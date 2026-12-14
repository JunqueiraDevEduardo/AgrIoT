# AgrIoT v2 — Android Mobile Software (100% Kotlin)

<p align="center">
  <img src="https://img.shields.io/badge/Language-Kotlin%202.0.21-5A3E9B?style=for-the-badge&logo=kotlin&logoColor=white" alt="Kotlin"/>
  <img src="https://img.shields.io/badge/Android-API%2024%E2%80%9334-2E7D3A?style=for-the-badge&logo=android&logoColor=white" alt="Android"/>
  <img src="https://img.shields.io/badge/Gradle-8.9%20%7C%20AGP%208.7.3-2B6CB0?style=for-the-badge&logo=gradle&logoColor=white" alt="Gradle"/>
  <img src="https://img.shields.io/badge/Data-100%25%20Live%20Telemetry-B45F06?style=for-the-badge" alt="Live Data"/>
  <img src="https://img.shields.io/badge/i18n-English%20(Default)%20%2F%20PT-10261A?style=for-the-badge" alt="Bilingual"/>
</p>

Bilingual (**English default** / **Portuguese**) native Android companion software for the **AgrIoT Smart Greenhouse** (`ISEP — LAMEC`, developed by **Eduardo Junqueira** & **Pedro Pinto**). Built with clean layered Kotlin architecture, zero mock simulations, custom pinch-to-zoom charts, analytical SICOC control-engineering tools, and native multi-page A4 PDF reporting.

---

## 1. Layered Mobile Software Architecture

The Android client cleanly separates **Presentation UI**, **Domain / Engineering Engines**, and **Data / Network Access** so control formulas, psychrometrics, validation rules, and PDF rendering remain completely decoupled from Android Views:

<p align="center">
  <img src="docs/app_architecture_layers.svg" alt="AgrIoT Android Kotlin Layered Software Architecture" width="100%"/>
</p>

---

## 2. Screen Navigation & Role-Based Access Control (RBAC) Flow

Navigation is hosted by `MainActivity` with a 7-tab bottom bar plus a back-stack **Software Suite**, dynamically gated by both **user role** (`Session.admin`) and **physical hardware availability** (`Estufa #1` live vs. `Estufa #2` reserved):

<p align="center">
  <img src="docs/app_navigation_flow.svg" alt="AgrIoT Mobile Navigation and Role-Based Access Flow" width="100%"/>
</p>

---

## 3. UML Sequence Diagram — Real-Time Data, Control & PDF Flow

All network I/O runs off the UI thread via `runAsync()` with explicit connect/read timeouts (`4 s / 6 s`), Bearer-token headers, and defensive client-side clamping (`InputValidators.kt`) matching `raspberry/servidor.py`:

<p align="center">
  <img src="docs/app_sequence_diagram.svg" alt="AgrIoT UML Sequence Diagram" width="100%"/>
</p>

---

## 4. Software Features & Modules

### Hardware Monitoring & Control Tabs (`Estufa #1`)
| Screen | Kotlin / XML Files | Real-Time Functionality |
| :--- | :--- | :--- |
| **Home Dashboard** | `HomeFragment.kt`, `fragment_home.xml` | Live 1 s clock, mini sensor KPIs, Admin 1-tap `Estufa #1 / #2` switcher, no-hardware banner for `Estufa #2`, and 2×2 Software Suite launcher. |
| **Live Sensors (30 m)** | `SensoresFragment.kt`, `fragment_sensores.xml` | Live BME280 + ADS1115 cards with status chips and a pinch-to-zoom 30-minute multi-series chart overlaying all 4 sensors (solid) + 3 actuators (dashed). |
| **Actuators** | `AtuadoresFragment.kt`, `fragment_atuadores.xml` | Real-time switches for LED, Fan, Manual PWM slider, Heater, SICOC PID, and Hysteresis with automatic UI interlocks when closed-loop control is active. |
| **SICOC Practical PID** | `PidFragment.kt`, `fragment_pid.xml`, `Pid.kt` | Zoomable live response chart, sliders for `Setpoint`, `Kp`, `Ki`, `Kd`, and derivative filter `N`, plus live analytical SICOC readout ($T_s, T_i, T_d, T_t, a_d, b_d, C_1, C_2, C_3$). |
| **Hysteresis Heating** | `HistFragment.kt`, `fragment_hist.xml` | Zoomable live chart showing Temperature, Setpoint, Lower Threshold ($T_{\text{set}} - h$), and GPIO17 relay state with switch count, ON %, and ripple amplitude. |
| **Manual PWM Fan** | `PwmFragment.kt`, `fragment_pwm.xml` | Zoomable chart with live tachometer RPM (`0–5000 RPM` scale), duty %, continuous slider, high-contrast quick presets (`OFF`, `25%`, `50%`, `75%`, `100%`), and PID lock banner. |

