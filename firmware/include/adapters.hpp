#pragma once
#include <Arduino.h>
#include <FS.h>
#include <ArduinoJson.h>
#include "core.hpp"

struct Assignment {
    String id, mode, site;
    unsigned seconds = 0;
    bool valid() const {
        return pb::validId(id.c_str()) && pb::validDuration(seconds) && (mode == "heart" || mode == "lung");
    }
};
struct Recording { String exam, id, digest; bool infrared; };
enum class UploadResult { accepted, retry, held };

struct AudioSource {
    virtual bool start(const Assignment &) = 0;
    virtual bool readBlock(int16_t *pcm, size_t frames) = 0;
    virtual void stop() = 0;
};
struct PulseSource {
    virtual bool start() = 0;
    // Available infrared samples only; no SpO2 or clinical interpretation.
    virtual size_t readAvailable(uint32_t *ir, size_t capacity) = 0;
    virtual void stop() = 0;
};
struct Storage {
    virtual bool begin() = 0;
    virtual bool capture(const Assignment &, AudioSource &, PulseSource &) = 0;
    virtual bool next(Recording &) = 0;
    virtual File payload(const Recording &) = 0;
    virtual bool acknowledge(const Recording &) = 0;
    virtual bool hold(const Recording &) = 0;
    virtual bool hasExam(const String &) = 0;
};
struct Transport {
    virtual bool assignment(Assignment &) = 0;
    virtual UploadResult transmit(const Recording &, File &) = 0;
};

AudioSource &audioSource();
PulseSource &pulseSource();
Storage &cardStorage();
Transport &networkTransport();
void configureNetwork();
void tickNetwork();
bool connectedAndTimed();
bool demoMode();
void fault(const char *code);
