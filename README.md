<p align="center">
  <img src="docs/images/agriot_hero_banner.png" alt="AgrIoT — Smart Greenhouse Monitoring & Control System" width="100%"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Hardware-Raspberry%20Pi%203%20B%2B-2E7D3A?style=for-the-badge&logo=raspberrypi&logoColor=white" alt="Raspberry Pi"/>
  <img src="https://img.shields.io/badge/Backend-Python%203%20%2B%20Flask%203.1-1F5E7A?style=for-the-badge&logo=python&logoColor=white" alt="Python Flask"/>
  <img src="https://img.shields.io/badge/Mobile-Kotlin%202.0%20Android-5A3E9B?style=for-the-badge&logo=kotlin&logoColor=white" alt="Kotlin Android"/>
  <img src="https://img.shields.io/badge/Web-100%25%20Kotlin%2FJS%20IR-7F52FF?style=for-the-badge&logo=kotlin&logoColor=white" alt="Kotlin Web"/>
  <img src="https://img.shields.io/badge/Control-SICOC%20Discrete%20PID-2B6CB0?style=for-the-badge" alt="SICOC PID"/>
  <img src="https://img.shields.io/badge/Network-Tailscale%20VPN-B45F06?style=for-the-badge" alt="Tailscale"/>
  <img src="https://img.shields.io/badge/Milestone-R3%20Final%20Implementation-14532D?style=for-the-badge" alt="R3 Final"/>
</p>

# AgrIoT — Smart Greenhouse Monitoring & Control System

Academic engineering project developed for **LAMEC (Laboratório de Mecatrónica)** within the **MSc in Electrical and Computer Engineering — Automation and Systems Specialization (MEEC)** at **DEE / ISEP (Instituto Superior de Engenharia do Porto)**.

**AgrIoT** (*Estudo e Implementação de uma Estufa Inteligente de Pequena Dimensão*) is an end-to-end IoT smart greenhouse that automatically monitors and regulates plant growing conditions from anywhere in the world. A **Raspberry Pi 3 Model B+** reads air temperature, air humidity, atmospheric pressure, and soil moisture every **2 seconds**, controls a **30 W 3.3 Ω ceramic heater** (operating at 5 V / 7.62 W), a **Noctua NF-A4x10 5V PWM cooling fan** (25 kHz, 0–5000 RPM), and **LED lighting**, and connects securely over **Tailscale VPN** to a bilingual (**English / Portuguese**) **Kotlin Android app & Web Console**.

---

## Quick Navigation

