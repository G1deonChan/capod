// SPDX-License-Identifier: GPL-3.0-only
package eu.darken.capod.common.upgrade.core

import android.content.Context
import android.content.res.Configuration
import android.graphics.Color
import android.graphics.drawable.AdaptiveIconDrawable
import android.graphics.drawable.VectorDrawable
import androidx.test.core.app.ApplicationProvider
import eu.darken.capod.R
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import testhelpers.TestApplication
import java.util.Locale

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [33], application = TestApplication::class)
class PersonalFossLocaleAndArtworkTest {
    private val context: Context = ApplicationProvider.getApplicationContext()

    private fun localized(locale: Locale, night: Boolean = false): Context =
        context.createConfigurationContext(Configuration(context.resources.configuration).apply {
            setLocale(locale)
            uiMode = (uiMode and Configuration.UI_MODE_NIGHT_MASK.inv()) or
                (if (night) Configuration.UI_MODE_NIGHT_YES else Configuration.UI_MODE_NIGHT_NO)
        })

    @Test
    fun simplifiedChineseUsesPersonalResourcesAndFormatsNumbers() {
        val zh = localized(Locale.SIMPLIFIED_CHINESE)
        assertEquals("CAPod Personal", zh.getString(R.string.app_name))
        assertEquals("个人 FOSS 版本", zh.getString(R.string.personal_foss_status_title))
        assertEquals("设备设置", zh.getString(R.string.device_settings_title))
        assertEquals("开盖弹窗", zh.getString(R.string.settings_popup_caseopen_label))
        assertEquals("蓝牙扫描", zh.getString(R.string.permission_bluetooth_scan_label))
        assertTrue(zh.getString(R.string.permission_bluetooth_scan_description).contains("AirPods"))
        assertEquals("左耳", zh.getString(R.string.pods_dual_left_label))
        assertEquals("此个人版已启用全部高级功能。", zh.getString(R.string.onboarding_body4))
        assertEquals("约为额定值的 82%", zh.getString(R.string.device_settings_info_battery_health_value, 82))
        assertEquals("另有 3 台设备", zh.resources.getQuantityString(R.plurals.overview_more_devices_upgrade, 3, 3))
        assertEquals("Personal FOSS build", localized(Locale.ENGLISH).getString(R.string.personal_foss_status_title))
        assertEquals("Personal FOSS build", localized(Locale.FRENCH).getString(R.string.personal_foss_status_title))
    }

    @Test
    fun launcherAndDeviceVectorsInflateInBothThemeModes() {
        for (night in listOf(false, true)) {
            val zh = localized(Locale.SIMPLIFIED_CHINESE, night)
            for (id in listOf(R.mipmap.ic_launcher, R.mipmap.ic_launcher_round)) {
                val icon = zh.getDrawable(id) as AdaptiveIconDrawable
                assertTrue(icon.background is VectorDrawable)
                assertTrue(icon.foreground is VectorDrawable)
                assertNotNull(icon.monochrome)
            }

            val deviceAndControlArtwork = listOf(
                R.drawable.device_airpods_gen3_both,
                R.drawable.device_airpods_pro2_both,
                R.drawable.device_airpods_pro2_left,
                R.drawable.device_airpods_pro2_right,
                R.drawable.device_airpods_pro2_case,
                R.drawable.device_airpods_max,
                R.drawable.splash_graphic,
                R.drawable.splash_graphic2,
                R.drawable.ic_anc_on,
                R.drawable.ic_anc_off,
                R.drawable.ic_anc_transparency,
                R.drawable.ic_anc_adaptive,
            )
            for (id in deviceAndControlArtwork) {
                assertTrue(zh.resources.getResourceEntryName(id), zh.getDrawable(id) is VectorDrawable)
            }
        }
    }

    @Test
    fun notificationResourcesUseNightAndVersionQualifiers() {
        val dark = localized(Locale.SIMPLIFIED_CHINESE, night = true)
        val light = localized(Locale.SIMPLIFIED_CHINESE, night = false)
        assertEquals(Color.rgb(238, 238, 238), dark.getColor(R.color.notification_icon_tint))
        assertEquals(dark.getColor(android.R.color.system_accent1_200), dark.getColor(R.color.notification_battery_fill))
        assertEquals(light.getColor(android.R.color.system_accent1_600), light.getColor(R.color.notification_battery_fill))
        assertEquals(0, dark.resources.getDimensionPixelSize(R.dimen.notification_big_content_inset_start))
    }
}
