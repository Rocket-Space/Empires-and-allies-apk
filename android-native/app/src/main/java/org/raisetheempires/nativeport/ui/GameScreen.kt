package org.raisetheempires.nativeport.ui

import android.content.Context
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import org.raisetheempires.nativeport.audio.GameAudio
import org.raisetheempires.nativeport.data.BuildingDef
import org.raisetheempires.nativeport.data.BuildCategory
import org.raisetheempires.nativeport.data.GameData
import org.raisetheempires.nativeport.data.GameEvent
import org.raisetheempires.nativeport.data.IslandRepository
import org.raisetheempires.nativeport.data.MissionSnapshot
import org.raisetheempires.nativeport.data.ResourceManifest
import org.raisetheempires.nativeport.data.Snapshot
import org.raisetheempires.nativeport.data.SpriteRepository
import org.raisetheempires.nativeport.data.TutorialSnapshot
import org.raisetheempires.nativeport.data.UnitDef
import org.raisetheempires.nativeport.data.WorldObject
import org.raisetheempires.nativeport.data.mergeIslandObjects
import org.raisetheempires.nativeport.engine.NativeEngine
import org.raisetheempires.nativeport.render.IslandSceneBuilder
import java.io.File


private fun formatMs(ms: Long): String {
    val seconds = (ms / 1000).coerceAtLeast(0)
    return "%02d:%02d".format(seconds / 60, seconds % 60)
}

private fun cycleSelection(ids: List<Long>, current: Long?, delta: Int): Long? {
    if (ids.isEmpty()) return null
    val index = ids.indexOf(current)
    val next = if (index < 0) 0 else (index + delta + ids.size) % ids.size
    return ids[next]
}

