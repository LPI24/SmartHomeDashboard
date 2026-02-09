import dvb
import time
from datetime import datetime
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
import os
from dotenv import load_dotenv

load_dotenv()

# --- INFLUXDB KONFIGURATION ---
INFLUX_URL = "http://localhost:8086"
INFLUX_TOKEN = os.getenv("INFLUX_TOKEN")  # Replace by your Influx Token
INFLUX_ORG = os.getenv("INFLUX_ORG")         # Replace by your influx org
INFLUX_BUCKET = os.getenv("INFLUX_BUCKET_DVB")   # Replace by your Bucket

# set connection
client = InfluxDBClient(url=INFLUX_URL, token=INFLUX_TOKEN, org=INFLUX_ORG)
write_api = client.write_api(write_options=SYNCHRONOUS)

STOPS = [
    {"name": "Tharandter Straße", "offset": 3, "results": 10, "city": "Dresden"},
    {"name": "Bonhoefferplatz", "offset": 0, "results": 10, "city": "Dresden"}
]

def dresden_data_worker():
    print(f"--- Start InfluxDB Bridge for DVB Data ---")
    while True:
        now = datetime.now()
        print(f"[{now:%H:%M:%S}] send Data to InfluxDB...")

        for stop in STOPS:
            try:
                departures = dvb.monitor(stop["name"], stop["offset"], stop["results"], stop["city"])

                # id for retrival
                request_id = str(int(time.time()))

                for i, dep in enumerate(departures):
                    line = str(dep.get('line', '?'))
                    direction = dep.get('direction', 'n/a')
                    arrival = int(dep.get('arrival', 0))

                    point = Point("transport_departures") \
                        .tag("stop", stop["name"]) \
                        .tag("line", line) \
                        .tag("direction", direction) \
                        .tag("nr", str(i)) \
                        .tag("request_id", request_id) \
                        .field("arrival_min", arrival)

                    write_api.write(bucket=INFLUX_BUCKET, record=point)

                print(f"  > {stop['name']}: {len(departures)} Departure send.")

            except Exception as e:
                print(f"  ! Error by {stop['name']}: {e}")

        print(f"--- Done next query in 30 seconds ---\n")
        time.sleep(30) #sleeper nex query in x seconds

if __name__ == "__main__":
    dresden_data_worker()
