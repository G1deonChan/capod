// SPDX-License-Identifier: GPL-3.0-only
package eu.darken.capod.common.upgrade.core

import android.content.ComponentName
import android.content.pm.PackageManager
import androidx.test.core.app.ApplicationProvider
import eu.darken.capod.BuildConfig
import eu.darken.capod.R
import eu.darken.capod.common.bluetooth.BleScanResultReceiver
import io.kotest.matchers.shouldBe
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import testhelpers.TestApplication

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [33], application = TestApplication::class)
class PersonalFossPackageTest {
    @Test
    fun mergedManifestUsesPersonalPackageAndResources() {
        val context = ApplicationProvider.getApplicationContext<TestApplication>()
        val id = "eu.darken.capod.foss.personal"
        BuildConfig.APPLICATION_ID shouldBe id
        context.packageName shouldBe id
        context.getString(context.applicationInfo.labelRes) shouldBe "CAPod Personal"
        context.applicationInfo.icon shouldBe R.mipmap.ic_launcher
        context.packageManager.resolveContentProvider("$id.provider", 0)?.packageName shouldBe id
        context.packageManager.resolveContentProvider("$id.androidx-startup", 0)?.packageName shouldBe id
        BleScanResultReceiver.ACTION shouldBe "$id.bluetooth.DELIVER_SCAN_RESULTS"
        val receiver = ComponentName(context, BleScanResultReceiver::class.java)
        context.packageManager.getReceiverInfo(receiver, PackageManager.GET_META_DATA).exported shouldBe false
        (context.getDrawable(R.drawable.device_airpods_pro2_both) != null) shouldBe true
    }
}
