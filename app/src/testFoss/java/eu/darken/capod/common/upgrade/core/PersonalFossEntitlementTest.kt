// SPDX-License-Identifier: GPL-3.0-only
package eu.darken.capod.common.upgrade.core

import eu.darken.capod.common.WebpageTool
import eu.darken.capod.common.upgrade.UpgradeModule
import eu.darken.capod.common.upgrade.UpgradeRepo
import io.kotest.matchers.shouldBe
import io.mockk.mockk
import io.mockk.verify
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.test.runTest
import org.junit.Test
import javax.inject.Provider

class PersonalFossEntitlementTest {
    @Test
    fun personalBuildEnablesFeaturesWithoutSponsorState() = runTest {
        val cache = mockk<Provider<FossCache>>()
        val webpage = mockk<Provider<WebpageTool>>()
        val repo = UpgradeRepoFoss(backgroundScope, cache, webpage, UpgradeModule.entitlement())

        val info = repo.upgradeInfo.first() as UpgradeRepoFoss.Info
        info.type shouldBe UpgradeRepo.Type.FOSS
        info.isPro shouldBe true
        info.isSettled shouldBe true
        info.upgradedAt shouldBe null
        info.upgradeReason shouldBe null
        info.error shouldBe null
        repo.sponsorSite shouldBe null
        repo.openGithubSponsorsPage() shouldBe false
        repo.persistUpgrade() shouldBe false
        repo.refresh()
        repo.upgradeInfo.first() shouldBe info
        verify(exactly = 0) { cache.get() }
        verify(exactly = 0) { webpage.get() }
    }
}
