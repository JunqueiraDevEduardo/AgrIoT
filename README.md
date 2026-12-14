<p align="center">
  <img src="docs/images/agriot_hero_banner.svg" alt="AgrIoT — Smart Greenhouse Monitoring & Control System" width="100%"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Hardware-Raspberry%20Pi%203%20B%2B-2E7D3A?style=for-the-badge&logo=raspberrypi&logoColor=white" alt="Raspberry Pi"/>
  <img src="https://img.shields.io/badge/Backend-Python%203%20%2B%20Flask%203.1-1F5E7A?style=for-the-badge&logo=python&logoColor=white" alt="Python Flask"/>
  <img src="https://img.shields.io/badge/Mobile-Kotlin%202.0%20Android-5A3E9B?style=for-the-badge&logo=kotlin&logoColor=white" alt="Kotlin Android"/>
  <img src="https://img.shields.io/badge/Control-SICOC%20Discrete%20PID-2B6CB0?style=for-the-badge" alt="SICOC PID"/>
  <img src="https://img.shields.io/badge/Network-Tailscale%20VPN-B45F06?style=for-the-badge" alt="Tailscale"/>
</p>

# AgrIoT — Smart Greenhouse Monitoring & Control System

Academic engineering project developed at **LAMEC — ISEP (Instituto Superior de Engenharia do Porto)**.

**AgrIoT** is an end-to-end IoT smart greenhouse that automatically monitors and regulates plant growing conditions from anywhere in the world. A **Raspberry Pi** reads air temperature, air humidity, atmospheric pressure, and soil moisture every **2 seconds**, controls a **30 W heater**, a **25 kHz PWM cooling fan**, and **LED lighting**, and connects securely over **Tailscale** to a bilingual (**English / Portuguese**) **Kotlin Android app**.

---

## Quick Navigation

