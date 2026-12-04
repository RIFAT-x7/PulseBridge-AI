#include <Arduino.h>
#include <math.h>
#include "adapters.hpp"
#include "board.hpp"

#if PB_SIMULATED
class GeneratedAudio final : public AudioSource {
    size_t frame = 0;
    bool heart = true;
public:
    bool start(const Assignment &a) override { frame = 0; heart = a.mode == "heart"; return true; }
    bool readBlock(int16_t *pcm, size_t frames) override {
        for (size_t i = 0; i < frames; ++i, ++frame) {
            const float t = float(frame) / pb::rate;
            float phase = fmodf(t, 0.8f);
            float v = heart ? sinf(2 * PI * 80 * t) *
                (expf(-phase * 24) + (phase > .3f ? .55f * expf(-28 * (phase - .3f)) : 0))
                : sinf(2 * PI * 360 * t) * (.4f + .3f * sinf(2 * PI * .23f * t));
            pcm[i] = int16_t(5000 * v);
        }
        delay(frames * 1000 / pb::rate);
        return true;
    }
    void stop() override {}
};
class GeneratedPulse final : public PulseSource {
    unsigned phase = 0;
    unsigned remainder = 0;
public:
    bool start() override { phase = 0; remainder = 0; return true; }
    void stop() override {}
    size_t readAvailable(uint32_t *ir, size_t capacity) override {
        remainder += pb::chunk * 100;
        size_t n = 0;
        while (remainder >= pb::rate && n < capacity) {
            ir[n++] = uint32_t(44000 + 5000 * sinf(2 * PI * (phase++ % 80) / 80.0f));
            remainder -= pb::rate;
        }
        return n;
    }
};
using SelectedAudio = GeneratedAudio;
using SelectedPulse = GeneratedPulse;
#else
#include <driver/i2s.h>
#include <Wire.h>

class I2sPcm final : public AudioSource {
    int32_t dmaBlock[pb::chunk];
    QueueHandle_t events = nullptr;
    bool active = false;
public:
    bool start(const Assignment &) override {
        if (audioBclk < 0 || audioWs < 0 || audioData < 0) return false;
        i2s_config_t config{};
        config.mode = i2s_mode_t(I2S_MODE_MASTER | I2S_MODE_RX);
        config.sample_rate = pb::rate;
        config.bits_per_sample = I2S_BITS_PER_SAMPLE_32BIT;
        config.channel_format = I2S_CHANNEL_FMT_ONLY_LEFT;
        config.communication_format = I2S_COMM_FORMAT_STAND_I2S;
        config.intr_alloc_flags = ESP_INTR_FLAG_LEVEL1;
        config.dma_buf_count = 12;
        config.dma_buf_len = pb::chunk;
        config.use_apll = false;
        if (i2s_driver_install(I2S_NUM_0, &config, 24, &events) != ESP_OK) return false;
        active = true;
        i2s_pin_config_t pins{};
        pins.mck_io_num = I2S_PIN_NO_CHANGE;
        pins.bck_io_num = audioBclk; pins.ws_io_num = audioWs;
        pins.data_out_num = I2S_PIN_NO_CHANGE; pins.data_in_num = audioData;
        if (i2s_set_pin(I2S_NUM_0, &pins) == ESP_OK) return true;
        stop(); return false;
    }
    bool readBlock(int16_t *pcm, size_t frames) override {
        size_t bytes = 0;
        if (frames > pb::chunk ||
            i2s_read(I2S_NUM_0, dmaBlock, 4 * frames, &bytes, pdMS_TO_TICKS(350)) != ESP_OK ||
            bytes != 4 * frames) return false;
        i2s_event_t event{};
        while (xQueueReceive(events, &event, 0) == pdTRUE)
            if (event.type == I2S_EVENT_RX_Q_OVF || event.type == I2S_EVENT_DMA_ERROR) return false;
        for (size_t i = 0; i < frames; ++i) pcm[i] = int16_t(dmaBlock[i] >> 16);
        return true;
    }
    void stop() override {
        if (active) i2s_driver_uninstall(I2S_NUM_0);
        active = false; events = nullptr;
    }
};

class Max30102 final : public PulseSource {
    static constexpr uint8_t address = 0x57;
    bool enabled = false;
    bool writeReg(uint8_t reg, uint8_t value) {
        Wire.beginTransmission(address); Wire.write(reg); Wire.write(value);
        return Wire.endTransmission() == 0;
    }
    bool readRegs(uint8_t reg, uint8_t *bytes, size_t count) {
        Wire.beginTransmission(address); Wire.write(reg);
        if (Wire.endTransmission(false) || Wire.requestFrom(address, uint8_t(count)) != count) return false;
        for (size_t i = 0; i < count; ++i) bytes[i] = Wire.read();
        return true;
    }
public:
    bool start() override {
        enabled = false;
        if (pulseSda < 0 || pulseScl < 0 || !Wire.begin(pulseSda, pulseScl, 400000)) return false;
        uint8_t id;
        if (!readRegs(0xff, &id, 1) || id != 0x15 || !writeReg(0x09, 0x40)) return false;
        delay(10);
        // Two FIFO slots: red then IR, 100 samples/s, 411 microsecond LED pulses.
        enabled = writeReg(0x04, 0) && writeReg(0x05, 0) && writeReg(0x06, 0)
            && writeReg(0x08, 0) && writeReg(0x0a, 0x27) && writeReg(0x0c, 0x12)
            && writeReg(0x0d, 0x12) && writeReg(0x09, 0x03);
        return enabled;
    }
    size_t readAvailable(uint32_t *ir, size_t capacity) override {
        if (!enabled) return 0;
        uint8_t pointers[3];
        if (!readRegs(0x04, pointers, 3) || pointers[1] != 0) {
            enabled = false; fault("pulse_gap"); return 0;
        }
        const size_t available = (pointers[0] - pointers[2]) & 0x1f;
        size_t count = 0;
        while (count < capacity && count < available) {
            uint8_t data[6];
            if (!readRegs(0x07, data, 6)) { enabled = false; fault("pulse_read"); break; }
            ir[count++] = (uint32_t(data[3] & 3) << 16) | (uint32_t(data[4]) << 8) | data[5];
        }
        return count;
    }
    void stop() override {
        if (pulseSda >= 0 && pulseScl >= 0) writeReg(0x09, 0x80);
        enabled = false;
    }
};
using SelectedAudio = I2sPcm;
using SelectedPulse = Max30102;
#endif

AudioSource &audioSource() { static SelectedAudio source; return source; }
PulseSource &pulseSource() { static SelectedPulse source; return source; }
