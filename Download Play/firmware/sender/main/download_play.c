// DS Download Play framing follows GBATEK. The two-stage distribution
// sequence is cross-checked against FIX94's MIT-licensed Wii DS ROM Sender.
#include "download_play.h"
#include <string.h>
#include "esp_log.h"

static const char *DLP_TAG = "dlp";

// Beacon advertises 0x1FE-byte MP packets: six command bytes leave 0x1F8
// (504) bytes of ARM data. The client derives its expected packet count from
// this value. Sending 490 bytes caused it to boot with a truncated program.
#define CHUNK 504
#define GAME_ID 0x00400120u
#define FRAME_CAPACITY 600

static dlp_assets_t assets;
static dlp_transmit_fn transmit_frame;
static uint8_t host[6], client[6];
static uint16_t stream_id, sequence, packet;
static uint8_t name_mask, port_sequence;
static dlp_state_t state;
static uint64_t last_beacon, last_command, state_since, last_reply;
static uint32_t position;
static uint16_t station_blocks;
// Download Station stage, paced like FIX94's sender: got_reply is set by the
// MP reply that answers our latest CMD, and a send only counts once the
// client has answered it. The same variables serve the menu and the game.
static bool got_reply, menu_sent, menu_end, game_pre;
static unsigned menu_phase, menu_idle, sends_ok, reply_logs, length_bursts;
static uint64_t phase_since;
// Set to 1 to log the client's distinct replies during the station stage.
#ifndef DLP_TRACE_REPLIES
#define DLP_TRACE_REPLIES 0
#endif
static bool associated;
static uint8_t snippets[10][136];
static const uint8_t command_mac[6] = {3, 9, 0xBF, 0, 0, 0};
static const uint8_t ack_mac[6] = {3, 9, 0xBF, 0, 0, 3};

