#include "core.hpp"
#include <array>
#include <cstdio>
#include <cstdlib>
#include <string>

int checks = 0;
void check(bool value, const char *name) {
    if (!value) { std::fprintf(stderr, "FAIL %s\n", name); std::exit(1); }
    ++checks; std::printf("PASS %s\n", name);
}
uint32_t field(const uint8_t *p) {
    return uint32_t(p[0]) | uint32_t(p[1]) << 8 | uint32_t(p[2]) << 16 | uint32_t(p[3]) << 24;
}
int main() {
    using namespace pb;
    const char *id = "00112233-4455-4677-8899-aabbccddeeff";
    const char *other = "00112233-4455-4677-8899-aabbccddeefa";
    std::string hash(64, 'a'); const char *h = hash.c_str();
    std::string stem = std::string(id) + "_" + other;
    check(queuedFileName((stem + ".wav").c_str(), false), "finalized audio queue entry");
    check(queuedFileName((stem + ".ir").c_str(), true), "finalized infrared queue entry");
    check(!queuedFileName((stem + ".ir").c_str(), false), "infrared never sent as audio");
    for (const char *suffix : {".irpart", ".irsha", ".irdone", ".irheld"})
        check(!queuedFileName((stem + suffix).c_str(), true), "private infrared marker excluded from queue");
    check(!queuedFileName(("x"+stem.substr(1)+".ir").c_str(), true), "invalid infrared exam ID");
    check(validId(id) && !validId("../00112233-4455-4677-8899-aabbccdd"), "UUID syntax");
    check(!validId(nullptr) && !validDigest(nullptr) && !validDigest("abc"), "missing identifiers");
    check(!validDuration(0) && !validDuration(61), "reject invalid duration");
    for (unsigned seconds : {20, 30, 60}) {
        check(validDuration(seconds), "allowed duration");
        std::array<uint8_t, 44> header{}; waveHeader(header.data(), seconds); auto p = header.data();
        check(!memcmp(p, "RIFF", 4) && !memcmp(p+8, "WAVEfmt ", 8) && !memcmp(p+36, "data", 4), "RIFF identifiers");
        check(field(p+4) == rate*seconds*2+36 && field(p+40) == rate*seconds*2, "RIFF lengths");
        check(field(p+24) == rate && field(p+28) == rate*2 && p[20] == 1 && p[22] == 1 && p[32] == 2 && p[34] == 16, "PCM profile");
    }
    check(transition(State::idle, Event::send) == State::idle, "cannot send incomplete");
    check(transition(State::idle, Event::start) == State::capturing, "button starts capture");
    check(transition(State::capturing, Event::ready) == State::queued, "finalized enters queue");
    check(transition(State::idle, Event::ready) == State::queued, "restore queued capture");
    check(transition(State::queued, Event::send) == State::sending, "queue starts upload");
    check(transition(State::sending, Event::retry) == State::queued, "lost ACK retains queue");
    check(transition(State::sending, Event::ack) == State::idle, "matched ACK completes");
    check(transition(State::capturing, Event::error) == State::fault, "capture fault");
    check(transition(State::fault, Event::reset) == State::idle, "fault recovery");
    check(retryMs(0) == 1000 && retryMs(5) == 32000 && retryMs(60) == 60000, "bounded exponential backoff");
    check(!due(0xfffffffe, 2) && due(3, 2), "monotonic time rollover");
    check(matchesAck(200, "accepted", id,h,id,h) && matchesAck(201,"accepted",id,h,id,h), "valid ACK");
    check(!matchesAck(200, "accepted",other,h,id,h), "unrelated ID retained");
    check(!matchesAck(200, "accepted",id,std::string(64, 'b').c_str(),id,h), "digest mismatch retained");
    check(!matchesAck(200, "pending",id,h,id,h) && !matchesAck(401,"accepted",id,h,id,h), "incorrect status retained");
    check(!matchesAck(200, nullptr,id,h,id,h), "partial ACK retained");
    std::printf("%d firmware checks passed\n", checks);
}
