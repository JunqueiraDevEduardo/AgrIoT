# AgrIoT Web Console — 100% Pure Kotlin (Kotlin/JS IR)

<p align="center">
  <img src="https://img.shields.io/badge/Language-100%25%20Kotlin%202.0.21-5A3E9B?style=for-the-badge&logo=kotlin&logoColor=white" alt="Kotlin"/>
  <img src="https://img.shields.io/badge/Target-Kotlin%2FJS%20IR%20Web-2B6CB0?style=for-the-badge" alt="Kotlin JS IR"/>
  <img src="https://img.shields.io/badge/Backend-Flask%20REST%20API-1F5E7A?style=for-the-badge&logo=python&logoColor=white" alt="Flask"/>
  <img src="https://img.shields.io/badge/Deploy-GitHub%20Pages%20CI%2FCD-2E7D3A?style=for-the-badge&logo=githubactions&logoColor=white" alt="GitHub Actions"/>
</p>

Browser-based companion dashboard for the **AgrIoT Smart Greenhouse** (**MEEC — DEE / ISEP — LAMEC**), written in **100% pure Kotlin** (Android-matched dark emerald `#10261A` / `#2E7D3A` visual theme, DOM UI, CSS-in-Kotlin styling, interactive zoomable SVG charts, SICOC Practical Discrete PID math, Magnus-Tetens Agronomy VPD analytics, REST client, and bilingual EN/PT localization) with **zero JavaScript source files** and **zero simulations**.

> 📱 **See also:** [Root Repository README](../README.md) · [Android Mobile App README (`android/AgrIoTV2/`)](../android/AgrIoTV2/README.md) (includes continuous X/Y auto-rotating fullscreen charts, live Porto Open-Meteo comparison, and SQL View Logs).

---

## Architecture & Two Ways to Run

```text
[ Any Browser (PC / Mac / iOS / Android) ]
  ├── Option A: Directly from Raspberry Pi Flask (http://100.94.67.33:5000/)
  └── Option B: GitHub Pages CI/CD URL (https://junqueiradeveduardo.github.io/AgrIoT/)
                    │
                    │  HTTP / JSON + Bearer Token + CORS (over Tailscale VPN)
                    ▼
         [ raspberry/servidor.py ]  ◄──►  [ raspberry/basedados.py → agriot.db ]
```

### 1. Build Locally (Serves Directly from Raspberry Pi `servidor.py`)

```bash
cd web
gradle jsBrowserDistribution --no-daemon
```

The production bundle is generated in `web/build/dist/js/productionExecutable/` (and mirrored into `raspberry/static_web/` so Raspberry Pi deployments work immediately after `git pull` without needing Gradle on the Pi). Once started, `raspberry/servidor.py` (or `android/AgrIoTV2/server/app.py`) automatically serves the compiled Kotlin Web Console at **`http://100.94.67.33:5000/`** (or `http://localhost:5000/`) in any browser over Tailscale VPN!

### 2. Automatic GitHub Pages Workflow (`.github/workflows/deploy-web.yml`)

Every push to `main` touching `web/` automatically compiles `agriot-web.js` with Gradle 8.9 + JDK 21 and deploys the live site to **GitHub Pages**:
1. On GitHub, open **Settings → Pages → Source** and select **GitHub Actions**.
2. Push your changes to `main` (or trigger **Actions → Build & Deploy AgrIoT Kotlin Web Console → Run workflow**).
3. Open your live GitHub Pages URL, verify the Raspberry Pi Tailscale URL (`http://100.94.67.33:5000`), and sign in with `AGRIOT-SYSADMIN`, `PEDRO_PINTO`, or `EDUARDO_JUNQUEIRA`.

---

## Kotlin Module Layout (`web/src/jsMain/kotlin/pt/isep/agriot/web/`)

| Kotlin File | Responsibility |
| :--- | :--- |
| `Main.kt` | Reactive state store, 2 s live telemetry polling, 1 s clock, 4 s log refresh, RBAC tab routing |
| `ApiClient.kt` | Pure Kotlin `window.fetch` REST client with Bearer auth, CORS support, and live HTTP ping (ms) |
| `Models.kt` | Typed snapshots, 30-min `LiveTelemetryBuffer`, and `InputValidators` matching `servidor.py` `LIMITES` |
| `SicocMath.kt` | SICOC Practical Discrete PID model, Schur $|z_p|<1$ stability, Digital ZN tuning, Magnus-Tetens Dew Point & VPD |
| `SvgCharts.kt` | Interactive zoomable (`1×`–`8×`) SVG charts: 30-min Multi-Series, PID, Hysteresis, and `0–5000 RPM` PWM |
| `DashboardViews.kt` | Login, Home (`Estufa #1/#2` RBAC switcher), Live Sensors, Actuators & Manual PWM presets, PID & Hysteresis |
| `SoftwareSuiteViews.kt` | Agronomy VPD + CSV export, Live SQLite Logs Console, SICOC Control Studio, Diagnostics, Admin CRUD & A4 PDF print |
| `ThemeStyles.kt` | Pure Kotlin CSS-in-Kotlin responsive styling and `@media print` A4 PDF report layout |
| `I18n.kt` | Bilingual **English (default)** / **Portuguese** catalog persisted in `localStorage` |

---

## Automated Kotlin Unit Tests (`web/src/jsTest/kotlin/pt/isep/agriot/web/`)

Run all **11 Kotlin Multiplatform Web unit tests** natively on Node.js (also executed automatically in GitHub Actions before deploying to GitHub Pages):

```bash
cd web
gradle jsNodeTest --no-daemon
```

| Test File | Tests | Verified Scope |
| :--- | :---: | :--- |
| `SicocMathWebTest.kt` | 6 | SICOC Practical Discrete PID coefficients ($T_i, T_d, T_t, a_d, b_d, C_1, C_2, C_3$), Schur $|z_p|<1$ check, $\omega_s/\omega_{BW}$, Digital ZN ($\tau_{CD} = \tau_D + T_s/2$), Magnus-Tetens Dew Point & VPD zones, live KPIs |
| `ModelsChartsI18nWebTest.kt` | 5 | RBAC (`AGRIOT-SYSADMIN`, `PEDRO_PINTO`, `EDUARDO_JUNQUEIRA`), `Estufa #1/#2` hardware lock, `LIMITES` clamping, rolling `LiveTelemetryBuffer`, interactive SVG charts & zoom (`1×–8×`), EN/PT switching |
