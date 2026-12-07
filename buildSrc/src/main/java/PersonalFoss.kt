// SPDX-License-Identifier: GPL-3.0-only

import com.android.build.api.dsl.SigningConfig
import org.gradle.api.DefaultTask
import org.gradle.api.file.DirectoryProperty
import org.gradle.api.file.FileSystemOperations
import org.gradle.api.file.FileTree
import org.gradle.api.file.RegularFileProperty
import org.gradle.api.provider.ProviderFactory
import org.gradle.api.tasks.InputFiles
import org.gradle.api.tasks.Internal
import org.gradle.api.tasks.InputFile
import org.gradle.api.tasks.OutputDirectory
import org.gradle.api.tasks.PathSensitive
import org.gradle.api.tasks.PathSensitivity
import org.gradle.api.tasks.TaskAction
import java.io.File
import javax.inject.Inject
import javax.xml.XMLConstants
import javax.xml.parsers.DocumentBuilderFactory
import javax.xml.transform.TransformerFactory
import javax.xml.transform.dom.DOMSource
import javax.xml.transform.stream.StreamResult

const val PERSONAL_FOSS_APP_ID = "eu.darken.capod.foss.personal"

fun ProviderFactory.personalFossSigning(): PersonalFossSigning? {
    val keys = listOf("CAPOD_KEYSTORE_PATH", "CAPOD_KEYSTORE_PASSWORD", "CAPOD_KEY_ALIAS", "CAPOD_KEY_PASSWORD")
    val values = keys.map { environmentVariable(it).orNull?.takeUnless(String::isBlank) }
    if (values.all { it == null }) return null
    val missing = keys.filterIndexed { index, _ -> values[index] == null }
    require(missing.isEmpty()) { "Missing CAPod signing environment variables: ${missing.joinToString()}" }
    val (path, storePassword, alias, keyPassword) = values.map { requireNotNull(it) }
    val keystore = File(path)
    require(keystore.isAbsolute && keystore.isFile && keystore.canRead()) {
        "CAPOD_KEYSTORE_PATH must name an absolute, readable keystore file"
    }
    return PersonalFossSigning(keystore, storePassword, alias, keyPassword)
}

class PersonalFossSigning(
    private val keystore: File,
    private val password: String,
    private val alias: String,
    private val key: String,
) {
    fun applyTo(config: SigningConfig) {
        config.storeFile = keystore
        config.storePassword = password
        config.keyAlias = alias
        config.keyPassword = key
    }
}

abstract class PersonalFossResources : DefaultTask() {
    @get:Internal
    abstract val upstreamResources: DirectoryProperty

    @get:InputFiles
    @get:PathSensitive(PathSensitivity.RELATIVE)
    val functionalResources: FileTree
        get() = upstreamResources.asFileTree.matching {
            include(
                "layout/*.xml",
                "xml/*.xml",
                "values/*.xml",
                "values-night/colors.xml",
                "values-night/themes.xml",
                "values-night-v31/colors.xml",
                "values-v31/colors.xml",
                "values-v31/dimens.xml",
                "values-v37/dimens.xml",
                "drawable/notification_battery_progress.xml",
                "drawable/splash_screen.xml",
                "drawable/widget_container_bg.xml",
            )
        }

    @get:InputFile
    @get:PathSensitive(PathSensitivity.RELATIVE)
    abstract val personalStrings: RegularFileProperty

    @get:OutputDirectory
    abstract val outputDirectory: DirectoryProperty

    @get:Inject
    abstract val fileOperations: FileSystemOperations

    @TaskAction
    fun copyFunctionalResources() {
        fileOperations.sync {
            from(functionalResources)
            into(outputDirectory)
        }

        // Generated variant resources take precedence over the static FOSS source set.
        // Remove the base definitions for strings explicitly supplied by Personal FOSS.
        val parser = DocumentBuilderFactory.newInstance().apply {
            setAttribute(XMLConstants.ACCESS_EXTERNAL_DTD, "")
            setAttribute(XMLConstants.ACCESS_EXTERNAL_SCHEMA, "")
        }.newDocumentBuilder()
        val personal = parser.parse(personalStrings.get().asFile).getElementsByTagName("string")
        val replacements = (0 until personal.length).map { personal.item(it).attributes.getNamedItem("name").nodeValue }.toSet()
        val stringsFile = outputDirectory.file("values/strings.xml").get().asFile
        val document = parser.parse(stringsFile)
        val strings = document.getElementsByTagName("string")
        for (index in strings.length - 1 downTo 0) {
            val string = strings.item(index)
            if (string.attributes.getNamedItem("name").nodeValue in replacements) {
                string.parentNode.removeChild(string)
            }
        }
        TransformerFactory.newInstance().newTransformer().transform(DOMSource(document), StreamResult(stringsFile))
    }
}
