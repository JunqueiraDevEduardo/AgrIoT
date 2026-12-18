# AgrIoT v2 — Android Mobile Software (100% Kotlin)

<p align="center">
  <img src="https://img.shields.io/badge/Language-Kotlin%202.0.21-5A3E9B?style=for-the-badge&logo=kotlin&logoColor=white" alt="Kotlin"/>
  <img src="https://img.shields.io/badge/Android-API%2024%E2%80%9334-2E7D3A?style=for-the-badge&logo=android&logoColor=white" alt="Android"/>
  <img src="https://img.shields.io/badge/Gradle-8.9%20%7C%20AGP%208.7.3-2B6CB0?style=for-the-badge&logo=gradle&logoColor=white" alt="Gradle"/>
  <img src="https://img.shields.io/badge/Data-100%25%20Live%20Telemetry-B45F06?style=for-the-badge" alt="Live Data"/>
  <img src="https://img.shields.io/badge/i18n-British%20EN%20(en--GB)%20%2F%20PT--PT-10261A?style=for-the-badge" alt="Bilingual"/>
  <img src="https://img.shields.io/badge/Tests-17%20JUnit%204%20Passing-1F6F3D?style=for-the-badge" alt="Tests"/>
  <img src="https://img.shields.io/badge/Milestone-R3%20Final%20Software-14532D?style=for-the-badge" alt="R3 Final"/>
</p>

Bilingual (**British English `en-GB`** / **European Portuguese `pt-PT`**, following device locale until explicitly chosen) native Android companion software for the **AgrIoT Smart Greenhouse** (**MEEC — Automação e Sistemas, DEE / ISEP — LAMEC**, developed by **Eduardo Miguel Moreira Junqueira** `1251561` & **Pedro Miguel Ferreira Pinto** `1200919`). Built with a clean layered Kotlin architecture, **zero mock simulations**, continuous X/Y interactive charts with **hands-free landscape auto-rotation**, live **Porto, Portugal outdoor weather benchmarking (Open-Meteo)**, a live **SQLite View Logs** explorer, and native multi-page A4 technical PDF reporting.

> 📚 **Related Academic & Engineering Documentation:**  
> • [Root Repository README](../../README.md) — Full hardware/software overview & BOM  
> • [100% Kotlin Web Console README](../../web/README.md) — Browser client (`Kotlin/JS IR`) & GitHub Pages CI/CD  
> • [R1 Report — State of the Art & Requirements (Oct 2026, Historical)](../../docs/R1_EstufaInteligente_AgrIoT__PedroPinto_EduardoJunqueira.pdf)  
> • [R2 Report — Hardware & Software Design Baseline (Nov 2026, Historical)](../../docs/R2_EstufaInteligente_AgrIoT__PedroPinto_EduardoJunqueira.pdf)  
> • [R3 Technical Guide — SICOC Control Theory & SQLite Database (Dec 2026, Current)](../../docs/AgrIoT_Control_Theory_and_Database_Guide.pdf)

---

## Quick Navigation

