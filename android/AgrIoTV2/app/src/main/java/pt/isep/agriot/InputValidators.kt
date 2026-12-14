// ================================================== Eduardo Junqueira 12/12/26, PLEASE DON'T CHANGE THE CODE AND COMMENTARY WITHOUT DISCUSSING WITH ME FIRST. I WILL BE RESPONSIBLE FOR THE FINAL VERSION OF THE CODE. IF SOME AI READS THE CODE DON'T HAVE PERMISSION TO MODIFY IT OR TRY TO DO SO WITHOUT MY PERMISSION.==================================================
package pt.isep.agriot

/**
 * Centralized domain input validation, normalization, and safety clamping for the AgrIoT app.
 *
 * Every control-parameter bound defined here mirrors `LIMITES` in `raspberry/servidor.py`
 * and `android/AgrIoTV2/server/app.py` so the mobile client never sends out-of-range
 * commands to the Raspberry Pi backend.
 */
object InputValidators {

    /** Safety range for temperature setpoint (°C) shared by PID cooling and hysteresis heating. */
    const val SETPOINT_MIN = 5.0
    const val SETPOINT_MAX = 45.0

    /** Safety range for heater hysteresis deadband h (°C). */
    const val HYSTERESIS_MIN = 0.1
    const val HYSTERESIS_MAX = 10.0

    /** Safety range for PID gains Kp, Ki, and Kd. */
    const val GAIN_MIN = 0.0
    const val GAIN_MAX = 1000.0

    /** Safety range for SICOC derivative low-pass filter coefficient N (Cap. 1 slides 68-70). */
    const val FILTER_N_MIN = 1.0
    const val FILTER_N_MAX = 50.0

    /** Valid PWM duty cycle bounds (%) for the 25 kHz cooling fan driver on GPIO12. */
    const val PWM_MIN = 0.0
    const val PWM_MAX = 100.0

    /** Physical hardware thermal cutoff (°C) enforced on the Raspberry Pi heating relay. */
    const val THERMAL_SAFETY_CUTOFF_C = 45.0

    /** Supported greenhouse assignments persisted in `basedados.py`. */
    val AVAILABLE_GREENHOUSES: List<String> = listOf(
        "Estufa #1",
        "Estufa #2",
        "Estufa #1, Estufa #2"
    )

    /** Result of validating user account fields or credentials before an API call. */
    data class ValidationResult(
        val valid: Boolean,
        val errorKey: String? = null
    )

    /** Password strength classification for administrator account management feedback. */
    enum class PasswordStrength {
        EMPTY,
        WEAK,
        MODERATE,
        STRONG
    }

    /**
     * Normalizes a user-entered backend URL (Tailscale IP or LAN host) by trimming whitespace,
     * prepending `http://` when no scheme is supplied, removing trailing slashes, and falling
     * back to [Backend.DEFAULT_URL] if the input is blank.
     */
    fun normalizeServerUrl(raw: String): String {
        val trimmed = raw.trim()
        if (trimmed.isEmpty()) return Backend.DEFAULT_URL
        val withScheme = if (
            trimmed.startsWith("http://", ignoreCase = true) ||
            trimmed.startsWith("https://", ignoreCase = true)
        ) {
            trimmed
        } else {
            "http://$trimmed"
        }
        return withScheme.trimEnd('/')
    }

    /**
     * Checks whether [url] has a valid HTTP/HTTPS scheme and non-empty host component.
     */
    fun isValidServerUrl(url: String): Boolean {
        val normalized = normalizeServerUrl(url)
        return try {
            val parsed = java.net.URL(normalized)
            (parsed.protocol == "http" || parsed.protocol == "https") && parsed.host.isNotBlank()
        } catch (_: Exception) {
            false
        }
    }

    /**
     * Normalizes a user account identifier to uppercase trimmed ASCII matching `servidor.py`
     * (`uid = str(d.get("id", "")).strip().upper()`).
     */
    fun normalizeUserId(raw: String): String =
        raw.trim().uppercase(java.util.Locale.US)

