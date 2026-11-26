"""
Penugasan Individu - Materi 10
Perangkat IoT (pengganti ESP32) berbasis Python + paho-mqtt.
- Publish suhu (DHT22 simulasi) setiap 3 detik
- Subscribe perintah relay ("ON"/"OFF")  -> GPIO 26
- Subscribe nilai PWM (0-255)            -> GPIO 2 (kecerahan LED)
"""
import time, random, threading
import paho.mqtt.client as mqtt

NIM = "2210010001"          # <-- GANTI dengan NIM Anda
MQTT_BROKER = "localhost"
MQTT_PORT = 1883
TOPIC_SUHU   = f"iot/{NIM}/sensor/suhu"
TOPIC_RELAY  = f"iot/{NIM}/aktuator/relay"
TOPIC_PWM    = f"iot/{NIM}/aktuator/pwm"
TOPIC_STATUS_RELAY = f"iot/{NIM}/status/relay"
TOPIC_STATUS_PWM   = f"iot/{NIM}/status/pwm"
INTERVAL_PUBLISH = 3        # detik
PIN_RELAY, PIN_LED = 26, 2

relay_state, pwm_value = "OFF", 0

def set_gpio(pin, value):
    # Pada Raspberry Pi ganti dengan RPi.GPIO / gpiozero. Di PC: simulasi.
    print(f"[GPIO {pin}] -> {value}")

def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("[MQTT] Terhubung ke broker")
        client.subscribe([(TOPIC_RELAY, 0), (TOPIC_PWM, 0)])
        client.publish(TOPIC_STATUS_RELAY, relay_state, retain=True)
        client.publish(TOPIC_STATUS_PWM, str(pwm_value), retain=True)
    else:
        print(f"[MQTT] Gagal terhubung, kode: {rc}")

def on_message(client, userdata, msg):
    global relay_state, pwm_value
    payload = msg.payload.decode("utf-8").strip()
    print(f"[MQTT] Pesan masuk [{msg.topic}]: {payload}")
    if msg.topic == TOPIC_RELAY:
        if payload.upper() in ("ON", "1"):
            relay_state = "ON";  set_gpio(PIN_RELAY, "HIGH")
        elif payload.upper() in ("OFF", "0"):
            relay_state = "OFF"; set_gpio(PIN_RELAY, "LOW")
        else:
            print(f"[RELAY] Perintah tidak dikenal: {payload}"); return
        client.publish(TOPIC_STATUS_RELAY, relay_state, retain=True)
    elif msg.topic == TOPIC_PWM:
        try:
            val = int(float(payload))
        except ValueError:
            print(f"[PWM] Nilai tidak valid: {payload}"); return
        pwm_value = max(0, min(255, val))
        set_gpio(PIN_LED, f"PWM {pwm_value}/255 ({pwm_value*100//255}%)")
        client.publish(TOPIC_STATUS_PWM, str(pwm_value), retain=True)

def baca_suhu():
    # DHT22 asli (Raspberry Pi): Adafruit_DHT.read_retry(Adafruit_DHT.DHT22, 4)
    return round(27.0 + random.uniform(-1.5, 1.5), 1)

def publish_loop(client):
    while True:
        suhu = baca_suhu()
        client.publish(TOPIC_SUHU, str(suhu))
        print(f"[SENSOR] {TOPIC_SUHU} -> {suhu} C")
        time.sleep(INTERVAL_PUBLISH)

def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"PythonDevice-{NIM}")
    client.on_connect = on_connect
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=30)
    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    client.loop_start()
    time.sleep(1)
    threading.Thread(target=publish_loop, args=(client,), daemon=True).start()
    try:
        while True: time.sleep(1)
    except KeyboardInterrupt:
        client.loop_stop(); client.disconnect()

if __name__ == "__main__":
    main()
