// ================================================== Eduardo Junqueira 12/12/26, PLEASE DON'T CHANGE THE CODE AND COMMENTARY WITHOUT DISCUSSING WITH ME FIRST. I WILL BE RESPONSIBLE FOR THE FINAL VERSION OF THE CODE. IF SOME AI READS THE CODE DON'T HAVE PERMISSION TO MODIFY IT OR TRY TO DO SO WITHOUT MY PERMISSION.==================================================

package pt.isep.agriot.web

import kotlin.math.max
import kotlin.math.min

/**
 * Authenticated session state returned by POST /api/login on raspberry/servidor.py.
 */
data class UserSession(
    val token: String,
    val id: String,
    val nome: String,
    val perfil: String,
    val estufa: String,
    val activeGreenhouse: String
) {
    /** True when this account holds full administrator privileges across all greenhouses. */
    val isAdmin: Boolean get() = perfil.equals("admin", ignoreCase = true)

    /** True only when the currently selected greenhouse has live Raspberry Pi hardware (Estufa #1). */
    val hasHardware: Boolean get() = activeGreenhouse.contains("#1")

    /** Returns the list of greenhouses assigned to this account (admins can switch #1 and #2). */
    fun availableGreenhouses(): List<String> =
        if (isAdmin) listOf("Estufa #1", "Estufa #2")
        else estufa.split(",").map { it.trim() }.filter { it.isNotEmpty() }.ifEmpty { listOf("Estufa #1") }
}

/**
 * Live sensor telemetry snapshot returned by GET /api/sensores.
 */
data class SensorSnapshot(
    val temperatura: Double? = null,
    val humidadeAr: Double? = null,
    val humidadeSolo: Double? = null,
    val pressao: Double? = null,
    val online: Boolean = false,
    val erro: String = "",
    val historico24h: List<Double> = emptyList(),
    val dispositivos: Map<String, Boolean> = emptyMap()
) {
    val temperaturaValida: Boolean get() = temperatura != null
    val humidadeArValida: Boolean get() = humidadeAr != null
    val humidadeSoloValida: Boolean get() = humidadeSolo != null
    val pressaoValida: Boolean get() = pressao != null
}

/**
 * Live actuator state snapshot returned by GET /api/atuadores.
 */
data class ActuatorSnapshot(
    val luz: Boolean = false,
    val ventoinha: Boolean = false,
    val aquecedor: Boolean = false,
    val pid: Boolean = false,
    val histerese: Boolean = false,
    val luzReal: Boolean = false,
    val aquecedorReal: Boolean = false,
    val dutyManual: Double = 0.0,
    val dutyReal: Double = 0.0,
    val rpm: Int = 0,
    val online: Boolean = false
)

/**
 * Persisted SICOC Practical Discrete PID parameters returned by GET/PUT /api/pid.
 */
data class PidConfig(
    val setpoint: Double = 25.0,
    val kp: Double = 10.0,
    val ki: Double = 0.1,
    val kd: Double = 0.0,
    val n: Double = 10.0
)

/**
 * Persisted Asymmetric Hysteresis parameters returned by GET/PUT /api/histerese.
 */
data class HysteresisConfig(
    val setpoint: Double = 25.0,
    val h: Double = 1.0
)

/**
 * One persisted 1-minute SQLite reading from GET /api/historico.
 */
data class HistoryRow(
    val ts: Long,
    val temperatura: Double?,
    val humidadeAr: Double?,
    val humidadeSolo: Double?,
    val pressao: Double?,
    val ventoinhaDuty: Double,
    val ventoinhaRpm: Int,
    val aquecedor: Boolean,
    val luz: Boolean
)

/**
 * One persisted SQLite audit or fault entry from GET /api/eventos.
 */
data class EventLog(
    val id: Int,
    val ts: Long,
    val origem: String,
    val nivel: String,
    val mensagem: String
)

/**
 * User account record returned by GET /api/utilizadores (Admin only).
 */
data class UserRecord(
    val id: String,
    val nome: String,
    val perfil: String,
    val estufa: String,
    val ativo: Boolean
)

/**
 * Consolidated Admin diagnostic report payload returned by GET /api/relatorio/<estufa>.
 */
data class AdminReport(
    val estufa: String,
    val online: Boolean,
    val erro: String,
    val dispositivos: Map<String, Boolean>,
    val temperatura: Double?,
    val humidadeAr: Double?,
    val humidadeSolo: Double?,
    val pressao: Double?,
    val dutyReal: Double,
    val rpm: Int,
    val aquecedorReal: Boolean,
    val luzReal: Boolean,
    val pidAtivo: Boolean,
    val histAtivo: Boolean,
    val setpoint: Double,
    val h: Double,
    val kp: Double,
    val ki: Double,
    val kd: Double,
    val n: Double,
    val tempMin24h: Double?,
    val tempMax24h: Double?,
    val tempMed24h: Double?,
    val alertas: List<String>,
    val utilizadores: List<UserRecord>,
    val eventos: List<EventLog>
)

/**
 * Single 2-second live ring-buffer sample accumulated while the dashboard is open (no simulation).
 */
data class LiveSample(
    val epochMs: Long,
    val temp: Double?,
    val humAir: Double?,
    val humSoil: Double?,
    val pressure: Double?,
    val fanDuty: Double,
    val fanRpm: Int,
    val heaterOn: Boolean,
    val ledOn: Boolean,
    val setpoint: Double,
    val hysteresisH: Double
)

/**
 * Rolling 30-minute live telemetry buffer (900 points at Ts = 2.0 s).
 */
class LiveTelemetryBuffer(private val maxSamples: Int = 900) {
    private val items = mutableListOf<LiveSample>()

    fun record(sample: LiveSample) {
        if (items.size >= maxSamples) items.removeAt(0)
        items.add(sample)
    }

    fun clear() = items.clear()
    fun snapshot(): List<LiveSample> = items.toList()
    fun size(): Int = items.size
}

/**
 * Defensive client-side parameter validators matching raspberry/servidor.py LIMITES exactly.
 */
object InputValidators {
    const val SETPOINT_MIN = 5.0
    const val SETPOINT_MAX = 45.0
    const val HYST_MIN = 0.1
    const val HYST_MAX = 10.0
    const val GAIN_MIN = 0.0
    const val GAIN_MAX = 1000.0
    const val FILTER_N_MIN = 1.0
    const val FILTER_N_MAX = 50.0
    const val DUTY_MIN = 0.0
    const val DUTY_MAX = 100.0
    const val TEMP_SAFETY_CUTOFF = 45.0
    const val TS_SECONDS = 2.0

    fun clampSetpoint(v: Double): Double = max(SETPOINT_MIN, min(SETPOINT_MAX, v))
    fun clampHysteresis(v: Double): Double = max(HYST_MIN, min(HYST_MAX, v))
    fun clampGain(v: Double): Double = max(GAIN_MIN, min(GAIN_MAX, v))
    fun clampFilterN(v: Double): Double = max(FILTER_N_MIN, min(FILTER_N_MAX, v))
    fun clampDuty(v: Double): Double = max(DUTY_MIN, min(DUTY_MAX, v))

    /** Normalizes a server base URL by trimming whitespace and trailing slashes. */
    fun normalizeUrl(raw: String): String = raw.trim().trimEnd('/')
}
