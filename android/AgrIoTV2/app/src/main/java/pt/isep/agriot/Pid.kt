package pt.isep.agriot

import kotlin.math.max

/**
 * Shared control parameters synced with `servidor.py` / `basedados.py`.
 * Defaults match `PARAMETROS_INICIAIS` in `raspberry/basedados.py`.
 */
object Params {
    var setpoint = 25.0
    var h = 1.0
    var kp = 10.0
    var ki = 0.1
    var kd = 0.0
}

/**
 * Live telemetry history buffer for the PID screen.
 * Stores real measurements polled from `servidor.py` (BME280 temperature, active setpoint, real fan PWM & RPM).
 */
object LivePidTracker {
    const val MAX_POINTS = 120

    var paused = false
    var online = false
    var pidAtivo = false
    var tempValida = false
    var lastTemp = 0.0
    var lastDuty = 0.0
    var lastRpm = 0

    val temps = ArrayList<Double>()
    val setpoints = ArrayList<Double>()
    val saidas = ArrayList<Double>()

    fun record(s: Sensores, a: Atuadores) {
        online = s.online && a.online
        pidAtivo = a.pid
        tempValida = s.temperaturaValida
        lastDuty = a.dutyReal
        lastRpm = a.rpm

        if (!s.temperaturaValida) return
        lastTemp = s.temperatura
        if (temps.size >= MAX_POINTS) {
            temps.removeAt(0)
            setpoints.removeAt(0)
            saidas.removeAt(0)
        }
        temps.add(s.temperatura)
        setpoints.add(Params.setpoint)
        saidas.add(a.dutyReal)
    }

    fun reset() {
        temps.clear()
        setpoints.clear()
        saidas.clear()
        paused = false
    }

    /** Real live control error: e = T - Tset (null if no valid temperature yet). */
    fun currentError(): Double? = if (tempValida && temps.isNotEmpty()) lastTemp - Params.setpoint else null
}

/**
 * Live telemetry history buffer for the Hysteresis screen.
 * Tracks real BME280 temperature and real GPIO17 heater relay transitions from `servidor.py`.
 */
object LiveHistTracker {
    const val MAX_POINTS = 120

    var paused = false
    var online = false
    var histereseAtiva = false
    var tempValida = false
    var releReal = false
    var comutacoes = 0
    private var lastReleRecorded: Boolean? = null
    private var samplesOn = 0

    val temps = ArrayList<Double>()
    val setpoints = ArrayList<Double>()
    val limites = ArrayList<Double>()
    val reles = ArrayList<Boolean>()

    fun record(s: Sensores, a: Atuadores) {
        online = s.online && a.online
        histereseAtiva = a.histerese
        tempValida = s.temperaturaValida
        releReal = a.aquecedorReal

        if (lastReleRecorded != null && lastReleRecorded != a.aquecedorReal) {
            comutacoes++
        }
        lastReleRecorded = a.aquecedorReal
        if (a.aquecedorReal) samplesOn++

        if (!s.temperaturaValida) return
        if (temps.size >= MAX_POINTS) {
            temps.removeAt(0)
            setpoints.removeAt(0)
            limites.removeAt(0)
            reles.removeAt(0)
        }
        temps.add(s.temperatura)
        setpoints.add(Params.setpoint)
        limites.add(Params.setpoint - Params.h)
        reles.add(a.aquecedorReal)
    }

    fun reset() {
        temps.clear()
        setpoints.clear()
        limites.clear()
        reles.clear()
        comutacoes = 0
        samplesOn = 0
        lastReleRecorded = null
        paused = false
    }

    fun tempoLigadoPercent(): Double {
        if (reles.isEmpty()) return 0.0
        val onCount = reles.count { it }
        return onCount * 100.0 / max(1, reles.size)
    }

    /** Real peak-to-peak temperature amplitude observed in the live window. */
    fun amplitude(): Double {
        if (temps.size < 2) return 0.0
        return (temps.maxOrNull() ?: 0.0) - (temps.minOrNull() ?: 0.0)
    }
}

/**
 * Live telemetry history buffer for the PWM Fan screen.
 * Tracks real tachometer RPM, real PWM duty cycle, real BME280 temperature, and observed thermal rate (°C/min).
 */
object LivePwmTracker {
    const val MAX_POINTS = 120

    var paused = false
    var online = false
    var pidAtivo = false
    var tempValida = false
    var lastTemp = 0.0
    var lastDuty = 0.0
    var lastRpm = 0

    val temps = ArrayList<Double>()
    val saidas = ArrayList<Double>()
    val setpoints = ArrayList<Double>()
    private val timestampsMs = ArrayList<Long>()

    fun record(s: Sensores, a: Atuadores) {
        online = s.online && a.online
        pidAtivo = a.pid
        tempValida = s.temperaturaValida
        lastDuty = a.dutyReal
        lastRpm = a.rpm

        if (!s.temperaturaValida) return
        lastTemp = s.temperatura
        if (temps.size >= MAX_POINTS) {
            temps.removeAt(0)
            saidas.removeAt(0)
            setpoints.removeAt(0)
            timestampsMs.removeAt(0)
        }
        temps.add(s.temperatura)
        saidas.add(a.dutyReal)
        setpoints.add(Params.setpoint)
        timestampsMs.add(System.currentTimeMillis())
    }

    fun reset() {
        temps.clear()
        saidas.clear()
        setpoints.clear()
        timestampsMs.clear()
        paused = false
    }

    /** Observed temperature rate of change (°C/min) across the recent live readings. */
    fun taxaVariacao(): Double {
        if (temps.size < 2) return 0.0
        val lookback = max(0, temps.size - 10)
        val dtSec = (timestampsMs.last() - timestampsMs[lookback]) / 1000.0
        if (dtSec < 1.0) return 0.0
        return (temps.last() - temps[lookback]) / dtSec * 60.0
    }
}
