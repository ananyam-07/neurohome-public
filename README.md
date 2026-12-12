# NEUROHOME – EEG-Based Smart Appliances Control System Using Machine Learning
### *Brainwave-Based Intelligent Home Automation*

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-emerald.svg)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18.3-cyan.svg)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.4-blue.svg)](https://www.typescriptlang.org/)
[![License](https://img.shields.io/badge/License-MIT-purple.svg)](LICENSE)

---

## 1. Project Overview

**NEUROHOME** is a real-time Brain-Computer Interface (BCI) home automation system designed for engineering college project demonstrations. It continuously acquires electroencephalogram (EEG) signals from a **Gelo BCI Dry Electrode Headset**, filters and extracts spectral features via scientific digital signal processing (Welch PSD, band powers, IAPF), classifies the user's mental state into **ALERT** or **RELAXED** using Machine Learning, and controls a physical appliance (light bulb) via an **edge-triggered NOT-gate toggle mechanism** interfaced to an **Arduino Uno, ESP32, or Raspberry Pi**.

---

## 2. System Architecture

```
+---------------------------------------------------------------------------------------+
|                                    USER'S BRAIN                                       |
+---------------------------------------------------------------------------------------+
                                          |
                                          v (Dry Electrodes)
+---------------------------------------------------------------------------------------+
|                              GELO BCI DRY ELECTRODE HEADSET                           |
|                    Bluetooth Low Energy (BLE) / 2.4 GHz USB Dongle                    |
+---------------------------------------------------------------------------------------+
                                          |
                                          v
+---------------------------------------------------------------------------------------+
|                               PYTHON FASTAPI BACKEND                                  |
|  - Gelo Adapter (BLE / USB / Demo / CSV Modes)                                       |
|  - Preprocessing: 4th-Order Butterworth Bandpass (0.5-45Hz) + 50Hz Notch + Artifacts  |
|  - Feature Extraction: Welch PSD, Alpha/Beta/Theta/Delta, IAPF, Alertness Metric     |
|  - Baseline Calibration: Individualized Resting vs. Concentration Threshold           |
|  - ML Classification: Random Forest, SVM, Logistic Regression, Decision Tree          |
|  - NOT-Gate Logic: Edge-Triggered Toggle on (RELAXED -> ALERT)                        |
|  - Serial Communication: Transmits target BULB_ON / BULB_OFF commands                 |
+---------------------------------------------------------------------------------------+
                 |                                                     |
                 | (WebSockets @ 25Hz & REST)                          | (USB Serial @ 9600)
                 v                                                     v
+-----------------------------------+             +-------------------------------------+
|        REACT TYPESCRIPT GUI       |             |         MICROCONTROLLER             |
|  - 11 Dynamic Monitoring Pages    |             |  Arduino Uno / ESP32 / Raspberry Pi |
|  - Real-time Waveform Canvas      |             +-------------------------------------+
|  - Animated Light Bulb Visualizer |                                  |
|  - Spectral Power & Gauge Displays|                                  v (Relay IN Pin)
+-----------------------------------+             +-------------------------------------+
                                                  |        ISOLATED RELAY MODULE        |
                                                  +-------------------------------------+
                                                                       |
                                                                       v
                                                  +-------------------------------------+
                                                  |        PHYSICAL LIGHT BULB          |
                                                  +-------------------------------------+
```

---

## 3. The Core NOT-Gate Toggle Logic

The most critical control rule in the project is the **Edge-Triggered NOT-Gate Mechanism**:

- **Initial Condition:** `bulb_state = OFF`, `previous_state = RELAXED`.
- **Toggle Condition:** The bulb ONLY toggles when transitioning from `RELAXED` to `ALERT`.
- **Safety & Stability:**
  - When state remains `ALERT`, the bulb does NOT retrigger or flicker.
  - When state drops from `ALERT` to `RELAXED`, the bulb stays in its current state (`RELAXED` never toggles).
  - The system waits until the user relaxes, and ONLY the NEXT new `ALERT` event toggles the bulb.

### Truth Table

| Event | Transition | State Before | State After | Bulb Before | Bulb After | Command Sent |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | User focuses | RELAXED | **ALERT** | OFF | **ON** | `BULB_ON` |
| - | Focus continues | ALERT | ALERT | ON | ON | *(None)* |
| - | User relaxes | ALERT | **RELAXED** | ON | ON | *(None)* |
| **2** | User refocuses | RELAXED | **ALERT** | ON | **OFF** | `BULB_OFF` |
| - | Focus continues | ALERT | ALERT | OFF | OFF | *(None)* |
| - | User relaxes | ALERT | **RELAXED** | OFF | OFF | *(None)* |
| **3** | User refocuses | RELAXED | **ALERT** | OFF | **ON** | `BULB_ON` |

---

## 4. Hardware Pinout & Wiring Connections

### A. Arduino Uno
```
Arduino Uno Pin          Relay Module Pin          Function
-----------------------------------------------------------------------------
Digital Pin 7      --->  IN                        Relay Trigger Signal
5V                 --->  VCC                       Power Supply
GND                --->  GND                       Ground
Relay COM          --->  Power Supply Live (+)     Switched Load Line
Relay NO           --->  Bulb Terminal (+)         Normally Open Contact
Power Neutral (-)  --->  Bulb Terminal (-)         Return Line
```

### B. ESP32
```
ESP32 Pin                Relay Module Pin          Function
-----------------------------------------------------------------------------
GPIO 16 (RX2)      --->  IN                        Digital Relay Control
5V (VIN)           --->  VCC                       Relay Supply (5V coil)
GND                --->  GND                       Ground
```

### C. Raspberry Pi
```
Raspberry Pi Pin         Relay Module Pin          Function
-----------------------------------------------------------------------------
GPIO 17 (Pin 11)   --->  IN                        BCM 17 Relay Trigger
3.3V (Pin 1)       --->  VCC                       Logic Power
GND (Pin 6 or 9)   --->  GND                       Ground
```

> **SAFETY WARNING:** For initial classroom and laboratory testing, **always use a 5V/12V DC LED bulb and isolated power source**. Do not connect to 110V/220V AC mains voltage without certified instructor supervision!

---

## 5. Gelo BCI Headset Integration Guide

The Gelo BCI headset operates via **Bluetooth Low Energy (BLE)** or its dedicated **USB Dongle receiver**.

### Operating Modes
1. **DEMO MODE (Default):** Realistic synthetic EEG generation (alpha 10Hz, beta 18Hz, theta 6Hz, random noise) locked at 256Hz. Fully validates the GUI, ML pipeline, and hardware relays without requiring physical hardware.
2. **BLUETOOTH BLE MODE:** Direct wireless connection to the Gelo headset using Python's `bleak` library.
3. **OFFLINE CSV REPLAY MODE:** Streams real scientific EEG recordings row-by-row at exactly 256Hz.

### Real BLE Integration Steps:
1. Scan for the headset using nRF Connect on mobile or running:
   ```bash
   python -m bleak --discover
   ```
2. Note the device MAC address and GATT Service/Characteristic UUIDs.
3. Open `backend/eeg/gelo_adapter.py` and set:
   ```python
   GELO_EEG_SERVICE_UUID = "<YOUR_SERVICE_UUID>"
   GELO_EEG_CHAR_UUID    = "<YOUR_CHARACTERISTIC_UUID>"
   ```
4. If your Gelo headset sends 16-bit or 24-bit samples, adjust `_on_ble_packet()` to decode the manufacturer's exact packet format.

---

## 6. Installation & Execution Guide

### Prerequisites
- Python 3.10+
- Node.js 18+ (for building the frontend)
- Arduino IDE (for uploading firmware)

### Step 1: Install Backend Dependencies
```powershell
cd path/to/neurohome
pip install -r requirements.txt
```

### Step 2: Generate Initial Sample Datasets & Run Unit Tests
```powershell
python generate_sample_data.py
python test_neurohome.py
```

### Step 3: Start the FastAPI Backend
```powershell
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```
API Documentation will be live at: `http://localhost:8000/docs`

### Step 4: Start the React Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## 7. Complete Demonstration Workflow

1. **Dashboard:** Open the main page to view the live animated bulb, 14 status metric cards, and the real-time EEG waveform.
2. **Headset Connection:** Ensure DEMO mode is connected (or pair physical Gelo via Bluetooth).
3. **Live EEG:** Watch real-time alpha/beta/theta/delta spectral powers computed via Welch PSD.
4. **Baseline Calibration:** Run the 2-step calibration wizard (Resting -> Concentration) to personalize your alertness threshold.
5. **ML Classification:** Select `training_features_dataset.csv`, click **Train & Benchmark All Models**, review the cross-validated accuracy, and deploy the highest-scoring model.
6. **Appliance Control:** Watch the NOT-gate toggle mechanism: when state transitions from `RELAXED` into `ALERT`, the light bulb flips from `OFF` to `ON`. When you relax and refocus again, it flips from `ON` to `OFF`!
7. **Hardware Integration:** Upload the `.ino` for your board from the Arduino IDE, connect on the USB COM port it shows, and watch the real physical relay click!

---

## 8. License
Developed for educational and engineering project demonstrations under the **MIT License**.
