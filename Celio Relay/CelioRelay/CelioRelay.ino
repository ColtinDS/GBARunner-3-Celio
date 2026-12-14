#include <WiFi.h>
#include <WiFiUdp.h>
#include <esp_wifi.h>
#include "RubyWire.h"

constexpr uint16_t AP_PORT = 4210;
constexpr uint16_t DS_PORT = 4211;
constexpr char TO_RUBY[] = "TO_RUBY ";
const IPAddress dsAddress(192, 168, 4, 200);
WiFiUDP udp;
uint32_t epoch;
bool pongPending;
bool listening;

constexpr unsigned toRubyPrefix = sizeof(TO_RUBY) - 1;
char usbLine[toRubyPrefix + sizeof(RubyPeerPacket) * 2];
unsigned usbLength;
bool discardLine;

int hexDigit(char digit) {
    if (digit >= '0' && digit <= '9') return digit - '0';
    if (digit >= 'A' && digit <= 'F') return digit - 'A' + 10;
    return -1;
}

void sendDs(const void* data, unsigned length) {
    if (udp.beginPacket(dsAddress, DS_PORT)) {
        udp.write(static_cast<const uint8_t*>(data), length);
        udp.endPacket();
    }
}

void handleSerialLine() {
    if (usbLength == 4 && memcmp(usbLine, "PONG", 4) == 0 && pongPending) {
        sendDs("PONG", 4);
        pongPending = false;
        Serial.println("SENT_TO_DS PONG");
        return;
    }
    if (!epoch || (usbLength != toRubyPrefix + sizeof(RubyPacket) * 2 &&
                   usbLength != sizeof(usbLine)) || memcmp(usbLine, TO_RUBY, toRubyPrefix) != 0)
        return;
    const unsigned length = (usbLength - toRubyPrefix) / 2;
    RubyPeerPacket packet;
    auto* raw = reinterpret_cast<uint8_t*>(&packet);
    for (unsigned i = 0; i < length; ++i) {
        const unsigned start = toRubyPrefix + i * 2;
        const int hi = hexDigit(usbLine[start]);
        const int lo = hexDigit(usbLine[start + 1]);
        if (hi < 0 || lo < 0) return;
        raw[i] = (hi << 4) | lo;
    }
    if (packet.first.magic == RubyFromPc && packet.first.epoch == epoch)
        sendDs(raw, length);
}

void receiveDs(int length) {
    uint8_t raw[80];
    const bool expected = udp.remoteIP() == dsAddress && udp.remotePort() == DS_PORT;
    const int read = udp.read(raw, sizeof(raw));
    udp.clear();
    if (!expected || read != length || length <= 0) return;
    if (length == sizeof(RubyPacket) && raw[0] == 'D' && raw[1] == '1') {
        RubyPacket packet;
        memcpy(&packet, raw, sizeof(packet));
        if (!packet.epoch) return;
        epoch = packet.epoch;
        constexpr char hex[] = "0123456789ABCDEF";
        char line[] = "FROM_RUBY 0000000000000000000000000000000000000000000000000000000000000000";
        for (unsigned i = 0; i < sizeof(packet); ++i) {
            line[10 + i * 2] = hex[raw[i] >> 4];
            line[11 + i * 2] = hex[raw[i] & 15];
        }
        Serial.println(line);
    } else if (length == 8 && memcmp(raw, "DS-HELLO", 8) == 0) {
        // Keep the tracked epoch. Clearing it here dropped every valid TO_RUBY
        // reply that arrived between a DS-HELLO and the next D1 packet. The DS
        // already rejects replies from an old epoch, so nothing stale gets through.
        pongPending = true;
        Serial.println("FROM_DS DS-HELLO");
    } else if (length == 7 && memcmp(raw, "DS-IDLE", 7) == 0) {
        // Standby keepalive from the DS (Wi-Fi mode on, not in the Cable Club yet).
    } else if (length == 10 && memcmp(raw, "DS-PONG-OK", 10) == 0) {
        Serial.println("FROM_DS DS-PONG-OK");
    } else if (length >= 4 && memcmp(raw, "SIO", 3) == 0) {
        Serial.print("FROM_DS ");
        Serial.write(raw, length);
        Serial.println();
    }
}

void setup() {
    Serial.begin(115200);
    delay(1500);
    WiFi.mode(WIFI_AP);
#if CONFIG_SOC_WIFI_SUPPORT_5G
    // Dual-band chips (ESP32-C5): the DS only has 2.4 GHz 802.11b.
    WiFi.setBandMode(WIFI_BAND_MODE_2G_ONLY);
#endif
    // Open network on channel 1: the runner only scans channel 1.
    if (!WiFi.softAP("DSLINK-LAB", nullptr, 1)) {
        Serial.println("Access point failed");
        return;
    }
    Serial.printf("11b mode result: %d\n", static_cast<int>(esp_wifi_set_protocol(WIFI_IF_AP, WIFI_PROTOCOL_11B)));
    listening = udp.begin(AP_PORT);
    Serial.println(listening ? "Ruby Celio USB relay ready (" CONFIG_IDF_TARGET ")" : "Ruby relay UDP bind failed");
}

void loop() {
    if (!listening) return;
    const int length = udp.parsePacket();
    if (length > 0) receiveDs(length);
    while (Serial.available()) {
        const char c = Serial.read();
        if (c == '\r') continue;
        if (c == '\n') {
            if (!discardLine) handleSerialLine();
            usbLength = 0;
            discardLine = false;
        } else if (usbLength < sizeof(usbLine)) {
            usbLine[usbLength++] = c;
        } else {
            discardLine = true;
        }
    }
}