- [How the System Works (Architecture)](#how-the-system-works)
- [Automatic Climate Control (SICOC PID & Hysteresis)](#automatic-climate-control)
- [Hardware & Wiring Map](#hardware--wiring-map)
- [Android App Features & Live Test](#android-app-features)
- [Built-In Safety Protections](#built-in-safety-protections)
- [Multi-Greenhouse Access & Roles](#multi-greenhouse-access--roles)
- [Project Structure](#project-structure)
- [Quick Start Guide](#quick-start-guide)

---

## How the System Works

AgrIoT is cleanly separated into **4 independent layers** so that a failure in the mobile app or web server never stops the Raspberry Pi from protecting the greenhouse:

<p align="center">
  <img src="docs/images/agriot_architecture.svg" alt="AgrIoT 4-Layer System Architecture" width="100%"/>
</p>

| Layer | Component | What It Does |
| :---: | :--- | :--- |
| **1** | **Android App (Kotlin)**<br>`android/AgrIoTV2/` | Displays live 2-second readings, pinch-to-zoom charts, manual PWM control, SICOC PID / Hysteresis tuning, user management, and exportable A4 technical PDF reports. |
| **2** | **Flask REST API**<br>`raspberry/servidor.py` | Connects the Android app, database, and Raspberry Pi hardware. Handles Bearer-token authentication, Admin/User permissions, live telemetry caching, and 60-second history saving. |
| **3** | **SQLite Database**<br>`raspberry/basedados.py` | Persists users (salted Werkzeug password hashes), sensor history, actuator states, control parameters, and system event logs in **WAL mode** with automatic **30-day retention**. |
| **4** | **Hardware Controller**<br>`raspberry/agriot.py` | Runs a deterministic **2-second control loop** reading all I2C/GPIO sensors, executing PID & Hysteresis control, updating the local OLED display, and keeping safe defaults if offline. |

---

## Automatic Climate Control

Temperature is regulated around a shared target temperature (**Setpoint** $T_{\text{set}}$) using two complementary control loops based on the **SICOC (Sistemas Controlados por Computador — ISEP)** digital control curriculum:

<p align="center">
  <img src="docs/images/agriot_pid_control.jpg" alt="AgrIoT SICOC Practical Discrete PID and Hysteresis Control Loops" width="100%"/>
</p>

### 1. Cooling Loop — SICOC Practical Discrete PID (`Fan PWM, GPIO12`)
- **Sampling period:** $T_s = 2.0\text{ s}$ ($\omega_s / \omega_{BW} \gg 30$, satisfying the SICOC continuous-equivalence criterion).
- **Cooling error:** $e(k) = T(k) - T_{\text{set}}$ (positive when the greenhouse is warmer than $T_{\text{set}}$, keeping $K_p, K_i, K_d \ge 0$).
- **Proportional term:** $P(k) = K_p\, e(k)$.
- **Filtered derivative on measurement** (Backward Differences with filter $N \in [1, 50]$, default $N = 10$ — attenuates BME280 sensor noise and eliminates derivative kick on setpoint changes):
  $$D(k) = \frac{T_d}{T_d + N\,T_s}\, D(k-1) + \frac{K_d\, N}{T_d + N\,T_s}\,\big[T(k) - T(k-1)\big]$$
- **Actuator saturation:** $v(k) = P(k) + I(k) + D(k)$, $\quad u(k) = \text{sat}_{[0,\,100\%]}(v(k))$.
- **Dynamic back-calculation anti-windup** (Forward Euler with tracking time $T_t = \max(T_s, T_i)$):
  $$I(k+1) = \text{clamp}_{[0,\,100]}\!\left(I(k) + K_i T_s\, e(k) + \frac{T_s}{T_t}\,[u(k) - v(k)]\right)$$
- **Bumpless transfer:** Switching from manual fan PWM to PID seeds $I$ with the current duty cycle for a smooth transition.

### 2. Heating Loop — Hysteresis Control (`30 W Relay, GPIO17`)
- Turns **ON** when $T < T_{\text{set}} - h$.
- Turns **OFF** when $T \ge T_{\text{set}}$.
- Holds its previous state inside the deadband $[T_{\text{set}} - h,\ T_{\text{set}})$ to prevent rapid relay wear.

---

## Hardware & Wiring Map

<p align="center">
  <img src="docs/images/agriot_hardware_wiring.svg" alt="AgrIoT Raspberry Pi Hardware Wiring Map" width="100%"/>
</p>

| Component | Interface / Pin | Function |
| :--- | :--- | :--- |
| **BME280** | I2C (`0x76`) | Air temperature (°C), relative humidity (%), atmospheric pressure (hPa) |
| **ADS1115 + Capacitive Probe** | I2C (`0x48`, Ch. `A0`) | Soil moisture % with 5-sample median + stability filter |
| **OLED SSD1306 (128×64)** | I2C (`0x3C`) | Local multi-page status display on the greenhouse |
| **Push Button** | `GPIO11` | Cycles OLED display pages locally |
| **5 V 4-Pin PWM Fan** | `GPIO12` (25 kHz PWM) / `GPIO13` (RPM) | Progressive cooling (0–5000 RPM tachometer with 4.7 kΩ pull-up) |
| **30 W Heater + Relay** | `GPIO17` (`COM–NO`) | Greenhouse heating with hysteresis and thermal safety cutoff |
| **Grow LED** | `GPIO16` | Remote lighting control |

---

## Android App Features

Built in **100% Kotlin** (`minSdk 24`, `compileSdk 34`, **English by default** with 1-tap switch to **Portuguese**) using **live hardware data only** (zero mock simulations):

- **Home Dashboard:** Live clock, quick sensor KPIs, and an Administrator 1-tap greenhouse switcher (`Estufa #1` / `Estufa #2`).
- **Live Sensors (30-Minute Multi-Series Chart):** Zoomable chart showing all 4 sensors (solid lines: Temperature, Air Humidity, Soil Moisture, Pressure) overlaid with all 3 actuators (dashed lines: Fan PWM %, Heater, LED) in distinct colors.
- **Actuators & Manual PWM:** Real-time switches, continuous PWM slider + high-contrast quick presets (`OFF`, `25%`, `50%`, `75%`, `100%`), live tachometer RPM curve (`0–5000 RPM` scale), and automatic PID lock warnings.
- **SICOC PID & Hysteresis Tuning:** Live zoomable response charts, real-time parameter sliders (`Setpoint`, `Kp`, `Ki`, `Kd`, `Filter N`, `Hysteresis h`), and an analytical **SICOC Discrete Model** readout ($T_s, T_i, T_d, T_t, a_d, b_d, C_1, C_2, C_3$).
- **Admin Technical PDF Reports:** Generates multi-page A4 PDF reports containing calendar date, clock timestamps, live sensor telemetry, **psychrometric Dew Point & VPD (kPa)**, **SICOC digital stability verification**, hardware diagnostics, user directory, active alerts, and full system error logs — ready to open or share.

### Live Integration Test (Raspberry Pi API + Android App)

<p align="center">
  <img src="docs/images/live_integration_test.png" alt="AgrIoT Live Integration Test — Raspberry Pi Flask Logs and Android App" width="95%"/>
</p>

---

## Built-In Safety Protections

1. **Safe Boot & Clean Shutdown:** All actuators initialize **OFF** at startup and are forced **OFF** immediately on `Ctrl+C`, `SIGTERM`, or unexpected errors.
2. **Hard Thermal Cutoff:** The 30 W heater is unconditionally disabled whenever $T \ge 45.0^\circ\text{C}$.
3. **No Blind Heating:** If the BME280 sensor disconnects or reports out-of-range data, the heater turns **OFF**, PID memory resets, and the controller attempts I2C recovery every 30 seconds.
4. **Mutual Exclusion Interlock:** The heater relay and cooling fan are **never allowed to run simultaneously** (enforced in both `servidor.py` API validation and `agriot.py` hardware actuation).
5. **Degraded Autonomous Mode:** If the Flask server becomes unreachable, `agriot.py` keeps regulating safely with the last known parameters and shows the fault on the local OLED screen.

---

## Multi-Greenhouse Access & Roles

| Account ID | Role | Assigned Greenhouse(s) | Hardware Status |
| :--- | :---: | :--- | :--- |
| `AGRIOT-SYSADMIN` | **Admin** | `Estufa #1, Estufa #2` | Full control, greenhouse switcher, user CRUD & PDF reports |
| `PEDRO_PINTO` | **User** | `Estufa #1` | Live Raspberry Pi sensors & actuators connected |
| `EDUARDO_JUNQUEIRA` | **User** | `Estufa #2` | Reserved for future installation (hardware tabs locked) |

---

## Project Structure

```text
AgrIoT/
├── docs/images/              # Architecture, control loop, wiring SVGs & live test screenshot
├── raspberry/
│   ├── agriot.py             # Main 2 s hardware control loop (SICOC PID + Hysteresis + Safety)
│   ├── servidor.py           # Flask 3.1 REST API gateway (sole owner of SQLite access)
│   ├── basedados.py          # SQLite WAL persistence (5 tables, scrypt hashes, 30-day retention)
│   ├── sensores/             # Hardware drivers (BME280, ADS1115, SSD1306, PWM fan, relay, LED, button)
│   └── testes/               # Automated DB, API, wiring, module & soil calibration tests
├── android/AgrIoTV2/
│   ├── app/                  # Bilingual Kotlin Android app (live charts, SICOC math, A4 PDF reports)
│   ├── gradle/               # Gradle 8.9 version catalog (Kotlin 2.0.21, AGP 8.7.3)
│   └── server/               # Optional standalone PC dev server aligned with agriot.py
├── SICOC-Info-PID/           # ISEP SICOC reference lectures & MATLAB discretization examples
├── requirements.txt          # Pinned Python 3 production dependencies for Raspberry Pi
└── sync.sh                   # Automatic Raspberry Pi Git synchronization script
```

---

## Quick Start Guide

### 1. Raspberry Pi Setup

```bash
# Ensure pigpio daemon is running (required for 25 kHz hardware PWM & tachometer)
sudo systemctl enable --now pigpiod

# Create virtual environment and install pinned dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Start the two processes in separate terminals (or as `systemd` services):

```bash
# Terminal 1 — Flask REST API Server (listens on 0.0.0.0:5000)
cd raspberry
python3 servidor.py

# Terminal 2 — 2-Second Hardware Controller (talks to 127.0.0.1:5000)
cd raspberry
python3 agriot.py
```

### 2. Android App Setup

1. Open [`android/AgrIoTV2/`](android/AgrIoTV2/) in **Android Studio**.
2. Select **JDK 21** under *Settings → Build, Execution, Deployment → Build Tools → Gradle → Gradle JDK*.
3. Sync Gradle and run on an Android device or emulator (`minSdk 24`, `compileSdk 34`).
4. Tap the **Settings** icon (or long-press the Login logo) to verify the Raspberry Pi Tailscale URL (default: `http://100.94.67.33:5000`).

---

*Developed by **Eduardo Junqueira** — LAMEC / ISEP (2026).*
