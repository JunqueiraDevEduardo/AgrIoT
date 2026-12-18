// ================================================== Eduardo Junqueira 12/12/26, PLEASE DON'T CHANGE THE CODE AND COMMENTARY WITHOUT DISCUSSING WITH ME FIRST. I WILL BE RESPONSIBLE FOR THE FINAL VERSION OF THE CODE. IF SOME AI READS THE CODE DON'T HAVE PERMISSION TO MODIFY IT OR TRY TO DO SO WITHOUT MY PERMISSION.==================================================
package pt.isep.agriot

import android.graphics.Color
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.View
import android.widget.TextView
import android.widget.Toast
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment

/**
 * Live Sensors dashboard displaying real-time readings from BME280 (air temperature,
 * relative humidity, atmospheric pressure) and ADS1115 (capacitive soil moisture),
 * alongside a pinch-to-zoom 30-minute multi-series chart overlaying all 4 sensors
 * (solid lines) and all 3 actuators (dashed lines).
 */
class SensoresFragment : Fragment(R.layout.fragment_sensores) {

    // Main-thread handler scheduling periodic 3-second sensor and actuator polls.
    private val h = Handler(Looper.getMainLooper())
    // Pinch-to-zoom 30-minute multi-series telemetry chart.
    private lateinit var chart: LineChartView
    // Periodic polling runnable while this Fragment is resumed.
    private val tick = object : Runnable {
        override fun run() {
            load()
            h.postDelayed(this, 3000)
        }
    }

    override fun onViewCreated(v: View, savedInstanceState: Bundle?) {
        chart = v.findViewById(R.id.chartTemp)
        chart.maxPoints = 0
        chart.xStepSeconds = 3.0
        chart.yMin = 0.0
        chart.yMax = 100.0
        chart.yUnit = "%"
        chart.yDecimals = 0
        chart.yAxisTitle = "0–100%"
        chart.zoomEnabled = true
        chart.onChartTap = {
            ChartFullscreenActivity.open(requireContext(), ChartFullscreenActivity.MODE_SENSORS)
        }
        v.findViewById<TextView>(R.id.valTemp).text = "--"
        v.findViewById<TextView>(R.id.valHumAr).text = "--"
        v.findViewById<TextView>(R.id.valHumSolo).text = "--"
        v.findViewById<TextView>(R.id.valPressao).text = "--"
        renderMultiSeriesChart()
    }

    override fun onResume() {
        super.onResume()
        h.post(tick)
    }

    override fun onPause() {
        super.onPause()
        h.removeCallbacksAndMessages(null)
    }

    /** Updates a sensor range status chip (`Normal`, `Low`, or `High`) with green/amber styling. */
    private fun setChip(id: Int, value: Double, min: Double, max: Double, normalText: String = getString(R.string.sensors_normal)) {
        val tv = requireView().findViewById<TextView>(id)
        val ok = value in min..max
        tv.text = if (ok) normalText else if (value < min) getString(R.string.sensors_low) else getString(R.string.sensors_high)
        tv.setBackgroundResource(if (ok) R.drawable.bg_chip_green else R.drawable.bg_chip_warn)
        tv.setTextColor(ContextCompat.getColor(requireContext(), if (ok) R.color.chip_green_text else R.color.chip_warn_text))
    }

    /** Displays an amber warning chip when a sensor reading is offline or unstable. */
    private fun setChipInvalid(id: Int, label: String) {
        val tv = requireView().findViewById<TextView>(id)
        tv.text = label
        tv.setBackgroundResource(R.drawable.bg_chip_warn)
        tv.setTextColor(ContextCompat.getColor(requireContext(), R.color.chip_warn_text))
    }

    /** Plots all 4 normalized sensors (solid) and 3 actuators (dashed) over the rolling 30-minute window. */
    private fun renderMultiSeriesChart() {
        if (!isAdded || view == null) return
        val ctx = requireContext()
        val series = listOf(
            // Sensors (solid lines)
            LineChartView.Serie(LiveSensors30mTracker.seriesOrPair(LiveSensors30mTracker.tempNorm), ContextCompat.getColor(ctx, R.color.green_primary), width = 2.8f),
            LineChartView.Serie(LiveSensors30mTracker.seriesOrPair(LiveSensors30mTracker.humArNorm), ContextCompat.getColor(ctx, R.color.icon_blue), width = 2.2f),
            LineChartView.Serie(LiveSensors30mTracker.seriesOrPair(LiveSensors30mTracker.humSoloNorm), ContextCompat.getColor(ctx, R.color.icon_purple), width = 2.2f),
            LineChartView.Serie(LiveSensors30mTracker.seriesOrPair(LiveSensors30mTracker.pressNorm), ContextCompat.getColor(ctx, R.color.icon_yellow), width = 1.8f),
            // Actuators (dashed lines)
            LineChartView.Serie(LiveSensors30mTracker.seriesOrPair(LiveSensors30mTracker.fanPwmNorm), Color.parseColor("#00897B"), dashed = true, width = 2.0f),
            LineChartView.Serie(LiveSensors30mTracker.seriesOrPair(LiveSensors30mTracker.heaterNorm), ContextCompat.getColor(ctx, R.color.red), dashed = true, width = 2.0f),
            LineChartView.Serie(LiveSensors30mTracker.seriesOrPair(LiveSensors30mTracker.ledNorm), ContextCompat.getColor(ctx, R.color.icon_orange), dashed = true, width = 1.8f)
        )
        chart.setData(series)
    }

