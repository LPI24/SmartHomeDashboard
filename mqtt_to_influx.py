import paho.mqtt.client as mqtt
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
import json
import os
from datetime import datetime
from dotenv import load_dotenv


load_dotenv()

# --- Config ---
MQTT_BROKER = os.getenv("MQTT_BROKER")
# all topics from mqtt and zigbee
MQTT_TOPICS = [("tele/sensor/temp_hum", 0), ("zigbee2mqtt/#", 0)]

INFLUX_URL = "http://localhost:8086"
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN")
INFLUX_ORG = os.getenv("INFLUX_ORG")
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET_SENSOR")

MAPPING_FILE = "mapping.json"

# --- SETUP ---
influx_client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
write_api = influx_client.write_api(write_options=SYNCHRONOUS)

sensor_cache = {}
last_mtime = 0

def load_mapping():
    """Loads mapping new if adjusted."""
    global sensor_cache, last_mtime
    try:
        if os.path.exists(MAPPING_FILE):
            current_mtime = os.path.getmtime(MAPPING_FILE)
            if current_mtime > last_mtime:
                with open(MAPPING_FILE, 'r') as f:
                    sensor_cache = json.load(f)
                last_mtime = current_mtime
                print(f"[{datetime.now():%H:%M:%S}] Mapping file updated.")
    except Exception as e:
        print(f"error loading mapping.json: {e}")

def on_connect(client, userdata, flags, rc, properties=None):
    """if connection is stabled."""
    if rc == 0:
        print(f"[{datetime.now():%H:%M:%S}] Bridge connected. Abo to topics...")
        client.subscribe(MQTT_TOPICS)
    else:
        print(f"Connection Error! Code: {rc}")

def on_message(client, userdata, msg):
    """process MQTT-Payload."""
    try:
        load_mapping()
        payload = msg.payload.decode()
        data = json.loads(payload)

        # ignore inter Zigbee lists and status notifications
        if isinstance(data, list):
            return

        # ID check
        sensor_id = data.get("id")
        if not sensor_id:
            sensor_id = msg.topic.split('/')[-1]

        mapping = sensor_cache.get(sensor_id)

        if mapping:
            # Which measurement decision
            if "contact" in data:
                measurement_name = "door_sensor"
            else:
                measurement_name = "clima_measure"

            point = Point(measurement_name) \
                .tag("house", mapping["house"]) \
                .tag("owner", mapping["owner"]) \
                .tag("room", mapping["room_display"]) \
                .tag("hardware_id", sensor_id)

            has_data = False

            # Data logic Door sensors
            if "contact" in data:
                val = 1 if data["contact"] is True else 0
                point.field("contact", val)
                print(f"[{mapping['room_display']}] Tür: {'ZU' if val else 'OFFEN'} -> {measurement_name}")
                has_data = True

            # Data Logic Temp Hum
            if "temperature" in data:
                point.field("temp", float(data["temperature"]))
                has_data = True
            if "humidity" in data:
                point.field("hum", float(data["humidity"]))
                has_data = True

            # write in InfluxDB
            if has_data:
                write_api.write(bucket=INFLUX_BUCKET, record=point)
                if "temperature" in data:
                    print(f"[{mapping['room_display']}] Klima: {data['temperature']}°C / {data.get('humidity')}% -> {measurement_name}")

    except Exception as e:
        # if message empty
        if msg.payload:
            # optional list filter
            if "'list' object" not in str(e):
                print(f"Fehler bei Topic {msg.topic}: {e}")

# --- MQTT Client Setup (Compatible with Paho 1.x und 2.x) ---
try:
    from paho.mqtt.enums import CallbackAPIVersion
    mqtt_client = mqtt.Client(CallbackAPIVersion.VERSION1)
except (ImportError, AttributeError):
    mqtt_client = mqtt.Client()

mqtt_client.on_connect = on_connect
mqtt_client.on_message = on_message

load_mapping()
print("Starte Bridge-Service...")
mqtt_client.connect(MQTT_BROKER, 1883, 60)
mqtt_client.loop_forever()
