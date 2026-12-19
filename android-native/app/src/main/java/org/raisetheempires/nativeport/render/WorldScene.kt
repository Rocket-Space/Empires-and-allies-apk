package org.raisetheempires.nativeport.render

import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.ImageBitmap

data class ScreenRect(val left: Float, val top: Float, val right: Float, val bottom: Float) {
    val width: Float get() = right - left
    val height: Float get() = bottom - top

    fun contains(x: Float, y: Float): Boolean = x >= left && x <= right && y >= top && y <= bottom

    fun intersects(other: ScreenRect, margin: Float = 0f): Boolean =
        left - margin < other.right && right + margin > other.left &&
            top - margin < other.bottom && bottom + margin > other.top

    fun union(other: ScreenRect): ScreenRect = ScreenRect(
        minOf(left, other.left),
        minOf(top, other.top),
        maxOf(right, other.right),
        maxOf(bottom, other.bottom)
    )

    companion object {
        fun fromSize(left: Float, top: Float, width: Float, height: Float) =
            ScreenRect(left, top, left + width, top + height)
    }
}

data class CameraTransform(val origin: Offset, val zoom: Float) {    fun toScreen(point: IsoPoint): Offset = Offset(origin.x + point.x * zoom, origin.y + point.y * zoom)

    fun toProjected(screen: Offset): IsoPoint =
        IsoPoint((screen.x - origin.x) / zoom, (screen.y - origin.y) / zoom)

    fun toCell(screen: Offset): IsoPoint {
        val projected = toProjected(screen)
        return IsoGeometry.unproject(projected.x, projected.y)
    }

    companion object {
        fun create(viewport: Size, center: Offset, pan: Offset, zoom: Float): CameraTransform {
            val projected = IsoGeometry.project(center.x, center.y)
            return CameraTransform(
                Offset(
                    viewport.width / 2f + pan.x - projected.x * zoom,
                    viewport.height / 2f + pan.y - projected.y * zoom
                ),
                zoom
            )
        }
    }
}

data class TerrainChunk(
    val image: ImageBitmap,
    val cellX: Int,
    val cellY: Int,
    val width: Float = image.width.toFloat(),
    val height: Float = image.height.toFloat()
) {
    fun bounds(): ScreenRect {
        val top = IsoGeometry.project(cellX.toFloat(), cellY.toFloat())
        return ScreenRect.fromSize(top.x - width / 2f, top.y, width, height)
    }
}

data class RoadChunk(
    val image: ImageBitmap,
    val cellX: Int,
    val cellY: Int,
    val width: Float = image.width.toFloat(),
    val height: Float = image.height.toFloat()
) {
    fun bounds(): ScreenRect {
        val top = IsoGeometry.project(cellX.toFloat(), cellY.toFloat())
        return ScreenRect.fromSize(top.x - IsoGeometry.CELL / 2f, top.y, width, height)
    }
}

data class SpriteOverlay(
    val frames: List<ImageBitmap>,
    val fps: Float,
    val x: Float,
    val y: Float
) {
    fun frame(timeMs: Long): ImageBitmap? {
        if (frames.isEmpty()) return null
        if (fps <= 0f) return frames.first()
        val index = ((timeMs / 1000.0) * fps).toInt() % frames.size
        return frames[index]
    }

    fun bounds(): ScreenRect? {
        val first = frames.firstOrNull() ?: return null
        return ScreenRect.fromSize(x, y, first.width.toFloat(), first.height.toFloat())
    }
}

data class ObjectSprite(
    val image: ImageBitmap,
    val offsetX: Float,
    val offsetY: Float,
    val overlay: SpriteOverlay? = null
)

data class SceneObject(
    val uid: Long,
    val itemId: String,
    val cellX: Float,
    val cellY: Float,
    val z: Float,
    val footprintW: Float,
    val footprintH: Float,
    val depth: Float,
    val sprite: ObjectSprite?,
    val state: String = "Idle",
    val layer: SceneLayer = SceneLayer.ENVIRONMENT
) {
    fun container(): IsoPoint = IsoGeometry.project(cellX, cellY, z)

    fun bounds(): ScreenRect {
        val base = container()
        val current = sprite ?: return footprintBounds()
        val rect = ScreenRect.fromSize(
            base.x + current.offsetX,
            base.y + current.offsetY,
            current.image.width.toFloat(),
            current.image.height.toFloat()
        )
        val overlay = current.overlay?.bounds() ?: return rect
        return rect.union(
            ScreenRect.fromSize(base.x + overlay.left, base.y + overlay.top, overlay.width, overlay.height)
        )
    }

    fun footprintBounds(): ScreenRect {
        val corners = listOf(
            IsoGeometry.project(cellX, cellY, z),
            IsoGeometry.project(cellX + footprintW, cellY, z),
            IsoGeometry.project(cellX + footprintW, cellY + footprintH, z),
            IsoGeometry.project(cellX, cellY + footprintH, z)
        )
        return ScreenRect(
            corners.minOf { it.x },
            corners.minOf { it.y },
            corners.maxOf { it.x },
            corners.maxOf { it.y }
        )
    }
}

class WorldScene(
    val water: List<TerrainChunk>,
    val terrain: List<TerrainChunk>,
    val roads: List<RoadChunk>,
    val objects: List<SceneObject>
) {
    fun hitTest(transform: CameraTransform, point: Offset): SceneObject? {
        val world = transform.toProjected(point)
        for (index in objects.indices.reversed()) {
            val objectBounds = objects[index].bounds()
            if (objectBounds.contains(world.x, world.y)) return objects[index]
        }
        return null
    }

    fun visibleObjects(transform: CameraTransform, viewport: Size): List<SceneObject> {
        val view = ScreenRect(0f, 0f, viewport.width, viewport.height)
        return objects.filter { objectScreenBounds(it, transform).intersects(view, 64f) }
    }

    fun objectScreenBounds(sceneObject: SceneObject, transform: CameraTransform): ScreenRect {
        val bounds = sceneObject.bounds()
        val topLeft = Offset(transform.origin.x + bounds.left * transform.zoom, transform.origin.y + bounds.top * transform.zoom)
        return ScreenRect.fromSize(topLeft.x, topLeft.y, bounds.width * transform.zoom, bounds.height * transform.zoom)
    }
}
