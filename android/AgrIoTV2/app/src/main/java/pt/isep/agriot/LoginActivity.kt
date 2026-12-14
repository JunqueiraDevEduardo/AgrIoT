package pt.isep.agriot

import android.content.Intent
import android.os.Bundle
import android.widget.Button
import android.widget.EditText
import android.widget.ImageButton
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat

class LoginActivity : AppCompatActivity() {

    override fun attachBaseContext(newBase: android.content.Context) {
        super.attachBaseContext(LanguageManager.applyLanguage(newBase))
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = ContextCompat.getColor(this, R.color.bg_dark)
        setContentView(R.layout.activity_login)

        findViewById<ImageButton>(R.id.btnLoginSettings)?.setOnClickListener {
            SettingsDialog.show(this)
        }

        val etId: EditText = findViewById(R.id.etId)
        val etPass: EditText = findViewById(R.id.etPass)
        val btn: Button = findViewById(R.id.btnEntrar)
        wireEye(etPass, findViewById<ImageButton>(R.id.eyePass))

        findViewById<TextView>(R.id.tvForgot).setOnClickListener {
            Toast.makeText(this, getString(R.string.login_forgot_toast), Toast.LENGTH_LONG).show()
        }

        // Long press on logo: configure the Flask server address (Tailscale / LAN)
        findViewById<android.view.View>(R.id.brand).setOnLongClickListener {
            showServerDialog()
            true
        }

        btn.setOnClickListener {
            val id = etId.text.toString().trim()
            val pass = etPass.text.toString()
            if (id.isEmpty() || pass.isEmpty()) {
                Toast.makeText(this, getString(R.string.login_fill_fields), Toast.LENGTH_SHORT).show()
                return@setOnClickListener
            }
            btn.isEnabled = false
            btn.text = getString(R.string.login_signing_in)
            runAsync({ Backend.repo().login(id, pass) }) { r ->
                btn.isEnabled = true
                btn.text = getString(R.string.login_btn)
                r.onSuccess { u ->
                    Session.id = u.id
                    Session.nome = u.nome
                    Session.estufa = u.estufa
                    Session.admin = u.perfil == "admin"
                    Session.initEstufaAtiva()
                    startActivity(Intent(this, MainActivity::class.java))
                    finish()
                }
                r.onFailure {
                    Toast.makeText(this, it.message ?: getString(R.string.login_error), Toast.LENGTH_LONG).show()
                }
            }
        }
    }

    private fun showServerDialog() {
        val et = EditText(this).apply {
            hint = Backend.DEFAULT_URL
            setText(Backend.url)
            setPadding(48, 32, 48, 32)
        }
        AlertDialog.Builder(this)
            .setTitle(getString(R.string.server_title))
            .setMessage(getString(R.string.server_config_msg))
            .setView(et)
            .setPositiveButton(getString(R.string.save)) { _, _ ->
                Backend.url = et.text.toString()
                Toast.makeText(
                    this,
                    getString(R.string.server_toast_prefix, Backend.url),
                    Toast.LENGTH_SHORT
                ).show()
            }
            .setNegativeButton(getString(R.string.cancel), null)
            .show()
    }
}
