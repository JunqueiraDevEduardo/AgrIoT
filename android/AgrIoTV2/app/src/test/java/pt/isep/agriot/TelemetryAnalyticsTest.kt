// ================================================== Eduardo Junqueira 12/12/26, PLEASE DON'T CHANGE THE CODE AND COMMENTARY WITHOUT DISCUSSING WITH ME FIRST. I WILL BE RESPONSIBLE FOR THE FINAL VERSION OF THE CODE. IF SOME AI READS THE CODE DON'T HAVE PERMISSION TO MODIFY IT OR TRY TO DO SO WITHOUT MY PERMISSION.==================================================

package pt.isep.agriot

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Automated JVM unit tests for [TelemetryAnalytics]:
 *   - Magnus-Tetens saturation vapor pressure, Dew Point (°C), and VPD (kPa)
 *   - All 5 agronomic greenhouse VPD zones + EN/PT localization strings
 *   - Rolling descriptive statistics (min, max, mean, stdDev, peak-to-peak, linear slope)
 *   - Closed-loop PID tracking KPIs (mean error, MAE, RMSE, max abs error, in-band %, average duty)
 */
class TelemetryAnalyticsTest {

    // Verify Magnus-Tetens psychrometrics at 25 °C / 65% RH land in the optimal vegetative VPD zone.
    @Test
    fun psychrometricsComputesAccurateDewPointAndVegetativeVpd() {
        // Act: Compute greenhouse psychrometrics at T = 25.0 °C and RH = 65.0%.
        val m = TelemetryAnalytics.computePsychrometrics(tempC = 25.0, rhPct = 65.0)

        // Assert: Saturation vapor pressure at 25 °C is ~3.168 kPa.
        assertEquals(3.168, m.saturationVaporPressureKpa, 0.02)
        // Assert: VPD = es * (1 - 0.65) ≈ 1.109 kPa -> VEGETATIVE (0.8..1.2 kPa).
        assertEquals(1.109, m.vpdKpa, 0.02)
        assertEquals(TelemetryAnalytics.VpdZone.VEGETATIVE, m.zone)
        // Assert: Dew point at 25 °C / 65% RH is ~17.95 °C and condensation margin ~7.05 °C.
        assertEquals(17.95, m.dewPointC, 0.25)
        assertEquals(m.temperatureC - m.dewPointC, m.condensationMarginC, 1e-9)
    }

    // Verify all 5 agronomic VPD zones classify extremes accurately and format EN/PT descriptions.
    @Test
    fun psychrometricsClassifiesAllFiveVpdZones() {
        // Assert: 20 °C / 92% RH -> VPD < 0.4 kPa (TOO_HUMID / mold risk).
        val humid = TelemetryAnalytics.computePsychrometrics(20.0, 92.0)
        assertEquals(TelemetryAnalytics.VpdZone.TOO_HUMID, humid.zone)
        assertTrue(TelemetryAnalytics.formatVpdZone(humid.zone, isEn = true).contains("condensation", ignoreCase = true))
        assertTrue(TelemetryAnalytics.formatVpdZone(humid.zone, isEn = false).contains("condensação", ignoreCase = true))

        // Assert: 22 °C / 78% RH -> VPD ~0.58 kPa (PROPAGATION).
        assertEquals(TelemetryAnalytics.VpdZone.PROPAGATION, TelemetryAnalytics.computePsychrometrics(22.0, 78.0).zone)

        // Assert: 26 °C / 58% RH -> VPD ~1.41 kPa (FLOWERING).
        assertEquals(TelemetryAnalytics.VpdZone.FLOWERING, TelemetryAnalytics.computePsychrometrics(26.0, 58.0).zone)

        // Assert: 34 °C / 35% RH -> VPD > 1.6 kPa (HEAT_STRESS).
        assertEquals(TelemetryAnalytics.VpdZone.HEAT_STRESS, TelemetryAnalytics.computePsychrometrics(34.0, 35.0).zone)
    }

    // Verify descriptive statistics and OLS trend slope on a linearly increasing temperature ramp.
    @Test
    fun computeStatsCalculatesExactMeanStdDevAndLinearSlope() {
        // Arrange: Strictly linear series increasing by +0.5 °C per sample.
        val series = listOf(20.0, 20.5, 21.0, 21.5, 22.0)

        // Act: Compute descriptive statistics.
        val stats = TelemetryAnalytics.computeStats(series)

        // Assert: Exact min, max, mean, peak-to-peak, and slope = +0.5/sample.
        assertNotNull(stats)
        assertEquals(5, stats!!.count)
        assertEquals(20.0, stats.min, 1e-9)
        assertEquals(22.0, stats.max, 1e-9)
        assertEquals(21.0, stats.mean, 1e-9)
        assertEquals(2.0, stats.peakToPeak, 1e-9)
        assertEquals(0.5, stats.slopePerSample, 1e-9)
        assertTrue(stats.stdDev > 0.7)

        // Assert: Empty list returns null safely.
        assertNull(TelemetryAnalytics.computeStats(emptyList()))
    }

    // Verify closed-loop PID KPIs (MAE, RMSE, max abs error, in-band %, average duty).
    @Test
    fun computeClosedLoopKpisCalculatesExactTrackingMetrics() {
        // Arrange: 4 live samples against setpoint 25.0 °C with errors [0.0, +0.4, -0.4, +1.0].
        val temps = listOf(25.0, 25.4, 24.6, 26.0)
        val setpoints = listOf(25.0, 25.0, 25.0, 25.0)
        val duties = listOf(0.0, 20.0, 0.0, 60.0)

        // Act: Compute closed-loop KPIs with ±0.5 °C tolerance band.
        val kpis = TelemetryAnalytics.computeClosedLoopKpis(temps, setpoints, duties, bandToleranceC = 0.5)

        // Assert: 3 of 4 samples are within ±0.5 °C (75%), MAE = 1.8/4 = 0.45 °C, avg duty = 20%.
        assertNotNull(kpis)
        assertEquals(4, kpis!!.samples)
        assertEquals(0.25, kpis.meanErrorC, 1e-9)
        assertEquals(0.45, kpis.maeC, 1e-9)
        assertEquals(1.0, kpis.maxAbsErrorC, 1e-9)
        assertEquals(75.0, kpis.inBandPercent, 1e-9)
        assertEquals(20.0, kpis.avgFanDutyPct, 1e-9)
        assertTrue(kpis.rmseC >= kpis.maeC)

        // Assert: Empty series returns null safely.
        assertNull(TelemetryAnalytics.computeClosedLoopKpis(emptyList(), emptyList(), emptyList()))
    }
}
