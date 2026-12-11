#Public Repository to demonstrate AgrIoT — Smart Greenhouse Monitoring & Control System

Academic project developed in **LAMEC** (ISEP).

**AgrIoT** is an end-to-end IoT smart greenhouse system running on a **Raspberry Pi** with a **Flask REST API**, an **SQLite** database, and a bilingual (PT/EN) **Android** companion app connected over **Tailscale**.

---

## System Architecture

The system is organized into three decoupled layers:

```text
[ Android App (Kotlin) ]
          │  HTTP / JSON (Tailscale)
          ▼
[ raspberry/servidor.py ]  ◄────►  [ raspberry/basedados.py → agriot.db ]
          ▲  HTTP / JSON (127.0.0.1 only, every 2 s)
          │
[ raspberry/agriot.py ]  ───────►  [ Sensors & Actuators (I2C / GPIO) ]
```

1. **Hardware Control Loop — `raspberry/agriot.py` & `raspberry/sensores/`**
   - Runs a deterministic **2-second control cycle** on the Raspberry Pi.
   - Reads environmental sensors, executes automatic or manual climate control, updates the local OLED display, and syncs state with `servidor.py` over `127.0.0.1:5000`.
   - Never accesses SQLite directly; if the server becomes unreachable, it keeps controlling safely with the last received parameters.

2. **Backend API Server — `raspberry/servidor.py`**
   - Flask REST API listening on `0.0.0.0:5000` (accessed remotely by the Android app via Tailscale).
   - **Sole owner of database access** (`basedados.py`).
   - Separates external App API routes (Bearer-token authentication + `admin` / `utilizador` roles) from internal hardware routes (`/api/saude`, `/api/hardware`, `/api/hardware/evento`) restricted to `localhost`.
   - Persists sensor telemetry to SQLite once every **60 seconds** while serving live 2-second readings from a thread-safe in-memory cache.

3. **Persistence Layer — `raspberry/basedados.py`**
   - Manages `raspberry/agriot.db` in **WAL mode** (`PRAGMA journal_mode=WAL`) for concurrent reads and better power-loss resilience on the Raspberry Pi.
   - Stores 5 tables: `utilizadores` (salted Werkzeug password hashes), `leituras` (1-minute telemetry history), `atuadores` (desired app states), `parametros` (PID, hysteresis, and manual PWM settings), and `eventos` (system logs).
   - Enforces automatic **30-day data retention** (`apagar_antigos()`) to prevent filling the SD card, and resets manual fan/heater commands to OFF on boot.

4. **Mobile Application — `android/AgrIoTV2/`**
   - Bilingual (Portuguese / English) Kotlin Android app featuring live sensor telemetry & temperature charts, manual/PWM fan control, PID and hysteresis control loops with real-time thermal simulations, user management, and exportable admin diagnostic reports.

---

## Hardware Map (Raspberry Pi)

| Component | Interface / Pin | Function |
| :--- | :--- | :--- |
| **BME280** | I2C (`0x76`) | Air temperature, relative humidity, and atmospheric pressure |
| **ADS1115 + Capacitive Probe** | I2C (`0x48`) | Soil moisture (5-sample median + stability filter) |
| **OLED SSD1306** | I2C (`0x3C`) | Local multi-page status display |
| **Push
