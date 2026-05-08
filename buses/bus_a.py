import paho.mqtt.client as mqtt
import time, json, random, threading

BUS_ID = "bus_A"
LABEL  = "Fajara → Faraba"
BROKER = "localhost"

# Real GPS coordinates from The Gambia
FAJARA = (13.4679, -16.6913)  # Starting point
UTG    = (13.2472, -16.5331)  # Destination

# Waypoints the bus follows from Fajara to UTG
ROUTE_TO_UTG = [
    (13.4679, -16.6913),  # Fajara Traffic Light
    (13.4500, -16.6800),  # Fajara road
    (13.4200, -16.6600),  # Brikama road junction
    (13.3800, -16.6200),  # Yundum area
    (13.3200, -16.5800),  # Lamin area
    (13.2800, -16.5600),  # Faraba road
    (13.2600, -16.5450),  # Approaching Faraba
    (13.2472, -16.5331),  # UTG Faraba Campus
]

# Return journey — same route reversed
ROUTE_TO_BASE = list(reversed(ROUTE_TO_UTG))

TRAVEL_TIME = 90                              # Seconds to complete one trip
PARKED_TIME = 30                              # Seconds parked at each end
STEP_DELAY  = TRAVEL_TIME / len(ROUTE_TO_UTG) # Time between each waypoint

# Controls whether bus is actively sending — used for demo (s=stop, r=resume)
is_running = True

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"[{BUS_ID}] Connected to broker!")

def on_disconnect(client, userdata, rc):
    # Automatically reconnects if connection drops — handles network instability
    print(f"[{BUS_ID}] Disconnected. Reconnecting...")
    while True:
        try:
            client.reconnect()
            print(f"[{BUS_ID}] Reconnected!")
            break
        except:
            time.sleep(5)

def keyboard_control():
    # Runs in background — lets you type s/r during demo without stopping the bus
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
    # Builds and sends a location message to Mosquitto via MQTT
    # qos=1 guarantees delivery even if connection is temporarily unstable
    payload = json.dumps({
        "bus_id"   : BUS_ID,
        "label"    : LABEL,
        "lat"      : round(lat + random.uniform(-0.0001, 0.0001), 6),  # small GPS noise
        "lon"      : round(lon + random.uniform(-0.0001, 0.0001), 6),
        "speed_kmh": speed,
        "timestamp": time.time(),
        "status"   : status   # "active" when moving, "arrived" when parked
    })
    client.publish(f"campus/bus/{BUS_ID}/location", payload, qos=1)
    print(f"[{BUS_ID}] {status} → lat:{lat:.4f} lon:{lon:.4f}")

# Start keyboard listener in a background thread
thread = threading.Thread(target=keyboard_control, daemon=True)
thread.start()

# clean_session=False — broker remembers this bus if it disconnects
client = mqtt.Client(client_id=BUS_ID, clean_session=False)
client.on_connect    = on_connect
client.on_disconnect = on_disconnect
client.connect(BROKER, 1883, keepalive=60)
client.loop_start()  # Runs MQTT connection in background

print(f"[{BUS_ID}] {LABEL} | Type 's' to stop, 'r' to resume")
time.sleep(2)

# ── Main loop — bus travels continuously ──────────────────────
while True:
    # Trip to UTG
    print(f"[{BUS_ID}] Departing from Fajara...")
    for lat, lon in ROUTE_TO_UTG:
        while not is_running:
            time.sleep(1)  # Pause here if manually stopped
        publish(client, lat, lon, "active", random.randint(40, 80))
        time.sleep(STEP_DELAY)

    # Parked at UTG
    print(f"[{BUS_ID}] Arrived at UTG Faraba!")
    for _ in range(int(PARKED_TIME / 3)):
        publish(client, UTG[0], UTG[1], "arrived", 0)
        time.sleep(3)

    # Return trip to Fajara
    print(f"[{BUS_ID}] Departing from UTG back to Fajara...")
    for lat, lon in ROUTE_TO_BASE:
        while not is_running:
            time.sleep(1)
        publish(client, lat, lon, "active", random.randint(40, 80))
        time.sleep(STEP_DELAY)

    # Parked at Fajara
    print(f"[{BUS_ID}] Arrived back at Fajara!")
    for _ in range(int(PARKED_TIME / 3)):
        publish(client, FAJARA[0], FAJARA[1], "arrived", 0)
        time.sleep(3)