@Composable
fun GameScreen(context: Context) {
    val data = remember { GameData(context) }
    val resources = remember { ResourceManifest(context) }
    val sprites = remember { SpriteRepository(context, data.sprites(), resources) }
    val islandRepository = remember { IslandRepository(context) }
    val island = remember { islandRepository.loadIsland() }
    val initial = remember { islandRepository.loadInitialIsland() }
    val islandItems = remember { data.islandItems().associateBy { it.id } }
    val terrain = remember { data.terrain() }
    val roads = remember { data.roads() }
    val animations = remember { data.animations() }
    val animationAssets = remember { data.animationAssets() }
    val sceneBuilder = remember { IslandSceneBuilder(sprites, terrain, roads, animations, animationAssets, islandItems) }
    val buildings = remember { data.buildings() }
    val categories = remember { data.buildCategories() }
    val units = remember { data.units() }
    val localization = remember { data.localization() }
    val audio = remember { GameAudio(context) }
    val engine = remember {
        NativeEngine(
            data.read("game-data/buildings.json"),
            data.read("game-data/resources.json"),
            data.missionsJson(),
            data.tutorialJson(),
            data.read("game-data/levels.json"),
            File(context.filesDir, "empires.db").absolutePath
        )
    }
    var snapshot by remember { mutableStateOf(Snapshot()) }
    var selectedUid by remember { mutableStateOf<Long?>(null) }
    var buildDef by remember { mutableStateOf<BuildingDef?>(null) }
    var status by remember { mutableStateOf("Iniciando") }
    var showSkipConfirm by remember { mutableStateOf(false) }
    var showMissions by remember { mutableStateOf(false) }
    var showBuild by remember { mutableStateOf(false) }
    var showStorage by remember { mutableStateOf(false) }
    var showWorld by remember { mutableStateOf(false) }
    var showProfile by remember { mutableStateOf(false) }
    var moveMode by remember { mutableStateOf(false) }
    var searchQuery by remember { mutableStateOf("") }
    var placement by remember { mutableStateOf<PlacementOverlay?>(null) }
    var musicMuted by remember { mutableStateOf(audio.musicMuted) }
    var sfxMuted by remember { mutableStateOf(audio.sfxMuted) }
    val merged = remember(snapshot.objects) { mergeIslandObjects(initial, snapshot.objects) }
    val scene = remember(merged) { sceneBuilder.build(merged.objects, island.roads) }
    val selected = selectedUid?.let { merged.selectable[it] }

    fun localize(key: String?): String {
        if (key.isNullOrEmpty()) return ""
        return localization[key]?.text ?: key
    }

    fun refresh() {
        snapshot = data.snapshot(engine.snapshot())
    }

    fun playEvents(events: List<GameEvent>) {
        events.forEach { event ->
            when (event.type) {
                "building_placed", "construction_complete", "upgrade_started" -> audio.playSfx("click_generic_structure1.mp3")
                "collected" -> audio.playSfx("click_house.mp3")
                "unit_queued", "unit_collected" -> audio.playSfx("button.mp3")
                "mission_claimed" -> audio.playSfx("button_click1.mp3")
            }
        }
    }

    fun applyResult(raw: String) {
        val events = data.events(raw)
        playEvents(events)
        val rejected = events.firstOrNull { it.type == "rejected" }
        val tutorial = events.firstOrNull { it.type == "tutorial_advanced" }
        status = rejected?.reason
            ?: tutorial?.pausedReason
            ?: tutorial?.text?.let { localize(it) }
            ?: events.firstOrNull()?.type
            ?: status
        refresh()
    }

    LaunchedEffect(Unit) {
        audio.playMainTheme()
        if (data.snapshot(engine.snapshot()).objects.isEmpty()) {
            val placed = engine.seedIsland(data.read("initial-island.json"))
            status = "Isla inicial: $placed objetos"
        }
        applyResult(engine.sync(System.currentTimeMillis()))
        var ticks = 0
        while (true) {
            delay(1000)
            applyResult(engine.sync(System.currentTimeMillis()))
            ticks += 1
            if (ticks % 10 == 0) engine.save()
        }
    }

    DisposableEffect(Unit) {
        onDispose {
            engine.save()
            engine.close()
            audio.close()
        }
    }

    Box(modifier = Modifier.fillMaxSize()) {
        IsometricMap(
            scene = scene,
            camera = terrain.camera,
            selectedUid = selectedUid,
            modifier = Modifier.fillMaxSize(),
            placement = placement,
            onCellTap = { x, y ->
                val def = buildDef
                if (moveMode && selected != null) {
                    applyResult(engine.move(selected.uid, x, y))
                    moveMode = false
                } else if (def != null) {
                    val events = data.events(engine.preview(def.id, x, y))
                    val preview = events.firstOrNull { it.type == "placement_preview" }
                    placement = PlacementOverlay(
                        cells = preview?.cells ?: emptyList(),
                        originX = x,
                        originY = y,
                        marker = sprites.image("McMannBulldozer_96.png")
                    )
                } else {
                    selectedUid = null
                }
            },
            onObjectTap = { obj ->
                selectedUid = obj.uid
                buildDef = null
                placement = null
                val code = merged.selectable[obj.uid]?.code ?: ""
                applyResult(engine.tutorialEvent("object_selected", code))
                applyResult(engine.tutorialEvent("contract_screen_loaded", code))
            }
        )

        Column(modifier = Modifier.align(Alignment.TopCenter).fillMaxWidth().padding(8.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            ResourceBar(snapshot = snapshot, sprites = sprites)
            ScarlettDialog(
                tutorial = snapshot.tutorial,
                sprites = sprites,
                localize = ::localize,
                onEvent = { event -> applyResult(engine.tutorialEvent(event, "")) },
                onSkip = { showSkipConfirm = true }
            )
        }

        selected?.let { obj ->
            Box(modifier = Modifier.align(Alignment.BottomStart).padding(start = 8.dp, bottom = 104.dp)) {
                SelectedPanel(
                    obj = obj,
                    units = units,
                    onCollect = { applyResult(engine.collect(obj.uid)) },
                    onTrain = { unit ->
                        applyResult(engine.train(obj.uid, unit.id))
                        applyResult(engine.tutorialEvent("contract_market_buy_click", unit.id))
                    },
                    onCollectUnit = { applyResult(engine.collectUnit(obj.uid)) },
                    onUpgrade = { applyResult(engine.upgrade(obj.uid)) },
                    onRemove = {
                        applyResult(engine.remove(obj.uid))
                        selectedUid = null
                    },
                    onRepair = { applyResult(engine.repair(obj.uid)) }
                )
            }
        }

        ClassicBottomBar(
            modifier = Modifier.align(Alignment.BottomCenter),
            sprites = sprites,
            onPrevious = { selectedUid = cycleSelection(merged.objects.map { it.uid }, selectedUid, -1) },
            onNext = { selectedUid = cycleSelection(merged.objects.map { it.uid }, selectedUid, 1) },
            onSearch = { showBuild = true; searchQuery = "" },
            onBuild = { showBuild = true },
            onStorage = { showStorage = true },
            onMove = {
                if (selected != null) {
                    moveMode = true
                    status = "Toca el nuevo lugar para mover ${selected?.name}"
                } else {
                    status = "Selecciona una estructura para mover"
                }
            },
            onUnknown = { status = "Este icono aun no tiene funcion asignada" },
            onGlobe = { showWorld = true },
            onCard = { showProfile = true },
            onFlag = { showProfile = true }
        )

        Text(
            status,
            color = Color(0xFFB7D5E8),
            modifier = Modifier.align(Alignment.TopStart).padding(start = 8.dp, top = 48.dp)
        )

        if (showMissions) {
            MissionOverlay(
                missions = snapshot.missions,
                localize = ::localize,
                onTaskClick = { mission -> applyResult(engine.tutorialEvent("task_click", mission.id)) },
                onClaim = { mission -> applyResult(engine.claimMission(mission.id)) },
                onClose = { showMissions = false }
            )
        }

        if (showBuild) {
            BuildOverlay(
                buildings = buildings,
                categories = categories,
                level = snapshot.level.toInt(),
                sprites = sprites,
                selected = buildDef,
                query = searchQuery,
                onQuery = { searchQuery = it },
                onSelect = { def ->
                    buildDef = def
                    showBuild = false
                    status = "Colocar ${def.name}"
                    applyResult(engine.tutorialEvent("store_click", def.code))
                },
                onClose = { showBuild = false }
            )
        }

        if (showStorage) {
            StorageOverlay(snapshot, onClose = { showStorage = false })
        }

        if (showWorld) {
            WorldOverlay(snapshot, onClose = { showWorld = false })
        }

        if (showProfile) {
            ProfileOverlay(snapshot, onClose = { showProfile = false })
        }

        if (placement != null && buildDef != null) {
            Row(
                modifier = Modifier.align(Alignment.BottomCenter).padding(bottom = 160.dp),
                horizontalArrangement = Arrangement.spacedBy(6.dp)
            ) {
                Button(onClick = {
                    val def = buildDef
                    val current = placement
                    if (def != null && current != null) {
                        applyResult(engine.place(def.id, current.originX, current.originY))
                    }
                    placement = null
                    buildDef = null
                    showBuild = false
                }) { Text("Construir aqui") }
                TextButton(onClick = { placement = null; buildDef = null }) { Text("Cancelar") }
            }
        }

        AudioSettings(
            musicMuted = musicMuted,
            sfxMuted = sfxMuted,
            onMusic = { audio.toggleMusicMute(); musicMuted = audio.musicMuted },
            onSfx = { audio.toggleSfxMute(); sfxMuted = audio.sfxMuted },
            modifier = Modifier.align(Alignment.TopEnd).padding(top = 56.dp, end = 8.dp)
        )
    }

    if (showSkipConfirm) {
        AlertDialog(
            onDismissRequest = { showSkipConfirm = false },
            title = { Text("Saltar tutorial") },
            text = { Text("El tutorial guarda el progreso. Saltarlo lo marca como omitido de forma permanente en esta partida.") },
            confirmButton = {
                TextButton(onClick = {
                    showSkipConfirm = false
                    applyResult(engine.skipTutorial())
                }) { Text("Saltar") }
            },
            dismissButton = { TextButton(onClick = { showSkipConfirm = false }) { Text("Cancelar") } }
        )
    }
}

@Composable
private fun ResourceBar(snapshot: Snapshot, sprites: SpriteRepository) {
    val bar = remember { sprites.image("PlayerStats.png") }
    if (bar == null) {
        Row(modifier = Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            ResourcePill(sprites, "Coins_96.png", snapshot.wallet["coins"] ?: 0, Color(0xFFFECB00))
            ResourcePill(sprites, "WoodStack_04_96.png", snapshot.wallet["wood"] ?: 0, Color(0xFFB56246))
            ResourcePill(sprites, "Oil_96.png", snapshot.wallet["oil"] ?: 0, Color(0xFFC9BFCE))
            ResourcePill(sprites, "Energy_96.png", snapshot.wallet["energy"] ?: 0, Color(0xFF7FBCA4))
            ResourcePill(sprites, "Star_96.png", snapshot.level, Color(0xFF9AC5FF))
        }
        return
    }
    BoxWithConstraints(modifier = Modifier.fillMaxWidth().height(40.dp)) {
        val scale = maxWidth.value / 950f
        Canvas(modifier = Modifier.fillMaxSize()) {
            val destinationWidth = size.width.toInt()
            val destinationHeight = (80f * size.width / 950f).toInt().coerceAtLeast(1)
            drawImage(
                image = bar,
                srcOffset = IntOffset(0, 70),
                srcSize = IntSize(950, 80),
                dstOffset = IntOffset(0, 0),
                dstSize = IntSize(destinationWidth, destinationHeight)
            )
        }
        BarValue(snapshot.wallet["coins"] ?: 0, 196f * scale, 12f * scale)
        BarValue(snapshot.wallet["wood"] ?: 0, 312f * scale, 12f * scale)
        BarValue(snapshot.wallet["oil"] ?: 0, 425f * scale, 12f * scale)
        BarValue(snapshot.wallet["energy"] ?: 0, 600f * scale, 12f * scale)
        BarValue(snapshot.level, 890f * scale, 12f * scale)
    }
}

@Composable
private fun BarValue(value: Long, x: Float, y: Float) {
    Box(
        modifier = Modifier
            .offset(x = x.dp, y = y.dp)
            .background(Color(0xFFF4E7C6), RoundedCornerShape(4.dp))
            .padding(horizontal = 2.dp)
    ) {
        Text("$value", color = Color(0xFF2B1A0C), fontSize = 9.sp)
    }
}

@Composable
private fun ResourcePill(sprites: SpriteRepository, symbol: String, value: Long, tint: Color) {
    val icon = remember(symbol) { sprites.image(symbol) }
    Row(
        modifier = Modifier
            .background(Color(0xCC101820), RoundedCornerShape(50))
            .padding(horizontal = 8.dp, vertical = 4.dp),
        horizontalArrangement = Arrangement.spacedBy(4.dp),
        verticalAlignment = Alignment.CenterVertically
    ) {
        if (icon != null) Image(bitmap = icon, contentDescription = symbol, modifier = Modifier.size(20.dp))
        Text("$value", color = tint, style = MaterialTheme.typography.labelMedium)
    }
}

@Composable
private fun ScarlettDialog(tutorial: TutorialSnapshot, sprites: SpriteRepository, localize: (String?) -> String, onEvent: (String) -> Unit, onSkip: () -> Unit) {
    if (tutorial.completed || tutorial.skipped) return
    if (!tutorial.active && tutorial.pausedReason == null) return
    val popup = remember { sprites.image("TutorialPopup.png") }
    val message = if (tutorial.text.isNotEmpty()) localize(tutorial.text) else tutorial.pausedReason.orEmpty()
    if (popup == null) {
        Card(colors = CardDefaults.cardColors(containerColor = Color(0xEE233C4A))) {
            Column(modifier = Modifier.padding(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("Scarlett", color = Color(0xFFFFC0A0), style = MaterialTheme.typography.labelLarge)
                Text(message, color = Color.White, style = MaterialTheme.typography.bodySmall)
                TutorialActions(tutorial, onEvent, onSkip)
            }
        }
        return
    }
    BoxWithConstraints(modifier = Modifier.fillMaxWidth()) {
        val scale = maxWidth.value / 417f
        Box(modifier = Modifier.fillMaxWidth().height((239f * scale).dp)) {
            Image(bitmap = popup, contentDescription = "Scarlett", modifier = Modifier.fillMaxSize(), contentScale = ContentScale.Fit)
            Box(
                modifier = Modifier
                    .offset(x = (14f * scale).dp, y = (46f * scale).dp)
                    .width((210f * scale).dp)
                    .height((82f * scale).dp)
                    .background(Color(0xFFF7F0DA), RoundedCornerShape(8.dp))
                    .padding(6.dp)
            ) {
                Text(message, color = Color(0xFF3B2A1A), style = MaterialTheme.typography.labelSmall)
            }
            Box(modifier = Modifier.offset(x = (14f * scale).dp, y = (136f * scale).dp)) {
                TutorialActions(tutorial, onEvent, onSkip)
            }
        }
    }
}

@Composable
private fun TutorialActions(tutorial: TutorialSnapshot, onEvent: (String) -> Unit, onSkip: () -> Unit) {
    Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
        if (tutorial.waiting.any { it == "episode_continue" || it == "speech_popup_continue" }) {
            Button(onClick = { onEvent(if ("episode_continue" in tutorial.waiting) "episode_continue" else "speech_popup_continue") }) { Text("Continuar") }
        }
        if (tutorial.waiting.any { it == "task_click" }) {
            Button(onClick = { onEvent("task_click") }) { Text("Ver mision") }
        }
        TextButton(onClick = onSkip) { Text("Saltar", color = Color(0xFF3B2A1A)) }
    }
}

@Composable
private fun ClassicBottomBar(
    sprites: SpriteRepository,
    onPrevious: () -> Unit,
    onNext: () -> Unit,
    onSearch: () -> Unit,
    onBuild: () -> Unit,
    onStorage: () -> Unit,
    onMove: () -> Unit,
    onUnknown: () -> Unit,
    onGlobe: () -> Unit,
    onCard: () -> Unit,
    onFlag: () -> Unit,
    modifier: Modifier = Modifier
) {
    val bar = remember { sprites.asset("recursos", listOf("bottom_bar.png")) } ?: return
    val icons = remember {
        listOf("prev", "next", "search", "build", "storage", "move", "unknown", "globe", "card", "flag")
            .associateWith { name -> sprites.asset("recursos", listOf("icon_$name.png")) }
    }
    BoxWithConstraints(modifier = modifier.fillMaxWidth()) {
        val containerWidth = maxWidth
        val barHeight = containerWidth * (320f / 1344f)
        Box(modifier = Modifier.fillMaxWidth().height(barHeight)) {
            Image(bitmap = bar, contentDescription = null, modifier = Modifier.fillMaxSize(), contentScale = ContentScale.FillBounds)
            val slotY = 0.703f
            val coin = barHeight * 0.30f
            val square = barHeight * 0.19f
            BarIcon(icons["prev"], 0.056f, slotY, square, containerWidth, barHeight, onPrevious)
            BarIcon(icons["card"], 0.134f, slotY, barHeight * 0.44f, containerWidth, barHeight, onCard)
            BarIcon(icons["search"], 0.290f, slotY, square, containerWidth, barHeight, onSearch)
            BarIcon(icons["next"], 0.733f, slotY, square, containerWidth, barHeight, onNext)
            BarIcon(icons["globe"], 0.906f, 0.681f, barHeight * 0.59f, containerWidth, barHeight, onGlobe)
            BarIcon(icons["storage"], 0.852f, 0.303f, coin, containerWidth, barHeight, onStorage)
            BarIcon(icons["move"], 0.908f, 0.253f, coin, containerWidth, barHeight, onMove)
            BarIcon(icons["unknown"], 0.952f, 0.325f, barHeight * 0.23f, containerWidth, barHeight, onUnknown)
            BarIcon(icons["build"], 0.811f, 0.563f, coin, containerWidth, barHeight, onBuild)
            BarIcon(
                icons["flag"], 0.145f, 0.319f, barHeight * 0.42f, containerWidth, barHeight, onFlag,
                width = containerWidth * 0.26f, height = barHeight * 0.42f
            )
        }
    }
}

@Composable
private fun BarIcon(icon: androidx.compose.ui.graphics.ImageBitmap?, xFraction: Float, yFraction: Float, size: Dp, containerWidth: Dp, containerHeight: Dp, onClick: () -> Unit, width: Dp = size, height: Dp = size) {
    if (icon == null) return
    Image(
        bitmap = icon,
        contentDescription = null,
        modifier = Modifier
            .offset(x = containerWidth * xFraction - width * 0.5f, y = containerHeight * yFraction - height * 0.5f)
            .size(width, height)
            .clickable(onClick = onClick)
    )
}

@Composable
private fun OverlayCard(title: String, onClose: () -> Unit, content: @Composable ColumnScope.() -> Unit) {
    Box(modifier = Modifier.fillMaxSize().background(Color(0x99000000)), contentAlignment = Alignment.Center) {
        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF1B2631)), modifier = Modifier.fillMaxWidth().padding(16.dp)) {
            Column(modifier = Modifier.padding(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Row(horizontalArrangement = Arrangement.SpaceBetween, modifier = Modifier.fillMaxWidth()) {
                    Text(title, color = Color.White, style = MaterialTheme.typography.titleMedium)
                    TextButton(onClick = onClose) { Text("Cerrar") }
                }
                content()
            }
        }
    }
}

