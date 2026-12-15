#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

// ============================================================
//  CONFIG
// ============================================================
const char* WIFI_SSID     = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

const char* MQTT_SERVER   = "broker.hivemq.com";
const int   MQTT_PORT     = 1883;
const char* MQTT_USER     = "";          // "" if no auth
const char* MQTT_PASS     = "";
const char* MQTT_CLIENTID = "esp32-light-001";

const char* TOPIC_LIGHT   = "esp/light";
const char* TOPIC_ACK     = "esp/ack";

// Hardware
#define LED_PIN       2
#define LED_ON        HIGH
#define LED_OFF       LOW

// Blink timing (customisable)
const unsigned long BLINK_INTERVAL_MS = 200;   // half-period

// Queue
const int QUEUE_MAX = 10;

// ============================================================
//  GLOBALS
// ============================================================
WiFiClient   wifiClient;
PubSubClient mqtt(wifiClient);

// ONLY ON/OFF tracked here (per requirement #6)
String lightState = "OFF";

// ---- Queue (simple ring buffer of actions) ----
enum ActionType { ACT_ON, ACT_OFF, ACT_BLINK };

struct Action {
  ActionType type;
  int        value;   // blink count (used only for ACT_BLINK)
};

Action queueBuf[QUEUE_MAX];
int qHead = 0, qTail = 0, qCount = 0;

// ============================================================
//  QUEUE HELPERS
// ============================================================
bool queuePush(Action a) {
  if (qCount >= QUEUE_MAX) {
    Serial.println("[QUEUE] FULL — dropping action");
    return false;
  }
  queueBuf[qTail] = a;
  qTail = (qTail + 1) % QUEUE_MAX;
  qCount++;
  Serial.printf("[QUEUE] pushed, size=%d\n", qCount);
  return true;
}

bool queuePop(Action &a) {
  if (qCount == 0) return false;
  a = queueBuf[qHead];
  qHead = (qHead + 1) % QUEUE_MAX;
  qCount--;
  return true;
}

bool queueEmpty() { return qCount == 0; }

// ============================================================
//  LED ACTIONS
// ============================================================
void applyOn() {
  digitalWrite(LED_PIN, LED_ON);
  lightState = "ON";
  Serial.println("[LED] ON");
}

void applyOff() {
  digitalWrite(LED_PIN, LED_OFF);
  lightState = "OFF";
  Serial.println("[LED] OFF");
}

// Blink N times, then return to previous state
void applyBlink(int count) {
  Serial.printf("[LED] BLINK %d\n", count);
  String prev = lightState;                 // remember previous ON/OFF

  for (int i = 0; i < count; i++) {
    digitalWrite(LED_PIN, LED_ON);
    delay(BLINK_INTERVAL_MS);
    digitalWrite(LED_PIN, LED_OFF);
    delay(BLINK_INTERVAL_MS);
  }

  // Restore previous state (requirement #3)
  if (prev == "ON") digitalWrite(LED_PIN, LED_ON);
  else               digitalWrite(LED_PIN, LED_OFF);

  Serial.printf("[LED] blink done, restored to %s\n", prev.c_str());
}

// Process exactly one queued action (non-blocking per loop iteration)
void processQueueOne() {
  Action a;
  if (!queuePop(a)) return;

  switch (a.type) {
    case ACT_ON:    applyOn();           break;
    case ACT_OFF:   applyOff();          break;
    case ACT_BLINK: applyBlink(a.value); break;
  }
}

// ============================================================
//  ACK
// ============================================================
void sendAck(const String &status) {
  StaticJsonDocument<128> doc;
  doc["CURRENT_DEVICE_STATUS"] = status;

  char buf[128];
  size_t n = serializeJson(doc, buf);

  if (mqtt.publish(TOPIC_ACK, buf, n)) {
    Serial.printf("[ACK] -> %s : %s\n", TOPIC_ACK, buf);
  } else {
    Serial.println("[ACK] publish FAILED");
  }
}

// ============================================================
//  MQTT CALLBACK
// ============================================================
void mqttCallback(char* topic, byte* payload, unsigned int length) {
  if (String(topic) != TOPIC_LIGHT) return;

  // Build payload string
  String msg;
  msg.reserve(length + 1);
  for (unsigned int i = 0; i < length; i++) msg += (char)payload[i];
  Serial.printf("[MQTT] %s -> %s\n", topic, msg.c_str());

  // Parse JSON
  StaticJsonDocument<256> doc;
  DeserializationError err = deserializeJson(doc, msg);
  if (err) {
    Serial.printf("[JSON] parse error: %s\n", err.c_str());
    return;
  }

  // ---- Case A: LIGHT command ----
  if (doc.containsKey("LIGHT")) {
    String cmd = doc["LIGHT"].as<String>();

    if (cmd == "ON") {
      sendAck(lightState = "ON");            // immediate ack with new target
      queuePush({ ACT_ON, 0 });
    }
    else if (cmd == "OFF") {
      sendAck(lightState = "OFF");
      queuePush({ ACT_OFF, 0 });
    }
    else if (cmd == "STATUS") {
      // Requirement #7 — report current tracked ON/OFF
      sendAck(lightState);
    }
    else {
      Serial.printf("[WARN] unknown LIGHT cmd: %s\n", cmd.c_str());
    }
    return;
  }

  // ---- Case B: BLINK command ----
  if (doc.containsKey("BLINK")) {
    int n = doc["BLINK"].as<int>();
    if (n <= 0) {
      Serial.println("[WARN] BLINK count must be > 0");
      return;
    }
    String ackStatus = "BLINK " + String(n);
    sendAck(ackStatus);
    queuePush({ ACT_BLINK, n });
    return;
  }

  Serial.println("[WARN] unknown payload format");
}

// ============================================================
//  WIFI
// ============================================================
void connectWiFi() {
  Serial.printf("[WIFI] connecting to %s", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.printf("\n[WIFI] connected, IP=%s\n", WiFi.localIP().toString().c_str());
}

// ============================================================
//  MQTT CONNECT
// ============================================================
void connectMQTT() {
  while (!mqtt.connected()) {
    Serial.print("[MQTT] connecting...");
    bool ok = (strlen(MQTT_USER) > 0)
              ? mqtt.connect(MQTT_CLIENTID, MQTT_USER, MQTT_PASS)
              : mqtt.connect(MQTT_CLIENTID);

    if (ok) {
      Serial.println("OK");
      mqtt.subscribe(TOPIC_LIGHT);
      Serial.printf("[MQTT] subscribed to %s\n", TOPIC_LIGHT);
    } else {
      Serial.printf("failed rc=%d, retry 3s\n", mqtt.state());
      delay(3000);
    }
  }
}

// ============================================================
//  SETUP
// ============================================================
void setup() {
  Serial.begin(115200);
  delay(200);

  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LED_OFF);

  connectWiFi();

  mqtt.setServer(MQTT_SERVER, MQTT_PORT);
  mqtt.setCallback(mqttCallback);
  mqtt.setKeepAlive(30);

  connectMQTT();
}

// ============================================================
//  LOOP
// ============================================================
void loop() {
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("[WIFI] lost, reconnecting");
    connectWiFi();
  }

  if (!mqtt.connected()) {
    connectMQTT();
  }

  mqtt.loop();          // handle incoming messages

  processQueueOne();    // handle ONE queued light action per iteration
}