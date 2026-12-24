package org.raisetheempires.nativeport.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import kotlinx.coroutines.delay
import org.raisetheempires.nativeport.data.CameraStart
import org.raisetheempires.nativeport.data.PlacementCell
import org.raisetheempires.nativeport.render.CameraTransform
import org.raisetheempires.nativeport.render.IsoGeometry
import org.raisetheempires.nativeport.render.SceneObject
import org.raisetheempires.nativeport.render.WorldScene
import org.raisetheempires.nativeport.render.drawWorldScene
import kotlin.math.floor
import kotlin.math.roundToInt

data class PlacementOverlay(
    val cells: List<PlacementCell>,
    val originX: Int,
    val originY: Int,
    val marker: ImageBitmap? = null
)

@Composable
fun IsometricMap(
    scene: WorldScene,
    camera: CameraStart,
    selectedUid: Long?,
    modifier: Modifier = Modifier,
    placement: PlacementOverlay? = null,
    unlockedExpansions: Set<Int> = emptySet(),
    avatarFrames: List<ImageBitmap> = emptyList(),
    avatarRootX: Float = 49f,
    avatarRootY: Float = 89f,
    onCellTap: (Int, Int) -> Unit,
    onObjectTap: (SceneObject) -> Unit
) {
    var scale by remember(camera) { mutableStateOf(camera.zoom) }
    var pan by remember { mutableStateOf(Offset.Zero) }
    var canvasSize by remember { mutableStateOf(IntSize.Zero) }
    var timeMs by remember { mutableStateOf(0L) }
    val animated = remember(scene, avatarFrames) { avatarFrames.isNotEmpty() || scene.objects.any { it.sprite?.overlay != null } }
    if (animated) {
        LaunchedEffect(Unit) {
            while (true) {
                timeMs = System.currentTimeMillis()
                delay(66)
            }
        }
    }
    val currentScale by rememberUpdatedState(scale)
    val currentPan by rememberUpdatedState(pan)
    val currentSize by rememberUpdatedState(canvasSize)
    val currentScene by rememberUpdatedState(scene)

    Canvas(
        modifier = modifier
            .onSizeChanged { canvasSize = it }
            .pointerInput(Unit) {
                detectTransformGestures { _, panChange, zoom, _ ->
                    scale = (scale * zoom).coerceIn(camera.minZoom, camera.maxZoom)
                    pan += panChange
                }
            }
            .pointerInput(Unit) {
                detectTapGestures { offset ->
                    val transform = CameraTransform.create(
                        Size(currentSize.width.toFloat(), currentSize.height.toFloat()),
                        Offset(camera.x.toFloat(), camera.y.toFloat()),
                        currentPan,
                        currentScale
                    )
                    val hit = currentScene.hitTest(transform, offset)
                    if (hit != null) {
                        onObjectTap(hit)
                    } else {
                        val cell = transform.toCell(offset)
                        onCellTap(floor(cell.x).toInt(), floor(cell.y).toInt())
                    }
                }
            }
    ) {
        drawRect(Color(0xFF0E2230))
        val transform = CameraTransform.create(
            Size(size.width, size.height),
            Offset(camera.x.toFloat(), camera.y.toFloat()),
            pan,
            scale
        )
        drawWorldScene(scene, transform, timeMs, selectedUid)
        if (unlockedExpansions.isNotEmpty()) {
            for (cellY in 0 until 14) {
                for (cellX in 0 until 14) {
                    if ((cellY * 14 + cellX) in unlockedExpansions) continue
                    val x0 = (cellX * 8).toFloat()
                    val y0 = (cellY * 8).toFloat()
                    val corners = listOf(x0 to y0, (x0 + 8f) to y0, (x0 + 8f) to (y0 + 8f), x0 to (y0 + 8f))
                    val path = Path()
                    corners.forEachIndexed { index, (cx, cy) ->
                        val screen = transform.toScreen(IsoGeometry.project(cx, cy))
                        if (index == 0) path.moveTo(screen.x, screen.y) else path.lineTo(screen.x, screen.y)
                    }
                    path.close()
                    drawPath(path, color = Color(0x66000000))
                    drawPath(path, color = Color(0xAA000000), style = Stroke(width = 2f))
                }
            }
        }
        if (avatarFrames.isNotEmpty()) {
            val frame = avatarFrames[((timeMs / 66) % avatarFrames.size).toInt()]
            val anchor = transform.toScreen(IsoGeometry.project(56f, 56f))
            drawImage(
                image = frame,
                dstOffset = IntOffset(
                    (anchor.x - avatarRootX * transform.zoom).roundToInt(),
                    (anchor.y - avatarRootY * transform.zoom).roundToInt()
                ),
                dstSize = IntSize(
                    (frame.width * transform.zoom).roundToInt(),
                    (frame.height * transform.zoom).roundToInt()
                )
            )
        }
        placement?.let { overlay ->
            overlay.cells.forEach { cell ->
                val path = Path()
                val corners = listOf(
                    cell.x.toFloat() to cell.y.toFloat(),
                    (cell.x + 1).toFloat() to cell.y.toFloat(),
                    (cell.x + 1).toFloat() to (cell.y + 1).toFloat(),
                    cell.x.toFloat() to (cell.y + 1).toFloat()
                )
                corners.forEachIndexed { index, (x, y) ->
                    val screen = transform.toScreen(IsoGeometry.project(x, y))
                    if (index == 0) path.moveTo(screen.x, screen.y) else path.lineTo(screen.x, screen.y)
                }
                path.close()
                drawPath(path, color = if (cell.valid) Color(0x5500FF00) else Color(0x55FF0000))
                drawPath(path, color = if (cell.valid) Color(0xFF00FF00) else Color(0xFFFF0000), style = Stroke(width = 3f))
            }
            overlay.marker?.let { marker ->
                val anchor = transform.toScreen(IsoGeometry.project(overlay.originX.toFloat(), overlay.originY.toFloat()))
                drawImage(
                    image = marker,
                    dstOffset = IntOffset((anchor.x - marker.width / 2f).roundToInt(), (anchor.y - marker.height).roundToInt()),
                    dstSize = IntSize(marker.width, marker.height)
                )
            }
        }
    }
}