static uint16_t get16(const uint8_t *p) { return p[0] | ((uint16_t)p[1] << 8); }
static uint32_t get32(const uint8_t *p)
{
    return get16(p) | ((uint32_t)get16(p + 2) << 16);
}
static void put16(uint8_t *p, uint16_t value) { p[0] = value; p[1] = value >> 8; }
static void put32(uint8_t *p, uint32_t value)
{
    put16(p, value); put16(p + 2, value >> 16);
}
static bool range(size_t length, uint32_t offset, uint32_t count)
{
    return offset <= length && count <= length - offset;
}
static void change_state(dlp_state_t next, uint64_t now)
{
    state = next;
    state_since = now;
}
static uint16_t new_sequence(void)
{
    uint16_t result = sequence;
    sequence = (sequence + 2) & 0xFFF;
    return result;
}
static void ieee_header(uint8_t *out, uint16_t control, const uint8_t to[6],
                        const uint8_t from[6], const uint8_t bssid[6], uint16_t seq)
{
    memset(out, 0, 24);
    put16(out, control);
    memcpy(out + 4, to, 6);
    memcpy(out + 10, from, 6);
    memcpy(out + 16, bssid, 6);
    put16(out + 22, seq << 4);
}
size_t dlp_command_ack(uint8_t *out, size_t capacity, const uint8_t mac[6],
                       const uint8_t peer[6], uint16_t command_sequence)
{
    if (capacity < 28) return 0;
    ieee_header(out, 0x0218, ack_mac, mac, mac, (command_sequence + 1) & 0xFFF);
    put16(out + 24, 0);
    put16(out + 26, 0);
    (void)peer;
    return 28;
}
static void utf16(uint8_t *destination, const char *text, size_t capacity)
{
    for (size_t i = 0; i < capacity && text[i]; ++i)
        put16(destination + i * 2, (uint8_t)text[i]);
}
static void build_snippets(void)
{
    uint8_t advertisement[9 * 98] = {0};
    memcpy(advertisement, assets.palette, 32);
    memcpy(advertisement + 32, assets.icon, 512);
    advertisement[0x221] = 9;
    utf16(advertisement + 0x222, "DSPlayGBA", 10);
    advertisement[0x236] = 2;
    utf16(advertisement + 0x238, "HaxxStation", 48);
    utf16(advertisement + 0x298, "GBARunner3 cartridge boot", 96);
    for (unsigned i = 0; i < 10; ++i) {
        uint8_t *p = snippets[i];
        memset(p, 0, 136);
        memcpy(p, "\x00\x09\xBF\x00", 4);
        put16(p + 4, 10);
        put32(p + 8, 0x00400001);
        put32(p + 12, GAME_ID);
        put16(p + 16, stream_id);
        p[18] = 0x70;
        p[19] = 0x0B;
        put16(p + 20, 0x1FE);
        put16(p + 22, 8);
        put32(p + 24, GAME_ID);
        p[28] = i == 9 ? 2 : 0;
        p[30] = 1;
        p[31] = i;
        p[34] = i == 9 ? 0 : i;
        p[35] = i == 9 ? 0 : 9;
        put16(p + 36, i == 9 ? 1 : i == 8 ? 72 : 98);
        if (i < 9) memcpy(p + 38, advertisement + i * 98, 98);
        uint32_t sum = 0;
        for (unsigned offset = 34; offset < 136; offset += 2)
            sum += get16(p + offset);
        put16(p + 32, (uint16_t)~(sum + (sum >> 16)));
    }
}
static void beacon(uint64_t now)
{
    static const uint8_t broadcast[6] = {255, 255, 255, 255, 255, 255};
    uint8_t frame[200] = {0};
    ieee_header(frame, 0x0080, broadcast, host, host, new_sequence());
    memcpy(frame + 24, &now, 8);
    put16(frame + 32, 200);
    put16(frame + 34, 0x21);
    const uint8_t tags[] = {1, 2, 0x82, 0x84, 3, 1, 7, 5, 5, 0, 2, 0, 0, 0, 0xDD, 136};
    memcpy(frame + 36, tags, sizeof(tags));
    unsigned index = (unsigned)(now / 200000) % 10;
    uint8_t *info = frame + 36 + sizeof(tags);
    memcpy(info, snippets[index], 136);
    put16(info + 6, (uint16_t)(0u - (uint32_t)(now / 64)));
    transmit_frame(frame, 36 + sizeof(tags) + 136);
}
static void command(uint8_t flags, uint8_t halfwords, const uint8_t *data, size_t length)
{
    uint8_t frame[FRAME_CAPACITY];
    if (length > sizeof(frame) - 30) return;
    ieee_header(frame, 0x0228, command_mac, host, host, new_sequence());
    // Reserve the MP reply exchange in the IEEE Duration field. The previous
    // sender left this at zero, unlike the DS host CMD frame.
    put16(frame + 2, 512);
    put16(frame + 24, 0x0106);
    put16(frame + 26, 2);
    frame[28] = halfwords;
    frame[29] = flags;
    memcpy(frame + 30, data, length);
    transmit_frame(frame, length + 30);
}
static void simple_command(uint8_t type)
{
    // Working DS sender capture: 38-byte NameRequest, size=3 halfwords,
    // five reserved bytes and a two-byte slave footer.
    uint8_t data[8] = {type, 0, 0, 0, 0, 0, 2, 0};
    command(0x11, 3, data, sizeof(data));
}
static void station_idle(void)
{
    static const uint8_t data[8] = {0, 0, 0x48, 0, 2, 0, 2, 0};
    command(0x11, 3, data, sizeof(data));
}
static void signature(void)
{
    // The working sender transmits 266 bytes here: 24 IEEE + 6 MP header +
    // 236 command bytes. The five reserved bytes after the RSA block matter
    // for the Download Play client's boot metadata layout.
    uint8_t data[236] = {0};
    const uint8_t *s = assets.station;
    data[0] = 3;
    uint8_t *p = data + 1;
    put32(p, get32(s + 0x24));
    put32(p + 4, get32(s + 0x34));
    put32(p + 12, 0x027FFE00);
    put32(p + 16, 0x027FFE00);
    put32(p + 20, 0x160);
    put32(p + 28, get32(s + 0x28));
    put32(p + 32, get32(s + 0x28));
    put32(p + 36, get32(s + 0x2C));
    put32(p + 44, 0x022C0000);
    put32(p + 48, get32(s + 0x38));
    put32(p + 52, get32(s + 0x3C));
    put32(p + 56, 1);
    memcpy(p + 60, s + get32(s + 0x80), 136);
    data[233] = port_sequence++;
    put16(data + 234, 2);
    command(0x11, 0x75, data, sizeof(data));
}
static uint16_t blocks(uint32_t length) { return (length + CHUNK - 1) / CHUNK; }

