package org.raisetheempires.nativeport.data

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

@Serializable
data class IslandObject(
    val id: Long,
    val itemName: String,
    val position: String,
    val referenceItem: String? = null
)

@Serializable
data class IslandData(
    val objects: List<IslandObject> = emptyList(),
    val roads: List<String> = emptyList()
)

data class GridObject(
    val id: Long,
    val itemName: String,
    val x: Int,
    val y: Int,
    val z: Int
)

@Serializable
data class CameraStart(
    val x: Int = 57,
    val y: Int = 58,
    val zoom: Float = 0.5f,
    @SerialName("min_zoom") val minZoom: Float = 0.25f,
    @SerialName("max_zoom") val maxZoom: Float = 1f
)

@Serializable
data class TerrainData(
    @SerialName("cell_size") val cellSize: Int = 64,
    @SerialName("map_size") val mapSize: Int = 112,
    @SerialName("tile_span") val tileSpan: Int = 4,
    val camera: CameraStart = CameraStart(),
    val tilesets: Map<String, TilesetData> = emptyMap(),
    val islands: List<IslandLayout> = emptyList()
)

@Serializable
data class TilesetData(
    val swf: String = "",
    val source: String? = null,
    val sha256: String? = null,
    val tiles: Map<String, TilesetTile> = emptyMap()
)

@Serializable
data class TilesetTile(
    val symbol: String = "",
    @SerialName("tag_id") val tagId: Int = 0,
    val status: String = "",
    val kind: String = "",
    val width: Int = 0,
    val height: Int = 0,
    val files: List<String> = emptyList(),
    val pattern: String? = null
)

@Serializable
data class IslandLayout(
    val name: String = "",
    val code: String = "",
    val tileset: String = "",
    val water: Boolean = false,
    val avatar: String? = null,
    val tiles: List<IslandTile> = emptyList()
)

@Serializable
data class IslandTile(
    val x: Int = 0,
    val y: Int = 0,
    val type: String = ""
)

@Serializable
data class RoadData(
    @SerialName("cell_size") val cellSize: Int = 64,
    val junctions: Map<String, RoadTile> = emptyMap(),
    val decorations: Map<String, RoadTile> = emptyMap()
)

@Serializable
data class RoadTile(
    val symbol: String = "",
    val status: String = "",
    val files: List<String> = emptyList()
)

@Serializable
data class ItemAnimationRef(
    val name: String = "",
    val anchor: String? = null
)

@Serializable
data class ItemImageData(
    val name: String = "",
    val url: String? = null,
    val offset: String = "0,0",
    val skew: String? = null,
    val animations: List<ItemAnimationRef> = emptyList()
)

@Serializable
data class AdditionalImageData(
    val name: String = "",
    val url: String? = null,
    val offset: String = "0,0",
    val skew: String? = null,
    @SerialName("add_rare") val addRare: Boolean = false
)

@Serializable
data class AnimationDef(
    val name: String = "",
    @SerialName("num_frames") val numFrames: Int = 0,
    @SerialName("frame_width") val frameWidth: Float = 0f,
    @SerialName("frame_height") val frameHeight: Float = 0f,
    val fps: Float = 0f,
    val root: String = "0,0",
    val url: String? = null,
    val symbol: String? = null,
    @SerialName("loop_count") val loopCount: Int? = null,
    @SerialName("do_not_loop") val doNotLoop: Boolean = false,
    @SerialName("random_start") val randomStart: Boolean = true,
    val pausable: Boolean = false,
    @SerialName("use_last_offset") val useLastOffset: Boolean = false,
    val movie: Boolean = false
)

@Serializable
data class AnimationAsset(
    val status: String = "",
    val files: List<String> = emptyList(),
    val width: Int = 0,
    val height: Int = 0,
    val fps: Float = 0f,
    @SerialName("num_frames") val numFrames: Int = 0,
    @SerialName("frame_width") val frameWidth: Float = 0f,
    @SerialName("frame_height") val frameHeight: Float = 0f,
    val root: String = "0,0",
    val url: String? = null
)
