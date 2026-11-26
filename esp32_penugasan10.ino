// Penugasan Individu Materi 10 - ESP32: DHT22 + Relay (GPIO26) + PWM LED (GPIO2)
#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>

const char* WIFI_SSID = "NAMA_WIFI";
const char* WIFI_PASS = "PASSWORD_WIFI";
const char* MQTT_SERVER = "192.168.1.10";   // IP broker Mosquitto
const int   MQTT_PORT = 1883;
const char* NIM = "2210010001";             // GANTI dengan NIM

#define DHT_PIN 4
#define DHT_TYPE DHT22
#define RELAY_PIN 26
#define LED_PIN 2
#define PWM_CH 0

DHT dht(DHT_PIN, DHT_TYPE);
WiFiClient espClient;
PubSubClient client(espClient);
unsigned long lastPublish = 0;
const unsigned long INTERVAL = 3000;        // 3 detik
String tSuhu, tRelay, tPwm, tStRelay, tStPwm;

void callback(char* topic, byte* payload, unsigned int length) {
  String msg;
  for (unsigned int i = 0; i < length; i++) msg += (char)payload[i];
  msg.trim();
  if (String(topic) == tRelay) {
    if (msg == "ON")       { digitalWrite(RELAY_PIN, HIGH); client.publish(tStRelay.c_str(), "ON", true); }
    else if (msg == "OFF") { digitalWrite(RELAY_PIN, LOW);  client.publish(tStRelay.c_str(), "OFF", true); }
  } else if (String(topic) == tPwm) {
    int v = constrain(msg.toInt(), 0, 255);
    ledcWrite(PWM_CH, v);                   // ESP32 core 2.x; core 3.x: ledcWrite(LED_PIN, v)
    client.publish(tStPwm.c_str(), String(v).c_str(), true);
  }
}

void reconnect() {
  while (!client.connected()) {
    String id = "ESP32-" + String(NIM);
    if (client.connect(id.c_str())) {
      client.subscribe(tRelay.c_str());
      client.subscribe(tPwm.c_str());
    } else delay(2000);
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(RELAY_PIN, OUTPUT); digitalWrite(RELAY_PIN, LOW);
  ledcSetup(PWM_CH, 5000, 8); ledcAttachPin(LED_PIN, PWM_CH);   // core 3.x: ledcAttach(LED_PIN, 5000, 8)
  dht.begin();
  String base = String("iot/") + NIM;
  tSuhu = base + "/sensor/suhu";  tRelay = base + "/aktuator/relay";  tPwm = base + "/aktuator/pwm";
  tStRelay = base + "/status/relay"; tStPwm = base + "/status/pwm";
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) delay(500);
  client.setServer(MQTT_SERVER, MQTT_PORT);
  client.setCallback(callback);
}

void loop() {
  if (!client.connected()) reconnect();
  client.loop();
  if (millis() - lastPublish >= INTERVAL) {
    lastPublish = millis();
    float t = dht.readTemperature();
    if (!isnan(t)) client.publish(tSuhu.c_str(), String(t, 1).c_str());
  }
}