// A short final block repeats the previous block and overwrites its prefix.
// This is the fixed-size block arrangement used by the Wii host.
static void program_block(uint16_t number)
{
    uint8_t data[CHUNK + 8] = {4, 0, 0};
    put16(data + 3, number);
    if (!number) {
        memcpy(data + 5, assets.station, 0x160);
        data[5 + 0x160] = port_sequence++;
        put16(data + 6 + 0x160, 2);
        command(0x11, 0xB3, data, 8 + 0x160);
        return;
    }
    uint32_t arm9_length = get32(assets.station + 0x2C);
    uint32_t arm7_length = get32(assets.station + 0x3C);
    uint16_t arm9_blocks = blocks(arm9_length);
    uint32_t start = get32(assets.station + 0x20);
    uint32_t length = arm9_length;
    unsigned block = number - 1;
    if (block >= arm9_blocks) {
        block -= arm9_blocks;
        start = get32(assets.station + 0x30);
        length = arm7_length;
    }
    if (block >= blocks(length)) return;
    uint32_t offset = block * CHUNK;
    if (length - offset < CHUNK && block) {
        memcpy(data + 5, assets.station + start + offset - CHUNK, CHUNK);
        memcpy(data + 5, assets.station + start + offset, length - offset);
    } else {
        size_t count = length - offset < CHUNK ? length - offset : CHUNK;
        memcpy(data + 5, assets.station + start + offset, count);
    }
    data[5 + CHUNK] = port_sequence++;
    put16(data + 6 + CHUNK, 2);
    command(0x11, 0xFF, data, sizeof(data));
}
// Every Download Station port message below follows the working flashcart
// capture: [halfwords][0x10|port][payload][sequence u16 LE][bitmap 02 00],
// with the port-1 idle message (03 11 00 00 48 00 02 00 02 00) in the same
// CMD frame. Sequence numbers count per port from 1; the client ignores a
// message whose sequence it has already seen.
static const uint8_t idle_port[10] = {3, 0x11, 0, 0, 0x48, 0, 2, 0, 2, 0};
static void station_length(size_t length, bool game)
{
    // Port 13 carries the menu length (sequence 1), then the game length
    // (sequence 2).
    uint8_t data[18];
    memcpy(data, idle_port + 2, 8);
    data[8] = 2;
    data[9] = 0x1d;
    put32(data + 10, length);
    put16(data + 14, game ? 2 : 1);
    put16(data + 16, 2);
    command(0x11, 3, data, sizeof(data));
}
static void station_chunk(bool game)
{
    // Menu: port 14, 30-byte packets. Game: port 15, 126-byte packets, led by
    // FIX94's 0xFFFE packet of 30 zero bytes. Both end with an empty packet
    // numbered 0xFFFF.
    const uint8_t *source = game ? assets.game : assets.menu;
    size_t total = game ? assets.game_length : assets.menu_length;
    size_t step = game ? 126 : 30;
    uint8_t port = game ? 0x1f : 0x1e;
    uint16_t number, sequence_number;
    size_t count;
    bool zeros = false;
    if (game && game_pre) {
        number = 0xFFFE;
        count = 30;
        zeros = true;
        sequence_number = 1;
    } else {
        number = menu_end ? 0xFFFF : packet;
        count = menu_end || position >= total ? 0 : total - position;
        if (count > step) count = step;
        sequence_number = packet + (game ? 2 : 1);
    }
    uint8_t data[8 + 2 + 2 + 126 + 4 + 10] = {0};
    uint8_t *part = data;
    bool lead_idle = !zeros && !menu_end && packet < 16;
    if (lead_idle) {
        memcpy(data, idle_port + 2, 8);
        part += 8;
        part[0] = count / 2 + 1;
        part[1] = port;
        part += 2;
    }
    put16(part, number);
    if (count && !zeros) memcpy(part + 2, source + position, count);
    put16(part + 2 + count, sequence_number);
    put16(part + 4 + count, 2);
    if (lead_idle) {
        command(0x11, 3, data, 8 + 2 + count + 6);
    } else {
        memcpy(part + 6 + count, idle_port, sizeof(idle_port));
        command(port, count / 2 + 1, data, count + 6 + sizeof(idle_port));
    }
}
bool dlp_init(const dlp_assets_t *input, const uint8_t mac[6], uint16_t stream,
              dlp_transmit_fn callback)
{
    if (!input || !callback || !mac || !input->station || !input->menu ||
        !input->game || !input->icon || !input->palette || input->station_length < 0x160 ||
        !range(input->station_length, get32(input->station + 0x80), 136) ||
        !range(input->station_length, get32(input->station + 0x20), get32(input->station + 0x2C)) ||
        !range(input->station_length, get32(input->station + 0x30), get32(input->station + 0x3C)) ||
        !input->menu_length || !input->game_length ||
        (input->menu_length & 1) || (input->game_length & 1)) return false;
    assets = *input;
    memcpy(host, mac, 6);
    stream_id = stream;
    transmit_frame = callback;
    state = DLP_WAITING;
    associated = false;
    sequence = packet = name_mask = port_sequence = 0;
    position = 0;
    last_beacon = last_command = last_reply = state_since = 0;
    station_blocks = blocks(get32(assets.station + 0x2C)) + blocks(get32(assets.station + 0x3C));
    build_snippets();
    return true;
}
void dlp_associate(const uint8_t peer[6], uint64_t now)
{
    memcpy(client, peer, 6);
    associated = true;
    name_mask = 0;
    packet = 0;
    position = 0;
    last_reply = now;
    change_state(DLP_USERNAME, now);
}
void dlp_disconnect(const uint8_t peer[6], uint64_t now)
{
    if (memcmp(peer, client, 6)) return;
    associated = false;
    if (state == DLP_BOOT) change_state(DLP_MENU_WAIT, now);
    else if (state != DLP_COMPLETE) change_state(DLP_WAITING, now);
}
void dlp_receive(const uint8_t *frame, size_t length, uint64_t now)
{
    if (length < 26 || memcmp(frame + 10, client, 6) || !associated) return;
    uint16_t control = get16(frame) & 0x03FC;
    if (control != 0x0118 && control != 0x0158) return;
    const uint8_t *reply = frame + 24;
    size_t reply_length = length - 24;
    unsigned port = reply[1] & 15;
    if (reply[0] * 2u + 2u > reply_length) return;
    last_reply = now;
    got_reply = true;
    bool menu_phase_state = state >= DLP_MENU_WAIT && state <= DLP_GAME_DATA;
    bool length_state = state == DLP_MENU_LENGTH || state == DLP_GAME_LENGTH;
    bool game_stage = state == DLP_GAME_LENGTH || state == DLP_GAME_DATA;
    if (DLP_TRACE_REPLIES && menu_phase_state && reply_logs < 48) {
        // Diagnostic: record what the Download Station client answers.
        static uint8_t previous[12];
        static size_t previous_length;
        size_t shown = reply_length < sizeof(previous) ? reply_length : sizeof(previous);
        if (shown != previous_length || memcmp(previous, reply, shown)) {
            memcpy(previous, reply, shown);
            previous_length = shown;
            ++reply_logs;
            char hex[sizeof(previous) * 2 + 1];
            for (size_t i = 0; i < shown; ++i) {
                static const char digits[] = "0123456789abcdef";
                hex[i * 2] = digits[reply[i] >> 4];
                hex[i * 2 + 1] = digits[reply[i] & 15];
            }
            hex[shown * 2] = 0;
            ESP_LOGI(DLP_TAG, "reply state=%d phase=%u packet=%u port=%u fc=%04x len=%u data=%s",
                     (int)state, menu_phase, (unsigned)packet, port, get16(frame),
                     (unsigned)reply_length, hex);
        }
    }
    if (length_state && (menu_phase == 0 || menu_phase == 2)) {
        // FIX94: 10 idle reply cycles before a length; after its ack, 60
        // before the menu data and 5 before the game data.
        if (++menu_idle >= (menu_phase ? (game_stage ? 5u : 60u) : 10u)) {
            if (menu_phase == 0) {
                menu_phase = 1;
                sends_ok = 0;
                menu_sent = false;
                phase_since = now;
            } else {
                position = packet = 0;
                sends_ok = 0;
                menu_sent = menu_end = false;
                game_pre = game_stage;
                change_state(game_stage ? DLP_GAME_DATA : DLP_MENU_DATA, now);
                ESP_LOGI(DLP_TAG, "%s data start after length ack", game_stage ? "game" : "menu");
            }
        }
    }
    if (port == 13 && reply_length >= 10) {
        if (!memcmp(reply + 2, "demomenu", 8)) {
            // The client repeats this request until its port-13 message is
            // acknowledged. FIX94 only starts the menu from the waiting
            // state; a restart resends identical sequence numbers, which the
            // client treats as duplicates. Restart only after a long stall.
            bool start = state != DLP_MENU_LENGTH && state != DLP_MENU_DATA &&
                         state != DLP_SELECTION;
            if (state == DLP_SELECTION && now - state_since > 5000000) start = true;
            if (start) {
                menu_phase = menu_idle = sends_ok = 0;
                menu_sent = menu_end = false;
                length_bursts = 0;
                change_state(DLP_MENU_LENGTH, now);
                phase_since = now;
                ESP_LOGI(DLP_TAG, "menu requested");
            }
        } else if (state == DLP_SELECTION && !memcmp(reply + 2, "rom0000d", 8)) {
            position = packet = 0;
            menu_phase = menu_idle = sends_ok = 0;
            menu_sent = menu_end = game_pre = false;
            length_bursts = 0;
            reply_logs = 0;
            change_state(DLP_GAME_LENGTH, now);
            phase_since = now;
            ESP_LOGI(DLP_TAG, "game selected (rom0000d): sending length %u",
                     (unsigned)assets.game_length);
        }
        return;
    }
    if ((state == DLP_MENU_LENGTH && port == 14) || (state == DLP_GAME_LENGTH && port == 15)) {
        if (menu_phase == 1) {
            ESP_LOGI(DLP_TAG, "%s length acknowledged on port %u after %u counted sends",
                     game_stage ? "game" : "menu", port, sends_ok);
            menu_phase = 2;
            menu_idle = 0;
        }
        return;
    }
    if (state == DLP_MENU_DATA || state == DLP_GAME_DATA) return;
    if (port != 1 || reply_length < 3) return;
    unsigned type = reply[2];
    if (state == DLP_USERNAME && type == 7 && reply_length >= 4 && reply[3] < 5) {
        name_mask |= 1 << reply[3];
        if (name_mask == 31) change_state(DLP_SIGNATURE, now);
    } else if (state == DLP_SIGNATURE && type == 8) {
        change_state(DLP_SIGNATURE_WAIT, now);
    } else if (state == DLP_PROGRAM && type == 9 && reply_length >= 7) {
        // Nintendo's port-1 reply carries received count followed by next wanted.
        uint16_t wanted = get16(reply + 5);
        if (wanted <= station_blocks) {
            packet = wanted;
            position = wanted;
        }
    } else if (state == DLP_PROGRAM && type == 10) {
        change_state(DLP_BOOT, now);
    } else if (state == DLP_BOOT && type == 11) {
        change_state(DLP_MENU_WAIT, now);
    }
}
void dlp_tick(uint64_t now)
{
    if (now - last_beacon >= 200000) {
        beacon(now);
        last_beacon = now;
        // Leave a listen window around each beacon.
        return;
    }
    if (!associated || now - last_command <
        (state == DLP_MENU_DATA || state == DLP_GAME_DATA ? 4000u : 6000u)) return;
    if (now - last_reply > 15000000) {
        associated = false;
        change_state(DLP_WAITING, now);
        return;
    }
    last_command = now;
    switch (state) {
    case DLP_USERNAME: simple_command(1); break;
    case DLP_SIGNATURE: signature(); break;
    case DLP_SIGNATURE_WAIT:
        simple_command(0);
        if (now - state_since >= 400000) change_state(DLP_PROGRAM, now);
        break;
    case DLP_PROGRAM: program_block(packet); break;
    case DLP_BOOT: simple_command(5); break;
    case DLP_MENU_LENGTH: case DLP_GAME_LENGTH: {
        bool game = state == DLP_GAME_LENGTH;
        bool answered = got_reply;
        got_reply = false;
        if (menu_phase != 1) { station_idle(); break; }
        // FIX94 sends a length 32 times, counting only sends that were
        // answered, then waits for the port-14/15 acknowledgement.
        if (menu_sent && answered) ++sends_ok;
        if (sends_ok < 32) {
            station_length(game ? assets.game_length : assets.menu_length, game);
            menu_sent = true;
        } else {
            station_idle();
            menu_sent = false;
            if (now - phase_since >= 500000) {
                ++length_bursts;
                ESP_LOGW(DLP_TAG, "no port-%u length ack yet; burst %u",
                         game ? 15u : 14u, length_bursts);
                sends_ok = 0;
                phase_since = now;
                if (length_bursts >= 6) {
                    ESP_LOGW(DLP_TAG, "starting %s data without length ack",
                             game ? "game" : "menu");
                    position = packet = 0;
                    menu_sent = menu_end = false;
                    game_pre = game;
                    change_state(game ? DLP_GAME_DATA : DLP_MENU_DATA, now);
                }
            }
        }
        break;
    }
    case DLP_MENU_DATA: case DLP_GAME_DATA: {
        bool game = state == DLP_GAME_DATA;
        size_t total = game ? assets.game_length : assets.menu_length;
        size_t step = game ? 126 : 30;
        bool answered = got_reply;
        got_reply = false;
        if (menu_sent && answered) ++sends_ok;
        // FIX94: the lead-in packet, the first packet and the end marker go
        // out 32 answered times, every other packet twice.
        unsigned needed = game_pre || packet == 0 || menu_end ? 32 : 2;
        if (sends_ok >= needed) {
            sends_ok = 0;
            if (game_pre) {
                game_pre = false;
            } else if (menu_end) {
                ESP_LOGI(DLP_TAG, "%s sent: %u packets", game ? "game" : "menu",
                         (unsigned)packet);
                menu_sent = false;
                change_state(game ? DLP_COMPLETE : DLP_SELECTION, now);
                station_idle();
                break;
            } else {
                position += total - position < step ? total - position : step;
                ++packet;
                if (position >= total) menu_end = true;
                if (game && !(packet % 200))
                    ESP_LOGI(DLP_TAG, "game data %u/%u bytes", (unsigned)position,
                             (unsigned)total);
            }
        }
        station_chunk(game);
        menu_sent = true;
        break;
    }
    case DLP_MENU_WAIT: case DLP_SELECTION: station_idle(); break;
    default: simple_command(0); break;
    }
}
dlp_state_t dlp_state(void) { return state; }
uint32_t dlp_position(void) { return position; }
