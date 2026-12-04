#include <Arduino.h>
#include <Preferences.h>
#include <esp_system.h>
#include <esp_task_wdt.h>
#include "adapters.hpp"
#include "board.hpp"

namespace {
Preferences settings;
pb::State state = pb::State::idle;
Assignment active;
uint32_t pollTime = 0, sendTime = 0;
unsigned failures = 0;
bool mounted = false, previousButton = false;
const char *name(pb::State s) {
    switch (s) {
        case pb::State::idle: return "idle";
        case pb::State::capturing: return "capturing";
        case pb::State::queued: return "queued";
        case pb::State::sending: return "sending";
        case pb::State::fault: return "fault";
    }
    return "invalid";
}
void change(pb::Event e) {
    auto next = pb::transition(state, e);
    if (next != state) {
        state = next;
        Serial.printf("state %s\n", name(state));
        if (statusLed >= 0) digitalWrite(statusLed, state == pb::State::capturing || state == pb::State::sending);
    }
}

bool saveAssignment(const Assignment &a) {
    JsonDocument d; d["id"] = a.id; d["mode"] = a.mode; d["site"] = a.site; d["duration"] = a.seconds;
    String json; serializeJson(d, json);
    return settings.putString("assignment", json) == json.length();
}
void restoreAssignment() {
    JsonDocument d;
    if (deserializeJson(d, settings.getString("assignment", ""))) return;
    active.id = d["id"] | ""; active.mode = d["mode"] | "";
    active.site = d["site"] | ""; active.seconds = d["duration"] | 0u;
    if (!active.valid()) active = Assignment{};
}

void refreshAssignment() {
    Assignment updated;
    if (!networkTransport().assignment(updated)) return;
    if (updated.id == active.id && updated.mode == active.mode &&
        updated.site == active.site && updated.seconds == active.seconds) return;
    if (saveAssignment(updated)) active = updated;
    else fault("assignment_cache");
}

void captureIfRequested() {
    bool pressed = digitalRead(recordButton) == LOW;
    bool edge = pressed && !previousButton;
    previousButton = pressed;
    if (!edge) return;
    if (!active.valid() || cardStorage().hasExam(active.id)) { fault("no_new_assignment"); return; }
    change(pb::Event::reset); change(pb::Event::start);
    if (cardStorage().capture(active, audioSource(), pulseSource())) change(pb::Event::ready);
    else change(pb::Event::error);
    sendTime = millis();
}

void recoverAndSend() {
    Recording next;
    if (!cardStorage().next(next)) {
        if (state == pb::State::queued) change(pb::Event::reset);
        sendTime = millis() + 5000; return;
    }
    change(pb::Event::ready);
    if (!connectedAndTimed() || demoMode()) { sendTime = millis() + 10000; return; }
    File f = cardStorage().payload(next);
    change(pb::Event::send);
    UploadResult result = f ? networkTransport().transmit(next, f) : UploadResult::retry;
    f.close();
    if (result == UploadResult::held && cardStorage().hold(next)) {
        fault("server_rejected_recording"); change(pb::Event::reset);
        sendTime = millis(); return;
    }
    if (result == UploadResult::accepted) {
        if (cardStorage().acknowledge(next)) {
            failures = 0; change(pb::Event::ack); pollTime = 0;
            sendTime = millis(); return;
        }
        fault("ack_storage");
    }
    change(pb::Event::retry);
    sendTime = millis() + pb::retryMs(failures++);
}
}
void fault(const char *code) { Serial.printf("fault %s\n", code); }

void setup() {
    Serial.begin(115200);
    esp_task_wdt_init(30, true);
    if (esp_task_wdt_status(nullptr) != ESP_OK) esp_task_wdt_add(nullptr);
    Serial.printf("PulseBridge %s; reset reason %d\n", PB_SIMULATED ? "SIMULATED" : "hardware bench", int(esp_reset_reason()));
#if !PB_SIMULATED
    loadBoardProfile();
#endif
    if (recordButton < 0 || statusLed < 0) { fault("board_profile_required"); change(pb::Event::error); return; }
    pinMode(recordButton, INPUT_PULLUP); pinMode(statusLed, OUTPUT); digitalWrite(statusLed, LOW);
    mounted = cardStorage().begin() && settings.begin("pulsebridge", false);
    if (!mounted) { fault("storage_or_nvs"); change(pb::Event::error); return; }
    configureNetwork(); restoreAssignment();
    if (demoMode()) {
        // Fixed, offline-only assignment for the button/SD simulation. No network requests.
        active.id = "00000000-0000-4000-8000-000000000001";
        active.mode = "heart"; active.site = "simulated"; active.seconds = 20;
        Serial.println("SIMULATED offline exercise; press RECORD");
    }
    Serial.println("state idle");
}

void loop() {
    esp_task_wdt_reset();
#if !PB_SIMULATED
    pollBoardProvisioning();
#endif
    if (!mounted) { delay(250); return; }
    tickNetwork();
    if (connectedAndTimed() && pb::due(millis(), pollTime)) {
        refreshAssignment(); pollTime = millis() + 5000;
    }
    captureIfRequested();
    if (pb::due(millis(), sendTime)) recoverAndSend();
    if (statusLed >= 0 && (state == pb::State::queued || state == pb::State::fault))
        digitalWrite(statusLed, (millis() / (state == pb::State::fault ? 130 : 600)) % 2);
    delay(20);
}
