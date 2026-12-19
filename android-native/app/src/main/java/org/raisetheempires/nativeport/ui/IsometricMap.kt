package org.raisetheempires.nativeport.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import org.raisetheempires.nativeport.data.IslandItem
import org.raisetheempires.nativeport.data.SpriteRepository
import org.raisetheempires.nativeport.data.WorldObject
import kotlin.math.floor
import kotlin.math.roundToInt

private const val TILE_W = 64f
private const val TILE_H = 32f
private const val HEIGHT_STEP = 16f
private const val WORLD_SIZE = 200

@Composable
fun IsometricMap(
    objects: List<WorldObject>,
    islandItems: Map<String, IslandItem>,
    sprites: SpriteRepository,
    selectedUid: Long?,
    modifier: Modifier = Modifier,
    onCellTap: (Int, Int) -> Unit,
    onObjectTap: (WorldObject) -> Unit
) {
    var scale by remember { mutableFloatStateOf(1f) }
    var pan by remember { mutableStateOf(Offset.Zero) }
    var canvasSize by remember { mutableStateOf(IntSize.Zero) }
    val center = remember(objects) {
        if (objects.isEmpty()) Offset(50f, 50f)
        else Offset(objects.map { it.x + it.width / 2f }.average().toFloat(), objects.map { it.y + it.height / 2f }.average().toFloat())
    }
    val currentScale by rememberUpdatedState(scale)
    val currentPan by rememberUpdatedState(pan)
    val currentSize by rememberUpdatedState(canvasSize)
    val currentCenter by rememberUpdatedState(center)
    val currentObjects by rememberUpdatedState(objects)

    Canvas(
        modifier = modifier
            .onSizeChanged { canvasSize = it }
            .pointerInput(Unit) {
                detectTransformGestures { _, panChange, zoom, _ ->
                    scale = (scale * zoom).coerceIn(0.35f, 2.5f)
                    pan += panChange
                }
            }
            .pointerInput(Unit) {
                detectTapGestures { offset ->
                    val base = baseOffset(currentSize, currentScale, currentPan, currentCenter)
                    val cell = unproject(offset, currentScale, base)
                    val cx = floor(cell.x).toInt()
                    val cy = floor(cell.y).toInt()
                    val hit = currentObjects.lastOrNull { cx in it.x until it.x + it.width && cy in it.y until it.y + it.height }
                    if (hit != null) onObjectTap(hit) else onCellTap(cx, cy)
                }
            }
    ) {
        val base = baseOffset(IntSize(size.width.roundToInt(), size.height.roundToInt()), scale, pan, center)
        drawRect(Color(0xFF16313D))
        drawTerrain(base, scale)
        objects
            .sortedWith(compareBy({ it.x + it.y }, { islandItems[it.defId]?.z ?: 0f }))
            .forEach { obj -> drawObject(obj, base, scale, islandItems, sprites, obj.uid == selectedUid) }
    }
}

private fun baseOffset(size: IntSize, scale: Float, pan: Offset, center: Offset): Offset {
    val cx = (center.x - center.y) * TILE_W / 2f * scale
    val cy = (center.x + center.y) * TILE_H / 2f * scale
    return Offset(size.width / 2f + pan.x - cx, size.height / 2f + pan.y - cy)
}

private fun project(x: Float, y: Float, z: Float, scale: Float, base: Offset): Offset =
    Offset(base.x + (x - y) * TILE_W / 2f * scale, base.y + (x + y) * TILE_H / 2f * scale - z * HEIGHT_STEP * scale)

private fun unproject(offset: Offset, scale: Float, base: Offset): Offset {
    val sx = (offset.x - base.x) / (TILE_W / 2f * scale)
    val sy = (offset.y - base.y) / (TILE_H / 2f * scale)
    return Offset((sx + sy) / 2f, (sy - sx) / 2f)
}

private fun diamond(center: Offset, width: Float, height: Float): Path = Path().apply {
    moveTo(center.x, center.y - height / 2f)
    lineTo(center.x + width / 2f, center.y)
    lineTo(center.x, center.y + height / 2f)
    lineTo(center.x - width / 2f, center.y)
    close()
}

private fun DrawScope.drawTerrain(base: Offset, scale: Float) {
    val corners = listOf(Offset(0f, 0f), Offset(size.width, 0f), Offset(0f, size.height), Offset(size.width, size.height))
        .map { unproject(it, scale, base) }
    val minX = corners.minOf { it.x }.toInt().coerceAtLeast(0)
    val maxX = corners.maxOf { it.x }.toInt().coerceAtMost(WORLD_SIZE - 1)
    val minY = corners.minOf { it.y }.toInt().coerceAtLeast(0)
    val maxY = corners.maxOf { it.y }.toInt().coerceAtMost(WORLD_SIZE - 1)
    if (minX > maxX || minY > maxY) return
    for (y in minY..maxY) {
        for (x in minX..maxX) {
            val p = project(x.toFloat(), y.toFloat(), 0f, scale, base)
            val path = diamond(p, TILE_W * scale, TILE_H * scale)
            val shade = if ((x + y) % 2 == 0) Color(0xFF2F5D43) else Color(0xFF2A543C)
            drawPath(path, shade)
            drawPath(path, Color(0x22000000), style = Stroke(width = 1f))
        }
    }
}

private fun DrawScope.drawObject(
    obj: WorldObject,
    base: Offset,
    scale: Float,
    islandItems: Map<String, IslandItem>,
    sprites: SpriteRepository,
    selected: Boolean
) {
    val item = islandItems[obj.defId]
    val image = sprites.image(item?.symbol)
    val anchor = project(obj.x + obj.width / 2f, obj.y + obj.height / 2f, item?.z ?: 0f, scale, base)
    if (image != null) {
        val w = image.width * scale
        val h = image.height * scale
        drawImage(
            image = image,
            dstOffset = IntOffset((anchor.x - w / 2f).roundToInt(), (anchor.y - h + TILE_H * scale / 2f).roundToInt()),
            dstSize = IntSize(w.roundToInt(), h.roundToInt())
        )
    } else {
        val p = project(obj.x.toFloat(), obj.y.toFloat(), 0f, scale, base)
        val path = diamond(p, TILE_W * scale * obj.width, TILE_H * scale * obj.height)
        drawPath(path, if (obj.state == "Producing") Color(0xFFC9A227) else Color(0xFFB07A4A))
    }
    if (selected) {
        val p = project(obj.x + obj.width / 2f, obj.y + obj.height / 2f, 0f, scale, base)
        drawPath(diamond(p, TILE_W * scale * obj.width, TILE_H * scale * obj.height), Color.White, style = Stroke(width = 3f))
    }
}
