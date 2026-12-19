package org.raisetheempires.nativeport.render

import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import kotlin.math.roundToInt

fun DrawScope.drawWorldScene(
    scene: WorldScene,
    transform: CameraTransform,
    timeMs: Long,
    selectedUid: Long?
) {
    val view = ScreenRect(0f, 0f, size.width, size.height)
    drawChunks(scene.water, transform, view)
    drawChunks(scene.terrain, transform, view)
    drawRoads(scene.roads, transform, view)
    for (sceneObject in scene.visibleObjects(transform, size)) {
        drawObject(sceneObject, transform, timeMs)
    }
    val selected = scene.objects.firstOrNull { it.uid == selectedUid }
    if (selected != null) {
        drawSelection(selected, transform)
    }
}

private fun DrawScope.drawChunks(chunks: List<TerrainChunk>, transform: CameraTransform, view: ScreenRect) {
    for (chunk in chunks) {
        val bounds = chunk.bounds()
        if (!screenBounds(bounds, transform).intersects(view)) continue
        drawWorldImage(chunk.image, bounds.left, bounds.top, transform)
    }
}

private fun DrawScope.drawRoads(chunks: List<RoadChunk>, transform: CameraTransform, view: ScreenRect) {
    for (chunk in chunks) {
        val bounds = chunk.bounds()
        if (!screenBounds(bounds, transform).intersects(view)) continue
        drawWorldImage(chunk.image, bounds.left, bounds.top, transform)
    }
}

private fun DrawScope.drawObject(sceneObject: SceneObject, transform: CameraTransform, timeMs: Long) {
    val container = sceneObject.container()
    val sprite = sceneObject.sprite
    if (sprite == null) {
        drawPlaceholder(sceneObject, transform)
        return
    }
    drawWorldImage(sprite.image, container.x + sprite.offsetX, container.y + sprite.offsetY, transform)
    val overlay = sprite.overlay ?: return
    val frame = overlay.frame(timeMs) ?: return
    drawWorldImage(frame, container.x + overlay.x, container.y + overlay.y, transform)
}

private fun DrawScope.drawPlaceholder(sceneObject: SceneObject, transform: CameraTransform) {
    val path = Path()
    val corners = listOf(
        sceneObject.cellX to sceneObject.cellY,
        sceneObject.cellX + sceneObject.footprintW to sceneObject.cellY,
        sceneObject.cellX + sceneObject.footprintW to sceneObject.cellY + sceneObject.footprintH,
        sceneObject.cellX to sceneObject.cellY + sceneObject.footprintH
    )
    corners.forEachIndexed { index, (x, y) ->
        val screen = transform.toScreen(IsoGeometry.project(x, y, sceneObject.z))
        if (index == 0) path.moveTo(screen.x, screen.y) else path.lineTo(screen.x, screen.y)
    }
    path.close()
    val color = if (sceneObject.state == "Producing") Color(0xFFC9A227) else Color(0xFFB07A4A)
    drawPath(path, color)
    drawPath(path, Color(0x55000000), style = Stroke(width = 1f))
}

private fun DrawScope.drawSelection(sceneObject: SceneObject, transform: CameraTransform) {
    val path = Path()
    val corners = listOf(
        sceneObject.cellX to sceneObject.cellY,
        sceneObject.cellX + sceneObject.footprintW to sceneObject.cellY,
        sceneObject.cellX + sceneObject.footprintW to sceneObject.cellY + sceneObject.footprintH,
        sceneObject.cellX to sceneObject.cellY + sceneObject.footprintH
    )
    corners.forEachIndexed { index, (x, y) ->
        val projected = IsoGeometry.project(x, y, sceneObject.z)
        val screen = transform.toScreen(projected)
        if (index == 0) path.moveTo(screen.x, screen.y) else path.lineTo(screen.x, screen.y)
    }
    path.close()
    drawPath(path, Color(0x66FFFFFF))
    drawPath(path, Color.White, style = Stroke(width = 3f))
}

private fun DrawScope.drawWorldImage(image: ImageBitmap, worldLeft: Float, worldTop: Float, transform: CameraTransform) {
    val screenX = transform.origin.x + worldLeft * transform.zoom
    val screenY = transform.origin.y + worldTop * transform.zoom
    val width = (image.width * transform.zoom).roundToInt()
    val height = (image.height * transform.zoom).roundToInt()
    if (width <= 0 || height <= 0) return
    drawImage(
        image = image,
        dstOffset = IntOffset(screenX.roundToInt(), screenY.roundToInt()),
        dstSize = IntSize(width, height)
    )
}

private fun screenBounds(bounds: ScreenRect, transform: CameraTransform): ScreenRect {
    val topLeft = Offset(
        transform.origin.x + bounds.left * transform.zoom,
        transform.origin.y + bounds.top * transform.zoom
    )
    return ScreenRect.fromSize(topLeft.x, topLeft.y, bounds.width * transform.zoom, bounds.height * transform.zoom)
}