### Software Engineering Suite (Zero Simulation, 100% Real Data & Analytics)
| Tool | Kotlin / XML Files | Engineering Capability |
| :--- | :--- | :--- |
| **Agronomy Analytics & VPD** | `AnalyticsFragment.kt`, `TelemetryAnalytics.kt`, `fragment_analytics.xml` | Live Magnus-Tetens **Dew Point** ($T_{\text{dp}}$), **Vapor Pressure Deficit (VPD, kPa)**, agronomic zone badge, SQLite history statistics, live PID MAE/RMSE/In-Band %, and **1-tap CSV export**. |
| **Live System Logs Console** | `LogsFragment.kt`, `fragment_logs.xml`, `item_event_log.xml` | Real-time persisted event feed from `GET /api/eventos` with severity pills (`ALL`, `ERROR`, `WARN`, `INFO`), keyword search, and 4 s auto-refresh. |
| **SICOC Control Studio** | `SicocLabFragment.kt`, `SicocTuningAdvisor.kt`, `fragment_sicoc_lab.xml` | Live $z$-plane Schur stability verifier ($|z_p| = a_d < 1$), sampling ratio ($\omega_s / \omega_{BW}$), ZOH phase lag, and interactive **Two-Point FOPDT + Digital Ziegler-Nichols** calculator with 1-tap apply to `Estufa #1`. |
| **System Diagnostics** | `SystemInfoDialog.kt`, `dialog_about_system.xml` | Live authenticated HTTP latency ping (ms), Server URL, active user/role/greenhouse matrix, control $T_s = 2.0\text{ s}$, and $45^\circ\text{C}$ cutoff verification. |
| **Admin A4 PDF Reports** | `AdminFragment.kt`, `ReportPdfGenerator.kt`, `dialog_relatorio.xml` | Multi-page A4 technical PDF with calendar date, clock timestamp, telemetry, Dew Point/VPD, SICOC stability check, hardware diagnostics, users, alerts, and full error-log table via `FileProvider`. |

---

## 5. REST API Contract (`RemoteRepository.kt`)

| Method & Endpoint | Auth | Purpose |
| :--- | :---: | :--- |
| `POST /api/login` | Public | Authenticates user ID + password (scrypt) and returns Bearer token, role, and greenhouse(s). |
| `GET /api/sensores` | User | Live BME280 + ADS1115 readings, validity flags, online status, and 24 h history. |
| `GET /api/historico?limite=N` | User | Recent 1-minute persisted SQLite snapshots for Analytics statistics & CSV export. |
| `GET /api/eventos?limite=N` | User | Recent persisted `agriot` and `servidor` audit/fault logs for the Live Logs Console. |
| `GET /api/atuadores` | User | Requested UI states + real hardware states (`*_real`), PWM duty, and measured RPM. |
| `PUT /api/atuadores/<nome>` | User | Toggles `luz`, `ventoinha`, `aquecedor`, `pid`, or `histerese` (HTTP `409` on interlock). |
| `PUT /api/atuadores/pwm` | User | Sets manual fan PWM duty `0..100%` (rejected with `409` if PID or Heater is active). |
| `GET / PUT /api/pid` | User | Reads/updates clamped SICOC PID parameters (`setpoint`, `kp`, `ki`, `kd`, `n`). |
| `GET / PUT /api/histerese` | User | Reads/updates clamped Hysteresis parameters (`setpoint`, `h`). |
| `GET/POST/PUT/DELETE /api/utilizadores` | **Admin** | Full account lifecycle management (self-deletion & self-demotion protected). |
| `GET /api/relatorio/<estufa>` | **Admin** | Consolidated telemetry, 24 h stats, hardware diagnostics, alerts, users, and 100 event logs. |

---

## 6. Live Integration Screenshot

<p align="center">
  <img src="../../docs/images/live_integration_test.png" alt="AgrIoT Android App Connected Live to Raspberry Pi Flask Server" width="92%"/>
</p>

---

## 7. Building & Running in Android Studio

1. Open `android/AgrIoTV2/` in **Android Studio**.
2. Set **Gradle JDK** to **JDK 21** (*Settings → Build, Execution, Deployment → Build Tools → Gradle → Gradle JDK* — Gradle 8.9 requires JDK 17–21).
3. Sync Gradle (`AGP 8.7.3`, `Kotlin 2.0.21`, `compileSdk 34`, `minSdk 24`) and run on an Android device or emulator.
4. Configure the Raspberry Pi Tailscale URL via the **Settings** gear icon (default: `http://100.94.67.33:5000`).

### Optional Standalone Development Server (PC Testing)

```bash
cd android/AgrIoTV2/server
pip install -r requirements.txt
python3 app.py
```

Seeded accounts in `raspberry/basedados.py`:
- `AGRIOT-SYSADMIN` (`admin`, `Estufa #1, Estufa #2`)
- `PEDRO_PINTO` (`utilizador`, `Estufa #1`)
- `EDUARDO_JUNQUEIRA` (`utilizador`, `Estufa #2`)
