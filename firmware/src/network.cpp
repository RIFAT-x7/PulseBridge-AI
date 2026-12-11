#include <Arduino.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <SD.h>
#include <time.h>
#include "adapters.hpp"

namespace {
String url, token, ca, ssid, password, timeServer;
bool configured = false;
bool simulationOnly = false;
uint32_t connectDeadline = 0;
unsigned connectFailures = 0;
// HTTPClient calls this overload before sending any headers. The pinned TLS
// stack checks the textual name; additionally require the RFC 5280 IP entry.
class BenchClient final : public WiFiClientSecure {
public:
    int connect(const char *host, uint16_t port, int32_t timeout) override {
        if (!WiFiClientSecure::connect(host, port, timeout)) return 0;
        IPAddress ip;
        if (!ip.fromString(host)) return 1;
        const auto *leaf = getPeerCertificate();
        for (auto *san = leaf ? &leaf->subject_alt_names : nullptr; san; san = san->next) {
            const auto &b = san->buf;
            if (b.tag == (MBEDTLS_ASN1_CONTEXT_SPECIFIC | MBEDTLS_X509_SAN_IP_ADDRESS) &&
                b.len == 4 && b.p && !memcmp(b.p, &ip[0], 4)) return 1;
        }
        stop();
        return 0;
    }
};
bool startHttp(WiFiClientSecure &socket, HTTPClient &http, const String &suffix) {
    if (!connectedAndTimed()) return false;
    socket.setCACert(ca.c_str());
    socket.setHandshakeTimeout(6);
    http.setConnectTimeout(5000);
    http.setTimeout(8000);
    http.setFollowRedirects(HTTPC_DISABLE_FOLLOW_REDIRECTS);
    if (!http.begin(socket, url + suffix)) return false;
    http.addHeader("Authorization", "Bearer " + token);
    return true;
}
bool readReply(HTTPClient &http, JsonDocument &message) {
    // FastAPI emits Content-Length for JSON, so refuse unbounded and truncated replies.
    int length = http.getSize();
    if (length <= 0 || length > 4096) return false;
    String response = http.getString();
    return int(response.length()) == length && !deserializeJson(message, response);
}
class HttpsTransport final : public Transport {
public:
    bool assignment(Assignment &a) override {
        BenchClient client; HTTPClient http;
        if (!startHttp(client, http, "/api/v1/device/assignment")) return false;
        int status = http.GET(); JsonDocument reply;
        bool ok = status == 200 && readReply(http, reply);
        http.end();
        if (!ok || !reply.is<JsonObject>() || !reply.as<JsonObjectConst>()["exam"].is<JsonVariantConst>()) return false;
        JsonVariantConst obj = reply["exam"];
        if (obj.isNull()) { a = Assignment{}; return true; }
        Assignment value;
        value.id = obj["id"] | ""; value.mode = obj["mode"] | "";
        value.site = obj["site"] | ""; value.seconds = obj["duration"] | 0u;
        if (!value.valid()) return false;
        a = value; return true;
    }
    UploadResult transmit(const Recording &r, File &f) override {
        BenchClient client; HTTPClient http;
        String resource = "/api/v1/exams/" + r.exam + "/recordings/" + r.id;
        if (r.infrared) resource += "/infrared";
        if (!startHttp(client, http, resource)) return UploadResult::retry;
        http.addHeader("Content-Type", r.infrared ? "application/octet-stream" : "audio/wav");
        http.addHeader("X-Content-SHA256", r.digest);
        int code = http.sendRequest("PUT", &f, f.size());
        JsonDocument reply;
        bool ok = (code == 200 || code == 201) && readReply(http, reply)
            && pb::matchesAck(code, reply["status"], reply["recording_id"], reply["sha256"], r.id.c_str(), r.digest.c_str());
        http.end();
        if (!ok) Serial.printf("upload status %d, retained on SD\n", code);
        if (ok) return UploadResult::accepted;
        if (code == 404 || code == 409 || code == 413 || code == 415 || code == 422) return UploadResult::held;
        return UploadResult::retry;
    }
};
}

void configureNetwork() {
    File settings = SD.open("/device.json");
    if (!settings) {
        simulationOnly = PB_SIMULATED;
        return;
    }
    JsonDocument cfg;
    if (settings.size() > 12288 || deserializeJson(cfg, settings)) { fault("invalid_configuration"); return; }
    url = cfg["url"] | ""; ca = cfg["ca_pem"] | ""; token = cfg["token"] | "";
    ssid = cfg["ssid"] | ""; password = cfg["wifi_password"] | ""; timeServer = cfg["ntp"] | "";
    configured = url.startsWith("https://") && !url.endsWith("/") && ca.indexOf("BEGIN CERTIFICATE") >= 0
        && token.length() >= 16 && ssid.length() && timeServer.length();
    if (!configured) { fault("credentials_or_tls_missing"); return; }
    WiFi.persistent(false);
    WiFi.mode(WIFI_STA);
    configTime(0, 0, timeServer.c_str());
}

void tickNetwork() {
    if (!configured) return;
    if (WiFi.status() == WL_CONNECTED) { connectFailures = 0; return; }
    if (!pb::due(millis(), connectDeadline)) return;
    WiFi.begin(ssid.c_str(), password.c_str());
    connectDeadline = millis() + max(uint32_t(5000), pb::retryMs(connectFailures++));
}
bool connectedAndTimed() {
    return configured && WiFi.status() == WL_CONNECTED && time(nullptr) > 1704067200L;
}
bool demoMode() { return simulationOnly; }
Transport &networkTransport() { static HttpsTransport transport; return transport; }
