#include <Arduino.h>
#include <SD.h>
#include <SPI.h>
#include <esp_system.h>
#include <esp_task_wdt.h>
#include <mbedtls/sha256.h>
#include "adapters.hpp"
#include "board.hpp"

namespace {
String newId() {
    uint8_t b[16]; esp_fill_random(b, sizeof(b));
    b[6] = (b[6] & 15) | 64; b[8] = (b[8] & 63) | 128;
    char value[37];
    snprintf(value, sizeof(value), "%02x%02x%02x%02x-%02x%02x-%02x%02x-%02x%02x-%02x%02x%02x%02x%02x%02x",
        b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7], b[8], b[9], b[10], b[11], b[12], b[13], b[14], b[15]);
    return value;
}
String path(const Recording &r) { return "/queue/" + r.exam + "_" + r.id; }
const char *extension(const Recording &r) { return r.infrared ? ".ir" : ".wav"; }
class Hash {
    mbedtls_sha256_context ctx;
public:
    Hash() { mbedtls_sha256_init(&ctx); mbedtls_sha256_starts_ret(&ctx, 0); }
    ~Hash() { mbedtls_sha256_free(&ctx); }
    void feed(const uint8_t *data, size_t n) { mbedtls_sha256_update_ret(&ctx, data, n); }
    String finish() {
        uint8_t bytes[32]; mbedtls_sha256_finish_ret(&ctx, bytes);
        char hex[65];
        for (int i = 0; i < 32; ++i) snprintf(hex + 2 * i, 3, "%02x", bytes[i]);
        return hex;
    }
};
String fileDigest(File &file) {
    Hash hash; uint8_t bytes[1024]; size_t remaining = file.size();
    while (remaining) {
        size_t n = file.read(bytes, min(sizeof(bytes), remaining));
        if (!n || n > remaining) return "";
        hash.feed(bytes, n); remaining -= n; esp_task_wdt_reset(); delay(0);
    }
    return hash.finish();
}

class SdStorage final : public Storage {
public:
    bool begin() override {
        if (sdCs < 0 || sdMosi < 0 || sdClk < 0 || sdMiso < 0) return false;
        SPI.begin(sdClk, sdMiso, sdMosi, sdCs);
        if (!SD.begin(sdCs, SPI, 4000000)) return false;
        return SD.exists("/queue") || SD.mkdir("/queue");
    }

    bool hasExam(const String &exam) override {
        File dir = SD.open("/queue");
        if (!dir) return true;
        for (File f = dir.openNextFile(); f; f = dir.openNextFile()) {
            String name = f.name();
            if (name.startsWith(exam + "_") && (name.endsWith(".wav") || name.endsWith(".held") || name.endsWith(".done"))) return true;
        }
        return false;
    }

    bool capture(const Assignment &exam, AudioSource &audio, PulseSource &pulse) override {
        if (!exam.valid() || hasExam(exam.id)) return false;
        Recording record{exam.id, newId(), "", false};
        String base = path(record);
        if (SD.exists(base + ".part") || !audio.start(exam)) { fault("audio_start"); return false; }
        File raw = SD.open(base + ".part", FILE_WRITE);
        File ppg;
        if (pulse.start()) ppg = SD.open(base + ".irpart", FILE_WRITE);
        if (!ppg) fault("pulse_unavailable");
        uint8_t header[44]; pb::waveHeader(header, exam.seconds);
        bool ok = raw && raw.write(header, sizeof(header)) == sizeof(header);
        Hash hash; hash.feed(header, sizeof(header));
        Hash irHash;
        size_t irBytes = 0;
        int16_t pcm[pb::chunk];
        uint32_t ir[8];
        uint32_t remaining = exam.seconds * pb::rate;
        while (remaining && ok) {
            const size_t count = min(uint32_t(pb::chunk), remaining);
            size_t bytes = 2 * count;
            ok = audio.readBlock(pcm, count) && raw.write(reinterpret_cast<uint8_t *>(pcm), bytes) == bytes;
            if (ok) hash.feed(reinterpret_cast<uint8_t *>(pcm), bytes);
            remaining -= count;
            if (ppg) {
                size_t n = pulse.readAvailable(ir, 8) * sizeof(uint32_t);
                if (n) {
                    const auto *bytes = reinterpret_cast<const uint8_t *>(ir);
                    if (ppg.write(bytes, n) == n) {
                        irHash.feed(bytes, n);
                        irBytes += n;
                    } else {
                        fault("pulse_storage"); ppg.close();
                    }
                }
            }
            esp_task_wdt_reset(); delay(1);
        }
        audio.stop();
        pulse.stop();
        bool irReady = ppg && irBytes > 0;
        if (ppg) ppg.close();
        raw.flush(); raw.close();
        if (!ok) { fault("capture_incomplete"); return false; }
        record.digest = hash.finish();
        // Commit the digest before the WAV becomes eligible for transmit.
        File side = SD.open(base + ".sha", FILE_WRITE);
        if (!side || side.print(record.digest) != 64) return false;
        side.flush(); side.close();
        if (!SD.rename((base + ".part").c_str(), (base + ".wav").c_str())) return false;
        if (irReady) {
            File side = SD.open(base + ".irsha", FILE_WRITE);
            bool saved = side && side.print(irHash.finish()) == 64;
            side.close();
            if (!saved || !SD.rename((base + ".irpart").c_str(), (base + ".ir").c_str()))
                fault("pulse_finalize");
        }
        return true;
    }

    bool nextPayload(Recording &r, bool infrared) {
        File dir = SD.open("/queue");
        if (!dir) { fault("queue_unreadable"); return false; }
        for (File f = dir.openNextFile(); f; f = dir.openNextFile()) {
            String n = f.name();
            if (!pb::queuedFileName(n.c_str(), infrared)) continue;
            Recording candidate{n.substring(0, 36), n.substring(37, 73), "", infrared};
            String base = path(candidate);
            // Old firmware stored local-only traces without a capture-time digest.
            if (infrared && (!SD.exists(base + ".done") || !SD.exists(base + ".irsha"))) continue;
            File side = SD.open(base + (infrared ? ".irsha" : ".sha"));
            if (side && side.size() == 64) candidate.digest = side.readString();
            bool valid = pb::validDigest(candidate.digest.c_str()) && fileDigest(f) == candidate.digest;
            f.close();
            if (valid) { r = candidate; return true; }
            fault("stored_digest_mismatch");
            hold(candidate);
        }
        return false;
    }
    bool next(Recording &r) override { return nextPayload(r, false) || nextPayload(r, true); }
    File payload(const Recording &r) override { return SD.open(path(r) + extension(r)); }
    bool acknowledge(const Recording &r) override {
        String base = path(r);
        // The .done file retains the ACKed WAV for local reconciliation and blocks repeat capture.
        return SD.rename((base + extension(r)).c_str(), (base + (r.infrared ? ".irdone" : ".done")).c_str());
    }
    bool hold(const Recording &r) override {
        String base = path(r);
        return SD.rename((base + extension(r)).c_str(), (base + (r.infrared ? ".irheld" : ".held")).c_str());
    }
};
}

Storage &cardStorage() { static SdStorage storage; return storage; }
