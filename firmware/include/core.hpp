#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>

namespace pb {
constexpr uint32_t rate = 16000;
constexpr unsigned chunk = 256;
enum class State { idle, capturing, queued, sending, fault };
enum class Event { start, ready, send, ack, retry, error, reset };

inline State transition(State current, Event e) {
    if (e == Event::error) return State::fault;
    if (e == Event::reset) return State::idle;
    switch (current) {
        case State::idle:
            if (e == Event::start) return State::capturing;
            if (e == Event::ready) return State::queued;
            break;
        case State::capturing:
            if (e == Event::ready) return State::queued;
            break;
        case State::queued:
            if (e == Event::send) return State::sending;
            break;
        case State::sending:
            if (e == Event::ack) return State::idle;
            if (e == Event::retry) return State::queued;
            break;
        case State::fault: break;
    }
    return current;
}

inline bool validId(const char *s) {
    if (!s || strlen(s) != 36) return false;
    for (int i = 0; i < 36; ++i) {
        bool dash = i == 8 || i == 13 || i == 18 || i == 23;
        bool hex = (s[i] >= '0' && s[i] <= '9') || (s[i] >= 'a' && s[i] <= 'f');
        if (dash ? s[i] != '-' : !hex) return false;
    }
    return true;
}

inline bool validDigest(const char *s) {
    if (!s || strlen(s) != 64) return false;
    for (int i = 0; i < 64; ++i)
        if (!(s[i] >= '0' && s[i] <= '9') && !(s[i] >= 'a' && s[i] <= 'f')) return false;
    return true;
}

inline bool validDuration(unsigned seconds) { return seconds == 20 || seconds == 30 || seconds == 60; }

inline bool queuedFileName(const char *name, bool infrared) {
    if (!name || strlen(name) != (infrared ? 76u : 77u) || name[36] != '_' ||
        strcmp(name + 73, infrared ? ".ir" : ".wav") != 0) return false;
    char exam[37] = {}, recording[37] = {};
    memcpy(exam, name, 36);
    memcpy(recording, name + 37, 36);
    return validId(exam) && validId(recording);
}

inline uint32_t retryMs(unsigned failures) {
    unsigned exponent = failures > 6 ? 6 : failures;
    return exponent == 6 ? 60000u : (1000u << exponent);
}
inline bool due(uint32_t now, uint32_t deadline) { return int32_t(now - deadline) >= 0; }

inline void le32(uint8_t *p, uint32_t v) {
    for (unsigned i = 0; i < 4; ++i) p[i] = uint8_t(v >> (8 * i));
}
inline void waveHeader(uint8_t *header, unsigned seconds) {
    const uint32_t bytes = seconds * rate * 2;
    memset(header, 0, 44);
    memcpy(header, "RIFF", 4); le32(header + 4, bytes + 36);
    memcpy(header + 8, "WAVEfmt ", 8); le32(header + 16, 16);
    header[20] = 1; header[22] = 1; le32(header + 24, rate); le32(header + 28, 2 * rate);
    header[32] = 2; header[34] = 16; memcpy(header + 36, "data", 4); le32(header + 40, bytes);
}

inline bool matchesAck(int code, const char *status, const char *id, const char *digest,
                       const char *expectedId, const char *expectedDigest) {
    return (code == 200 || code == 201) && status && strcmp(status, "accepted") == 0
        && validId(id) && validDigest(digest)
        && strcmp(id, expectedId) == 0 && strcmp(digest, expectedDigest) == 0;
}
}