@Composable
private fun StorageOverlay(snapshot: Snapshot, onClose: () -> Unit) {
    OverlayCard("Almacen", onClose) {
        Text("Unidades", color = Color(0xFF9AC5FF), style = MaterialTheme.typography.labelLarge)
        if (snapshot.units.isEmpty()) Text("Sin unidades", color = Color(0xFFB7D5E8))
        snapshot.units.forEach { (name, count) -> Text("$name: $count", color = Color(0xFFE8F0F5)) }
        Text("Inventario", color = Color(0xFF9AC5FF), style = MaterialTheme.typography.labelLarge)
        if (snapshot.inventory.isEmpty()) Text("Sin objetos", color = Color(0xFFB7D5E8))
        snapshot.inventory.forEach { (name, count) -> Text("$name: $count", color = Color(0xFFE8F0F5)) }
    }
}

@Composable
private fun WorldOverlay(snapshot: Snapshot, onClose: () -> Unit) {
    OverlayCard("Mapa", onClose) {
        Text("Objetos en la isla: ${snapshot.objects.size}", color = Color(0xFFE8F0F5))
        Text("Nivel: ${snapshot.level}  XP: ${snapshot.xp}", color = Color(0xFFE8F0F5))
        Text("Misiones activas: ${snapshot.missions.size}", color = Color(0xFFE8F0F5))
        snapshot.wallet.forEach { (name, value) -> Text("$name: $value", color = Color(0xFFB7D5E8)) }
    }
}

