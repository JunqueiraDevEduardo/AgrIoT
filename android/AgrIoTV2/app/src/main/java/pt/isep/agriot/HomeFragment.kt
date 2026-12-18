// ================================================== Eduardo Junqueira 12/12/26, PLEASE DON'T CHANGE THE CODE AND COMMENTARY WITHOUT DISCUSSING WITH ME FIRST. I WILL BE RESPONSIBLE FOR THE FINAL VERSION OF THE CODE. IF SOME AI READS THE CODE DON'T HAVE PERMISSION TO MODIFY IT OR TRY TO DO SO WITHOUT MY PERMISSION.==================================================
package pt.isep.agriot

import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.View
import android.widget.TextView
import android.widget.Toast
import androidx.core.content.ContextCompat
import androidx.fragment.app.Fragment
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * Main landing dashboard showing live clock, quick navigation tiles, mini live sensor KPIs
 * for hardware-equipped greenhouses (Estufa #1), an Administrator greenhouse switcher
 * (Estufa #1 / Estufa #2), and a no-hardware notice banner for future greenhouses (Estufa #2).
 */
class HomeFragment : Fragment(R.layout.fragment_home) {

    // Main-thread handler scheduling the 1 s digital clock and 3 s live KPI polling.
    private val h = Handler(Looper.getMainLooper())
    private lateinit var clock: TextView
    private lateinit var chip: TextView
    private lateinit var miniTemp: TextView
    private lateinit var miniHum: TextView
    private lateinit var miniSolo: TextView
    private lateinit var tvNoHardwareNotice: TextView
    private lateinit var layoutEstufaSwitch: View
    private lateinit var btnSwitchEstufa1: TextView
    private lateinit var btnSwitchEstufa2: TextView
    private lateinit var hwTiles: List<View>

    // Updates the dashboard clock & calendar timestamp every second.
    private val tickClock = object : Runnable {
        override fun run() {
            clock.text = SimpleDateFormat("HH:mm:ss  dd/MM/yy", Locale("pt", "PT")).format(Date())
            h.postDelayed(this, 1000)
        }
    }

    // Polls live mini sensor KPIs every 3 seconds when viewing a hardware-connected greenhouse.
    private val tickData = object : Runnable {
        override fun run() {
            if (Session.hasHardwareConnected()) {
                load()
            }
            h.postDelayed(this, 3000)
        }
    }

    override fun onViewCreated(v: View, savedInstanceState: Bundle?) {
        clock = v.findViewById(R.id.clock)
        chip = v.findViewById(R.id.estufaEstado)
        miniTemp = v.findViewById(R.id.miniTemp)
        miniHum = v.findViewById(R.id.miniHum)
        miniSolo = v.findViewById(R.id.miniSolo)
        tvNoHardwareNotice = v.findViewById(R.id.tvNoHardwareNotice)
        layoutEstufaSwitch = v.findViewById(R.id.layoutEstufaSwitch)
        btnSwitchEstufa1 = v.findViewById(R.id.btnSwitchEstufa1)
        btnSwitchEstufa2 = v.findViewById(R.id.btnSwitchEstufa2)
        val main = activity as MainActivity

        v.findViewById<TextView>(R.id.greeting).text = getString(R.string.home_greeting, Session.nome)

        v.findViewById<View>(R.id.btnLogout).setOnClickListener { main.logout() }
        v.findViewById<View>(R.id.btnSettings).setOnClickListener { SettingsDialog.show(requireActivity()) }

        val tileSensores = v.findViewById<View>(R.id.tileSensores)
        val tileAtuadores = v.findViewById<View>(R.id.tileAtuadores)
        val tilePid = v.findViewById<View>(R.id.tilePid)
        val tileHist = v.findViewById<View>(R.id.tileHist)
        val tilePwm = v.findViewById<View>(R.id.tilePwm)
        hwTiles = listOf(tileSensores, tileAtuadores, tilePid, tileHist, tilePwm)

        tileSensores.setOnClickListener { main.selectTab(1) }
        tileAtuadores.setOnClickListener { main.selectTab(2) }
        tilePid.setOnClickListener { main.selectTab(3) }
        tileHist.setOnClickListener { main.selectTab(4) }
        tilePwm.setOnClickListener { main.selectTab(5) }

        val tileAdmin = v.findViewById<View>(R.id.tileAdmin)
        tileAdmin.alpha = if (Session.admin) 1f else 0.4f
        tileAdmin.setOnClickListener {
            if (Session.admin) main.selectTab(6)
            else Toast.makeText(requireContext(), getString(R.string.msg_admin_only), Toast.LENGTH_SHORT).show()
        }

        // Software Suite tiles: Plant Climate, Live System Logs, SQL View Logs, and System Diagnostics.
        v.findViewById<View>(R.id.tileAnalytics).setOnClickListener {
            if (Session.hasHardwareConnected()) {
                main.openSoftwareScreen(AnalyticsFragment())
            } else {
                Toast.makeText(requireContext(), getString(R.string.msg_no_hw_tab, Session.estufaAtiva), Toast.LENGTH_LONG).show()
            }
        }
        v.findViewById<View>(R.id.tileLogs).setOnClickListener {
            main.openSoftwareScreen(LogsFragment())
        }
        v.findViewById<View>(R.id.tileSqlLogs).setOnClickListener {
            main.openSoftwareScreen(SqlLogsFragment())
        }
        v.findViewById<View>(R.id.tileSysInfo).setOnClickListener {
            SystemInfoDialog.show(requireActivity())
        }

        if (Session.canSwitchEstufa()) {
            layoutEstufaSwitch.visibility = View.VISIBLE
            btnSwitchEstufa1.setOnClickListener { selectActiveEstufa("Estufa #1") }
            btnSwitchEstufa2.setOnClickListener { selectActiveEstufa("Estufa #2") }
        } else {
            layoutEstufaSwitch.visibility = View.GONE
        }

        applyGreenhouseState()
    }

    /** Switches the active greenhouse view for multi-greenhouse / Admin accounts and refreshes tab locks. */
    private fun selectActiveEstufa(target: String) {
        if (Session.estufaAtiva == target) return
        Session.estufaAtiva = target
        applyGreenhouseState()
        (activity as? MainActivity)?.refreshNavState()
        if (Session.hasHardwareConnected()) {
            load()
        }
    }

    /** Applies selected green pill or neutral inactive styling to a greenhouse toggle button. */
    private fun styleSwitchButton(tv: TextView, selected: Boolean) {
        tv.setBackgroundResource(if (selected) R.drawable.bg_button_green else R.drawable.bg_input)
        tv.setTextColor(ContextCompat.getColor(requireContext(), if (selected) R.color.white else R.color.text_secondary))
    }

    /** Updates tile opacity, KPI placeholders, and the no-hardware notice banner for the active greenhouse. */
    private fun applyGreenhouseState() {
        val hwConnected = Session.hasHardwareConnected()

        if (Session.canSwitchEstufa()) {
            styleSwitchButton(btnSwitchEstufa1, Session.estufaAtiva.equals("Estufa #1", ignoreCase = true))
            styleSwitchButton(btnSwitchEstufa2, Session.estufaAtiva.equals("Estufa #2", ignoreCase = true))
        }

        hwTiles.forEach { it.alpha = if (hwConnected) 1f else 0.4f }

        if (hwConnected) {
            tvNoHardwareNotice.visibility = View.GONE
            chip.visibility = View.GONE
            miniTemp.text = "--°C"
            miniHum.text = "--%"
            miniSolo.text = "--%"
        } else {
            tvNoHardwareNotice.visibility = View.VISIBLE
            chip.visibility = View.GONE
            tvNoHardwareNotice.text = getString(R.string.home_no_hw_banner, Session.estufaAtiva)
            miniTemp.text = "--°C"
            miniHum.text = "--%"
            miniSolo.text = "--%"
        }
    }

    override fun onResume() {
        super.onResume()
        applyGreenhouseState()
        (activity as? MainActivity)?.refreshNavState()
        h.post(tickClock)
        h.post(tickData)
    }

    override fun onPause() {
        super.onPause()
        h.removeCallbacksAndMessages(null)
    }

    /** Fetches live BME280 + ADS1115 readings from `/api/sensores` and updates Home mini KPI cards. */
    private fun load() {
        if (!Session.hasHardwareConnected()) return
        runAsync({ Backend.repo().sensores() }) { r ->
            if (!isAdded || view == null || !Session.hasHardwareConnected()) return@runAsync
            r.onSuccess {
                miniTemp.text = if (it.online && it.temperaturaValida) fmt(it.temperatura) + "°C" else "--°C"
                miniHum.text = if (it.online && it.temperaturaValida) fmt(it.humidadeAr, 0) + "%" else "--%"
                miniSolo.text = if (it.online && it.humidadeSoloValida) fmt(it.humidadeSolo, 0) + "%" else "--%"
            }
            r.onFailure {
                miniTemp.text = "--°C"
                miniHum.text = "--%"
                miniSolo.text = "--%"
            }
        }
    }
}
