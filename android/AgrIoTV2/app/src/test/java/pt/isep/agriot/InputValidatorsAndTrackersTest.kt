// ================================================== Eduardo Junqueira 12/12/26, PLEASE DON'T CHANGE THE CODE AND COMMENTARY WITHOUT DISCUSSING WITH ME FIRST. I WILL BE RESPONSIBLE FOR THE FINAL VERSION OF THE CODE. IF SOME AI READS THE CODE DON'T HAVE PERMISSION TO MODIFY IT OR TRY TO DO SO WITHOUT MY PERMISSION.==================================================

package pt.isep.agriot

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Automated JVM unit tests for [InputValidators] and live telemetry trackers
 * ([LivePidTracker], [LiveHystTracker], [LivePwmTracker], [LiveSensors30mTracker]):
 *   - Defensive parameter clamping matching `LIMITES` in `raspberry/servidor.py`
 *   - Multi-greenhouse RBAC (`AGRIOT-SYSADMIN`, `PEDRO_PINTO`, `EDUARDO_JUNQUEIRA`)
 *   - Live hardware sample buffering with zero mock simulations
 */
class InputValidatorsAndTrackersTest {

    // Verify URL normalization adds http:// when omitted and strips trailing slashes.
    @Test
    fun serverUrlNormalizationAndValidationWorkCorrectly() {
        assertEquals("http://100.94.67.33:5000", InputValidators.normalizeServerUrl(" 100.94.67.33:5000/ "))
        assertEquals("https://agriot.example.com", InputValidators.normalizeServerUrl("https://agriot.example.com///"))
        assertTrue(InputValidators.isValidServerUrl("100.94.67.33:5000"))
        assertFalse(InputValidators.isValidServerUrl("http://"))
    }

    // Verify user ID rules match seeded accounts (AGRIOT-SYSADMIN, PEDRO_PINTO, EDUARDO_JUNQUEIRA).
    @Test
    fun userIdValidationAndPasswordStrengthEnforcePolicy() {
        assertEquals("AGRIOT-SYSADMIN", InputValidators.normalizeUserId(" agriot-sysadmin "))
        assertTrue(InputValidators.isValidUserId("AGRIOT-SYSADMIN"))
        assertTrue(InputValidators.isValidUserId("PEDRO_PINTO"))
        assertTrue(InputValidators.isValidUserId("EDUARDO_JUNQUEIRA"))
        assertFalse(InputValidators.isValidUserId("ab"))
        assertFalse(InputValidators.isValidUserId("bad user!"))

        // Verify password strength classification on realistic 12-char and 24-char passwords.
        assertEquals(InputValidators.PasswordStrength.EMPTY, InputValidators.evaluatePasswordStrength(""))
        assertEquals(InputValidators.PasswordStrength.WEAK, InputValidators.evaluatePasswordStrength("1234"))
        assertEquals(InputValidators.PasswordStrength.STRONG, InputValidators.evaluatePasswordStrength("P3dr0#Est1!9"))
        assertEquals(InputValidators.PasswordStrength.STRONG, InputValidators.evaluatePasswordStrength("AgR!oT#2026\$Adm1n%9xQ4zW"))

        // Verify account creation validator catches password mismatch and empty fields.
        assertEquals("required", InputValidators.validateNewUser("", "abc", "abc").errorKey)
        assertEquals("mismatch", InputValidators.validateNewUser("NEW_USER", "Pass1234!", "Other1234!").errorKey)
        assertTrue(InputValidators.validateNewUser("NEW_USER", "P3dr0#Est1!9", "P3dr0#Est1!9").valid)
    }

    // Verify PID, Hysteresis, and PWM clamping match servidor.py LIMITES and survive NaN/Infinity.
    @Test
    fun controlParameterClampingMatchesBackendLimits() {
        val rawPid = PidParams(setpoint = 99.0, kp = -5.0, ki = 5000.0, kd = Double.NaN)
        val clampedPid = InputValidators.clampPidParams(rawPid)

        assertEquals(45.0, clampedPid.setpoint, 1e-9)
        assertEquals(0.0, clampedPid.kp, 1e-9)
        assertEquals(1000.0, clampedPid.ki, 1e-9)
        assertEquals(0.0, clampedPid.kd, 1e-9)
        assertEquals(10.0, clampedPid.n, 1e-9)

        val clampedHist = InputValidators.clampHistParams(HistParams(setpoint = 1.0, h = 0.0))
        assertEquals(5.0, clampedHist.setpoint, 1e-9)
        assertEquals(0.1, clampedHist.h, 1e-9)

        assertEquals(0.0, InputValidators.clampPwmDuty(-12.0), 1e-9)
        assertEquals(100.0, InputValidators.clampPwmDuty(140.0), 1e-9)
        assertEquals(0.0, InputValidators.clampPwmDuty(Double.NaN), 1e-9)
    }

