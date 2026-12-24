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
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.nativeCanvas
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

data class FlyReward(
    val id: Long,
    val kind: String,
    val amount: Long,
    val cellX: Int,
    val cellY: Int,
    val bornAt: Long,
    val collectedAt: Long = 0,
    val slot: Int = 0
)

private fun flyTargetX(kind: String, canvasWidth: Float): Float = canvasWidth * when (kind) {
    "coins" -> 0.06f
    "wood" -> 0.15f
    "oil" -> 0.24f
    "aluminum" -> 0.33f
    "copper" -> 0.42f
    "gold" -> 0.51f
    "iron" -> 0.60f
    "uranium" -> 0.69f
    "energy" -> 0.78f
    else -> 0.97f
}

private fun flyPosition(reward: FlyReward, nowMs: Long, transform: CameraTransform, canvasWidth: Float): Offset {
    val start = transform.toScreen(IsoGeometry.project(reward.cellX.toFloat(), reward.cellY.toFloat()))
    val slotSign = if (reward.slot % 2 == 0) 1f else -1f
    val slotOffset = slotSign * (34f + (reward.slot / 2) * 30f) * transform.zoom
    val startPos = Offset(start.x + slotOffset, start.y - 90f * transform.zoom)
    val flyStart = if (reward.collectedAt > 0) reward.collectedAt else reward.bornAt + 4000L
    if (nowMs < flyStart) {
        val bounceT = ((nowMs - reward.bornAt).toFloat() / 750f).coerceIn(0f, 1f)
        val hop = kotlin.math.sin(bounceT * Math.PI.toFloat()) * 36f * transform.zoom
        val bob = kotlin.math.sin(nowMs / 280f) * 3f * transform.zoom
        return Offset(startPos.x, startPos.y - hop + bob)
    }
    val t = ((nowMs - flyStart).toFloat() / 400f).coerceIn(0f, 1f)
    val e = t * t
    val target = Offset(flyTargetX(reward.kind, canvasWidth), 40f)
    return Offset(startPos.x + (target.x - startPos.x) * e, startPos.y + (target.y - startPos.y) * e)
}