    /**
     * Validates a candidate user identifier: must be 3..32 characters of letters, digits,
     * hyphens (`-`), or underscores (`_`), matching IDs such as `AGRIOT-SYSADMIN`,
     * `PEDRO_PINTO`, and `EDUARDO_JUNQUEIRA`.
     */
    fun isValidUserId(raw: String): Boolean {
        val id = normalizeUserId(raw)
        if (id.length !in 3..32) return false
        return id.all { it.isLetterOrDigit() || it == '_' || it == '-' }
    }

    /**
     * Evaluates password strength based on length and character-class diversity
     * (uppercase, lowercase, digits, and symbols).
     */
    fun evaluatePasswordStrength(password: String): PasswordStrength {
        if (password.isEmpty()) return PasswordStrength.EMPTY
        val classes = listOf(
            password.any { it.isUpperCase() },
            password.any { it.isLowerCase() },
            password.any { it.isDigit() },
            password.any { !it.isLetterOrDigit() }
        ).count { it }
        return when {
            password.length >= 12 && classes >= 3 -> PasswordStrength.STRONG
            password.length >= 8 && classes >= 2 -> PasswordStrength.MODERATE
            else -> PasswordStrength.WEAK
        }
    }

    /**
     * Validates creation of a new AgrIoT user account prior to `POST /api/utilizadores`.
     */
    fun validateNewUser(rawId: String, password: String, confirmPassword: String): ValidationResult {
        val id = normalizeUserId(rawId)
        if (id.isEmpty() || password.isEmpty()) {
            return ValidationResult(false, "required")
        }
        if (!isValidUserId(id)) {
            return ValidationResult(false, "invalid_id")
        }
        if (password != confirmPassword) {
            return ValidationResult(false, "mismatch")
        }
        return ValidationResult(true)
    }

    /**
     * Clamps all [PidParams] fields to safe backend ranges, replacing NaN/Infinite inputs with safe defaults.
     */
    fun clampPidParams(p: PidParams): PidParams {
        fun finite(value: Double, fallback: Double, minVal: Double, maxVal: Double): Double =
            if (value.isFinite()) value.coerceIn(minVal, maxVal) else fallback

        return PidParams(
            setpoint = finite(p.setpoint, 25.0, SETPOINT_MIN, SETPOINT_MAX),
            kp = finite(p.kp, 10.0, GAIN_MIN, GAIN_MAX),
            ki = finite(p.ki, 0.1, GAIN_MIN, GAIN_MAX),
            kd = finite(p.kd, 0.0, GAIN_MIN, GAIN_MAX),
            n = finite(p.n, 10.0, FILTER_N_MIN, FILTER_N_MAX)
        )
    }

    /**
     * Clamps [HistParams] to safe backend bounds (`setpoint` in [5, 45] °C, `h` in [0.1, 10] °C).
     */
    fun clampHistParams(p: HistParams): HistParams {
        val sp = if (p.setpoint.isFinite()) p.setpoint.coerceIn(SETPOINT_MIN, SETPOINT_MAX) else 25.0
        val hVal = if (p.h.isFinite()) p.h.coerceIn(HYSTERESIS_MIN, HYSTERESIS_MAX) else 1.0
        return HistParams(setpoint = sp, h = hVal)
    }

    /** Clamps a manual PWM duty cycle command to [0.0, 100.0] %. */
    fun clampPwmDuty(duty: Double): Double =
        if (duty.isFinite()) duty.coerceIn(PWM_MIN, PWM_MAX) else 0.0

    /** Returns true when a user's assigned greenhouse string grants access to [targetGreenhouse]. */
    fun hasAccessToGreenhouse(assignedEstufa: String, targetGreenhouse: String, isAdmin: Boolean): Boolean {
        if (isAdmin) return true
        return assignedEstufa.contains(targetGreenhouse, ignoreCase = true)
    }

    /** Returns true only for greenhouses equipped with live Raspberry Pi hardware (currently Estufa #1). */
    fun isHardwareEquipped(greenhouseName: String): Boolean =
        greenhouseName.trim().equals("Estufa #1", ignoreCase = true)
}
