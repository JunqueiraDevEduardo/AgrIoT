// ================================================== Eduardo Junqueira 12/12/26, PLEASE DON'T CHANGE THE CODE AND COMMENTARY WITHOUT DISCUSSING WITH ME FIRST. I WILL BE RESPONSIBLE FOR THE FINAL VERSION OF THE CODE. IF SOME AI READS THE CODE DON'T HAVE PERMISSION TO MODIFY IT OR TRY TO DO SO WITHOUT MY PERMISSION.==================================================

package pt.isep.agriot.web

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

/**
 * Automated Kotlin Multiplatform (JS/Node) unit tests for Web Console domain models,
 * RBAC multi-greenhouse rules, input clamping, SVG chart rendering, and EN/PT localization.
 */
class ModelsChartsI18nWebTest {

    // Verify RBAC roles and greenhouse availability for AGRIOT-SYSADMIN, PEDRO_PINTO, and EDUARDO_JUNQUEIRA.
    @Test
    fun userSessionEnforcesMultiGreenhouseRbacAndHardwareLock() {
        // Admin has access to both Estufa #1 (live) and Estufa #2 (reserved).
        val admin = UserSession("tok1", "AGRIOT-SYSADMIN", "Administrator", "admin", "Estufa #1, Estufa #2", "Estufa #1")
        assertTrue(admin.isAdmin)
        assertTrue(admin.hasHardware)
        assertEquals(listOf("Estufa #1", "Estufa #2"), admin.availableGreenhouses())

        // Switching admin to Estufa #2 safely flags hasHardware = false.
        val adminGh2 = admin.copy(activeGreenhouse = "Estufa #2")
        assertFalse(adminGh2.hasHardware)

        // PEDRO_PINTO is assigned exclusively to live Estufa #1.
        val pedro = UserSession("tok2", "PEDRO_PINTO", "Pedro_Pinto", "utilizador", "Estufa #1", "Estufa #1")
        assertFalse(pedro.isAdmin)
        assertTrue(pedro.hasHardware)
        assertEquals(listOf("Estufa #1"), pedro.availableGreenhouses())

        // EDUARDO_JUNQUEIRA is assigned to reserved Estufa #2 (hardware tabs locked).
        val eduardo = UserSession("tok3", "EDUARDO_JUNQUEIRA", "Eduardo_Junqueira", "utilizador", "Estufa #2", "Estufa #2")
        assertFalse(eduardo.isAdmin)
        assertFalse(eduardo.hasHardware)
        assertEquals(listOf("Estufa #2"), eduardo.availableGreenhouses())
    }

    // Verify defensive clamping matches raspberry/servidor.py LIMITES exactly.
    @Test
    fun inputValidatorsClampAllControlBounds() {
        assertEquals(5.0, InputValidators.clampSetpoint(-10.0))
        assertEquals(45.0, InputValidators.clampSetpoint(99.0))
        assertEquals(0.1, InputValidators.clampHysteresis(0.0))
        assertEquals(10.0, InputValidators.clampHysteresis(25.0))
        assertEquals(0.0, InputValidators.clampGain(-5.0))
        assertEquals(1000.0, InputValidators.clampGain(9999.0))
        assertEquals(1.0, InputValidators.clampFilterN(0.2))
        assertEquals(50.0, InputValidators.clampFilterN(100.0))
        assertEquals(0.0, InputValidators.clampDuty(-1.0))
        assertEquals(100.0, InputValidators.clampDuty(150.0))
        assertEquals("http://100.94.67.33:5000", InputValidators.normalizeUrl(" http://100.94.67.33:5000/// "))
    }

    // Verify rolling LiveTelemetryBuffer enforces its maximum capacity cleanly without growing unbounded.
    @Test
    fun liveTelemetryBufferEnforcesRollingWindowLimit() {
        val buf = LiveTelemetryBuffer(maxSamples = 3)
        for (i in 1..5) {
            buf.record(LiveSample(i * 2000L, 20.0 + i, 60.0, 45.0, 1013.0, i * 10.0, i * 500, false, true, 25.0, 1.0))
        }
        val snap = buf.snapshot()
        assertEquals(3, snap.size)
        // Oldest two samples (1 and 2) were evicted; samples 3, 4, 5 remain in chronological order.
        assertEquals(23.0, snap.first().temp)
        assertEquals(25.0, snap.last().temp)
    }

    // Verify all 4 interactive SVG chart generators render valid <svg> markup at every zoom level.
    @Test
    fun svgChartsRenderValidMarkupForEmptyAndLiveSeries() {
        // Empty series renders an informative placeholder SVG without crashing.
        val emptySvg = SvgCharts.multiSeriesTelemetrySvg(emptyList(), zoom = 1)
        assertTrue(emptySvg.contains("<svg") && emptySvg.contains("</svg>"))

        // Populate 12 live samples and test all 4 chart types at 1x and 4x zoom.
        val samples = (0 until 12).map { i ->
            LiveSample(i * 2000L, 24.0 + i * 0.2, 60.0, 48.0, 1012.5, i * 8.0, i * 350, i % 3 == 0, true, 25.0, 1.0)
        }
        val multi = SvgCharts.multiSeriesTelemetrySvg(samples, zoom = 2)
        val pid = SvgCharts.pidResponseSvg(samples, zoom = 4)
        val hyst = SvgCharts.hysteresisSvg(samples, zoom = 1)
        val pwm = SvgCharts.pwmRpmSvg(samples, zoom = 2)

        assertTrue(multi.contains("<polyline") && multi.contains("Zoom 2x"))
        assertTrue(pid.contains("<polyline") && pid.contains("Zoom 4x"))
        assertTrue(hyst.contains("<polyline") && hyst.contains("Tset"))
        assertTrue(pwm.contains("<polyline") && pwm.contains("RPM"))
    }

    // Verify bilingual localization defaults to English and toggles cleanly to Portuguese and back.
    @Test
    fun i18nDefaultsToEnglishAndTogglesCleanlyToPortuguese() {
        I18n.setLang(I18n.Lang.EN)
        assertEquals(I18n.Lang.EN, I18n.current)
        assertEquals("Sign In", I18n.t("sign_in"))

        val toggled = I18n.toggle()
        assertEquals(I18n.Lang.PT, toggled)
        assertEquals("Entrar", I18n.t("sign_in"))

        // Restore English default after test.
        I18n.setLang(I18n.Lang.EN)
        assertEquals("Sign In", I18n.t("sign_in"))
    }
}
