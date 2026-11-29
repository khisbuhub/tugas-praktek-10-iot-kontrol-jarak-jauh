import time
import random
import threading
import paho.mqtt.client as mqtt

# ================= KONFIGURASI (NPM: 2410020121) =================
MQTT_BROKER = "127.0.0.1"
MQTT_PORT = 1883
MQTT_CLIENT_ID = f"PythonDevice-2410020121-{random.randint(1000, 9999)}"

TOPIC_SUHU = "iot/2410020121/sensor/suhu"
TOPIC_RELAY = "iot/2410020121/aktuator/relay"
TOPIC_PWM = "iot/2410020121/aktuator/pwm"

INTERVAL_PUBLISH = 3  # Sesuai instruksi: kirim suhu setiap 3 detik

# ================= STATE GLOBAL =================
relay_state = "OFF"
pwm_value = 0

# ================= CALLBACK MQTT =================
def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("[MQTT] Terhubung ke broker Mosquitto")
        client.subscribe(TOPIC_RELAY, qos=0)
        client.subscribe(TOPIC_PWM, qos=0)
        print(f"[MQTT] Subscribe topik Relay : {TOPIC_RELAY}")
        print(f"[MQTT] Subscribe topik PWM   : {TOPIC_PWM}")
        print("-" * 55)
    else:
        print(f"[MQTT] Gagal terhubung, kode: {reason_code}")

def on_message(client, userdata, msg):
    global relay_state, pwm_value
    payload = msg.payload.decode("utf-8").strip()

    if msg.topic == TOPIC_RELAY:
        if payload in ("ON", "1"):
            relay_state = "ON"
            print("[AKTUATOR - GPIO 26] RELAY MENYALA (ON)")
        elif payload in ("OFF", "0"):
            relay_state = "OFF"
            print("[AKTUATOR - GPIO 26] RELAY MATI (OFF)")
        else:
            print(f"[AKTUATOR - GPIO 26] Perintah relay tidak dikenal: {payload}")

    elif msg.topic == TOPIC_PWM:
        try:
            val = int(float(payload))
            if 0 <= val <= 255:
                pwm_value = val
                persen = round((pwm_value / 255) * 100)
                print(f"[LED PWM - GPIO 2] Kecerahan LED diatur ke: {pwm_value}/255 ({persen}%)")
            else:
                print(f"[LED PWM - GPIO 2] Nilai di luar rentang (0-255): {val}")
        except ValueError:
            print(f"[LED PWM - GPIO 2] Payload PWM tidak valid: {payload}")

def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
    print(f"[MQTT] Terputus (kode: {reason_code}). Mencoba reconnect...")

# ================= PEMBACAAN SENSOR =================
def baca_suhu():
    base = 27.5
    noise = random.uniform(-1.5, 1.5)
    return round(base + noise, 2)

# ================= THREAD PUBLISH SENSOR =================
def publish_loop(client):
    while True:
        try:
            if client.is_connected():
                suhu = baca_suhu()
                client.publish(TOPIC_SUHU, str(suhu), qos=0)
                print(f"[SENSOR DHT22] Publish suhu -> {suhu} °C")
        except Exception as e:
            print(f"[ERROR] Gagal publish: {e}")
        time.sleep(INTERVAL_PUBLISH)

# ================= MAIN =================
def main():
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id=MQTT_CLIENT_ID,
        protocol=mqtt.MQTTv311
    )
    client.on_connect = on_connect
    client.on_message = on_message
    client.on_disconnect = on_disconnect
    client.reconnect_delay_set(min_delay=1, max_delay=30)

    print(f"[MQTT] Menghubungkan ke {MQTT_BROKER}:{MQTT_PORT}...")
    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)

    client.loop_start()
    time.sleep(1)

    publisher = threading.Thread(target=publish_loop, args=(client,), daemon=True)
    publisher.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[MAIN] Program dihentikan.")
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()