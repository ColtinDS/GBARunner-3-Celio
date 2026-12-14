#ifdef GBAR3_S3_WIFI_TEST

#include "common.h"
#include "LinkWifi.h"
#include "S3WifiTest.h"
#include <string.h>
#include <libtwl/ipc/ipcFifoSystem.h>
#include <libtwl/spi/spiPmic.h>
#include <libtwl/sys/swi.h>
#include "SioTraceMailbox.h"
#include "RubyCelioMailbox.h"

namespace {

constexpr char kSsid[] = "DSLINK-LAB";
constexpr int kChannel = 1;
constexpr u8 kDsIp[] = {192, 168, 4, 200};
constexpr u8 kApIp[] = {192, 168, 4, 1};
constexpr u16 kDsPort = 4211;
constexpr u16 kApPort = 4210;
constexpr u8 kBroadcast[] = {255, 255, 255, 255, 255, 255};
constexpr u8 kSnapHeader[] = {0xaa, 0xaa, 0x03, 0, 0, 0};
constexpr unsigned kMacLength = 6;
constexpr unsigned kHeaderLength = 24;
constexpr unsigned kRetryFrames = 60;
constexpr unsigned kTestFrames = 60 * 30;
// Standby keepalive so the ESP32 access point does not drop an idle DS.
constexpr unsigned kKeepaliveFrames = 60 * 10;
// Wait before retrying after the radio failed to start.
constexpr unsigned kInitRetryFrames = 60 * 2;
constexpr u16 kToApData = 0x0108;
constexpr u16 kIpv4Type = 0x0800;
constexpr u16 kArpType = 0x0806;

enum class Stage : u8
{
    Idle, Scan, Authenticate, Associate, ResolveArp, WaitForPong, Confirm, HelloDone, TraceStart, Trace, CelioStart, Celio
};

Stage sStage = Stage::Idle;
unsigned sFrame = 0;
unsigned sNextSendFrame = 0;
u16 sIpId = 0;
bool sReplyToArp = false;
bool sRequestSent = false;
bool sChordHeld = false;
bool sStandaloneHello = false;
// Stage to go back to after the access point dropped the DS and it rejoined.
Stage sResumeStage = Stage::Idle;
// DS-HELLOs sent without a PONG since the last (re)join.
unsigned sHelloAttempts = 0;
constexpr unsigned kHelloAttemptsBeforeRejoin = 5;
// Wi-Fi mode: toggled with L+R+SELECT. The Cable Club link only runs while it is on.
// While it is on, the power LED blinks and the DS stays joined to the ESP32.
bool sWifiMode = false;
unsigned sInitRetryDelay = 0;
enum class Hello : u8 { Idle, Send, WaitPong, Confirm };
Hello sHello = Hello::Idle;
unsigned sHelloNext = 0;
unsigned sHelloDeadline = 0;
u8 sBssid[kMacLength];
u8 sPeerMac[kMacLength];
u8 sArpRequester[kMacLength];
volatile SioTraceMailbox* volatile sTrace;
u32 sTraceSequence;
u32 sRubyHooksSeen;
unsigned sProbeDeadline;
bool sProbeReported;
RubyMailbox* volatile sRubyBox;
u32 sRadioRequest;
u32 sRadioTick;
u32 sRubyEpoch;
unsigned sRubyReplyAt;
unsigned sRubyStopAt;
RubyPacket sPcState;
u32 sRubySent;
u32 sRubyHighestSent;
unsigned sRubyRetryAt;
u32 sRubyPeerAck;
u32 sRubyPeerHigh;
u32 sRubyPeerPending[RubySendWindow];
constexpr unsigned kRubyRetryFrames = RubySendWindow;

void setRubyMailbox(u32, u32 data, void*)
{
    const u32 address = data << 5;
    if (!sRubyBox && address >= 0x02040000 && address <= 0x02200000 - sizeof(RubyMailbox))
        sRubyBox = reinterpret_cast<RubyMailbox*>(address);
}

void setRubyInput(const RubyPacket& packet)
{
    if (memcmp(&sPcState, &packet, sizeof(packet)) == 0)
        return;
    sPcState = packet;
    auto& slot = sRubyBox->fromPc;
    const u32 version = slot.version;
    slot.version = version + 1;
    rubyMemoryBarrier();
    slot.packet = packet;
    rubyMemoryBarrier();
    slot.version = version + 2;
}

RubyPacket rubyOutput()
{
    RubyPacket packet{};
    const auto& slot = sRubyBox->fromDs;
    const u32 version = slot.version;
    if (!(version & 1u))
    {
        rubyMemoryBarrier();
        packet = slot.packet;
        rubyMemoryBarrier();
        if (version == slot.version && packet.magic == RubyFromDs && packet.epoch == sRubyEpoch)
            return packet;
    }
    packet = {};
    packet.magic = RubyFromDs;
    packet.epoch = sRubyEpoch;
    return packet;
}

void resetRubyTransport(u32 epoch)
{
    sRubyEpoch = epoch;
    sRubyReplyAt = sFrame;
    sRubyStopAt = 0;
    sRubySent = 0;
    sRubyHighestSent = 0;
    sRubyRetryAt = 0;
    sRubyPeerAck = 0;
    sRubyPeerHigh = 0;
    memset(sRubyPeerPending, 0, sizeof(sRubyPeerPending));
    RubyPacket packet{};
    packet.magic = RubyFromPc;
    packet.epoch = epoch;
    setRubyInput(packet);
}

void acceptRubyPeer(RubyPeerPacket& incoming, bool multiPeer)
{
    const u32 delivered = rubyOutput().acknowledgment;
    if (delivered > sRubyPeerAck && delivered <= sRubyPeerHigh)
        sRubyPeerAck = delivered;

    auto& packet = incoming.first;
    const u32 sequence = packet.sequence;
    if (sequence > sRubyPeerHigh && sequence - sRubyPeerAck <= RubySendWindow)
    {
        const unsigned index = (sequence - 1) % RubySendWindow;
        if (sRubyPeerPending[index] != sequence)
        {
            auto& words = sRubyBox->peerCommands[index];
            memcpy(words, packet.words, sizeof(packet.words));
            if (multiPeer)
                memcpy(words + 8, incoming.extraWords, sizeof(incoming.extraWords));
            sRubyPeerPending[index] = sequence;
        }
        while (sRubyPeerHigh - sRubyPeerAck < RubySendWindow &&
               sRubyPeerPending[sRubyPeerHigh % RubySendWindow] == sRubyPeerHigh + 1)
            ++sRubyPeerHigh;
    }
    // Publish the contiguous high-water mark only after writing the payloads.
    packet.sequence = sRubyPeerHigh;
    memset(packet.words, 0, sizeof(packet.words));
}

void setTraceMailbox(u32, u32 data, void*)
{
    const u32 address = data << 5;
    if (!sTrace && address >= 0x02040000 && address <= 0x02200000 - sizeof(SioTraceMailbox))
        sTrace = reinterpret_cast<volatile SioTraceMailbox*>(address);
}

u16 readBe16(const u8* bytes)
{
    return (u16)((bytes[0] << 8) | bytes[1]);
}

u16 readLe16(const u8* bytes)
{
    return (u16)(bytes[0] | (bytes[1] << 8));
}

void writeBe16(u8* bytes, u16 value)
{
    bytes[0] = value >> 8;
    bytes[1] = value & 0xff;
}

u16 ipv4Checksum(const u8* bytes, unsigned length)
{
    u32 sum = 0;
    for (unsigned i = 0; i < length; i += 2)
        sum += readBe16(bytes + i);
    while (sum >> 16)
        sum = (sum & 0xffff) + (sum >> 16);
    return (u16)~sum;
}

void enter(Stage stage)
{
    sStage = stage;
    sNextSendFrame = sFrame;
}

bool sendFrame(u16 control, const u8* thirdAddress, const u8* body, unsigned length)
{
    u8 frame[24 + 8 + 20 + 8 + sizeof(RubyPacket)] = {};
    if (length > sizeof(frame) - kHeaderLength)
        return false;
    frame[0] = control & 0xff;
    frame[1] = control >> 8;
    memcpy(frame + 4, sBssid, kMacLength);
    memcpy(frame + 10, gLinkWifiMac, kMacLength);
    memcpy(frame + 16, thirdAddress, kMacLength);
    memcpy(frame + kHeaderLength, body, length);
    return lwifi_sendInfrastructure(frame, kHeaderLength + length);
}

bool sendAuth()
{
    constexpr u8 body[] = {0, 0, 1, 0, 0, 0}; // Open-system auth, transaction 1.
    return sendFrame(0x00b0, sBssid, body, sizeof(body));
}

bool sendAssociation()
{
    constexpr unsigned ssidLength = sizeof(kSsid) - 1;
    constexpr u8 rates[] = {1, 4, 0x82, 0x84, 0x8b, 0x96}; // as in 1.1.0: the ESP32 AP expects all 11b basic rates
    u8 body[6 + ssidLength + sizeof(rates)] = {1, 0, 10, 0, 0, ssidLength};
    memcpy(body + 6, kSsid, ssidLength);
    memcpy(body + 6 + ssidLength, rates, sizeof(rates));
    return sendFrame(0, sBssid, body, sizeof(body));
}

bool sendArp(bool reply)
{
    u8 body[8 + 28] = {};
    memcpy(body, kSnapHeader, sizeof(kSnapHeader));
    writeBe16(body + 6, kArpType);
    u8* arp = body + 8;
    writeBe16(arp, 1); // Ethernet hardware address.
    writeBe16(arp + 2, kIpv4Type);
    arp[4] = kMacLength;
    arp[5] = sizeof(kDsIp);
    writeBe16(arp + 6, reply ? 2 : 1);
    memcpy(arp + 8, gLinkWifiMac, kMacLength);
    memcpy(arp + 14, kDsIp, sizeof(kDsIp));
    if (reply)
        memcpy(arp + 18, sArpRequester, kMacLength);
    memcpy(arp + 24, kApIp, sizeof(kApIp));
    return sendFrame(kToApData, reply ? sArpRequester : kBroadcast, body, sizeof(body));
}

bool sendUdp(const char* message, unsigned length)
{
    constexpr unsigned ipHeader = 20;
    constexpr unsigned udpHeader = 8;
    u8 body[8 + ipHeader + udpHeader + sizeof(RubyPacket)] = {};
    if (length > sizeof(RubyPacket))
        return false;
    memcpy(body, kSnapHeader, sizeof(kSnapHeader));
    writeBe16(body + 6, kIpv4Type);
    u8* ip = body + 8;
    ip[0] = 0x45;
    writeBe16(ip + 2, ipHeader + udpHeader + length);
    writeBe16(ip + 4, ++sIpId);
    ip[8] = 64;
    ip[9] = 17; // UDP.
    memcpy(ip + 12, kDsIp, sizeof(kDsIp));
    memcpy(ip + 16, kApIp, sizeof(kApIp));
    writeBe16(ip + 10, ipv4Checksum(ip, ipHeader));

    u8* udp = ip + ipHeader;
    writeBe16(udp, kDsPort);
    writeBe16(udp + 2, kApPort);
    writeBe16(udp + 4, udpHeader + length);
    // A zero UDP checksum is permitted for IPv4.
    memcpy(udp + udpHeader, message, length);
    return sendFrame(kToApData, sPeerMac, body, 8 + ipHeader + udpHeader + length);
}

bool isLabBeacon(const u8* frame, unsigned length)
{
    constexpr unsigned ssidLength = sizeof(kSsid) - 1;
    if (length < 36 || (readLe16(frame + 34) & 0x0011) != 1)
        return false; // Require an open infrastructure AP.
    for (unsigned offset = 36; offset + 2 <= length;)
    {
        const unsigned size = frame[offset + 1];
        if (offset + 2 + size > length)
            return false;
        if (frame[offset] == 0 && size == ssidLength &&
            memcmp(frame + offset + 2, kSsid, ssidLength) == 0)
            return true;
        offset += 2 + size;
    }
    return false;
}

void receiveArp(const u8* arp, unsigned length)
{
    if (length < 28 || readBe16(arp) != 1 || readBe16(arp + 2) != kIpv4Type ||
        arp[4] != kMacLength || arp[5] != sizeof(kDsIp) ||
        memcmp(arp + 14, kApIp, sizeof(kApIp)) != 0 ||
        memcmp(arp + 24, kDsIp, sizeof(kDsIp)) != 0)
        return;

    const u16 operation = readBe16(arp + 6);
    if (operation == 1)
    {
        memcpy(sArpRequester, arp + 8, kMacLength);
        sReplyToArp = true;
    }
    else if (operation == 2 && sStage == Stage::ResolveArp &&
        memcmp(arp + 18, gLinkWifiMac, kMacLength) == 0)
    {
        memcpy(sPeerMac, arp + 8, kMacLength);
        enter(Stage::WaitForPong);
    }
}

const u8* udpPayload(const u8* ip, unsigned length, unsigned& payloadLength)
{
    if (length < 20 || (ip[0] >> 4) != 4 || ip[9] != 17 ||
        (readBe16(ip + 6) & 0x3fff) ||
        memcmp(ip + 12, kApIp, sizeof(kApIp)) != 0 ||
        memcmp(ip + 16, kDsIp, sizeof(kDsIp)) != 0)
        return nullptr;
    const unsigned headerLength = (ip[0] & 0xf) * 4;
    const unsigned totalLength = readBe16(ip + 2);
    if (headerLength < 20 || totalLength < headerLength + 8 ||
        totalLength > length || ipv4Checksum(ip, headerLength) != 0)
        return nullptr;
    const u8* udp = ip + headerLength;
    if (readBe16(udp) != kApPort || readBe16(udp + 2) != kDsPort ||
        readBe16(udp + 4) != totalLength - headerLength)
        return nullptr;
    payloadLength = totalLength - headerLength - 8;
    return udp + 8;
}

void receiveFrame(const u8* frame, u32 length)
{
    const u16 control = readLe16(frame);
    if (sStage == Stage::Scan)
    {
        if (control == 0x0080 && isLabBeacon(frame, length))
        {
            memcpy(sBssid, frame + 16, kMacLength);
            lwifi_setInfrastructureBssid(sBssid);
            enter(Stage::Authenticate);
        }
        return;
    }

    if (memcmp(frame + 10, sBssid, kMacLength) != 0)
        return;
    const bool addressedToDs = memcmp(frame + 4, gLinkWifiMac, kMacLength) == 0;
    // The access point dropped the DS (deauthentication or disassociation):
    // rejoin straight away instead of talking into the void until a timeout.
    const u16 subtype = control & 0x00fc;
    if (addressedToDs && sStage > Stage::Associate && (subtype == 0x00c0 || subtype == 0x00a0))
    {
        if (sStage >= Stage::HelloDone)
            sResumeStage = sStage; // keep standby or the running Celio session
        sHelloAttempts = 0;
        enter(Stage::Authenticate);
        return;
    }
    if (sStage == Stage::Authenticate && addressedToDs && (control & 0x43ff) == 0x00b0 &&
        length >= 30 && readLe16(frame + 24) == 0 &&
        readLe16(frame + 26) == 2 && readLe16(frame + 28) == 0)
    {
        enter(Stage::Associate);
        return;
    }
    if (sStage == Stage::Associate && addressedToDs && (control & 0x43ff) == 0x0010 &&
        length >= 30 && readLe16(frame + 26) == 0)
    {
        lwifi_setInfrastructureAid(readLe16(frame + 28));
        if (sResumeStage != Stage::Idle)
        {
            // Rejoined after being dropped: the relay already knows us.
            const Stage resume = sResumeStage;
            sResumeStage = Stage::Idle;
            enter(resume);
        }
        else
            enter(Stage::ResolveArp);
        return;
    }

    if (sStage < Stage::ResolveArp || length < kHeaderLength + 8 ||
        (control & 0xc7ff) != 0x0208 || (frame[22] & 0xf) ||
        (!addressedToDs && memcmp(frame + 4, kBroadcast, kMacLength) != 0))
        return;
    const u8* body = frame + kHeaderLength;
    if (memcmp(body, kSnapHeader, sizeof(kSnapHeader)) != 0)
        return;
    const u16 type = readBe16(body + 6);
    const unsigned packetLength = length - kHeaderLength - 8;
    if (type == kArpType)
        receiveArp(body + 8, packetLength);
    else if (type == kIpv4Type && addressedToDs)
    {
        unsigned bytes;
        const u8* payload = udpPayload(body + 8, packetLength, bytes);
        if (!payload)
            return;
        if (sStage == Stage::WaitForPong && sRequestSent && bytes == 4 && memcmp(payload, "PONG", 4) == 0)
            enter(Stage::Confirm);
        else if (sStage == Stage::Celio && sHello == Hello::WaitPong &&
                 bytes == 4 && memcmp(payload, "PONG", 4) == 0)
            sHello = Hello::Confirm;
        else if (sStage == Stage::Celio && (bytes == sizeof(RubyPacket) || bytes == sizeof(RubyPeerPacket)))
        {
            RubyPeerPacket incoming;
            memcpy(&incoming, payload, bytes);
            auto& packet = incoming.first;
            const unsigned players = rubyPlayerCount(packet.flags);
            const bool multiPeer = bytes == sizeof(RubyPeerPacket);
            if (packet.magic == RubyFromPc && packet.epoch == sRubyEpoch &&
                !(packet.flags & ~1023u) && players <= RubyMaxPlayers &&
                rubyPlayerSeat(packet.flags) < players &&
                multiPeer == (players > 2 && packet.sequence != 0) &&
                packet.acknowledgment <= sRubyHighestSent)
            {
                sRubyReplyAt = sFrame;
                if (packet.acknowledgment > sPcState.acknowledgment)
                    sRubyRetryAt = sFrame + kRubyRetryFrames;
                else
                    packet.acknowledgment = sPcState.acknowledgment;
                packet.flags |= sPcState.flags;
                if ((packet.flags & RubyStopped) && (!sRubyStopAt || sFrame + 8 < sRubyStopAt))
                    sRubyStopAt = sFrame + 8;
                acceptRubyPeer(incoming, multiPeer);
                setRubyInput(packet);
            }
        }
    }
}

void setWifiLed(bool on)
{
    // SystemIpcService's thread also talks to the PMIC (backlights). Keep this
    // read-modify-write in one piece so the two SPI transfers can't interleave.
    auto& ime = *reinterpret_cast<volatile u32*>(0x04000208);
    const u32 previousIme = ime;
    ime = 0;
    pmic_setPowerLedBlink(on ? PMIC_CONTROL_POWER_LED_BLINK_SLOW : PMIC_CONTROL_POWER_LED_BLINK_NONE);
    ime = previousIme;
}

bool startTest(bool standaloneHello)
{
    // In DSi mode (TWiLight Menu++ on DSi/3DS) the NTR radio must be selected first.
    if (isDSiMode() && !lwifi_selectNtrMode())
        return false;
    u32 pins;
    u32 power;
    if (lwifi_init(kChannel, &pins, &power) != LWIFI_OK)
    {
        lwifi_restoreMode();
        return false;
    }
    sFrame = 0;
    sIpId = 0;
    sReplyToArp = false;
    sRequestSent = false;
    sResumeStage = Stage::Idle;
    sHelloAttempts = 0;
    sStandaloneHello = standaloneHello;
    sHello = Hello::Idle;
    lwifi_setInfrastructureBssid(nullptr);
    enter(Stage::Scan);
    return true;
}

void shutdownRadio()
{
    if (sStage == Stage::Idle)
        return;
    auto* box = sRubyBox;
    if (box)
    {
        box->radioActive = 0;
        setRubyInput({});
    }
    if (sTrace)
    {
        sTrace->request = 0;
        sTrace->probeRequest = 0;
    }
    sHello = Hello::Idle;
    if (sStage > Stage::Associate)
    {
        // Tell the ESP32 we are leaving (deauthentication, reason 3), so the next
        // join with the same MAC address starts clean. Give the MAC time to send it.
        constexpr u8 reason[] = {3, 0};
        if (sendFrame(0x00c0, sBssid, reason, sizeof(reason)))
            swi_waitByLoop(67109); // ~8 ms
    }
    sResumeStage = Stage::Idle;
    lwifi_stopInfrastructure();
    lwifi_restoreMode();
    enter(Stage::Idle);
}

void requestTrace(volatile SioTraceMailbox& box)
{
    // Zero disables capture. Keep session requests distinct across chord presses.
    if (++sTraceSequence == 0)
        ++sTraceSequence;
    box.request = sTraceSequence;
}

void sendTrace()
{
    auto* box = sTrace;
    const bool acknowledged = box->probeAck == box->probeRequest;
    if (!sProbeReported && (acknowledged || sFrame >= sProbeDeadline))
    {
        const char* message = "SIO-IPC-TIMEOUT";
        if (acknowledged)
            message = box->rubyPatchInstalled ? "SIO-IPC-OK RFU1" : "SIO-IPC-OK RFU0";
        sProbeReported = sendUdp(message, 15);
        return;
    }
    if (acknowledged && box->rubyPatchInstalled)
    {
        const u32 hooks = box->rubyHookMask & 15u;
        const bool emptySummary = !hooks && sFrame >= kTestFrames - 8;
        if (hooks != sRubyHooksSeen || emptySummary)
        {
            char line[] = "SIO-RUBY-HOOK 0";
            line[sizeof(line) - 2] = "0123456789ABCDEF"[hooks];
            if (sendUdp(line, sizeof(line) - 1))
            {
                sRubyHooksSeen = hooks;
                if (emptySummary)
                    sNextSendFrame = kTestFrames;
            }
            return;
        }
    }
    if (box->completed != sTraceSequence)
        return;
    const u32 sample = box->sample;
    constexpr char hex[] = "0123456789ABCDEF";
    char line[] = "SIO 0000 0000";
    for (unsigned i = 0; i < 4; ++i)
    {
        line[4 + i] = hex[(sample >> (28 - 4 * i)) & 15];
        line[9 + i] = hex[(sample >> (12 - 4 * i)) & 15];
    }
    if (sendUdp(line, sizeof(line) - 1))
    {
        requestTrace(*box);
        sNextSendFrame = sFrame + 4;
    }
}

bool sendActiveHello()
{
    if (sHello == Hello::Idle)
        return false;
    if (sFrame >= sHelloDeadline)
    {
        sHello = Hello::Idle;
        return false;
    }
    if (sHello == Hello::Confirm)
    {
        if (!sendUdp("DS-PONG-OK", 10))
            return false;
        sHello = Hello::Idle;
        return true;
    }
    if (sFrame < sHelloNext || !sendUdp("DS-HELLO", 8))
        return false;
    sHello = Hello::WaitPong;
    // Allow game packets to restore the S3's tracked epoch between retries.
    sHelloNext = sFrame + 12;
    return true;
}

void sendForStage()
{
    bool sent = false;
    switch (sStage)
    {
        case Stage::Authenticate:
            sent = sendAuth();
            break;
        case Stage::Associate:
            sent = sendAssociation();
            break;
        case Stage::ResolveArp:
            sent = sendArp(false);
            break;
        case Stage::WaitForPong:
            if (sHelloAttempts >= kHelloAttemptsBeforeRejoin)
            {
                // No PONG for ~5 s: the relay may have dropped us silently. Rejoin.
                sHelloAttempts = 0;
                enter(Stage::Authenticate);
                return;
            }
            sent = sendUdp("DS-HELLO", 8);
            sRequestSent |= sent;
            if (sent)
                ++sHelloAttempts;
            break;
        case Stage::Confirm:
            if (sendUdp("DS-PONG-OK", 10))
            {
                enter(sStandaloneHello ? Stage::HelloDone : Stage::CelioStart);
                sNextSendFrame = sFrame + 12; // Let the MAC finish transmitting.
            }
            return;
        case Stage::CelioStart:
        {
            resetRubyTransport(sRadioTick ? sRadioTick : 1u);
            sRubyBox->radioActive = sRadioRequest;
            sRubyReplyAt = 0;
            enter(Stage::Celio);
            return;
        }
        case Stage::Celio:
        {
            RubyPacket packet = rubyOutput();
            const u32 newest = packet.sequence;
            const u32 ack = sPcState.acknowledgment;
            if (packet.flags & RubyReopen)
            {
                if (ack < newest)
                    packet.flags &= ~RubyReopen;
                else if (sPcState.flags & RubyRestart)
                {
                    resetRubyTransport(rubyNextEpoch(sRubyEpoch));
                    return;
                }
            }
            if (sRubySent < ack || (sRubySent > ack && sFrame >= sRubyRetryAt))
                sRubySent = ack;
            packet.sequence = 0;
            packet.flags |= RubyPeerWindow | RubyMultiPeer;
            if ((sPcState.flags & RubyLinked) && !(packet.flags & RubyClosed) &&
                sRubySent < newest && sRubySent - ack < RubySendWindow)
            {
                packet.sequence = sRubySent + 1;
                memcpy(packet.words, sRubyBox->commands[sRubySent % RubyCommandQueue],
                       sizeof(packet.words));
            }
            if (sendUdp(reinterpret_cast<const char*>(&packet), sizeof(packet)))
            {
                if (packet.sequence)
                {
                    if (sRubySent == ack)
                        sRubyRetryAt = sFrame + kRubyRetryFrames;
                    sRubySent = packet.sequence;
                    if (sRubySent > sRubyHighestSent)
                        sRubyHighestSent = sRubySent;
                }
                sNextSendFrame = sFrame + ((sPcState.flags & RubyLinked) ? 1 : 3);
            }
            return;
        }
        case Stage::HelloDone:
            // Connected and waiting for the Cable Club. The relay ignores this packet.
            if (sendUdp("DS-IDLE", 7))
                sNextSendFrame = sFrame + kKeepaliveFrames;
            return;
        case Stage::TraceStart:
            if (sTrace && sendUdp("SIO-TRACE-READY", 15))
            {
                sRubyHooksSeen = 0;
                sProbeDeadline = sFrame + 60;
                sProbeReported = false;
                requestTrace(*sTrace);
                sTrace->probeRequest = sTraceSequence;
                enter(Stage::Trace);
            }
            return;
        case Stage::Trace:
            sendTrace();
            return;
        default:
            return;
    }
    if (sent)
        sNextSendFrame = sFrame + kRetryFrames;
}

} // namespace