    // Verify greenhouse RBAC access and Estufa #1 live vs Estufa #2 reserved hardware gating.
    @Test
    fun greenhouseRbacAndHardwareEquipChecksMatchSpec() {
        // Admin has access to both greenhouses.
        assertTrue(InputValidators.hasAccessToGreenhouse("Estufa #1, Estufa #2", "Estufa #1", isAdmin = true))
        assertTrue(InputValidators.hasAccessToGreenhouse("Estufa #1, Estufa #2", "Estufa #2", isAdmin = true))

        // PEDRO_PINTO has Estufa #1 only; EDUARDO_JUNQUEIRA has Estufa #2 only.
        assertTrue(InputValidators.hasAccessToGreenhouse("Estufa #1", "Estufa #1", isAdmin = false))
        assertFalse(InputValidators.hasAccessToGreenhouse("Estufa #1", "Estufa #2", isAdmin = false))
        assertTrue(InputValidators.hasAccessToGreenhouse("Estufa #2", "Estufa #2", isAdmin = false))

        // Only Estufa #1 has live Raspberry Pi sensors & actuators attached.
        assertTrue(InputValidators.isHardwareEquipped("Estufa #1"))
        assertFalse(InputValidators.isHardwareEquipped("Estufa #2"))
    }

    // Verify live telemetry trackers record real samples and ignore invalid temperature readings.
    @Test
    fun liveTrackersRecordValidSamplesAndRespectRpmScale() {
        // Arrange: Reset trackers before testing to ensure test isolation.
        LivePidTracker.reset()
        LivePwmTracker.reset()
        Params.setpoint = 25.0

        val validSensors = Sensores(
            temperatura = 26.4,
            humidadeAr = 58.0,
            humidadeSolo = 44.0,
            pressao = 1013.2,
            historico = listOf(26.0, 26.4),
            online = true,
            temperaturaValida = true,
            humidadeSoloValida = true
        )
        val invalidSensors = validSensors.copy(temperaturaValida = false)
        val liveActuators = Atuadores(
            luz = true,
            ventoinha = true,
            aquecedor = false,
            pid = true,
            histerese = false,
            duty = 0.0,
            dutyReal = 42.5,
            rpm = 2450,
            aquecedorReal = false,
            luzReal = true,
            online = true
        )

        // Act: Record one valid sample and one invalid sample.
        LivePidTracker.record(validSensors, liveActuators)
        LivePidTracker.record(invalidSensors, liveActuators)
        LivePwmTracker.record(validSensors, liveActuators)

        // Assert: Only the valid sample is stored (including live error e = T - Tset); PWM scale defaults to 5000 RPM.
        assertEquals(1, LivePidTracker.temps.size)
        assertEquals(1, LivePidTracker.erros.size)
        assertEquals(1.4, LivePidTracker.lastError, 1e-9)
        assertEquals(1.4, LivePidTracker.erros.first(), 1e-9)
        assertEquals(26.4, LivePidTracker.lastTemp, 1e-9)
        assertEquals(42.5, LivePidTracker.lastDuty, 1e-9)
        assertEquals(2450, LivePidTracker.lastRpm)
        assertEquals(5000.0, LivePwmTracker.maxObservedRpmScale(), 1e-9)
    }

    // Verify Open-Meteo Porto weather JSON parsing and bilingual indoor-vs-outdoor comparison summary.
    @Test
    fun portoWeatherParserAndComparisonSummaryWorkCorrectly() {
        val sampleJson = """
            {"latitude":41.1579,"longitude":-8.6291,"current":{"time":"2026-12-17T23:30","temperature_2m":14.8,"relative_humidity_2m":78,"surface_pressure":1016.4}}
        """.trimIndent()
        val w = PortoWeatherClient.parseOpenMeteoJson(sampleJson, 123456L)
        assertTrue(w != null)
        assertEquals(14.8, w!!.temperatureC, 1e-6)
        assertEquals(78.0, w.humidityPct, 1e-6)
        assertEquals(1016.4, w.pressureHpa, 1e-6)
        assertEquals("+6.2 °C", PortoWeatherClient.formatSignedDelta(21.0 - w.temperatureC, "°C", 1))
        assertEquals("-18 %", PortoWeatherClient.formatSignedDelta(60.0 - w.humidityPct, "%", 0))
        val enMsg = PortoWeatherClient.formatComparisonSummary(21.0, 60.0, w, isEn = true)
        val ptMsg = PortoWeatherClient.formatComparisonSummary(21.0, 60.0, w, isEn = false)
        assertTrue(enMsg.contains("warmer") && enMsg.contains("drier"))
        assertTrue(ptMsg.contains("mais quente") && ptMsg.contains("mais seca"))
    }
}
