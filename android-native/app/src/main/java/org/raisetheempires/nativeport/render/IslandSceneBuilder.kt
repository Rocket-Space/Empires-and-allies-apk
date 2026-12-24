package org.raisetheempires.nativeport.render

import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.graphics.asImageBitmap
import org.raisetheempires.nativeport.data.AnimationAsset
import org.raisetheempires.nativeport.data.AnimationDef
import org.raisetheempires.nativeport.data.IslandItem
import org.raisetheempires.nativeport.data.ItemImageData
import org.raisetheempires.nativeport.data.RoadData
import org.raisetheempires.nativeport.data.SpriteRepository
import org.raisetheempires.nativeport.data.TerrainData
import kotlin.math.roundToInt

data class RenderObject(
    val uid: Long,
    val itemId: String,
    val x: Float,
    val y: Float,
    val z: Float = 0f,
    val state: String = "Idle"
)

class IslandSceneBuilder(
    private val sprites: SpriteRepository,
    private val terrain: TerrainData,
    private val roads: RoadData,
    private val animations: Map<String, AnimationDef>,
    private val animationAssets: Map<String, AnimationAsset>,
    private val items: Map<String, IslandItem>
) {
    private val spriteCache = HashMap<String, ObjectSprite?>()

    fun build(objects: List<RenderObject>, roadSegments: List<String>): WorldScene {
        val water = ArrayList<TerrainChunk>()
        val land = ArrayList<TerrainChunk>()
        for (island in terrain.islands) {
            val tileset = terrain.tilesets[island.tileset] ?: continue
            for (tile in island.tiles) {
                val info = tileset.tiles[tile.type] ?: continue
                if (info.status != "extracted") continue
                val image = sprites.asset("terrain/${island.tileset}", info.files) ?: continue
                val chunk = TerrainChunk(image, tile.x * terrain.tileSpan, tile.y * terrain.tileSpan)
                if (island.water) water.add(chunk) else land.add(chunk)
            }
        }
        return WorldScene(water, land, buildRoads(roadSegments), buildObjects(objects))
    }

    private fun buildRoads(segments: List<String>): List<RoadChunk> {
        val cells = RoadJunction.expandSegments(segments)
        val chunks = ArrayList<RoadChunk>()
        for ((x, y) in cells.sortedWith(compareBy({ it.second }, { it.first }))) {
            val mask = RoadJunction.mask(
                north = (x to y - 1) in cells,
                east = (x + 1 to y) in cells,
                south = (x to y + 1) in cells,
                west = (x - 1 to y) in cells
            )
            val index = RoadJunction.index(mask)
            val tile = roads.junctions[index.toString()] ?: continue
            if (tile.status != "extracted") continue
            val image = sprites.asset("roads", tile.files) ?: continue
            chunks.add(RoadChunk(image, x, y))
        }
        return chunks
    }

    private fun buildObjects(objects: List<RenderObject>): List<SceneObject> {
        val entries = ArrayList<DepthEntry<SceneObject>>(objects.size)
        objects.forEachIndexed { index, obj ->
            val item = items[obj.itemId]
            val footprintW = (item?.width ?: 1).toFloat()
            val footprintH = (item?.height ?: 1).toFloat()
            val sprite = if (item != null) spriteFor(item) else placeholderSprite(categoryFor(item))
            val depth = IsoGeometry.depthKey(obj.x, obj.y, obj.z, footprintW, footprintH)
            entries.add(
                DepthEntry(
                    SceneObject(
                        uid = obj.uid,
                        itemId = obj.itemId,
                        cellX = obj.x,
                        cellY = obj.y,
                        z = obj.z,
                        footprintW = footprintW,
                        footprintH = footprintH,
                        depth = depth,
                        sprite = sprite,
                        state = obj.state,
                        layer = item?.let { layerFor(it) } ?: SceneLayer.ENVIRONMENT
                    ),
                    depth,
                    index.toLong()
                )
            )
        }
        return stableDepthOrder(entries)
    }

    private fun layerFor(item: IslandItem): SceneLayer = when {
        item.type == "building" -> SceneLayer.BUILDINGS
        item.images.any { image -> image.animations.isNotEmpty() } -> SceneLayer.UNITS
        else -> SceneLayer.ENVIRONMENT
    }

    private fun spriteFor(item: IslandItem): ObjectSprite? {
        if (spriteCache.containsKey(item.id)) return spriteCache[item.id]
        val result = buildSprite(item)
        spriteCache[item.id] = result
        return result
    }

    private fun buildSprite(item: IslandItem): ObjectSprite? {
        val imageDef = item.images.firstOrNull { it.name == "sw" && it.url != null }
            ?: item.images.firstOrNull { it.name == "b3_n" && it.url != null }
            ?: item.images.firstOrNull { it.url != null }
        val symbol = symbolOf(imageDef?.url) ?: item.symbol
        val category = categoryFor(item)
        val baseImage = sprites.image(symbol, category) ?: sprites.placeholder(category) ?: return null
        val base = composite(baseImage, item)
        val (offsetX, offsetY) = IsoGeometry.parsePair(imageDef?.offset ?: item.offset)
        val imageOffsetX = -base.width / 2f + offsetX
        val imageOffsetY = -base.height + item.height * IsoGeometry.CELL + offsetY
        val overlay = buildOverlay(imageDef, imageOffsetX, imageOffsetY)
        return ObjectSprite(base, imageOffsetX, imageOffsetY, overlay)
    }

    private fun placeholderSprite(category: String): ObjectSprite? {
        val image = sprites.placeholder(category) ?: return null
        return ObjectSprite(image, -image.width / 2f, -image.height + IsoGeometry.CELL)
    }

    private fun categoryFor(item: IslandItem?): String = when {
        item == null -> "unknown"
        item.type == "building" -> "building"
        item.type == "unit" -> "unit"
        item.type == "decoration" -> "decoration"
        item.subtype == "weapon" -> "weapon"
        else -> "unknown"
    }

    private fun composite(base: ImageBitmap, item: IslandItem): ImageBitmap {
        if (item.additionalImages.isEmpty()) return base
        val layers = item.additionalImages.mapNotNull { additional ->
            val symbol = symbolOf(additional.url) ?: return@mapNotNull null
            val bitmap = sprites.image(symbol)?.asAndroidBitmap() ?: return@mapNotNull null
            val (offsetX, offsetY) = IsoGeometry.parsePair(additional.offset)
            val (skewX, skewY) = IsoGeometry.parsePair(additional.skew)
            SpriteRepository.Layer(
                bitmap = bitmap,
                x = offsetX,
                y = base.height - bitmap.height + offsetY,
                skewX = skewX,
                skewY = skewY
            )
        }
        return sprites.compose(base.asAndroidBitmap(), layers).asImageBitmap()
    }

    private fun buildOverlay(image: ItemImageData?, offsetX: Float, offsetY: Float): SpriteOverlay? {
        val reference = image?.animations?.firstOrNull { it.name.contains("IDLA") } ?: image?.animations?.firstOrNull() ?: return null
        val definition = animations[reference.name] ?: return null
        val asset = animationAssets[reference.name] ?: return null
        if (asset.status != "extracted") return null
        val frameWidth = definition.frameWidth.roundToInt()
        val frameHeight = definition.frameHeight.roundToInt()
        val frames = sprites.frames("animations", asset.files, frameWidth, frameHeight)
            .let { if (definition.numFrames > 0) it.take(definition.numFrames) else it }
        if (frames.isEmpty()) return null
        val (anchorX, anchorY) = IsoGeometry.parsePair(reference.anchor)
        val (rootX, rootY) = IsoGeometry.parsePair(definition.root)
        return SpriteOverlay(frames, definition.fps, anchorX - rootX + offsetX, anchorY - rootY + offsetY)
    }

    private fun symbolOf(url: String?): String? {
        if (url == null) return null
        val symbol = url.substringAfter(".swf/", "")
        return symbol.ifEmpty { null }
    }
}
