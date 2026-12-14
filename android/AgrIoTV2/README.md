# AgrIoT v2 — Android App (Kotlin) & Development Server

Bilingual (**English default** / **Portuguese**) Kotlin companion application for the **AgrIoT** Smart Greenhouse system (`ISEP — LAMEC`).

## Key Capabilities

- **100% Live Telemetry (Zero Simulations):** Connects directly to `raspberry/servidor.py` over Tailscale (`http://100.94.67.33:5000` by default) and polls real sensor readings, actuator states, and tachometer RPM every 2 seconds.
- **Multi-Greenhouse Role Access:**
  - `Estufa #1`: Full live monitoring and control (`PEDRO_PINTO` & `AGRIOT-SYSADMIN`).
  - `Estufa #2`: Reserved future greenhouse with no hardware connected yet (`EDUARDO_JUNQUEIRA` & `AGRIOT-SYSADMIN`); hardware tabs remain locked with a clear status banner.
  - `AGRIOT-SYSADMIN`: Full access to switch between `Estufa #1` and `Estufa #2`, manage user accounts, and export technical PDF reports.
- **Pinch-to-Zoom Interactive Charts (`LineChartView.kt`):** Two-finger zoom, pan, and double-tap reset across:
  - **Sensors (30-min rolling window):** All 4 sensors (Temperature, Air Humidity, Soil Moisture, Pressure) + all 3 actuators (Fan PWM %, Heater Relay, LED) in distinct colors.
  - **SICOC Practical Discrete PID:** Live temperature, setpoint, fan PWM %, filter coefficient $N$ slider, and live analytical SICOC model readout ($T_s, T_i, T_d, T_t, a_d, b_d, C_1, C_2, C_3$).
  - **Hysteresis Heating:** Live temperature, setpoint, deadband lower limit $T_{\text{set}} - h$, and real relay transitions.
  - **Manual PWM Fan (25 kHz / 0–5000 RPM):** Live tachometer RPM & duty curve, high-contrast quick presets (`OFF`, `25%`, `50%`, `75%`, `100%`), and PID interlock warning.
- **Admin-Only Technical PDF Reports (`ReportPdfGenerator.kt`):** Multi-page A4 PDF with calendar date, clock timestamp, environmental telemetry, psychrometric Dew Point & VPD (kPa), SICOC digital PID stability verification, hardware diagnostics, authorized users, alerts, and complete error/event logs. Open or share directly via `FileProvider`.

## Opening & Building in Android Studio

1. Open `android/AgrIoTV2` in **Android Studio**.
2. Set **Gradle JDK** to **JDK 21** (e.g., JetBrains Runtime 21 or OpenJDK 21 — Gradle 8.9 requires JDK 17–21).
3. Sync Gradle and run on an emulator or Android device (`minSdk 24`, `compileSdk 34`).
4. Configure the Flask server URL via the **Settings** gear icon (or long-press the logo on the Login screen).

## Standalone Development Server (Optional)

To test the app on a PC without the Raspberry Pi attached:

```bash
cd android/AgrIoTV2/server
pip install -r requirements.txt
python3 app.py
```

Initial accounts seeded in `raspberry/basedados.py`:
- `AGRIOT-SYSADMIN` (`admin`, `Estufa #1, Estufa #2`)
- `PEDRO_PINTO` (`utilizador`, `Estufa #1`)
- `EDUARDO_JUNQUEIRA` (`utilizador`, `Estufa #2`)