private fun selectionButtonRect(transform: CameraTransform, obj: SceneObject): Rect {
    val bottom = transform.toScreen(IsoGeometry.project(obj.cellX + obj.footprintW, obj.cellY + obj.footprintH))
    val w = 360f
    val h = 84f
    val cx = bottom.x
    val cy = bottom.y + 70f
    return Rect(cx - w / 2f, cy - h / 2f, cx + w / 2f, cy + h / 2f)
}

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
    avatarX: Float = 56f,
    avatarY: Float = 56f,
    avatarProgress: Float = -1f,
    avatarTargetX: Int = -1,
    avatarTargetY: Int = -1,
    avatarActionLabel: String = "",
    flyRewards: List<FlyReward> = emptyList(),
    flyIcons: Map<String, ImageBitmap> = emptyMap(),
    onFlyTap: (Long) -> Unit = {},
    selectionActionLabel: String = "",
    selectionActionEnabled: Boolean = false,
    onSelectionAction: () -> Unit = {},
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
    val currentFlyRewards by rememberUpdatedState(flyRewards)
    val currentSelectedUid by rememberUpdatedState(selectedUid)
    val currentSelectionLabel by rememberUpdatedState(selectionActionLabel)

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
                    val nowTap = System.currentTimeMillis()
                    val tapRadius = (56f * currentSize.width.toFloat() / 1600f).coerceAtLeast(40f)
                    val flyHit = currentFlyRewards.firstOrNull { reward ->
                        val pos = flyPosition(reward, nowTap, transform, currentSize.width.toFloat())
                        val dx = offset.x - pos.x
                        val dy = offset.y - pos.y
                        dx * dx + dy * dy < tapRadius * tapRadius
                    }
                    if (flyHit != null) {
                        onFlyTap(flyHit.id)
                        return@detectTapGestures
                    }
                    if (currentSelectionLabel.isNotEmpty()) {
                        val selectedObj = currentScene.objects.firstOrNull { it.uid == currentSelectedUid }
                        if (selectedObj != null && selectionButtonRect(transform, selectedObj).contains(offset)) {
                            onSelectionAction()
                            return@detectTapGestures
                        }
                    }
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
            val anchor = transform.toScreen(IsoGeometry.project(avatarX, avatarY))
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
        if (avatarProgress >= 0f && avatarTargetX >= 0) {
            val target = transform.toScreen(IsoGeometry.project(avatarTargetX.toFloat(), avatarTargetY.toFloat()))
            val barW = 110f * transform.zoom
            val barH = 16f * transform.zoom
            val barX = target.x - barW / 2f
            val barY = target.y - 150f * transform.zoom
            drawRect(Color(0xFF3E2708), Offset(barX, barY), Size(barW, barH))
            drawRect(Color(0xFFF7B500), Offset(barX + 2f, barY + 2f), Size((barW - 4f) * avatarProgress.coerceIn(0f, 1f), barH - 4f))
            if (avatarActionLabel.isNotEmpty()) {
                val paint = android.graphics.Paint().apply {
                    color = android.graphics.Color.WHITE
                    textSize = 26f * transform.zoom
                    isAntiAlias = true
                    textAlign = android.graphics.Paint.Align.CENTER
                }
                drawContext.canvas.nativeCanvas.drawText(avatarActionLabel, target.x, barY - 8f * transform.zoom, paint)
            }
        }
        val nowDraw = System.currentTimeMillis()
        flyRewards.forEach { reward ->
            val pos = flyPosition(reward, nowDraw, transform, size.width)
            val flyStart = if (reward.collectedAt > 0) reward.collectedAt else reward.bornAt + 4000L
            val untilFly = flyStart - nowDraw
            val jiggle = if (untilFly in 0L..1000L) 1.1f else 1f
            val flyT = if (untilFly <= 0L) ((nowDraw - flyStart).toFloat() / 400f).coerceIn(0f, 1f) else 0f
            val icon = flyIcons[reward.kind]
            val uiScale = size.width / 1600f
            if (icon != null) {
                val iconSize = ((56f - 22f * flyT) * uiScale * jiggle).roundToInt().coerceAtLeast(8)
                drawImage(
                    icon,
                    dstOffset = IntOffset((pos.x - iconSize / 2f).roundToInt(), (pos.y - iconSize / 2f).roundToInt()),
                    dstSize = IntSize(iconSize, iconSize)
                )
            }
            if (flyT > 0f) {
                val label = if (reward.kind == "xp") "+${reward.amount} XP" else "+${reward.amount}"
                val paint = android.graphics.Paint().apply {
                    color = android.graphics.Color.WHITE
                    textSize = 26f * uiScale
                    isAntiAlias = true
                    isFakeBoldText = true
                    textAlign = android.graphics.Paint.Align.CENTER
                }
                drawContext.canvas.nativeCanvas.drawText(label, pos.x, pos.y - 30f * uiScale, paint)
            }
        }
        if (selectionActionLabel.isNotEmpty()) {
            val selectedObj = scene.objects.firstOrNull { it.uid == selectedUid }
            if (selectedObj != null) {
                val rect = selectionButtonRect(transform, selectedObj)
                drawRoundRect(
                    color = if (selectionActionEnabled) Color(0xFFF7B500) else Color(0xFF9A8B74),
                    topLeft = rect.topLeft,
                    size = rect.size,
                    cornerRadius = CornerRadius(18f, 18f)
                )
                drawRoundRect(
                    color = Color(0xFF3E2708),
                    topLeft = rect.topLeft,
                    size = rect.size,
                    cornerRadius = CornerRadius(18f, 18f),
                    style = Stroke(width = 4f)
                )
                val paint = android.graphics.Paint().apply {
                    color = if (selectionActionEnabled) android.graphics.Color.rgb(0x3E, 0x27, 0x08) else android.graphics.Color.rgb(0x4A, 0x3A, 0x28)
                    textSize = 34f
                    isAntiAlias = true
                    isFakeBoldText = true
                    textAlign = android.graphics.Paint.Align.CENTER
                }
                drawContext.canvas.nativeCanvas.drawText(selectionActionLabel, rect.center.x, rect.center.y + 12f, paint)
            }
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