    /** Fetches live sensors, actuators, and Porto outdoor weather (cached 5 min) and updates cards & chart. */
    private fun load() {
        runAsync({
            val repo = Backend.repo()
            val s = repo.sensores()
            val a = repo.atuadores()
            val porto = PortoWeatherClient.fetchCurrent()
            Triple(s, a, porto)
        }) { r ->
            if (!isAdded || view == null) return@runAsync
            r.onSuccess { (s, a, porto) ->
                val v = requireView()
                val bmeOk = s.online && s.temperaturaValida
                val soloOk = s.online && s.humidadeSoloValida

                if (bmeOk) {
                    v.findViewById<TextView>(R.id.valTemp).text = fmt(s.temperatura)
                    v.findViewById<TextView>(R.id.valHumAr).text = fmt(s.humidadeAr, 0)
                    v.findViewById<TextView>(R.id.valPressao).text = fmt(s.pressao, 0)
                    setChip(R.id.chipTemp, s.temperatura, 18.0, 30.0)
                    setChip(R.id.chipHumAr, s.humidadeAr, 40.0, 80.0)
                    setChip(R.id.chipPressao, s.pressao, 980.0, 1040.0, getString(R.string.sensors_normal_sea))
                } else {
                    val label = if (!s.online) getString(R.string.hw_offline) else getString(R.string.no_reading)
                    v.findViewById<TextView>(R.id.valTemp).text = "--"
                    v.findViewById<TextView>(R.id.valHumAr).text = "--"
                    v.findViewById<TextView>(R.id.valPressao).text = "--"
                    setChipInvalid(R.id.chipTemp, label)
                    setChipInvalid(R.id.chipHumAr, label)
                    setChipInvalid(R.id.chipPressao, label)
                }

                if (soloOk) {
                    v.findViewById<TextView>(R.id.valHumSolo).text = fmt(s.humidadeSolo, 0)
                    setChip(R.id.chipHumSolo, s.humidadeSolo, 30.0, 60.0)
                } else {
                    v.findViewById<TextView>(R.id.valHumSolo).text = "--"
                    setChipInvalid(R.id.chipHumSolo, if (!s.online) getString(R.string.hw_offline) else getString(R.string.unstable_reading))
                }

                renderPortoComparison(v, s, bmeOk, porto)
                LiveSensors30mTracker.record(s, a)
                renderMultiSeriesChart()
            }
            r.onFailure {
                Toast.makeText(requireContext(), it.message ?: getString(R.string.error_generic), Toast.LENGTH_SHORT).show()
            }
        }
    }

    /** Populates the Porto, Portugal outdoor vs. greenhouse comparison card. */
    private fun renderPortoComparison(v: View, s: Sensores, bmeOk: Boolean, porto: PortoWeather?) {
        val tvTemp = v.findViewById<TextView>(R.id.tvPortoTemp)
        val tvHum = v.findViewById<TextView>(R.id.tvPortoHum)
        val tvDT = v.findViewById<TextView>(R.id.tvPortoDeltaTemp)
        val tvDH = v.findViewById<TextView>(R.id.tvPortoDeltaHum)
        val tvSummary = v.findViewById<TextView>(R.id.tvPortoSummary)

        if (porto == null) {
            tvTemp.text = "-- °C"
            tvHum.text = "-- %"
            tvDT.text = "-- °C"
            tvDH.text = "-- %"
            tvSummary.text = getString(R.string.porto_unavailable)
            return
        }

        tvTemp.text = "${fmt(porto.temperatureC, 1)} °C"
        tvHum.text = "${fmt(porto.humidityPct, 0)} %"
        if (bmeOk) {
            tvDT.text = PortoWeatherClient.formatSignedDelta(s.temperatura - porto.temperatureC, "°C", 1)
            tvDH.text = PortoWeatherClient.formatSignedDelta(s.humidadeAr - porto.humidityPct, "%", 0)
            tvSummary.text = PortoWeatherClient.formatComparisonSummary(
                s.temperatura,
                s.humidadeAr,
                porto,
                LanguageManager.isEnglish(requireContext())
            )
        } else {
            tvDT.text = "-- °C"
            tvDH.text = "-- %"
            tvSummary.text = getString(R.string.porto_source_badge) + " · Porto, PT"
        }
    }
}
