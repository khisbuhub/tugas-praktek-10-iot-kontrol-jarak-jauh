import time
import random
import threading
import paho.mqtt.client as mqtt

# ================= KONFIGURASI =================
MQTT_BROKER = "127.0.0.1"
MQTT_PORT = 1883
MQTT_CLIENT_ID = f"PythonDevice-2410020121-{random.randint(1000, 9999)}"

TOPIC_SUHU = "iot/kelas/sensor/suhu"
TOPIC_LED = "iot/kelas/aktuator/led"
TOPIC_STATUS = "iot/kelas/status/led"

INTERVAL_PUBLISH = 5  # detik

# ================= STATE GLOBAL =================
led_state = "OFF"

# ================= CALLBACK MQTT =================
def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("[MQTT] Terhubung ke broker")
        client.subscribe(TOPIC_LED, qos=0)
        print(f"[MQTT] Subscribe ke topik: {TOPIC_LED}")
        # Kirim status awal LED agar dashboard langsung sinkron
        client.publish(TOPIC_STATUS, led_state, qos=0)
        print(f"[MQTT] Publish status awal: {TOPIC_STATUS} -> {led_state}")
    else:
        print(f"[MQTT] Gagal terhubung, kode: {reason_code}")

def on_message(client, userdata, msg):
    """Dipanggil setiap ada pesan pada topik yang di-subscribe."""
    global led_state
    payload = msg.payload.decode("utf-8").strip()
    print(f"[MQTT] Pesan masuk [{msg.topic}]: {payload}")

    if msg.topic == TOPIC_LED:
        if payload in ("ON", "1"):
            led_state = "ON"
            print("[AKTUATOR] LED MENYALA")
        elif payload in ("OFF", "0"):
            led_state = "OFF"
            print("[AKTUATOR] LED MATI")
        else:
            print(f"[AKTUATOR] Perintah tidak dikenal: {payload}")
            return

        # Kirim feedback status kembali ke broker
        client.publish(TOPIC_STATUS, led_state, qos=0)
        print(f"[MQTT] Publish status: {TOPIC_STATUS} -> {led_state}")

def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
    print(f"[MQTT] Terputus (kode: {reason_code}). Mencoba reconnect...")

# ================= PEMBACAAN SENSOR =================
def baca_suhu():
    """Simulasi pembacaan suhu DHT22 (25.5 - 28.5 °C)."""
    base = 27.0
    noise = random.uniform(-1.5, 1.5)
    return round(base + noise, 2)

# ================= THREAD PUBLISH SENSOR =================
def publish_loop(client):
    """Loop terpisah untuk publish data sensor setiap INTERVAL_PUBLISH detik."""
    while True:
        try:
            if client.is_connected():
                suhu = baca_suhu()
                if suhu is not None:
                    client.publish(TOPIC_SUHU, str(suhu), qos=0)
                    print(f"[SENSOR] Publish suhu: {TOPIC_SUHU} -> {suhu} °C")
        except Exception as e:
            print(f"[ERROR] Gagal publish suhu: {e}")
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

    # Jalankan loop network di background (non-blocking)
    client.loop_start()
    time.sleep(1)

    # Jalankan thread publish sensor
    publisher = threading.Thread(target=publish_loop, args=(client,), daemon=True)
    publisher.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[MAIN] Menghentikan program...")
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()