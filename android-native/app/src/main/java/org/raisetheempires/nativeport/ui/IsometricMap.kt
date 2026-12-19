package org.raisetheempires.nativeport.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.unit.IntSize
import kotlinx.coroutines.delay
import org.raisetheempires.nativeport.data.CameraStart
import org.raisetheempires.nativeport.render.CameraTransform
import org.raisetheempires.nativeport.render.SceneObject
import org.raisetheempires.nativeport.render.WorldScene
import org.raisetheempires.nativeport.render.drawWorldScene
import kotlin.math.floor

@Composable
fun IsometricMap(
    scene: WorldScene,
    camera: CameraStart,
    selectedUid: Long?,
    modifier: Modifier = Modifier,
    onCellTap: (Int, Int) -> Unit,
    onObjectTap: (SceneObject) -> Unit
) {
    var scale by remember(camera) { mutableFloatStateOf(camera.zoom) }
    var pan by remember { mutableStateOf(Offset.Zero) }
    var canvasSize by remember { mutableStateOf(IntSize.Zero) }
    var timeMs by remember { mutableLongStateOf(0L) }
    val animated = remember(scene) { scene.objects.any { it.sprite?.overlay != null } }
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
                        val cell = transform.toWorld(offset)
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
    }
}
