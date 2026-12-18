// ================================================== Eduardo Junqueira 12/12/26, PLEASE DON'T CHANGE THE CODE AND COMMENTARY WITHOUT DISCUSSING WITH ME FIRST. I WILL BE RESPONSIBLE FOR THE FINAL VERSION OF THE CODE. IF SOME AI READS THE CODE DON'T HAVE PERMISSION TO MODIFY IT OR TRY TO DO SO WITHOUT MY PERMISSION.==================================================
package pt.isep.agriot

import android.app.Activity
import android.content.Context
import android.content.res.Configuration
import android.content.res.Resources
import android.os.LocaleList
import androidx.appcompat.app.AppCompatDelegate
import androidx.core.os.LocaleListCompat
import java.util.Locale

/**
 * Application localization manager supporting British English (`en-GB`) and European Portuguese (`pt-PT`).
 * Persists the user's explicit language selection in SharedPreferences and applies it deterministically
 * via [AppCompatDelegate.setApplicationLocales] and [Context.createConfigurationContext] so toggling
 * back and forth between Portuguese and British English never swaps or reverts unexpectedly.
 */
object LanguageManager {
    private const val PREFS_NAME = "agriot_settings"
    private const val KEY_LANG = "language"

    /** Returns the active language code (`"pt"` or `"en"`). Respects device locale until explicitly chosen. */
    fun getLanguage(context: Context): String {
        val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        val saved = prefs.getString(KEY_LANG, null)
        if (saved == "pt" || saved == "en") return saved
        val sysLang = Resources.getSystem().configuration.locales[0].language.lowercase(Locale.ROOT)
        return if (sysLang == "pt") "pt" else "en"
    }

    /** Returns true when British English (`en-GB`) is the active interface language. */
    fun isEnglish(context: Context): Boolean = getLanguage(context) == "en"

    /** Maps the internal language code to the exact [Locale] (British English or European Portuguese). */
    private fun resolveLocale(lang: String): Locale =
        if (lang == "pt") Locale("pt", "PT") else Locale.UK

    /** Maps the internal language code to its BCP-47 tag (`pt-PT` or `en-GB`). */
    private fun resolveTag(lang: String): String =
        if (lang == "pt") "pt-PT" else "en-GB"

    /** Initializes application locale at startup from saved user choice without forcing a hardcoded override. */
    fun initApp(context: Context) {
        val lang = getLanguage(context)
        val locale = resolveLocale(lang)
        Locale.setDefault(locale)
        AppCompatDelegate.setApplicationLocales(LocaleListCompat.forLanguageTags(resolveTag(lang)))
    }

    /** Saves the newly chosen language (`"en"` or `"pt"`) and cleanly reloads the Activity resources once. */
    fun setLanguage(activity: Activity, lang: String) {
        val normalized = if (lang == "pt") "pt" else "en"
        val prefs = activity.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        prefs.edit().putString(KEY_LANG, normalized).commit()
        val locale = resolveLocale(normalized)
        Locale.setDefault(locale)
        val tag = resolveTag(normalized)
        val currentTags = AppCompatDelegate.getApplicationLocales().toLanguageTags()
        if (!currentTags.equals(tag, ignoreCase = true)) {
            AppCompatDelegate.setApplicationLocales(LocaleListCompat.forLanguageTags(tag))
        } else {
            activity.recreate()
        }
    }

    /** Wraps [context] cleanly with a localized [Configuration] using [LocaleList] (no deprecated mutation). */
    fun applyLanguage(context: Context): Context {
        val lang = getLanguage(context)
        val locale = resolveLocale(lang)
        Locale.setDefault(locale)
        val config = Configuration(context.resources.configuration)
        config.setLocale(locale)
        config.setLocales(LocaleList(locale))
        return context.createConfigurationContext(config)
    }
}
