# 🔥 IoT Lab: Multi-Node Environmental Monitoring and Fuzzy Risk Alert System

## Abstract
Early detection of hazardous environmental conditions is critical in enclosed and semi-enclosed spaces such as parking garages, laboratories, and industrial facilities. Traditional threshold-based alarm systems often suffer from high false-alarm rates and poor adaptability to uncertain sensor data.

This project presents a **multi-node IoT environmental monitoring system** based on **ESP32**, **ESP-NOW**, **MQTT**, **Node-RED**, and a **Flask backend**, integrated with a **five-level Fuzzy Logic risk assessment model**. The system collects heterogeneous sensor data from multiple ESP32 nodes, performs data fusion and fuzzy inference at the gateway/edge layer, and provides real-time visualization and automated alerting via a web dashboard and email notifications.

The proposed architecture demonstrates a scalable and low-latency approach for intelligent environmental risk monitoring in smart infrastructure applications.

---

## Keywords
IoT, ESP32, ESP-NOW, Environmental Monitoring, Fuzzy Logic, Risk Assessment, Node-RED, Smart Systems

---

## 1. System Overview

The system follows a layered **Edge–Gateway–Backend–Visualization** architecture designed for reliability, scalability, and real-time performance.

### High-level Architecture

---

## 2. Hardware Architecture

### 2.1 ESP32 Sensor Nodes

#### Node 01 – Full Sensor Node
- **BME280**: Temperature, Atmospheric Pressure  
- **BH1750**: Illuminance (Lux)  
- **CCS811**: eCO2 (ppm), TVOC (ppb)  

#### Node 02 – Lightweight Sensor Node
- **DHT11**: Temperature, Relative Humidity  

All nodes communicate with the gateway using **ESP-NOW**, enabling low-latency, peer-to-peer data transmission without relying on continuous Wi-Fi connectivity.

---

### 2.2 ESP32 Gateway
- Receives ESP-NOW packets from sensor nodes
- Displays real-time data on **OLED SH1106 (1.3")**
- Forwards data to the upper layers via **MQTT**
- Acts as an edge processing and communication bridge

---

## 3. Software Architecture

### 3.1 Node-RED Data Processing Layer
Node-RED is used as the central data processing and orchestration layer, providing:
- MQTT data ingestion
- Data normalization and validation
- Multi-node data fusion
- **Fuzzy Logic risk inference**
- Alert triggering (email)
- REST communication with backend

---

### 3.2 Flask Backend
The backend is implemented using **Python Flask** and provides:
- RESTful APIs for data ingestion and querying
- SQLite database for persistent storage
- Separation of:
  - Sensor measurements
  - Latest node states
  - Fuzzy risk events

#### Main APIs
- `POST /api/ingest` – Sensor data & fuzzy risk ingestion  
- `GET /api/latest` – Latest data per node  
- `GET /api/history` – Sensor data history  
- `GET /api/risk_history` – Fuzzy risk event history  

---

### 3.3 Web Dashboard
A lightweight HTML/CSS/JavaScript dashboard provides:
- Real-time sensor visualization
- Historical data tables
- Fuzzy risk level visualization (5 levels)
- Offline node detection
- CSV export
- Auto-refresh and demo-friendly UI

---

## 4. Fuzzy Logic Risk Assessment

### 4.1 Motivation
Environmental risk is inherently uncertain and cannot be accurately represented using fixed thresholds. Fuzzy Logic allows gradual transitions between safety levels and better reflects real-world conditions.

---

### 4.2 Input Variables
The fuzzy inference system uses:
- Average temperature (from multiple nodes)
- Relative humidity (Node 02)
- eCO2, TVOC, illuminance, pressure (Node 01)
- Sensor availability and validity

---

### 4.3 Risk Levels
The system outputs one of five risk levels:

| Level       | Description        |
|------------|--------------------|
| VERY_LOW   | Safe               |
| LOW        | Normal             |
| MEDIUM     | Caution            |
| HIGH       | Dangerous          |
| VERY_HIGH  | Critical           |

Each event is also assigned a **risk score (0–100)**.

---

### 4.4 Alerting Mechanism
When the inferred risk reaches **HIGH** or **VERY_HIGH**:
- An email alert is automatically sent
- The event is stored in the database
- The dashboard highlights the event for immediate attention

Anti-spam logic and cooldown timers are implemented to prevent excessive notifications.

---

## 5. Database Schema

### 5.1 Sensor Measurements
- Time-series storage of raw sensor data
- Unique constraint on `(node_id, timestamp)`
- Latest state cached for fast dashboard access

### 5.2 Risk Events
- Aggregated fuzzy inference results
- Linked to station ID and timestamps
- Stores scores, levels, and contributing variables

---

## 6. Project Structure


---

## 7. Deployment and Execution

### 7.1 Backend
```bash
cd iot_lab_backend
python db_init.py
python app.py
