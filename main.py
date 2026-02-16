import adafruit_dht
import board
import paho.mqtt.client as mqtt
import json
import os
from dotenv import load_dotenv
from time import sleep
from datetime import datetime
#import uuid

#sensor at rasperri pi
load_dotenv()
MQTT_BROKER = os.getenv("MQTT_BROKER")
MQTT_PORT = 1883
MQTT_TOPIC = "tele/sensor/temp_hum"

SENSOR_ID = "PI-LUKAS-01"


DHT_PIN = board.D12
dht_device = adafruit_dht.DHT22(DHT_PIN)

INTERVAL = 600  #every x sekunden


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"[{datetime.now():%H:%M:%S}] Sensor PI connected to MQTT Broker")
    else:
        print(f"ERROR during connection to Broker. RC: {rc}")


def read_dht_data(retries=5, delay=2):
    for i in range(retries):
        try:
            temp = dht_device.temperature
            hum = dht_device.humidity
            if temp is not None and hum is not None:
                return round(temp,1), round(hum,1)
        except RuntimeError as error:
            sleep(delay)
    return None, None

if __name__ == "__main__":
    client = mqtt.Client()
    client.on_connect = on_connect

    try:
        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        client.loop_start()
    except Exception as e:
        print(f"No connection to Broker possible: {e}")
        exit(1)

    print(f"Starting MQTT forwarding to Topic: {MQTT_TOPIC}. Cancel with Str+C")

    try:
        while True:
            temp, hum = read_dht_data()

            if temp is not None and hum is not None:
                payload = {
                    "id": SENSOR_ID,
                    "temperature": temp,
                    "humidity": hum
                }

                result = client.publish(MQTT_TOPIC, json.dumps(payload))

                if result.rc == mqtt.MQTT_ERR_SUCCESS:
                    print(f"[{datetime.now():%H:%M:%S}] MQTT send: {payload}")
                else:
                    print("ERROR sending to MQTT")
            else:
                print(f"[{datetime.now():%H:%M:%S}] Fehler: Sensor could not been read.")

            sleep(INTERVAL)

    except KeyboardInterrupt:
        print("\nProgram ended by user.")
    finally:
        client.loop_stop()
        client.disconnect()
        dht_device.exit()
