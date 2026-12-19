package org.raisetheempires.nativeport.data

import android.content.Context
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

@Serializable
data class BuildingDef(
    val id: String,
    val name: String = "",
    val width: Int = 1,
    val height: Int = 1
)

@Serializable
data class IslandItem(
    val id: String,
    val name: String = "",
    val width: Int = 1,
    val height: Int = 1,
    val z: Float = 0f,
    val symbol: String? = null,
    val offset: String = "0,0",
    val images: List<ItemImageData> = emptyList(),
    @SerialName("additional_images") val additionalImages: List<AdditionalImageData> = emptyList(),
    val type: String? = null,
    val subtype: String? = null
)

@Serializable
data class WorldObject(
    val uid: Long = 0,
    @SerialName("def_id") val defId: String = "",
    val name: String = "",
    val x: Int = 0,
    val y: Int = 0,
    val width: Int = 1,
    val height: Int = 1,
    val state: String = "Idle"
)

@Serializable
data class Snapshot(
    @SerialName("clock_ms") val clockMs: Long = 0,
    val wallet: Map<String, Long> = emptyMap(),
    val objects: List<WorldObject> = emptyList()
)

@Serializable
data class GameEvent(
    val type: String = "",
    val reason: String? = null,
    val resource: String? = null,
    val amount: Long? = null
)

@Serializable
data class SpriteEntry(
    val swf: String = "",
    val symbol: String = "",
    val status: String = "",
    val files: List<String> = emptyList()
)

class GameData(private val context: Context) {
    private val json = Json { ignoreUnknownKeys = true }

    fun read(name: String): String =
        context.assets.open(name).bufferedReader().use { it.readText() }

    fun buildings(): List<BuildingDef> = json.decodeFromString(read("game-data/buildings.json"))

    fun islandItems(): List<IslandItem> = json.decodeFromString(read("game-data/island-items.json"))

    fun sprites(): List<SpriteEntry> = json.decodeFromString(read("extracted/manifest.json"))

    fun terrain(): TerrainData = json.decodeFromString(read("game-data/terrain.json"))

    fun roads(): RoadData = json.decodeFromString(read("game-data/roads.json"))

    fun animations(): Map<String, AnimationDef> = json.decodeFromString(read("game-data/animations.json"))

    fun animationAssets(): Map<String, AnimationAsset> = json.decodeFromString(read("animations/manifest.json"))

    fun snapshot(raw: String): Snapshot = json.decodeFromString(raw)

    fun events(raw: String): List<GameEvent> = json.decodeFromString(raw)
}