- [Project Evolution & Academic Reports (R1 → R2 → R3)](#project-evolution--academic-reports-r1--r2--r3)
- [How the System Works (R3 Architecture)](#how-the-system-works)
- [SQLite Database Architecture & ER Model](#sqlite-database-architecture--er-model)
- [Automatic Climate Control — Mathematical Theory (PID, Hysteresis & PWM)](#automatic-climate-control)
- [Hardware Design, Electrical Schematic, BOM & Real Prototypes (R2 → R3)](#hardware--wiring-map)
- [Raspberry Pi Boot & Control Cycle Flowcharts (R2 Baseline → R3)](#raspberry-pi-boot--control-cycle-flowcharts)
- [Android App Features & Software Suite (`android/AgrIoTV2/`)](#android-app-features)
- [100% Kotlin Web Console & GitHub Pages Workflow (`web/`)](#kotlin-web-console--github-pages-workflow)
- [Built-In Safety Protections](#built-in-safety-protections)
- [Multi-Greenhouse Access & Roles](#multi-greenhouse-access--roles)
- [Project Structure](#project-structure)
- [Quick Start Guide](#quick-start-guide)
- [Authors, Collaborators & Academic Supervision](#authors-collaborators--academic-supervision)

---

## Project Evolution & Academic Reports (R1 → R2 → R3)

This repository preserves the full engineering lifecycle of **AgrIoT** across three milestones — keeping **R1** and **R2** clearly documented as historical engineering deliverables while highlighting everything newly implemented and upgraded in **R3 (Current Codebase)**:

| Milestone | Status | Date | Deliverable / Document | Scope & Engineering Highlights |
| :---: | :---: | :---: | :--- | :--- |
| **R1** | *History* | Oct 2026 | [R1 — State of the Art & Requirements (PDF)](docs/R1_EstufaInteligente_AgrIoT__PedroPinto_EduardoJunqueira.pdf) | Agriculture 4.0 framing, global/EU/PT greenhouse context (~3,000 ha in Portugal), comparative study of 5 academic prototypes + domestic (`TrolMaster TCS-1`, `AC Infinity`) + industrial (`Litoral Regas / Hidrotek KW600`) systems, and **7 core system requirements**. |
| **R2** | *History* | Nov 2026 | [R2 — Hardware, Software & Integration Design (PDF)](docs/R2_EstufaInteligente_AgrIoT__PedroPinto_EduardoJunqueira.pdf) | Complete hardware architecture, KiCad electrical schematic, **167.29 € BOM**, dual power-supply sizing (`9.87 W` actuator rail), real soldered hardware adapters, Draw.io 3-layer software architecture, 9 Figma Android UI mockups, RPi startup/cycle flowcharts, and 3-level test vectors. |
| **R3** | **Current (New)** | Dec 2026 | Live Codebase + [Control Theory & Database Guide (PDF)](docs/AgrIoT_Control_Theory_and_Database_Guide.pdf) | Full working Raspberry Pi + Flask + SQLite WAL + 100% Kotlin Android & Web implementation: **SICOC Practical Discrete PID** (filtered derivative on measurement, back-calculation anti-windup $T_t$, bumpless transfer), **2 s** deterministic loop, **zero simulations** (100% live data), **continuous X/Y & fullscreen auto-rotating charts** (Y-only zoom + fixed X on PID, split Temp/Setpoint & Error/PWM cards), **live Porto, Portugal outdoor weather comparison** (Open-Meteo API), **Software Engineering Suite** (Plant Climate & History, Live System Logs, **SQL View Logs**, System Diagnostics), multi-greenhouse RBAC (`Estufa #1/#2`), British EN (`en-GB`) / PT (`pt-PT`) localisation, and **A4 technical PDF reports**. |

### Historical Context (R1 — Problem Formulation & System Requirements)

In **R1**, the project motivated small-scale smart greenhouses to reduce water, fertilizer, and energy waste while bridging the cost/complexity gap between hobbyist kits and industrial climate controllers:

<p align="center">
  <img src="docs/images/real/r1_smart_greenhouse.png" alt="R1 Fig. 1.1 — Real Smart Greenhouse with Zenithal Window (Own Authorship)" width="88%"/><br/>
  <em>Historical Figure (R1, Fig. 1.1 — Own Authorship): Real smart greenhouse equipped with an automated zenithal ventilation window for temperature and lighting regulation.</em>
</p>

**The 7 Baseline Requirements Defined in R1 (All Fulfilled in R3):**
1. Acquire multi-sensor environmental data inside the greenhouse (`BME280` + `ADS1115` capacitive soil probe).
2. Make acquired sensor values available locally for real-time inspection and control (`raspberry/agriot.py` + `servidor.py`).
3. Implement a proof-of-concept automatic climate control strategy (upgraded in R3 to **SICOC Practical Discrete PID + Asymmetric Hysteresis**).
4. Provide a local display for on-site inspection (`0.96"` `SSD1306` OLED with debounced `GPIO11` page button).
5. Provide an Android mobile application for remote monitoring and control ([`android/AgrIoTV2/`](android/AgrIoTV2/README.md) over Tailscale VPN).
6. Document full component costs to verify economic viability (**167.29 €** BOM in R2).
7. Present information clearly and intuitively both locally and on mobile (bilingual EN/PT Kotlin app + A4 technical PDF reports).

### What Changed from Historical Design (R2) to Current Implementation (R3)

| Engineering Aspect | Historical Design (R2 — Nov 2026) | Current Implementation (R3 — New) |
| :--- | :--- | :--- |
| **Sampling Period ($T_s$)** | Planned 1-minute cycle (`60 s`) | **Deterministic `2.0 s` control cycle** with `60 s` SQLite write throttling (protects SD card while giving 2 s live UI response) |
| **PID Control Law** | Basic textbook eq. (3.1) without derivative filter or anti-windup | **SICOC Practical Discrete PID**: Backward-Difference derivative filter $N \in [1, 50]$ on measurement $T(k)$ (zero derivative kick), dynamic back-calculation anti-windup ($T_t = \max(T_s, T_i)$), and bumpless manual→PID transfer |
| **Mobile App Data & Screens** | 9 Figma mockups (PT only) with an initial simulated PID view (`A simular`) | **100% live hardware data (zero simulations)**, bilingual **British English (`en-GB`) / Portuguese (`pt-PT`)** following device locale, **continuous X/Y charts** with tap & **hands-free auto-rotation** to horizontal fullscreen, split PID **Temperature/Setpoint** + **Error/PWM** cards (Y-only zoom, fixed X, direct ON/OFF switch, `PAUSE/START/CLEAR`), live **Porto (PT) outdoor weather comparison** (Open-Meteo), plus **4 Software Suite modules** (**Plant Climate & History + CSV**, **Live System Logs**, **SQL View Logs**, **System Diagnostics**) |
| **Persistence Layer** | Conceptual 3-entity SQLite store | **5-table SQLite WAL database** (`utilizadores`, `leituras`, `atuadores`, `parametros`, `eventos`) with `scrypt` password hashes, indexed timestamps, 30-day automatic retention, and safe boot reset |
| **Cooling Fan (Actuator)** | Reused laptop 4-pin blower (`Sunon EF75070S1`, `5 V / 2.25 W / 0.45 A`) | Upgraded to **Noctua NF-A4x10 5V PWM** (`40×40×10 mm`, `5 V / 0.35 W / 0.07 A`, `0–5000 RPM`, SSO2 bearing, NE-FD3 PWM IC, `19.6 dB(A)`), lowering peak actuator rail load from `9.87 W` to **`7.97 W`** |
| **User Accounts & Reporting** | Legacy mock IDs (`ADM-001`, `CLI-001..003`) | Hardened RBAC accounts (`AGRIOT-SYSADMIN` 24-char password across `Estufa #1 & #2`; `PEDRO_PINTO` on `Estufa #1`; `EDUARDO_JUNQUEIRA` on reserved `Estufa #2`) + **Admin A4 Technical PDF Reports** |

---

## How the System Works

AgrIoT **R3** is cleanly separated into **4 independent layers** so that a failure in the mobile app or web server never stops the Raspberry Pi from protecting the greenhouse:

<p align="center">
  <img src="docs/images/agriot_architecture.svg" alt="AgrIoT R3 — 4-Layer System Architecture" width="100%"/>
</p>

| Layer | Component | What It Does |
| :---: | :--- | :--- |
| **1** | **Android App & Web Console (100% Kotlin)**<br>`android/AgrIoTV2/` & `web/` | Native Android app + Kotlin Multiplatform Web Console (`Kotlin/JS IR`) displaying live 2-second readings, continuous X/Y auto-rotating fullscreen charts, live Porto (PT) outdoor weather comparison, manual PWM, PID / Hysteresis control, Plant Climate & CSV analytics, live System & SQL View Logs, user management, and A4 technical PDF reports. |
| **2** | **Flask REST API**<br>`raspberry/servidor.py` | Connects the Android app, database, and Raspberry Pi hardware. Handles Bearer-token authentication, Admin/User permissions, live telemetry caching, and 60-second history saving. |
| **3** | **SQLite Database**<br>`raspberry/basedados.py` | Persists users (salted Werkzeug `scrypt` hashes), sensor history, actuator states, control parameters, and system event logs in **WAL mode** with automatic **30-day retention**. |
| **4** | **Hardware Controller**<br>`raspberry/agriot.py` | Runs a deterministic **2-second control loop** reading all I2C/GPIO sensors, executing SICOC PID & Hysteresis control, updating the local OLED display, and keeping safe defaults if offline. |

<details>
<summary><strong>Historical Architecture Reference (R2, Fig. 1.1 &amp; Fig. 2.6 — Original Block &amp; Draw.io Diagrams)</strong></summary>
<br/>
<p align="center">
  <img src="docs/images/real/r2_block_diagram.png" alt="R2 Fig. 1.1 — General System Block Diagram" width="76%"/><br/>
  <em>Historical Figure (R2, Fig. 1.1): General hardware/software block diagram showing GPIO, I2C, and Wi-Fi links to the Android app.</em>
</p>
<p align="center">
  <img src="docs/images/real/r2_software_architecture.png" alt="R2 Fig. 2.6 — Original Draw.io 3-Layer Software Architecture over Tailscale" width="88%"/><br/>
  <em>Historical Figure (R2, Fig. 2.6 — Draw.io): Original 3-layer software architecture over the Tailscale private network (<code>100.X.Y.Z</code>) before R3 decoupled the hardware loop into its own dedicated local HTTP client (<code>agriot.py → 127.0.0.1:5000</code>).</em>
</p>
</details>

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
  <img src="docs/images/agriot_control_loops.svg" alt="AgrIoT R3 — Closed-Loop SICOC Practical Discrete PID and Asymmetric Hysteresis Control Architecture" width="100%"/>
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

### 2. Heating Loop — Asymmetric Hysteresis Control (`30 W 3.3 Ω Relay, GPIO17`)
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

### Real Electrical Schematic (R2, Fig. 1.2 — KiCad)

<p align="center">
  <img src="docs/images/real/r2_electrical_schematic.png" alt="R2 Fig. 1.2 — Real KiCad Electrical Schematic (Esquema Elétrico AgrIoT)" width="96%"/><br/>
  <em>Real Engineering Schematic (R2, Fig. 1.2): Complete Raspberry Pi 3 Model B+ wiring with isolated 5 V actuator power supply, 3.3 V I2C sensor bus, 4.7 kΩ tachometer pull-up, Songle relay (COM–NO), and 330 Ω LED current-limiting resistor.</em>
</p>

### Actuator Hardware Built & Upgraded for AgrIoT (R3 Noctua Fan + R2 Heater)

| Cooling Fan (R3 Current) — Noctua NF-A4x10 5V PWM | Ceramic Heating Resistor & PCB Adapter (R2, Fig. 1.9) |
| :---: | :---: |
| <img src="docs/images/real/noctua_nf_a4x10_5v_pwm.jpg" alt="Noctua NF-A4x10 5V PWM Official Product Image" width="320"/> | <img src="docs/images/real/r2_heater_resistor.png" alt="Real SR Passives 30W 3.3 Ohm Heating Resistor and Adapter" width="440"/> |
| **[Noctua NF-A4x10 5V PWM](https://noctua.at/en/nf-a4x10-5v-pwm)** (`40×40×10 mm`, `5 V DC`, **`0.07 A` / `0.35 W`**, **`0–5000 RPM ±10%`**, `8.9 m³/h` airflow, `1.95 mm H₂O`, `19.6 dB(A)`, SSO2 bearing, MTTF `>150,000 h`, NE-FD3 PWM IC + polarity protection). Wired via 4-pin PWM (`Black=GND`, `Yellow=+5V`, `Green=GPIO13 RPM`, `Blue=GPIO12 25 kHz PWM`). | **SR Passives 30 W 3.3 Ω ±5%** axial ceramic wirewound resistor powered at `5 V DC` via Songle `SRD-05VDC-SL-C` relay (`I = 5 / 3.3 ≈ 1.52 A`, real dissipated heat `P = 7.62 W` — far below its 30 W rating for thermal safety). |

<details>
<summary><strong>Noctua NF-A4x10 5V PWM — Official Manual Specifications &amp; Reference RPM Curve (R3)</strong></summary>
<br/>

| Official Datasheet Parameter | Noctua NF-A4x10 5V PWM Specification |
| :--- | :--- |
| **Dimensions &amp; Bearing** | `40 × 40 × 10 mm` · AAO Frame + Flow Acceleration Channels · **SSO2 Bearing** (`>150,000 h` MTTF) |
| **Electrical Rating** | `5 V DC` (`4.0–5.5 V` operating range; strict 5 V — never connect to a 12 V header) · `0.07 A ±10%` · `0.35 W` max (`0.30 W` typical) |
| **Aerodynamic &amp; Acoustic** | Max speed **`5000 RPM ±10%`** · Airflow **`8.9 m³/h` (`5.24 CFM`)** · Static pressure **`1.95 mm H₂O`** · Max noise **`19.6 dB(A)`** |
| **PWM Control &amp; Protection** | Custom **NE-FD3** PWM IC with Smooth Commutation Drive (SCD), 0% PWM full-stop support, integrated reverse-polarity protection diode |
| **4-Pin Wire Color Code** | **Pin 1 Black** = `GND` (shared Pi/PSU) · **Pin 2 Yellow** = `+5 V` (actuator PSU) · **Pin 3 Green** = `Tachometer (GPIO13 + pull-up)` · **Pin 4 Blue** = `25 kHz PWM (GPIO12)` |
| **Reference PWM → RPM Curve** | `0% → 0 RPM` · `20% → ~1050 RPM` · `40% → ~2150 RPM` · `60% → ~3250 RPM` · `80% → ~4150 RPM` · `100% → 5000 RPM` |
| **Included Accessories** | USB Power Adaptor Cable, OmniJoin™ Adaptor Set, `NA-EC1` 30 cm Extension Cable, 4× `NA-AV3` Anti-Vibration Mounts |

> **Historical R2 Prototype Note:** During the initial R2 bench prototype (Nov 2026), a reused 5 V laptop blower (**Sunon EF75070S1-C430-S9A**, `2.25 W / 0.45 A`, see [`docs/images/real/r2_fan_hardware.png`](docs/images/real/r2_fan_hardware.png)) was tested. Upgrading to the **Noctua NF-A4x10 5V PWM** in R3 provides verified 25 kHz PWM linearity (`0–5000 RPM`), near-silent `19.6 dB(A)` operation, and reduces simultaneous peak actuator rail consumption from `9.87 W` (`1.97 A`) to **`7.97 W` (`1.59 A`)**.

</details>

### Pinout & Dual Power-Supply Architecture

<details>
<summary><strong>Compact Visual Pinout Reference Diagram (SVG)</strong></summary>
<br/>
<p align="center">
  <img src="docs/images/agriot_hardware_wiring.svg" alt="AgrIoT Raspberry Pi Hardware Wiring Map" width="100%"/>
</p>
</details>

| Component | Exact Model (R2) | Interface / Pin | Function |
| :--- | :--- | :--- | :--- |
| **Compute Node** | Raspberry Pi 3 Model B+ (1 GB, Pi OS Lite 32-bit) | Official `5.1 V / 2.5 A` (`12.5 W`) PSU | Runs `servidor.py` + `agriot.py` + Tailscale VPN |
| **Environmental Sensor** | Whadda WPSE335 (`BME280`) | I2C (`0x76`, `3.3 V`) | Air temperature (`±1 °C`), relative humidity (`±3%`), pressure (`±1 hPa`) |
| **Soil Moisture + ADC** | Seeed Grove Capacitive + Joy-IT `ADS1115` (16-bit) | I2C (`0x48`, Ch. `A0`, `3.3 V`) | Corrosion-resistant soil moisture with 5-sample median + stability filter |
| **Local Display** | `0.96"` White OLED `128×64` (`SSD1306`) | I2C (`0x3C`, `3.3 V`) | Local multi-page status display on the greenhouse |
| **Local Push Button** | Miniature SPST-NO (`6×6×9.5 mm`) | `GPIO11` (software pull-up & debounce) | Cycles OLED display pages locally |
| **Cooling Fan** | **Noctua `NF-A4x10 5V PWM`** (`5 V`, `0.35 W`, `0.07 A`) *(R2 used Sunon `EF75070S1`)* | `GPIO12` (25 kHz PWM) / `GPIO13` (RPM) | Progressive cooling (`0–5000 RPM`, `19.6 dB(A)`, SSO2 bearing, 4.7 kΩ pull-up) |
| **Heater + Relay** | SR Passives `30 W 3.3 Ω` + Songle `SRD-05VDC-SL-C` | `GPIO17` (`COM–NO`, default open) | Greenhouse heating (`7.62 W` @ `5 V`, `1.52 A`) with hysteresis & `45 °C` cutoff |
| **Grow / Status LED** | 5 mm Red LED + `330 Ω` resistor | `GPIO16` | Remote lighting / status indicator |
| **Actuator Power Rail** | Dedicated Motorola TurboPower `5 V / 3 A` (`15 W`) | Isolated `Vin_5` rail (shared GND) | Max simultaneous load: **`1.52 A + 0.07 A = 1.59 A` (`7.97 W < 15 W`)** *(R2 Sunon peak: `9.87 W`)*, preventing Pi undervoltage |

<details>
<summary><strong>Bill of Materials (BOM) — Complete Prototype Cost Breakdown (R2, Table 1.2: 167.29 €)</strong></summary>
<br/>

| Component | Supplier / Ref. | Estimated Cost (€) |
| :--- | :--- | :---: |
| Raspberry Pi 3 Model B+ (1 GB) | Mauser | 45.90 |
| Integral Micro SDHC V30 32 GB | FNAC | 14.99 |
| Whadda BME280 (Temp. / RH / Pressure) | Mauser | 21.76 |
| Seeed Grove Capacitive Soil Moisture Sensor | Mauser | 6.90 |
| Joy-IT ADS1115 16-bit I2C ADC | Mauser | 9.25 |
| OLED 0.96" 128×64 I2C Display (SSD1306) | Mauser | 4.61 |
| 1-Channel 5 V Relay Module (Songle) | Mauser | 3.78 |
| SR Passives 30 W 3.3 Ω Axial Power Resistor | Mauser | 2.60 |
| 4-Pin 5 V Cooling Fan (Sunon EF75070S1) | Reused (Market Approx.) | ~20.00 |
| Miniature Tactile Push Button (`6×6×9.5 mm`) | Mauser | 0.11 |
| 5 mm Red LED | Mauser | 0.05 |
| Official Raspberry Pi 12.5 W Power Supply | Mauser | 7.45 |
| Motorola TurboPower 33 W Charger (`5 V / 3 A` rail) | PCDIGA | 13.90 |
| Official Raspberry Pi 3 B/B+ Enclosure | Mauser | 5.99 |
| Auxiliary Prototyping Material (breadboard, jumpers, resistors) | Mauser | ~10.00 |
| **Total Estimated Hardware Cost** | | **167.29 €** |

</details>

---

## Raspberry Pi Boot & Control Cycle Flowcharts

The real flowcharts designed in **R2 (Section 3.1.2)** establish the safe-boot sequence, degraded-mode recovery, and closed-loop cycle now running deterministically every **`Ts = 2.0 s`** in **R3 (`raspberry/agriot.py`)**:

| Startup Sequence (R2, Fig. 3.1) | Periodic Control Cycle (R2, Fig. 3.2) |
| :---: | :---: |
| <img src="docs/images/real/r2_flowchart_startup.png" alt="R2 Fig. 3.1 — Raspberry Pi Startup Flowchart" width="460"/> | <img src="docs/images/real/r2_flowchart_cycle.png" alt="R2 Fig. 3.2 — Raspberry Pi Control Cycle Flowchart" width="410"/> |
| Forces all actuators **OFF** first, initializes SQLite WAL + Flask + I2C devices, logs faults, and falls back gracefully into degraded mode if any bus or server is unavailable. | Reads BME280, ADS1115 (5-sample median), and tachometer RPM; syncs JSON over localhost; validates readings; runs Hysteresis + SICOC PID (R3 adds filter $N$ & anti-windup $T_t$); updates OLED; waits `Ts = 2.0 s`. |

---

## Android App Features

> 📱 **Detailed Mobile Software Engineering Docs:** See [`android/AgrIoTV2/README.md`](android/AgrIoTV2/README.md) for the layered Kotlin architecture, navigation/RBAC state machine, UML sequence diagram, SQLite ER model, and R2 Figma mockups vs. R3 live implementation.

Built in **100% Kotlin** (`minSdk 24`, `compileSdk 34`, **British English `en-GB` / European Portuguese `pt-PT`** respecting device locale with clean in-app switching via `AppCompatDelegate`) using **live hardware data only** (zero mock simulations):

- **Home Dashboard & Software Suite:** Live clock, quick sensor KPIs, Admin 1-tap greenhouse switcher (`Estufa #1` / `Estufa #2`), plus four dedicated software-engineering tools:
  - **Plant Climate & History (`AnalyticsFragment.kt`):** Plain-language greenhouse comfort guidance, 3-level condensation/dew risk (`Safe` / `Medium` / `High`), live **Porto, Portugal (Outside) vs. Greenhouse** comparison, recorded temperature summary (`Coldest` / `Average` / `Warmest` + trend), automatic control accuracy (`On Target %`, `Avg Diff`, `Avg Fan`), tappable/auto-rotating history chart, and 1-tap CSV export.
  - **Live System Logs Console (`LogsFragment.kt`):** Live SQLite `INFO` / `WARN` / `ERROR` feed from `GET /api/eventos` with severity filters, keyword search, and 4 s auto-refresh.
  - **SQL View Logs (`SqlLogsFragment.kt`):** Live read-only SQLite explorer for `raspberry/agriot.db` (`leituras`, `eventos`, `parametros`, `atuadores`, and admin-only `utilizadores`) with live `SELECT` query preview, instant keyword filtering, monospaced tabular view with error/warn highlights, Refresh, and CSV export.
  - **System Diagnostics (`SystemInfoDialog.kt`):** Live HTTP latency ping (ms), active session roles, and safety bounds.
- **Live Sensors & Porto Outdoor Weather Comparison (`SensoresFragment.kt`, `PortoWeatherClient.kt`):** Zoomable continuous X/Y 30-minute multi-series chart showing all 4 sensors (solid lines) overlaid with all 3 actuators (dashed lines), plus a live **Porto, Portugal (Open-Meteo API, 41.1579° N, −8.6291° W)** comparison card showing outside temperature, humidity, indoor-vs-outdoor deltas (`Δ Temp`, `Δ Hum`), and a plain bilingual summary.
- **Actuators & Manual PWM:** Real-time switches, continuous PWM slider + high-contrast quick presets (`OFF`, `25%`, `50%`, `75%`, `100%`), live tachometer RPM curve (`0–5000 RPM` scale) with dual left `°C` / right `PWM %` Y-axes, and automatic PID lock warnings.
- **PID & Hysteresis Tuning:**
  - **PID (`PidFragment.kt`, `Pid.kt`):** Direct **Automatic PID Control** ON/OFF switch, two separate continuous charts — **Temperature & Setpoint** (`5..45 °C`) above and **PID Error (`e(k) = T − Tset`) & Fan PWM Output (`0..100%`)** below with a dashed `0 °C` baseline — **Y-axis-only pinch-to-zoom** with a fixed 4-minute X-axis, `Setpoint / Kp / Ki / Kd` sliders, and **`PAUSE` / `START` / `CLEAR`** controls.
  - **Hysteresis (`HistFragment.kt`):** Clean `"Heater"` / `"Aquecedor"` labels, continuous X/Y chart showing Temperature, Setpoint, lower threshold ($T_{\text{set}} - h$), and heater transitions, plus `Setpoint` and `h` sliders.
- **Continuous X/Y Charts & Hands-Free Horizontal Rotation (`LineChartView.kt`, `ChartFullscreenActivity.kt`, `MainActivity.kt`):** Every chart renders labelled continuous X (time) and Y axes with smooth quadratic curves. Tapping any chart — or **simply rotating the phone sideways** (`OrientationEventListener` with 350 ms debounce) — opens a full-screen horizontal (`sensorLandscape`) live chart automatically; rotating the phone back upright returns to the portrait screen seamlessly.
- **Admin Technical PDF Reports:** Generates multi-page A4 PDF reports containing calendar date, clock timestamps, live sensor telemetry, **psychrometric Dew Point & VPD (kPa)**, **SICOC digital stability verification**, hardware diagnostics, user directory, active alerts, and full system error logs — ready to open or share.

### Live Integration Test (R3 — Raspberry Pi API + Android App)

<p align="center">
  <img src="docs/images/live_integration_test.png" alt="AgrIoT R3 Live Integration Test — Raspberry Pi Flask Logs and Android App" width="95%"/><br/>
  <em>Real R3 Integration Screenshot: Live Raspberry Pi Flask server logs streaming telemetry over Tailscale to the AgrIoT Kotlin Android application.</em>
</p>

<details>
<summary><strong>Historical UI Design (R2, Fig. 2.7 — Original 9-Screen Figma Mockups)</strong></summary>
<br/>
<p align="center">
  <img src="docs/images/real/r2_figma_mockups.png" alt="R2 Fig. 2.7 — Original 9-Screen AgrIoT Android Figma Mockups" width="92%"/><br/>
  <em>Historical Figure (R2, Fig. 2.7): Original 9 mobile layouts (<code>412×915 px</code>) prototyped in <a href="https://www.figma.com/design/nGE7FGaUWJ6amzYHQ8rDR0/LAMEC-AgrIoT?node-id=0-1&p=f&t=Pis0iK9KkCRR1XlV-0">Figma</a> before R3 expanded the app into a bilingual live Software Suite with zero simulations.</em>
</p>
</details>

---

## Kotlin Web Console & GitHub Pages Workflow

> 🌐 **Dedicated Web Console Docs:** See [`web/README.md`](web/README.md) for architecture, build steps, and GitHub Pages setup.

To bring the full AgrIoT experience to **any desktop or mobile browser** (Windows, macOS, Linux, iOS) using **100% pure Kotlin** (no JavaScript or CSS source files), the repository includes a standalone **Kotlin Multiplatform (`js(IR)`)** Web Console inside [`web/`](web/):

- **100% Live Telemetry & Feature Parity:** Mirrors the Android app with 2-second live polling, zoomable (`1×–8×`) SVG charts (30-min Multi-Series, SICOC PID, Hysteresis, `0–5000 RPM` PWM), high-contrast PWM presets, SICOC Control Studio (Schur $|z_p|<1$ + Digital ZN), Agronomy Dew Point / VPD + `.csv` export, Live SQLite Logs Console, RBAC (`Estufa #1/#2`), bilingual **EN/PT**, and Admin **A4 print/PDF** diagnostic reports.
- **CORS & Direct Raspberry Pi Serving:** Both `raspberry/servidor.py` and `android/AgrIoTV2/server/app.py` include CORS + Chrome Private Network Access headers and automatically serve `web/build/dist/js/productionExecutable/` at `/` (`http://100.94.67.33:5000/`).
- **Automated GitHub Actions CI/CD:** [`.github/workflows/deploy-web.yml`](.github/workflows/deploy-web.yml) automatically runs the **11 Kotlin Web unit tests (`gradle jsNodeTest`)**, compiles `gradle jsBrowserDistribution` (JDK 21 + Gradle 8.9), and publishes the live static site to **GitHub Pages** on pushes to `main`.

### Automated Software & Hardware Test Suites (Python + Kotlin)

| Layer | Suite Location | Test Runner | Coverage |
| :--- | :--- | :--- | :--- |
| **Android App (Kotlin)** | `android/AgrIoTV2/app/src/test/` | `gradle -p android/AgrIoTV2 testDebugUnitTest` | **17 JUnit 4 tests** (`SicocControlMathTest`, `TelemetryAnalyticsTest`, `InputValidatorsAndTrackersTest`) — SICOC PID discrete math, Two-Point FOPDT, Digital ZN, Schur stability, Magnus-Tetens Dew Point & VPD, `LIMITES` clamping, RBAC (`Estufa #1/#2`), live trackers + `LivePidTracker.erros`, and `PortoWeatherClient` Open-Meteo JSON parsing & bilingual delta formatting |
| **Web Console (Kotlin/JS)** | `web/src/jsTest/kotlin/` | `gradle -p web jsNodeTest` | **11 `kotlin.test` Node.js tests** (`SicocMathWebTest`, `ModelsChartsI18nWebTest`) — SICOC PID, ZOH delay, VPD zones, rolling telemetry buffer, interactive SVG chart rendering/zoom, EN/PT localization, RBAC |
| **Backend & DB (Python)** | `raspberry/testes/` | `python3 teste_basedados.py` & `teste_servidor.py` | SQLite WAL persistence, `scrypt` auth, 1-min write throttling, safe boot reset, 30-day cleanup, `LIMITES` clamping, `409` mutual exclusion interlock, CORS preflight & static serving |

---

## Built-In Safety Protections

1. **Safe Boot & Clean Shutdown:** All actuators initialize **OFF** at startup and are forced **OFF** immediately on `Ctrl+C`, `SIGTERM`, or unexpected errors.
2. **Hard Thermal Cutoff:** The heater relay is unconditionally disabled whenever $T \ge 45.0^\circ\text{C}$.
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
├── docs/
│   ├── R1_EstufaInteligente_AgrIoT__PedroPinto_EduardoJunqueira.pdf  # R1 (Oct 2026) State of Art & Requirements
│   ├── R2_EstufaInteligente_AgrIoT__PedroPinto_EduardoJunqueira.pdf  # R2 (Nov 2026) Hardware, Software & Integration Design
│   ├── AgrIoT_Control_Theory_and_Database_Guide.pdf                  # R3 Mathematical Proof & SQLite ER Guide (LaTeX/TikZ)
│   └── images/
│       ├── real/             # Real extracted photos, KiCad schematic, Draw.io, Figma & flowcharts from R1/R2
│       ├── live_integration_test.png   # Real R3 Raspberry Pi + Android live integration screenshot
│       └── *.svg             # Clean technical vector diagrams (Architecture, Control Loops, Wiring, Banner)
├── raspberry/
│   ├── agriot.py             # Main 2 s hardware control loop (SICOC PID + Hysteresis + Safety)
│   ├── servidor.py           # Flask 3.1 REST API gateway (sole owner of SQLite access)
│   ├── basedados.py          # SQLite WAL persistence (5 tables, scrypt hashes, 30-day retention)
│   ├── sensores/             # Hardware drivers (BME280, ADS1115, SSD1306, PWM fan, relay, LED, button)
│   ├── static_web/           # Pre-built Kotlin/JS Web Console bundle served directly by Flask on RPi
│   └── testes/               # Automated DB, API, wiring, module & soil calibration tests
├── android/AgrIoTV2/
│   ├── README.md             # Dedicated Mobile Software Engineering README (Architecture, UML, ER, R2→R3)
│   ├── app/                  # Bilingual Kotlin Android app (continuous X/Y auto-rotate charts, Porto Open-Meteo, SQL View Logs, A4 PDF, 17 JUnit tests)
│   ├── gradle/               # Gradle 8.9 version catalog (Kotlin 2.0.21, AGP 8.7.3, JUnit 4.13.2)
│   └── server/               # Optional standalone PC dev server aligned with agriot.py (with CORS & static web serving)
├── web/                      # 100% Kotlin Multiplatform (JS/IR) Web Console (zero JS/CSS sources)
│   ├── README.md             # Web Console architecture, build, tests & GitHub Pages deployment guide
│   ├── build.gradle.kts      # Kotlin 2.0.21 Multiplatform JS(IR) browser + Node.js test build config
│   ├── src/jsMain/kotlin/    # Pure Kotlin UI, SVG charts, SICOC math, VPD analytics & REST client
│   └── src/jsTest/kotlin/    # 11 automated Kotlin/JS unit tests (SICOC math, RBAC, SVG charts, i18n)
├── .github/workflows/
│   └── deploy-web.yml        # Automated CI/CD workflow compiling web/ and deploying to GitHub Pages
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

## Authors, Collaborators & Academic Supervision

**Mestrado em Engenharia Electrotécnica e de Computadores (MEEC) — Área de Especialização em Automação e Sistemas**  
**Departamento de Engenharia Eletrotécnica (DEE) — Instituto Superior de Engenharia do Porto (ISEP) / LAMEC**

| Name | ID / Email | Role & Contributions |
| :--- | :--- | :--- |
| **Eduardo Miguel Moreira Junqueira** | Student `1251561` | Author & Maintainer — Software architecture (`servidor.py`, `basedados.py`), SICOC Practical Discrete PID design, Kotlin Android app & Software Suite, Figma UI mockups, documentation & full-stack integration |
| **Pedro Miguel Ferreira Pinto** | Student `1200919` | Author & Collaborator — Hardware architecture (`Estufa #1`), KiCad electrical schematic, sensor/actuator fabrication & calibration, BOM/power sizing, hardware validation & academic reports (R1–R3) |
| **Prof. André Vaz da Silva Fidalgo** | `anf@isep.ipp.pt` | Academic Supervisor (DEE / ISEP) |
| **Prof. António José Matos de Meireles** | `aem@isep.ipp.pt` | Academic Co-Supervisor (DEE / ISEP) |

---

*Developed by **Eduardo Miguel Moreira Junqueira** (`1251561`) and **Pedro Miguel Ferreira Pinto** (`1200919`) — LAMEC / DEE / ISEP (2026).*
