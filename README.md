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
- [SQLite Database Architecture & ER Model](#sqlite-database-architecture--er-model)
- [Automatic Climate Control — Mathematical Theory (PID, Hysteresis & PWM)](#automatic-climate-control)
- [Hardware & Wiring Map](#hardware--wiring-map)
- [Android App Features & Software Suite](#android-app-features)
- [Built-In Safety Protections](#built-in-safety-protections)
- [Multi-Greenhouse Access & Roles](#multi-greenhouse-access--roles)
- [Project Structure](#project-structure)
- [Quick Start Guide](#quick-start-guide)
- [Technical Engineering PDF Guide](docs/AgrIoT_Control_Theory_and_Database_Guide.pdf)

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

## SQLite Database Architecture & ER Model

All persistent data lives in **`raspberry/agriot.db`**, managed exclusively by **`raspberry/basedados.py`** and accessed solely through **`raspberry/servidor.py`** (single-owner persistence architecture). Neither the Android app nor `raspberry/agriot.py` touches the database file directly.

```mermaid
erDiagram
    UTILIZADORES {
        TEXT id PK "Unique uppercase ID (e.g. AGRIOT-SYSADMIN)"
        TEXT nome "Display name"
        TEXT perfil "Role: admin | utilizador"
        TEXT estufa "Assigned greenhouse(s): Estufa #1, Estufa #2"
        INTEGER ativo "Account status: 1=Active, 0=Disabled"
        TEXT hash "Salted Werkzeug scrypt password hash (~160 chars)"
    }

    LEITURAS {
        INTEGER id PK "AUTOINCREMENT row identifier"
        INTEGER ts UK "Unix epoch seconds (INDEX idx_leituras_ts)"
        REAL temperatura "BME280 air temperature (deg C, nullable)"
        REAL humidade_ar "BME280 relative humidity (%, nullable)"
        REAL humidade_solo "ADS1115 soil moisture (%, NULL if unstable)"
        REAL pressao "BME280 atmospheric pressure (hPa, nullable)"
        REAL ventoinha_duty "Actual applied fan PWM duty cycle (0-100%)"
        INTEGER ventoinha_rpm "Actual tachometer speed (RPM)"
        INTEGER aquecedor "Actual heater relay state (0=OFF, 1=ON)"
        INTEGER luz "Actual grow LED state (0=OFF, 1=ON)"
    }

    ATUADORES {
        TEXT nome PK "luz | ventoinha | aquecedor | pid | histerese"
        INTEGER estado "Desired command flag (0=OFF, 1=ON)"
    }

    PARAMETROS {
        TEXT nome PK "setpoint | h | kp | ki | kd | n | duty_manual"
        REAL valor "Persisted control value (clamped by LIMITES)"
    }

    EVENTOS {
        INTEGER id PK "AUTOINCREMENT event identifier"
        INTEGER ts "Unix epoch seconds of event"
        TEXT origem "Event source: servidor | agriot"
        TEXT nivel "Severity: INFO | AVISO | ERRO"
        TEXT mensagem "Human-readable audit or fault description"
    }

    UTILIZADORES ||--o{ ATUADORES : "commands via REST API"
    UTILIZADORES ||--o{ PARAMETROS : "tunes via REST API"
    UTILIZADORES ||--o{ EVENTOS : "audits actions & logins"
    ATUADORES ||--o{ LEITURAS : "applied state recorded 1/min"
    PARAMETROS ||--o{ LEITURAS : "governs closed-loop response"
```

### Key Database Engineering Design Decisions

| Design Feature | Implementation in `raspberry/basedados.py` | Why It Matters on Raspberry Pi |
| :--- | :--- | :--- |
| **WAL Journal Mode** | `PRAGMA journal_mode=WAL` | Allows concurrent HTTP reads while writing, prevents `database is locked` errors, and improves SD-card resilience during sudden power loss. |
| **Per-Call Connections** | `ligar()` opens & closes a dedicated `sqlite3.connect(..., timeout=10)` per call | Prevents cross-thread SQLite object sharing errors across Flask's multithreaded request handlers. |
| **1-Minute Write Throttling** | `servidor.py` caches 2 s readings in RAM and writes `leituras` once every 60 s | Keeps live charts responsive at 2 s while drastically reducing SD-card flash wear (only 1,440 writes/day instead of 43,200). |
| **Indexed Time-Series** | `CREATE INDEX idx_leituras_ts ON leituras (ts)` | Makes 24-hour temperature statistics (`MIN/MAX/AVG`), 30-minute buckets, and 30-day cleanup queries fast. |
| **Automatic 30-Day Retention** | `apagar_antigos()` deletes `leituras` and `eventos` older than `30 × 86400 s` | Guarantees the Raspberry Pi SD card never fills up during long-term unattended greenhouse operation. |
| **Salted Password Hashing** | `werkzeug.security.generate_password_hash()` (`scrypt`) | Zero plaintext passwords stored; supports arbitrary password lengths (12-char users, 24-char SysAdmin). |
| **Safe Boot Recovery** | `UPDATE atuadores SET estado=0 WHERE nome IN ('ventoinha', 'aquecedor')` & `duty_manual=0` | After a power outage, manual heater/fan states always reset to **OFF**, while `setpoint`, `kp`, `ki`, `kd`, `n`, `h`, and automatic loop flags are safely preserved. |

---

## Automatic Climate Control

> 📘 **Full Mathematical Derivation & Proof PDF:** Read [docs/AgrIoT_Control_Theory_and_Database_Guide.pdf](docs/AgrIoT_Control_Theory_and_Database_Guide.pdf) for the complete academic derivation of SICOC Discrete PID, Asymmetric Hysteresis limit-cycle analysis, 25 kHz PWM + Tachometer quantization math, and the SQLite ER model.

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

### 2. Heating Loop — Asymmetric Hysteresis Control (`30 W Relay, GPIO17`)
- **Discrete switching law** ($q(k) \in \{0, 1\}$, deadband $h \in [0.1, 10.0]^\circ\text{C}$):
  $$q(k) = \begin{cases} 1 & \text{if } T(k) < T_{\text{set}} - h \\ 0 & \text{if } T(k) \ge T_{\text{set}} \\ q(k-1) & \text{if } T_{\text{set}} - h \le T(k) < T_{\text{set}} \end{cases}$$
- **Why lower-sided $[T_{\text{set}} - h,\ T_{\text{set}}]$:** Keeps heating strictly below $T_{\text{set}}$ so the heater shuts off before entering the cooling PID zone ($T > T_{\text{set}}$), preventing actuator conflict.
- **Limit-cycle properties:** Mean temperature $\bar{T} \approx T_{\text{set}} - h/2$, peak-to-peak amplitude $A_{pp} \ge h$ (plus thermal/sampling lag $\tau_{CD} = \tau_D + T_s/2$), and relay duty fraction $D_{\text{relay}} \approx (\bar{T} - T_{\text{amb}}) / (R_{\text{th}} P_{\text{heat}})$. Choosing $h \gg \sigma_{\text{BME280}} \approx 0.05^\circ\text{C}$ prevents relay contact chatter.

### 3. 25 kHz Hardware PWM & Tachometer RPM (`GPIO12` / `GPIO13`)
- **Carrier frequency:** $f_{\text{PWM}} = 25\text{ kHz}$ ($T_{\text{PWM}} = 40\,\mu\text{s}$, Intel 4-pin spec $21\text{–}28\text{ kHz}$, above 20 kHz human hearing). `pigpio.hardware_PWM(12, 25000, int(duty * 10000))` drives duty $D \in [0, 100\%]$ with average command $\bar{V}_{\text{ctrl}} = V_{\text{PWM}} \cdot D / 100$.
- **Tachometer speed formula:** With $N_{\text{ppr}} = 2$ falling pulses per revolution over window $\Delta t \approx 2.0\text{ s}$:
  $$\text{RPM} = \frac{N_{\text{pulses}}}{N_{\text{ppr}}} \cdot \frac{60}{\Delta t} = \frac{30\, N_{\text{pulses}}}{\Delta t}$$
  yielding a quantization step of $\Delta\text{RPM} = 15\text{ RPM}$ ($0.30\%$ at $5000\text{ RPM}$).
- **Glitch filter verification:** `set_glitch_filter(13, 100)` ($100\,\mu\text{s}$) blocks EMI spikes up to $5\text{ kHz}$ while max tachometer frequency at $5000\text{ RPM}$ is $166.7\text{ Hz}$ ($T_{\text{tach}} = 6000\,\mu\text{s}$ — a $30\times$ safety margin).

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

- **Home Dashboard & Software Suite:** Live clock, quick sensor KPIs, Admin 1-tap greenhouse switcher (`Estufa #1` / `Estufa #2`), plus four dedicated software-engineering tools:
  - **Agronomy Analytics (`AnalyticsFragment.kt`):** Real-time Dew Point ($T_{\text{dp}}$), Vapor Pressure Deficit (VPD, kPa), SQLite history statistics, closed-loop PID KPIs (MAE/RMSE/In-Band %), and 1-tap CSV export.
  - **Live System Logs Console (`LogsFragment.kt`):** Live SQLite `INFO` / `WARN` / `ERROR` feed from `GET /api/eventos` with severity filters, keyword search, and 4 s auto-refresh.
  - **SICOC Control Studio (`SicocLabFragment.kt`):** Real-time $z$-plane Schur stability check ($|z_p| < 1$), sampling adequacy ($\omega_s / \omega_{BW}$), and interactive Two-Point FOPDT + Digital Ziegler-Nichols calculator with 1-tap push to `Estufa #1`.
  - **System Diagnostics (`SystemInfoDialog.kt`):** Live HTTP latency ping (ms), active session roles, and safety bounds.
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

## Authors & Collaborators

| Collaborator | Role & Contributions |
| :--- | :--- |
| **Eduardo Junqueira** | Project author & maintainer — Raspberry Pi control architecture (`agriot.py`, `servidor.py`, `basedados.py`), SICOC Practical Discrete PID design, Kotlin Android app, documentation & integration |
| **Pedro Pinto** | Project collaborator — Hardware integration, testing (`Estufa #1`), smart greenhouse validation & academic development (LAMEC — ISEP) |

---

*Developed by **Eduardo Junqueira** and **Pedro Pinto** — LAMEC / ISEP (2026).*
