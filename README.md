# AgrIoT — Smart Greenhouse

Public demonstration repository for **AgrIoT**, an academic project developed in **LAMEC (ISEP)**.

**AgrIoT** is a smart greenhouse controlled by a **Raspberry Pi** and monitored from an **Android app** (available in Portuguese and English). It measures temperature, air humidity, pressure, and soil moisture, and automatically controls a **heater**, a **cooling fan**, and a **light** to keep plants in the right conditions.

---

## How It Works

The project has 4 simple parts working together:

```text
[ Android App ]  ──(internet via Tailscale)──►  [ servidor.py (Web Server) ] ──► [ basedados.py (Database) ]
                                                            ▲
                                                            │ (every 2 seconds)
                                                            ▼
                                                [ agriot.py (Controller) ] ──► [ Sensors, Heater, Fan, LED, Screen ]
```

1. **The Controller (`raspberry/agriot.py` & `raspberry/sensores/`)**
   - Runs on the Raspberry Pi and checks all sensors every **2 seconds**.
   - Automatically turns the heater or fan on/off to hold the target temperature, updates the small OLED screen on the greenhouse, and sends live readings to the server.
   - If the server goes offline, it keeps running safely using the last settings it received.

2. **The Server (`raspberry/servidor.py`)**
   - Acts as the bridge between the Android app, the database, and the Raspberry Pi hardware.
   - Handles user login (with **Admin** and **User** roles) and receives commands from the phone app.
   - Saves sensor history to the database once per minute while showing live 2-second readings in the app.

3. **The Database (`raspberry/basedados.py`)**
   - Stores everything in a local SQLite file (`agriot.db`): user accounts (with encrypted passwords), sensor history, settings, actuator commands, and system logs.
   - Automatically deletes records older than **30 days** so the Raspberry Pi's SD card never fills up.

4. **The Android App (`android/AgrIoTV2/`)**
   - Lets users monitor live sensor data and temperature charts from anywhere.
   - Supports manual control (light, heater, fan speed) as well as automatic temperature control, real-time simulations, user management, and downloadable greenhouse reports for admins.

---

## Hardware Used

| Part | What it does |
| :--- | :--- |
| **BME280 Sensor** | Measures air temperature, air humidity, and pressure |
| **Soil Moisture Sensor (ADS1115)** | Measures how wet or dry the soil is |
| **Mini OLED Screen + Button** | Shows live greenhouse status locally (button switches pages) |
| **Heating Relay (30 W)** | Warms up the greenhouse when it gets too cold |
| **Cooling Fan (5 V PWM + RPM)** | Cools down the greenhouse and measures fan speed |
| **LED** | Controls greenhouse lighting |

---

## Built-In Safety Rules

- **Safe start & stop:** All devices start **OFF** and automatically turn **OFF** if the program stops.
- **Overheat protection:** The heater always shuts off at **45 °C** or above.
- **No blind heating:** If the temperature sensor fails, the heater turns off immediately.
- **Never fight each other:** The heater and the cooling fan are never allowed to run at the same time.
- **Degraded mode:** If a sensor disconnects, the system keeps running safely and displays a warning on the screen and in the app.

---

## Project Folders

```text
AgrIoT/
├── raspberry/
│   ├── agriot.py          # Main hardware control loop (runs every 2 s)
│   ├── servidor.py        # Flask server connecting the app, DB, and hardware
│   ├── basedados.py       # SQLite database manager (users, history, logs)
│   ├── sensores/          # Drivers for each sensor and actuator
│   └── testes/            # Test scripts
├── android/AgrIoTV2/      # Android app (Kotlin)
└── requirements.txt       # Python packages needed on the Raspberry Pi
```

---

## Quick Start (Raspberry Pi)

1. **Install dependencies:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Start the server (Terminal 1):**
   ```bash
   cd raspberry
   python3 servidor.py
   ```

3. **Start the hardware controller (Terminal 2):**
   ```bash
   cd raspberry
   python3 agriot.py
   ```

4. **Open the Android app** (`android/AgrIoTV2` in Android Studio) and connect it to your Raspberry Pi's address.
