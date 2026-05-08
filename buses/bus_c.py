import paho.mqtt.client as mqtt
import time, json, random, threading

BUS_ID = "bus_C"
LABEL  = "Brikama → Faraba"
BROKER = "localhost"

# Real GPS coordinates
BRIKAMA = (13.2748, -16.6409)  # Starting point
UTG     = (13.2472, -16.5331)  # Destination

# Waypoints from Brikama to UTG Faraba
ROUTE_TO_UTG = [
    (13.2748, -16.6409),  # Brikama
    (13.2700, -16.6200),  # Brikama road
    (13.2650, -16.6000),  # Towards Faraba
    (13.2600, -16.5800),  # Mid route
    (13.2560, -16.5650),  # Approaching
    (13.2520, -16.5500),  # Near campus
    (13.2490, -16.5400),  # Very close
    (13.2472, -16.5331),  # UTG Faraba Campus
]

ROUTE_TO_BASE = list(reversed(ROUTE_TO_UTG))

TRAVEL_TIME = 90
PARKED_TIME = 30
STEP_DELAY  = TRAVEL_TIME / len(ROUTE_TO_UTG)

is_running = True

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"[{BUS_ID}] Connected to broker!")

def on_disconnect(client, userdata, rc):
    # Auto-reconnect on network failure
    print(f"[{BUS_ID}] Disconnected. Reconnecting...")
    while True:
        try:
            client.reconnect()
            print(f"[{BUS_ID}] Reconnected!")
            break
        except:
            time.sleep(5)

def keyboard_control():
    # Background thread for demo control
    global is_running
    while True:
        key = input()
        if key.lower() == 's':
            is_running = False
            print(f"[{BUS_ID}] ⏸ Stopped")
        elif key.lower() == 'r':
            is_running = True
            print(f"[{BUS_ID}] ▶ Resumed")

def publish(client, lat, lon, status, speed=0):
    # Publishes GPS location to MQTT broker with qos=1 for reliable delivery
    payload = json.dumps({
        "bus_id"   : BUS_ID,
        "label"    : LABEL,
        "lat"      : round(lat + random.uniform(-0.0001, 0.0001), 6),
        "lon"      : round(lon + random.uniform(-0.0001, 0.0001), 6),
        "speed_kmh": speed,
        "timestamp": time.time(),
        "status"   : status
    })
    client.publish(f"campus/bus/{BUS_ID}/location", payload, qos=1)
    print(f"[{BUS_ID}] {status} → lat:{lat:.4f} lon:{lon:.4f}")

thread = threading.Thread(target=keyboard_control, daemon=True)
thread.start()

client = mqtt.Client(client_id=BUS_ID, clean_session=False)
client.on_connect    = on_connect
client.on_disconnect = on_disconnect
client.connect(BROKER, 1883, keepalive=60)
client.loop_start()

print(f"[{BUS_ID}] {LABEL} | Type 's' to stop, 'r' to resume")
time.sleep(2)

while True:
    print(f"[{BUS_ID}] Departing from Brikama...")
    for lat, lon in ROUTE_TO_UTG:
        while not is_running:
            time.sleep(1)
        publish(client, lat, lon, "active", random.randint(40, 80))
        time.sleep(STEP_DELAY)

    print(f"[{BUS_ID}] Arrived at UTG Faraba!")
    for _ in range(int(PARKED_TIME / 3)):
        publish(client, UTG[0], UTG[1], "arrived", 0)
        time.sleep(3)

    print(f"[{BUS_ID}] Departing from UTG back to Brikama...")
    for lat, lon in ROUTE_TO_BASE:
        while not is_running:
            time.sleep(1)
        publish(client, lat, lon, "active", random.randint(40, 80))
        time.sleep(STEP_DELAY)

    print(f"[{BUS_ID}] Arrived back at Brikama!")
    for _ in range(int(PARKED_TIME / 3)):
        publish(client, BRIKAMA[0], BRIKAMA[1], "arrived", 0)
        time.sleep(3)