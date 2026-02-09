# Smart Home Monitoring & Security System

A robust monitoring system powered by a **Raspberry Pi 4**, designed to capture real-time sensor data (climate & security), store it in an **InfluxDB** time-series database, and provide instant notifications via **Telegram** for security events (e.g., doors or windows opening).

---

## Features
* **Real-time Monitoring:** Tracks temperature, humidity, and door/window contact status.
* **Intelligent Alerting:** Instant push notifications via Telegram Bot when unauthorized access is detected.
* **Data Visualization:** High-performance, interactive dashboards using Grafana.
* **Privacy Focused:** All data remains local on your own network and hardware.
* **Historical Analysis:** Long-term data storage using the InfluxDB Flux engine for trend analysis.
* **Public Transport Tool** Overview of next departures at Stations close by
* **Nextbike Tool** Overview of available Nextbikes close by

## Tech Stack
* **Hardware:** Raspberry Pi 4, ESP32 (Temp/Hum) Zigbee Sensors (Contact).
* **Protocol:** MQTT (Mosquitto Broker).
* **Database:** InfluxDB 2.x (Time-Series Database).
* **Visualization:** Grafana.
* **Automation:** Python 3 (MQTT-to-InfluxDB Bridge).

---

## System Architecture
1.  **Sensors** transmit data via Zigbee to the Raspberry Pi or ESP32 + Sensors trasmitting data vie MQTT
2.  **MQTT Broker** (Mosquitto) handles message distribution.
3.  **Python Bridge** subscribes to MQTT topics, maps IDs to friendly names, and writes data points to InfluxDB.
4.  **Grafana** monitors the database and triggers alerts based on specific thresholds (e.g., `contact == 0`).


---

## Installation & Setup
### 1. Setup Sensor Mapping
To map your hardware IDs to friendly names, copy the example mapping file and edit it with your device information:
```bash
cp mapping.json.example mapping.json
nano mapping.json
```

### 2. Install Python Dependencies
```bash
pip install paho-mqtt influxdb-client python-dotenv requests dvb adafruit-circuitpython-dht geopy
```

### 3. Environment Variables
This project requires a `.env` file for sensitive credentials. Copy the example file and fill in your data:

```bash
cp .env.example .env
nano .env
```
**Required Keys in .env:**
* INFLUX_TOKEN: Your InfluxDB API token.
* INFLUX_ORG
* INFLUX_BUCKETS
* MQTT_BROKER
* CITY
* LAT / LNG: Your location coordinates for the bike/transit tools.


## Usage
To start the monitoring system, run the scripts in the background:

```bash
python3 main.py &
python3 dvb_bridge.py &
python3 bikes.py &
```

Last updated: February 2026