void s3WifiTestRegister()
{
    ipc_setChannelHandler(SIO_TRACE_CHANNEL, setTraceMailbox, nullptr);
    ipc_setChannelHandler(RubyIpcChannel, setRubyMailbox, nullptr);
}

void s3WifiTestOnVBlank(bool rubyStarted)
{
    ++sRadioTick;
    constexpr u16 buttons = KEY_L | KEY_R | KEY_SELECT;
    const bool chord = (REG_KEYINPUT & buttons) == 0;
    const bool togglePressed = chord && !sChordHeld && rubyStarted;
    sChordHeld = chord;

    auto* box = sRubyBox;
    const u32 request = box ? box->radioRequest : 0;
    const bool newRequest = rubyStarted && request && request != sRadioRequest;

    if (togglePressed)
    {
        if (sWifiMode)
        {
            // Wi-Fi off: leave the ESP32 and power the radio down.
            sWifiMode = false;
            shutdownRadio();
            setWifiLed(false);
            return;
        }
        sWifiMode = true;
        sInitRetryDelay = 0;
        setWifiLed(true);
    }

    if (sStage == Stage::Idle)
    {
        // Wi-Fi only runs while Wi-Fi mode is on. A Cable Club request made while it
        // is off is picked up as soon as the player switches it on.
        if (!sWifiMode)
            return;
        if (sInitRetryDelay)
        {
            --sInitRetryDelay;
            return;
        }
        if (newRequest)
        {
            if (startTest(false))
                sRadioRequest = request;
            else
                sInitRetryDelay = kInitRetryFrames;
        }
        else if (!startTest(true))
        {
            // Join the ESP32 (round trip check), then stay connected in standby.
            sInitRetryDelay = kInitRetryFrames;
        }
    }
    else if (sStandaloneHello && newRequest)
    {
        sRadioRequest = request;
        sStandaloneHello = false;
        if (sStage == Stage::HelloDone)
        {
            // Restart the frame counter so the Celio start-up timeout is measured
            // from now, not from when standby began.
            sFrame = 0;
            sStage = Stage::CelioStart;
            sNextSendFrame = 12; // Preserve the confirmation transmit delay.
        }
    }
    if (sStage == Stage::Idle)
        return;

    ++sFrame;
    const bool useRuby = !sStandaloneHello;
    // A canceled request can stop immediately before UDP, or leave a short
    // window for the bridge to acknowledge the game's terminal packet.
    const bool canceled = useRuby && request != sRadioRequest;
    if (canceled && !request && sStage == Stage::Celio && !sRubyStopAt)
        sRubyStopAt = sFrame + 60;
    // Standby (HelloDone) never times out; the keepalive keeps the AP association.
    const bool expired = sStage == Stage::Celio
        ? (sRubyReplyAt ? sFrame - sRubyReplyAt >= 60 * 5 : sFrame >= 60 * 120)
        : (sStage != Stage::HelloDone && sFrame >= kTestFrames);
    if (expired || (canceled && (request || sStage != Stage::Celio)) ||
        (sStage == Stage::Celio && sRubyStopAt && sFrame >= sRubyStopAt))
    {
        // With Wi-Fi mode still on, the next VBlank reconnects and returns to standby.
        shutdownRadio();
        return;
    }
    lwifi_pollInfrastructure(receiveFrame);
    if (sReplyToArp)
    {
        if (sendArp(true))
            sReplyToArp = false;
        return;
    }
    if (sStage == Stage::Celio && sendActiveHello())
        return;
    if (sFrame >= sNextSendFrame)
        sendForStage();
}

#endif
