package org.raisetheempires.nativeport.data

import android.content.Context
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

@Serializable
data class ResourceEntry(
    val id: String = "",
    val logicalName: String = "",
    val category: String = "unknown",
    val file: String? = null,
    val provenance: String = "",
    val sha256: String? = null,
    val status: String = "PLACEHOLDER",
    val replaces: String? = null,
    val engineCompatibility: String = ""
)

@Serializable
data class ResourceManifestFile(
    val entries: List<ResourceEntry> = emptyList()
)

class ResourceManifest(context: Context) {
    private val assets = context.assets
    private val json = Json { ignoreUnknownKeys = true }
    private val entries: List<ResourceEntry> = runCatching {
        assets.open("resource_manifest.json").bufferedReader().use { json.decodeFromString<ResourceManifestFile>(it.readText()).entries }
    }.getOrDefault(emptyList())
    private val byId: Map<String, ResourceEntry> = entries.groupBy { it.id }.mapValues { it.value.first() }
    private val byName: Map<String, ResourceEntry> = entries.groupBy { it.logicalName }.mapValues { it.value.first() }
    private val categories: Set<String> = entries.map { it.category }.toSet()

    fun entry(identifier: String?): ResourceEntry? {
        if (identifier == null) return null
        return byId[identifier] ?: byName[identifier]
    }

    fun placeholder(category: String): String {
        val resolved = if (category in categories) category else "unknown"
        return "placeholders/$resolved.png"
    }

    fun resolve(identifier: String?, category: String): String? {
        val entry = entry(identifier)
        val file = entry?.file
        if (entry != null && entry.status != "PLACEHOLDER" && file != null) {
            val prefix = "android-native/app/src/main/assets/"
            if (file.startsWith(prefix)) return file.removePrefix(prefix)
        }
        return placeholder(category)
    }

    fun hasPackaged(identifier: String?): Boolean {
        val file = entry(identifier)?.file ?: return false
        return file.startsWith("android-native/app/src/main/assets/")
    }
}
