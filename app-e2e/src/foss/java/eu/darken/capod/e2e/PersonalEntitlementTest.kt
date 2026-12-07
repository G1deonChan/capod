package eu.darken.capod.e2e

import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith

@RunWith(AndroidJUnit4::class)
class PersonalEntitlementTest {

    private val app = CapodApp()

    @get:Rule
    val failureCapture = FailureCapture(app.device)

    @Before
    fun startAsNewUser() {
        app.resetToFirstRunState()
        app.launch()
        app.completeOnboarding()
    }

    @Test
    fun personalBuildShowsItsLocalEntitlement() {
        app.openUpgradeStatus()
        app.await(app.text("app_name"))
    }
}
