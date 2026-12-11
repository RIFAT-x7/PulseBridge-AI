#if !PB_SIMULATED
#include <Arduino.h>
#include <ArduinoJson.h>
#include <Preferences.h>
#include "board.hpp"
#include "adapters.hpp"

int recordButton = -1, statusLed = -1, sdCs = -1, sdMosi = -1, sdClk = -1, sdMiso = -1;
int audioBclk = -1, audioWs = -1, audioData = -1, pulseSda = -1, pulseScl = -1;

namespace {
const char *const keys[] = {"button","led","sd_cs","sd_mosi","sd_clk","sd_miso","i2s_bclk","i2s_ws","i2s_data","sda","scl"};
int *const pins[] = {&recordButton,&statusLed,&sdCs,&sdMosi,&sdClk,&sdMiso,&audioBclk,&audioWs,&audioData,&pulseSda,&pulseScl};
bool profile(const String &json, bool apply) {
    JsonDocument cfg;
    if (deserializeJson(cfg, json) || !cfg["board_verified"].is<bool>() ||
        !cfg["board_verified"].as<bool>()) return false;
    int values[11]{};
    uint64_t used = 0;
    for (int i = 0; i < 11; ++i) {
        JsonVariantConst item = cfg[keys[i]];
        if (!item.is<int>()) return false;
        int n = values[i] = item.as<int>();
        if (i >= 9 && n == -1) continue;
        // Conservative S3 shortlist excludes memory, strap, USB, UART and board LED pins.
        if (n < 1 || n > 42 || n == 3 || n == 19 || n == 20 || (n >= 22 && n <= 38)) return false;
        uint64_t bit = uint64_t(1) << n;
        if (used & bit) return false;
        used |= bit;
    }
    if ((values[9] < 0) != (values[10] < 0)) return false;
    if (apply) for (int i = 0; i < 11; ++i) *pins[i] = values[i];
    return true;
}
}
void loadBoardProfile() {
    Preferences config;
    if (config.begin("pb_board", true)) {
        profile(config.getString("pins", ""), true); config.end();
    }
}
// USB bench probe for an acoustic fixture. No examination, SD file or transmission.
static void microphoneProbe() {
    AudioSource &mic = audioSource();
    if (!mic.start(Assignment{})) { Serial.println("mic-test: I2S start failed"); return; }
    int16_t block[pb::chunk];
    unsigned frames = 0;
    int peak = 0;
    while (frames < pb::rate) {
        const size_t count = min(size_t(pb::rate - frames), size_t(pb::chunk));
        if (!mic.readBlock(block, count)) break;
        for (size_t i = 0; i < count; ++i) peak = max(peak, abs(int(block[i])));
        frames += count;
    }
    mic.stop();
    Serial.printf("mic-test: frames=%u peak_pcm16=%d\n", frames, peak);
}
void pollBoardProvisioning() {
    static String line;
    static bool discard = false;
    while (Serial.available()) {
        char c = Serial.read();
        if (c == '\r') continue;
        if (c != '\n') {
            if (line.length() < 512 && !discard) line += c; else discard = true;
            continue;
        }
        if (!discard && line.startsWith("pins ") && profile(line.substring(5), false)) {
            Preferences config;
            String json = line.substring(5);
            if (config.begin("pb_board", false) && config.putString("pins", json) == json.length()) {
                config.end(); Serial.println("board profile saved; restarting"); Serial.flush(); ESP.restart();
            }
        } else if (!discard && line == "mic-test") {
            microphoneProbe();
        } else Serial.println("invalid board command");
        line = ""; discard = false;
    }
}
#endif