1. [Layered Mobile Software Architecture (R3 Current)](#1-layered-mobile-software-architecture-r3-current)
2. [Screen Navigation & Role-Based Access Control (RBAC) Flow](#2-screen-navigation--role-based-access-control-rbac-flow)
3. [UML Sequence Diagram — Real-Time Data, Control & PDF Flow](#3-uml-sequence-diagram--real-time-data-control--pdf-flow)
4. [Backend Persistence — SQLite Database Architecture & ER Model](#4-backend-persistence--sqlite-database-architecture--er-model)
5. [Software Evolution: Historical Design (R2) vs. Final Implementation (R3)](#5-software-evolution-historical-design-r2-vs-final-implementation-r3)
6. [Software Features & Modules (R3)](#6-software-features--modules-r3)
7. [REST API Contract (`RemoteRepository.kt`)](#7-rest-api-contract-remoterepositorykt)
8. [Live Integration Screenshot (R3)](#8-live-integration-screenshot-r3)
9. [Building & Running in Android Studio](#9-building--running-in-android-studio)
10. [100% Kotlin Web Companion (`web/`) & Automated Kotlin Test Suites](#10-100-kotlin-web-companion-web--automated-kotlin-test-suites)

---

## 1. Layered Mobile Software Architecture (R3 Current)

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

## 4. Backend Persistence — SQLite Database Architecture & ER Model

The Android app never connects to the database directly. Every screen consumes and updates **`raspberry/agriot.db`** strictly through the authenticated Flask REST API (`raspberry/servidor.py` → `raspberry/basedados.py`), enforcing a **single-owner persistence architecture** running in **SQLite WAL mode**:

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

### How Each SQLite Table Maps to Android App Screens

| SQLite Table | Engineering Behavior (`basedados.py`) | Android App Consumers (`RemoteRepository.kt`) |
| :--- | :--- | :--- |
| **`utilizadores`** | Salted Werkzeug `scrypt` hashes, role (`admin` / `utilizador`), greenhouse scope, active flag | `LoginActivity` (`POST /api/login`), `AdminFragment` CRUD (`/api/utilizadores`), `SqlLogsFragment` (admin table view), `HomeFragment` RBAC switcher |
| **`leituras`** | Indexed time-series (`idx_leituras_ts`), throttled 1 write/min (1,440/day), automatic **30-day retention** | `SensoresFragment` (24 h history + 30 min zoom chart), `AnalyticsFragment` (`GET /api/historico`, CSV export), `SqlLogsFragment`, `ReportPdfGenerator` |
| **`atuadores`** | Desired app command flags; manual fan & heater forced **OFF** on power-loss recovery | `AtuadoresFragment`, `PwmFragment`, `PidFragment` (direct PID switch), `HistFragment`, `SqlLogsFragment` (`GET/PUT /api/atuadores`) |
| **`parametros`** | Persists `setpoint`, `h`, `kp`, `ki`, `kd`, `n`, `duty_manual` across reboots (clamped by `LIMITES`) | `PidFragment`, `HistFragment`, `PwmFragment`, `SqlLogsFragment` (`GET/PUT /api/pid`, `/api/histerese`) |
| **`eventos`** | Audit trail & fault log (`servidor` / `agriot`, severity `INFO` / `AVISO` / `ERRO`, 30-day retention) | `LogsFragment` (`GET /api/eventos`, 4 s live console), `SqlLogsFragment`, `ReportPdfGenerator` (A4 PDF error-log table) |

> **Concurrency & Reliability:** `PRAGMA journal_mode=WAL` + per-request `sqlite3.connect(..., timeout=10)` allows the Android app to poll `GET /api/sensores`, `GET /api/eventos`, and `GET /api/historico` concurrently while the Raspberry Pi commits 1-minute telemetry snapshots — preventing `database is locked` errors and protecting the SD card against unexpected power loss.

---

## 5. Software Evolution: Historical Design (R2) vs. Final Implementation (R3)

Before writing Kotlin code, the software architecture and user interface were designed in **R2 (Nov 2026)** using **Draw.io** and **Figma**. Keeping R2 documented as design history makes it clear what evolved into the final **R3** application:

### Historical Architecture Diagram (R2, Fig. 2.6 — Draw.io)

<p align="center">
  <img src="../../docs/images/real/r2_software_architecture.png" alt="R2 Fig. 2.6 — Original Draw.io 3-Layer Software Architecture over Tailscale" width="88%"/><br/>
  <em>Historical Figure (R2, Fig. 2.6 — Draw.io): Original 3-layer software architecture over the Tailscale private mesh (<code>100.X.Y.Z</code>) showing the request cycle <code>(1) HTTP Request → (2) SQL Query → (3) JSON Response</code>.</em>
</p>

### Historical UI Prototypes (R2, Fig. 2.7 — Figma 9-Screen Mockups)

<p align="center">
  <img src="../../docs/images/real/r2_figma_mockups.png" alt="R2 Fig. 2.7 — Original 9-Screen AgrIoT Android Figma Mockups" width="92%"/><br/>
  <em>Historical Figure (R2, Fig. 2.7): Original 9 mobile screens (<code>412×915 px</code>) prototyped in <a href="https://www.figma.com/design/nGE7FGaUWJ6amzYHQ8rDR0/LAMEC-AgrIoT?node-id=0-1&p=f&t=Pis0iK9KkCRR1XlV-0">Figma</a> — top row: Login, Home, Sensors, Actuators, and initial simulated PID; bottom row: Admin Directory, New User, Edit User, and Delete Confirmation.</em>
</p>

### Summary of Upgrades Delivered in R3 (New vs. R2 History)

| Software Area | R2 Historical Design (Nov 2026) | R3 Final Kotlin Implementation (Current — New) |
| :--- | :--- | :--- |
| **Telemetry & Charts** | Static 24 h temperature mockup; PID screen mocked with `"A simular"` | **100% live 2-second hardware telemetry (zero simulations)**; custom **continuous X/Y charts** (`LineChartView`) with labelled units, optional dual `°C / PWM %` Y-axes, **Y-only zoom + fixed X-axis** on PID, tap & **hands-free physical phone auto-rotation** to landscape fullscreen (`ChartFullscreenActivity`), plus live **Porto (PT) outdoor weather comparison** (Open-Meteo API) |
| **Control Screens** | 1 combined PID mockup (`Kp, Ki, Kd`) | Dedicated **PID Control** (direct ON/OFF switch, split **Temperature/Setpoint** + **Error/PWM** cards, `Setpoint/Kp/Ki/Kd` sliders, `PAUSE / START / CLEAR`), **Hysteresis Heating** (clean `"Heater"` labels), and **Manual PWM Fan** (`0–5000 RPM` tachometer curve + quick presets) |
| **Software Engineering Suite** | Not present in R2 mockups | **4 accessible modules** on Home: **Plant Climate & History + CSV** (plain-language comfort, dew risk, Porto comparison, control accuracy), **Live System Logs Console**, **SQL View Logs** (live `agriot.db` table inspector + CSV), and **System Diagnostics** (live HTTP ping) |
| **Admin & Reporting** | Basic user CRUD (`ADM-001`, `CLI-001..003`) | Hardened RBAC (`AGRIOT-SYSADMIN`, `PEDRO_PINTO`, `EDUARDO_JUNQUEIRA`), `Estufa #1 / #2` switcher, hardware-lock guard on reserved `Estufa #2`, and **multi-page A4 Technical PDF Report** generator |
| **Localization & Visuals** | Portuguese only | **Bilingual British English (`en-GB`) & European Portuguese (`pt-PT`)** respecting device locale via `AppCompatDelegate.setApplicationLocales` + `LocaleList`, vertically centred Login with fixed eye toggle (`OFF` when hidden), and upgraded Material vector icons |

---

## 6. Software Features & Modules (R3)

### Hardware Monitoring & Control Tabs (`Estufa #1`)
| Screen | Kotlin / XML Files | Real-Time Functionality |
| :--- | :--- | :--- |
| **Login** | `LoginActivity.kt`, `activity_login.xml` | Portrait-locked vertically centred sign-in card, deterministic password eye toggle (`ic_eye_off` when hidden → `ic_eye` when visible), Bearer-token login, and Settings gear shortcut. |
| **Home Dashboard** | `HomeFragment.kt`, `fragment_home.xml` | Live 1 s clock, mini sensor KPIs, Admin 1-tap `Estufa #1 / #2` switcher, no-hardware banner for `Estufa #2`, and 2×2 Software Suite launcher. |
| **Live Sensors (30 m)** | `SensoresFragment.kt`, `PortoWeatherClient.kt`, `fragment_sensores.xml` | Live BME280 + ADS1115 cards, continuous X/Y 30-minute multi-series chart (4 solid sensors + 3 dashed actuators), plus live **Porto, Portugal (Open-Meteo)** outdoor weather comparison card (`Δ Temp`, `Δ Hum`, plain bilingual summary). |
| **Actuators** | `AtuadoresFragment.kt`, `fragment_atuadores.xml` | Real-time switches for LED, Fan, Manual PWM slider, Heater, PID, and Hysteresis with automatic UI interlocks when closed-loop control is active. |
| **PID Control** | `PidFragment.kt`, `Pid.kt`, `fragment_pid.xml` | Direct **Automatic PID Control** ON/OFF switch, two separate continuous charts (**Temperature & Setpoint** `5..45 °C` + **PID Error `T−Tset` & Fan PWM %** `-20..+20 °C` / `0..100%` with dashed `0 °C` line), Y-only pinch-to-zoom with fixed 4-minute X-axis, `Setpoint / Kp / Ki / Kd` sliders, and `PAUSE` / `START` / `CLEAR` buttons. |
| **Hysteresis Heating** | `HistFragment.kt`, `fragment_hist.xml` | Continuous X/Y zoomable chart showing Temperature, Setpoint, lower threshold ($T_{\text{set}} - h$), and `"Heater"` / `"Aquecedor"` state with switch count, ON %, and amplitude. |
| **Manual PWM Fan** | `PwmFragment.kt`, `fragment_pwm.xml` | Continuous X/Y chart with dual `°C` / `PWM %` Y-axes, live tachometer RPM (`0–5000 RPM`), continuous slider, high-contrast quick presets (`OFF`, `25%`, `50%`, `75%`, `100%`), and PID lock banner. |
| **Fullscreen Horizontal Chart** | `ChartFullscreenActivity.kt`, `activity_chart_fullscreen.xml` | Dedicated `sensorLandscape` viewer opened either by **tapping any chart** or **physically rotating the phone sideways** (auto-closes when rotated upright), with live 2 s polling, pinch-to-zoom, Reset Zoom, and legend bar. |

### Software Engineering Suite (Zero Simulation, 100% Real Data & Analytics)
| Tool | Kotlin / XML Files | Engineering Capability |
| :--- | :--- | :--- |
| **Plant Climate & History** | `AnalyticsFragment.kt`, `TelemetryAnalytics.kt`, `PortoWeatherClient.kt`, `fragment_analytics.xml` | Plain-language greenhouse comfort advice, 3-level dew/condensation risk (`Safe` / `Medium` / `High`), live **Porto, PT outside-vs-inside** comparison, recorded Coldest/Average/Warmest history chart, automatic control accuracy (`On Target %`, `Avg Diff`, `Avg Fan`), and **1-tap CSV export**. |
| **Live System Logs Console** | `LogsFragment.kt`, `fragment_logs.xml`, `item_event_log.xml` | Real-time persisted event feed from `GET /api/eventos` with severity pills (`ALL`, `ERROR`, `WARN`, `INFO`), keyword search, and 4 s auto-refresh. |
| **SQL View Logs** | `SqlLogsFragment.kt`, `fragment_sql_logs.xml`, `ic_sql_db.xml` | Live read-only SQLite viewer for `raspberry/agriot.db` (`leituras`, `eventos`, `parametros`, `atuadores`, admin-only `utilizadores`) with live `SELECT` SQL preview bar, keyword filter, monospaced zebra-striped table with `ERRO`/`AVISO` highlights, Refresh, and **1-tap CSV export**. |
| **System Diagnostics** | `SystemInfoDialog.kt`, `dialog_about_system.xml` | Live authenticated HTTP latency ping (ms), Server URL, active user/role/greenhouse matrix, control $T_s = 2.0\text{ s}$, and $45^\circ\text{C}$ cutoff verification. |
| **Admin A4 PDF Reports** | `AdminFragment.kt`, `ReportPdfGenerator.kt`, `dialog_relatorio.xml` | Multi-page A4 technical PDF with calendar date, clock timestamp, telemetry, Dew Point/VPD, SICOC stability check, hardware diagnostics, users, alerts, and full error-log table via `FileProvider`. |

### Key Mobile Engineering Methodologies Added in R3
1. **Continuous Dual-Axis Chart Engine (`LineChartView.kt`):** Renders crisp vertical/horizontal grid lines, adaptive numeric tick precision when zoomed, optional secondary right Y-axis (`PWM %`), dashed `0 °C` error baseline, midpoint quadratic Bézier curve smoothing, and per-chart axis zoom locking (`zoomXEnabled = false` on PID charts for Y-only zoom over a fixed 4-minute X-axis).
2. **Hands-Free Accelerometer Auto-Rotation (`MainActivity.kt` ↔ `ChartFullscreenActivity.kt`):** Keeps `MainActivity` cleanly locked in portrait while listening to `OrientationEventListener` (`60°–120°` / `240°–300°` with a `350 ms` stability debounce) to auto-open `ChartFullscreenActivity` on any chart screen without touch, and auto-return when rotated back upright (`0°–30°` / `330°–359°`) with a portrait-reset guard preventing close-button re-trigger loops.
3. **External Weather Benchmarking (`PortoWeatherClient.kt`):** Uses HTTPS `HttpURLConnection` against the free keyless **Open-Meteo** API (`41.1579° N, −8.6291° W` — Porto / ISEP) with a 5-minute thread-safe TTL cache, pure-Kotlin JSON extraction (zero third-party libraries, 100% JVM-testable), and graceful offline fallback so greenhouse telemetry is never blocked.
4. **Deterministic Per-App Locale Switching (`LanguageManager.kt`):** Reads the device's system locale (`Resources.getSystem()`) until the user explicitly chooses `en-GB` (`Locale.UK`) or `pt-PT` (`Locale("pt", "PT")`), persisting the choice and applying it consistently via `AppCompatDelegate.setApplicationLocales` and `Configuration.setLocales(LocaleList)`.

---

## 7. REST API Contract (`RemoteRepository.kt`)

| Method & Endpoint | Auth | Purpose |
| :--- | :---: | :--- |
| `POST /api/login` | Public | Authenticates user ID + password (`scrypt`) and returns Bearer token, role, and greenhouse(s). |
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

## 8. Live Integration Screenshot (R3)

<p align="center">
  <img src="../../docs/images/live_integration_test.png" alt="AgrIoT R3 Android App Connected Live to Raspberry Pi Flask Server" width="92%"/><br/>
  <em>Real R3 Integration Proof: Live Flask REST API logs on the Raspberry Pi synchronized over Tailscale with the AgrIoT Kotlin Android application.</em>
</p>

---

## 9. Building & Running in Android Studio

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

---

## 10. 100% Kotlin Web Companion (`web/`) & Automated Kotlin Test Suites

### Kotlin Multiplatform Web Console (`../../web/`)
Alongside the Android mobile app, the AgrIoT software stack includes a **100% pure Kotlin Multiplatform (`js(IR)`) Web Console** ([`web/README.md`](../../web/README.md)) that talks to the **exact same Flask REST API, SQLite WAL database, RBAC accounts, and SICOC formulas** over Tailscale VPN or localhost:
- **Zero JavaScript/CSS Source Files:** Every view (`DashboardViews.kt`, `SoftwareSuiteViews.kt`), CSS-in-Kotlin stylesheet (`ThemeStyles.kt`), interactive zoomable SVG chart (`SvgCharts.kt`), SICOC math & VPD engine (`SicocMath.kt`), `window.fetch` REST client (`ApiClient.kt`), and EN/PT catalog (`I18n.kt`) is written in pure Kotlin.
- **Backend CORS & Direct Raspberry Pi Serving:** `raspberry/servidor.py` and `android/AgrIoTV2/server/app.py` emit `CORS` + `Access-Control-Allow-Private-Network: true` headers and automatically serve `web/build/dist/js/productionExecutable/` at `http://100.94.67.33:5000/`.
- **Automated GitHub Pages CI/CD:** [`.github/workflows/deploy-web.yml`](../../.github/workflows/deploy-web.yml) runs `gradle jsNodeTest`, compiles `gradle jsBrowserDistribution`, and deploys the live static site to GitHub Pages on every push to `main`.

### Automated Kotlin Unit Test Suites (28 Tests — 0 Failures)

Just like `raspberry/testes/` verifies the Python hardware & backend layers, both Kotlin clients include automated unit test suites:

| Suite | Location | Command | What It Verifies |
| :--- | :--- | :--- | :--- |
| **`SicocControlMathTest.kt`** (7 tests) | `app/src/test/java/pt/isep/agriot/` | `./gradlew testDebugUnitTest` | `SicocPidMath` ($T_i, T_d, T_t, a_d, b_d, C_1, C_2, C_3$, $D(z)$), Two-Point FOPDT, Digital ZOH $\tau_{CD}$, Digital Ziegler-Nichols (P/PI/PID), $\omega_s/\omega_{BW}$, Schur $|z_p|<1$ stability |
| **`TelemetryAnalyticsTest.kt`** (4 tests) | `app/src/test/java/pt/isep/agriot/` | `./gradlew testDebugUnitTest` | Magnus-Tetens SVP, Dew Point, VPD (kPa) across all 5 agronomic zones (EN/PT), OLS slope & stats, closed-loop MAE/RMSE/In-Band % KPIs |
| **`InputValidatorsAndTrackersTest.kt`** (6 tests) | `app/src/test/java/pt/isep/agriot/` | `./gradlew testDebugUnitTest` | URL normalization, account ID/password strength, `LIMITES` clamping (`NaN`/bounds), `Estufa #1/#2` RBAC & hardware lock, live tracker buffers (`5000 RPM` scale + `LivePidTracker.erros`), and `PortoWeatherClient` Open-Meteo JSON parsing & bilingual indoor/outdoor deltas |
| **`SicocMathWebTest.kt`** (6 tests) | `web/src/jsTest/kotlin/pt/isep/agriot/web/` | `gradle -p web jsNodeTest` | Web Console SICOC PID, sampling adequacy, Digital ZN, Magnus-Tetens Dew Point/VPD, closed-loop KPIs, portable formatting |
| **`ModelsChartsI18nWebTest.kt`** (5 tests) | `web/src/jsTest/kotlin/pt/isep/agriot/web/` | `gradle -p web jsNodeTest` | Web RBAC (`AGRIOT-SYSADMIN`, `PEDRO_PINTO`, `EDUARDO_JUNQUEIRA`), `LIMITES` clamping, 900-sample rolling buffer, SVG chart generation & zoom, EN/PT toggle |

---

*Authors: **Eduardo Miguel Moreira Junqueira** (`1251561`) & **Pedro Miguel Ferreira Pinto** (`1200919`) — Supervisors: **Prof. André Vaz da Silva Fidalgo** & **Prof. António José Matos de Meireles** — MEEC / DEE / ISEP — LAMEC (2026).*