@Composable
private fun ProfileOverlay(snapshot: Snapshot, onClose: () -> Unit) {
    OverlayCard("Perfil", onClose) {
        Text("Nivel ${snapshot.level}  XP ${snapshot.xp}", color = Color(0xFFFECB00))
        Text("Unidades: ${snapshot.units.values.sum()}", color = Color(0xFFE8F0F5))
        Text("Poblacion militar: ${snapshot.units.values.sum()}", color = Color(0xFFE8F0F5))
        snapshot.wallet.forEach { (name, value) -> Text("$name: $value", color = Color(0xFFB7D5E8)) }
    }
}

@Composable
private fun MissionOverlay(missions: List<MissionSnapshot>, localize: (String?) -> String, onTaskClick: (MissionSnapshot) -> Unit, onClaim: (MissionSnapshot) -> Unit, onClose: () -> Unit) {
    Box(modifier = Modifier.fillMaxSize().background(Color(0x99000000)), contentAlignment = Alignment.Center) {
        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF1E2E24)), modifier = Modifier.fillMaxWidth().padding(16.dp).heightIn(max = 420.dp)) {
            Column(modifier = Modifier.padding(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Row(horizontalArrangement = Arrangement.SpaceBetween, modifier = Modifier.fillMaxWidth()) {
                    Text("Misiones", color = Color.White, style = MaterialTheme.typography.titleMedium)
                    TextButton(onClick = onClose) { Text("Cerrar") }
                }
                Column(modifier = Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    missions.take(20).forEach { mission ->
                        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF26382C))) {
                            Column(modifier = Modifier.padding(6.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                                    Text(localize(mission.title), color = Color(0xFFF3F7FA), style = MaterialTheme.typography.labelMedium)
                                    Text(mission.status, color = Color(0xFF7FBCA4), style = MaterialTheme.typography.labelSmall)
                                    if (mission.status == "Completed") {
                                        Button(onClick = { onClaim(mission) }) { Text("Cobrar") }
                                    }
                                }
                                mission.tasks.take(4).forEach { task ->
                                    TextButton(onClick = { onTaskClick(mission) }) {
                                        Text(
                                            "${localize(task.description)} ${task.progress}/${task.required}${if (task.supported) "" else " (no soportada)"}",
                                            color = if (task.completed) Color(0xFF7FBCA4) else Color(0xFFE8F0F5),
                                            style = MaterialTheme.typography.labelSmall
                                        )
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun BuildOverlay(
    buildings: List<BuildingDef>,
    categories: List<BuildCategory>,
    level: Int,
    sprites: SpriteRepository,
    selected: BuildingDef?,
    query: String,
    onQuery: (String) -> Unit,
    onSelect: (BuildingDef) -> Unit,
    onClose: () -> Unit
) {
    val active = remember(categories) { mutableStateOf(categories.firstOrNull()?.id ?: "") }
    val byId = remember(buildings) { buildings.associateBy { it.id } }
    val visible = categories.firstOrNull { it.id == active.value }?.buildings?.mapNotNull { byId[it] } ?: emptyList()
    Box(modifier = Modifier.fillMaxSize().background(Color(0x77000000)), contentAlignment = Alignment.BottomCenter) {
        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF1B2631)), modifier = Modifier.fillMaxWidth().padding(8.dp)) {
            Column(modifier = Modifier.padding(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Row(horizontalArrangement = Arrangement.SpaceBetween, modifier = Modifier.fillMaxWidth()) {
                    Text("Construir", color = Color.White, style = MaterialTheme.typography.titleMedium)
                    TextButton(onClick = onClose) { Text("Cerrar") }
                }
                OutlinedTextField(
                    value = query,
                    onValueChange = onQuery,
                    label = { Text("Buscar") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
                Row(modifier = Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                    categories.forEach { category ->
                        Button(
                            onClick = { active.value = category.id },
                            colors = ButtonDefaults.buttonColors(containerColor = if (category.id == active.value) Color(0xFFC9A227) else Color(0xFF2F5D43))
                        ) { Text(category.label, style = MaterialTheme.typography.labelSmall) }
                    }
                }
                Column(modifier = Modifier.heightIn(max = 280.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    visible.filter { query.isBlank() || it.name.contains(query, ignoreCase = true) }.take(40).forEach { def ->
                        val locked = level < def.requiredLevel
                        val icon = remember(def.image) { def.image?.substringAfter(".swf/", "")?.let { sprites.image(it, "building") } }
                        Button(
                            onClick = { onSelect(def) },
                            enabled = !locked,
                            modifier = Modifier.fillMaxWidth(),
                            colors = ButtonDefaults.buttonColors(containerColor = if (selected?.id == def.id) Color(0xFFC9A227) else Color(0xFF2F5D43))
                        ) {
                            if (icon != null) Image(bitmap = icon, contentDescription = def.name, modifier = Modifier.size(24.dp))
                            Text(
                                " ${def.name}  ${def.cost.joinToString { "${it.resource}:${it.value}" }}  ${if (locked) "Nv ${def.requiredLevel}" else "${def.buildMsStatus} ${formatMs(def.buildMs)}"}",
                                style = MaterialTheme.typography.labelSmall
                            )
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun SelectedPanel(obj: WorldObject, units: List<UnitDef>, onCollect: () -> Unit, onTrain: (UnitDef) -> Unit, onCollectUnit: () -> Unit, onUpgrade: () -> Unit, onRemove: () -> Unit, onRepair: () -> Unit) {
    val trainable = units.filter { it.trainer == obj.name }
        .sortedWith(compareBy({ it.requiredLevel }, { it.tier }, { it.trainMs }))
        .take(6)
    Card(colors = CardDefaults.cardColors(containerColor = Color(0xEE2A2A2A)), modifier = Modifier.width(320.dp)) {
        Column(modifier = Modifier.padding(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Text("${obj.name} (${obj.code}) - ${obj.state} nivel ${obj.level}", color = Color.White)
            if (obj.readyInMs > 0) Text("Listo en ${formatMs(obj.readyInMs)}", color = Color(0xFFFECB00))
            if (obj.pending > 0) {
                Text("Produccion: ${obj.pending} ${obj.productionResource ?: ""}", color = Color(0xFF7FBCA4))
                Button(onClick = onCollect) { Text("Recolectar") }
            }
            if (obj.trainingUnit != null) {
                Text("Entrenando ${obj.trainingUnit}: ${formatMs(obj.trainingReadyInMs ?: 0)}", color = Color(0xFF9AC5FF))
                if ((obj.trainingReadyInMs ?: 1) == 0L) Button(onClick = onCollectUnit) { Text("Reclamar unidad") }
            } else if (trainable.isNotEmpty()) {
                Row(modifier = Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                    trainable.forEach { unit ->
                        Button(onClick = { onTrain(unit) }) {
                            Text("${unit.id}\n${unit.trainMsStatus} ${formatMs(unit.trainMs)}", style = MaterialTheme.typography.labelSmall)
                        }
                    }
                }
            }
            Button(onClick = onUpgrade) { Text("Mejorar") }
            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                if (obj.damaged || obj.repairable) Button(onClick = onRepair) { Text("Reparar") }
                if (obj.removable) Button(onClick = onRemove, colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF7A2E2E))) { Text("Remover") }
            }
        }
    }
}

@Composable
private fun AudioSettings(musicMuted: Boolean, sfxMuted: Boolean, onMusic: () -> Unit, onSfx: () -> Unit, modifier: Modifier = Modifier) {
    var open by remember { mutableStateOf(false) }
    Column(modifier = modifier, horizontalAlignment = Alignment.End, verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Button(
            onClick = { open = !open },
            shape = CircleShape,
            contentPadding = PaddingValues(4.dp),
            modifier = Modifier.size(40.dp),
            colors = ButtonDefaults.buttonColors(containerColor = Color(0xCC1B2631))
        ) { Text("⚙", style = MaterialTheme.typography.titleMedium) }
        if (open) {
            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                MuteIcon("♪", musicMuted, onMusic)
                MuteIcon(if (sfxMuted) "🔇" else "🔊", sfxMuted, onSfx)
            }
        }
    }
}

@Composable
private fun MuteIcon(glyph: String, muted: Boolean, onClick: () -> Unit) {
    Button(
        onClick = onClick,
        shape = CircleShape,
        contentPadding = PaddingValues(2.dp),
        modifier = Modifier.size(40.dp),
        colors = ButtonDefaults.buttonColors(containerColor = if (muted) Color(0xFF7A2E2E) else Color(0xFF2F5D43))
    ) { Text(glyph, style = MaterialTheme.typography.titleMedium) }
}
