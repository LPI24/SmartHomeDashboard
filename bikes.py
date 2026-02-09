import requests
import time
from geopy.distance import geodesic
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS
import os
from dotenv import load_dotenv


load_dotenv()

# --- INFLUXDB KONFIGURATION ---
INFLUX_URL = "http://localhost:8086"
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN")  # Replace by your influx token
INFLUX_ORG = os.getenv("INFLUX_ORG")         # Your Organisation
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET_BIKE")    # Your Bucket name


LAT = float(os.getenv("LAT")) #replace by your LAT
LNG = float(os.getenv("LNG")) # replace by your LNG
CITY = os.getenv("CITY") # replace by your target city
RADIUS = 500 #radius around coordination for searching available bikes

# InfluxDB Client Setup
client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
write_api = client.write_api(write_options=SYNCHRONOUS)

def fetch_and_push_bikes():
    # 1. EINE ID für diesen kompletten Durchlauf fixieren
    current_request_id = int(time.time())

    url = "https://api.nextbike.net/maps/nextbike-live.json"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] Fehler beim API-Abruf: {e}")
        return

    points = []

    for country in data.get("countries", []):
        for city in country.get("cities", []):
            if CITY in city["name"]:
                for place in city.get("places", []):
                    dist = geodesic((LAT, LNG), (place["lat"], place["lng"])).meters

                    if dist <= RADIUS:
                        # Aufbereitung für InfluxDB Line Protocol
                        bike_types = ",".join(list(place.get("bike_types", {}).keys()))

                        # Point Objekt erstellen
                        p = Point("bike_sharing") \
                            .tag("uid", str(place["uid"])) \
                            .tag("type", "station" if place.get("spot") else "flex") \
                            .field("request_id", current_request_id) \
                            .field("name", place["name"]) \
                            .field("distance", int(round(dist, 0))) \
                            .field("bikes", int(place.get("bikes_available_to_rent", 0))) \
                            .field("bike_types_list", bike_types if bike_types else "none") \
                            .field("lat", place["lat"]) \
                            .field("lng", place["lng"])

                        points.append(p)

    # 2. Daten gesammelt hochladen
    if points:
        try:
            write_api.write(bucket=INFLUX_BUCKET, org=INFLUX_ORG, record=points)
            print(f"[{time.strftime('%H:%M:%S')}] {len(points)} Data send (ID: {current_request_id})")
        except Exception as e:
            print(f"[{time.strftime('%H:%M:%S')}] Error writing in InfluxDB: {e}")
    else:
        print(f"[{time.strftime('%H:%M:%S')}] no bikes in range/radius available.")

if __name__ == "__main__":
    print(f"MOBI-Monitoring started... (Intervall: 120s)")
    while True:
        fetch_and_push_bikes()
        time.sleep(120) # Alle 2 Minuten
