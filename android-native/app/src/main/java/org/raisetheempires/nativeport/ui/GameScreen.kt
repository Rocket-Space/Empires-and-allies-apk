package org.raisetheempires.nativeport.ui

import android.content.Context
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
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
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ColorFilter
import androidx.compose.ui.graphics.ColorMatrix
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay
import org.raisetheempires.nativeport.R
import org.raisetheempires.nativeport.audio.GameAudio
import org.raisetheempires.nativeport.data.BuildingDef
import org.raisetheempires.nativeport.data.BuildCategory
import org.raisetheempires.nativeport.data.GameData
import org.raisetheempires.nativeport.data.GameEvent
import org.raisetheempires.nativeport.data.InventoryCategory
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
import org.raisetheempires.nativeport.render.IsoGeometry
import org.raisetheempires.nativeport.render.RoadJunction
import java.io.File
import java.util.Locale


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
    val roadCells = remember(island.roads) { RoadJunction.expandSegments(island.roads) }
    val flyRewards = remember { mutableStateListOf<FlyReward>() }
    var pendingFly by remember { mutableStateOf<List<FlyReward>>(emptyList()) }
    var wasActing by remember { mutableStateOf(false) }
    val flyIcons = remember(sprites) {
        mapOf(
            "xp" to sprites.image("Star_60.png"),
            "coins" to sprites.image("Coins_96.png"),
            "wood" to sprites.image("WoodStack_04_96.png"),
            "oil" to sprites.image("Oil_96.png"),
            "aluminum" to sprites.image("Aluminum_96.png"),
            "copper" to sprites.image("Copper_96.png"),
            "gold" to sprites.image("Gold_96.png"),
            "iron" to sprites.image("Iron_96.png"),
            "uranium" to sprites.image("Uranium_96.png"),
            "energy" to sprites.image("Energy_96.png")
        ).filterValues { it != null }.mapValues { it.value!! }
    }
    val initial = remember { islandRepository.loadInitialIsland() }
    val islandItems = remember { data.islandItems().associateBy { it.id } }
    val terrain = remember { data.terrain() }
    val roads = remember { data.roads() }
    val animations = remember { data.animations() }
    val animationAssets = remember { data.animationAssets() }
    val avatarSheets = remember(animationAssets, animations) {
        val sheets = mutableMapOf<String, List<androidx.compose.ui.graphics.ImageBitmap>>()
        for (dir in listOf("N", "NE", "E", "SE", "S", "SW", "W", "NW")) {
            for (kind in listOf("Idle", "Move")) {
                val sheetName = "AvatarBill_${kind}_$dir"
                val asset = animationAssets[sheetName]
                val definition = animations[sheetName]
                if (asset != null && definition != null) {
                    sheets[sheetName] = sprites.frames(
                        "animations", asset.files,
                        definition.frameWidth.toInt(), definition.frameHeight.toInt()
                    ).take(definition.numFrames)
                }
            }
        }
        sheets
    }
    val sceneBuilder = remember { IslandSceneBuilder(sprites, terrain, roads, animations, animationAssets, islandItems) }
    val buildings = remember { data.buildings() }
    val categories = remember { data.buildCategories() }
    val inventoryCategories = remember { data.inventoryCategories() }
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
    var showSkipConfirm by remember { mutableStateOf(false) }
    var showMissions by remember { mutableStateOf(false) }
    var showBuild by remember { mutableStateOf(false) }
    var showStorage by remember { mutableStateOf(false) }
    var showWorld by remember { mutableStateOf(false) }
    var moveMode by remember { mutableStateOf(false) }
    var placement by remember { mutableStateOf<PlacementOverlay?>(null) }
    var musicMuted by remember { mutableStateOf(audio.musicMuted) }
    var sfxMuted by remember { mutableStateOf(audio.sfxMuted) }
    val removedFile = remember { File(context.filesDir, "removed-objects.txt") }
    var removedKeys by remember {
        mutableStateOf(runCatching { removedFile.readLines().map { it.trim() }.filter { it.isNotEmpty() }.toSet() }.getOrDefault(emptySet()))
    }
    val merged = remember(snapshot.objects, removedKeys) { mergeIslandObjects(initial, snapshot.objects, removedKeys) }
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
        refresh()
    }

    LaunchedEffect(Unit) {
        audio.playMainTheme()
        if (data.snapshot(engine.snapshot()).objects.isEmpty()) {
            engine.seedIsland(data.read("initial-island.json"))
        }
        applyResult(engine.sync(System.currentTimeMillis()))
        var ticks = 0
        while (true) {
            delay(1000)
            applyResult(engine.sync(System.currentTimeMillis()))
            val nowPrune = System.currentTimeMillis()
            flyRewards.removeAll { reward ->
                val start = if (reward.collectedAt > 0) reward.collectedAt else reward.bornAt + 4000L
                nowPrune - start > 500L
            }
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
        val avatarSheetName = if (snapshot.avatar.moving) "AvatarBill_Move_${snapshot.avatar.dir}" else "AvatarBill_Idle_${snapshot.avatar.dir}"
        val avatarFrames = avatarSheets[avatarSheetName].orEmpty()
        val avatarRoot = animations[avatarSheetName]?.let { IsoGeometry.parsePair(it.root) } ?: (49f to 89f)
        val avatarLabel = when (snapshot.avatar.actionKind) {
            "remove" -> stringResource(R.string.clearing_word)
            "collect" -> stringResource(R.string.collecting_word)
            "step" -> when (snapshot.avatar.phase) {
                0 -> stringResource(R.string.clearing_word)
                1 -> stringResource(R.string.pouring_word)
                else -> stringResource(R.string.finishing_word)
            }
            else -> ""
        }
        LaunchedEffect(snapshot.avatar.acting, snapshot.avatar.actionKind) {
            val nowActing = snapshot.avatar.acting
            if (wasActing && !nowActing && pendingFly.isNotEmpty()) {
                val born = System.currentTimeMillis()
                flyRewards.addAll(pendingFly.map { it.copy(bornAt = born) })
                pendingFly = emptyList()
            }
            wasActing = nowActing
        }
        IsometricMap(
            scene = scene,
            camera = terrain.camera,
            selectedUid = selectedUid,
            modifier = Modifier.fillMaxSize(),
            placement = placement,
            unlockedExpansions = snapshot.expansions.toSet(),
            avatarFrames = avatarFrames,
            avatarRootX = avatarRoot.first,
            avatarRootY = avatarRoot.second,
            avatarX = snapshot.avatar.x,
            avatarY = snapshot.avatar.y,
            avatarProgress = if (snapshot.avatar.acting) snapshot.avatar.progress else -1f,
            avatarTargetX = snapshot.avatar.targetX,
            avatarTargetY = snapshot.avatar.targetY,
            avatarActionLabel = avatarLabel,
            flyRewards = flyRewards,
            flyIcons = flyIcons,
            onFlyTap = { id ->
                val index = flyRewards.indexOfFirst { it.id == id }
                if (index >= 0 && flyRewards[index].collectedAt == 0L) {
                    flyRewards[index] = flyRewards[index].copy(collectedAt = System.currentTimeMillis())
                }
            },
            onCellTap = { x, y ->
                val def = buildDef
                if (moveMode && selected != null) {
                    applyResult(engine.move(selected.uid, x, y))
                    moveMode = false
                } else if (def != null) {
                    val events = data.events(engine.preview(def.id, x, y))
                    val preview = events.firstOrNull { it.type == "placement_preview" }
                    placement = PlacementOverlay(
                        cells = preview?.cells?.map { cell -> if ((cell.x to cell.y) in roadCells) cell.copy(valid = false) else cell } ?: emptyList(),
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
                    energy = snapshot.wallet["energy"] ?: 0,
                    avatarBusy = snapshot.avatar.moving || snapshot.avatar.acting,
                    onAdvanceStep = {
                        pendingFly = listOf(FlyReward(System.nanoTime(), "xp", 1, obj.x, obj.y, 0))
                        applyResult(engine.avatarAction(obj.uid, "step"))
                    },
                    onCollect = {
                        pendingFly = listOfNotNull(
                            FlyReward(System.nanoTime(), "xp", 1, obj.x, obj.y, 0),
                            obj.productionResource?.let { FlyReward(System.nanoTime() + 1, it, obj.pending, obj.x, obj.y, 0) }
                        )
                        applyResult(engine.avatarAction(obj.uid, "collect"))
                    },
                    onTrain = { unit ->
                        applyResult(engine.train(obj.uid, unit.id))
                        applyResult(engine.tutorialEvent("contract_market_buy_click", unit.id))
                    },
                    onCollectUnit = { applyResult(engine.collectUnit(obj.uid)) },
                    onUpgrade = { applyResult(engine.upgrade(obj.uid)) },
                    onRemove = {
                        removedKeys = removedKeys + "${obj.defId}@${obj.x},${obj.y}"
                        runCatching { removedFile.writeText(removedKeys.joinToString("\n")) }
                        val def = buildings.firstOrNull { it.id == obj.defId }
                        val xpAmount = def?.producesXp ?: 0
                        val woodAmount = def?.producesWood ?: 0
                        val oilAmount = def?.producesOil ?: 0
                        val rareAmount = def?.producesRare ?: 0
                        pendingFly = listOfNotNull(
                            if (xpAmount > 0) FlyReward(System.nanoTime(), "xp", xpAmount, obj.x, obj.y, 0) else null,
                            if (woodAmount > 0) FlyReward(System.nanoTime() + 1, "wood", woodAmount, obj.x, obj.y, 0) else null,
                            if (oilAmount > 0) FlyReward(System.nanoTime() + 2, "oil", oilAmount, obj.x, obj.y, 0) else null,
                            if (rareAmount > 0) FlyReward(System.nanoTime() + 3, "aluminum", rareAmount, obj.x, obj.y, 0) else null
                        )
                        applyResult(engine.avatarAction(obj.uid, "remove"))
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
            onBuild = { showBuild = true },
            onStorage = { showStorage = true },
            onMove = {
                if (selected != null) {
                    moveMode = true
                }
            },
            onUnknown = {},
            onGlobe = { showWorld = true }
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
                onSelect = { def ->
                    buildDef = def
                    showBuild = false
                    applyResult(engine.tutorialEvent("store_click", def.code))
                },
                onClose = { showBuild = false }
            )
        }

        if (showStorage) {
            InventoryOverlay(
                snapshot, sprites, units, buildings, inventoryCategories,
                onSelectItem = { def -> buildDef = def; showStorage = false },
                onClose = { showStorage = false }
            )
        }

        if (showWorld) {
            WorldOverlay(snapshot, onClose = { showWorld = false })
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
                }, enabled = placement?.cells?.all { it.valid } == true) { Text(stringResource(R.string.build_here)) }
                TextButton(onClick = { placement = null; buildDef = null }) { Text(stringResource(R.string.cancel)) }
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
            title = { Text(stringResource(R.string.skip_tutorial_title)) },
            text = { Text(stringResource(R.string.skip_tutorial_body)) },
            confirmButton = {
                TextButton(onClick = {
                    showSkipConfirm = false
                    applyResult(engine.skipTutorial())
                }) { Text(stringResource(R.string.skip)) }
            },
            dismissButton = { TextButton(onClick = { showSkipConfirm = false }) { Text(stringResource(R.string.cancel)) } }
        )
    }
}

@Composable
private fun ResourceBar(snapshot: Snapshot, sprites: SpriteRepository) {
    Row(modifier = Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        ResourcePill(sprites, "Coins_96.png", snapshot.wallet["coins"] ?: 0, Color(0xFFFECB00))
        ResourcePill(sprites, "WoodStack_04_96.png", snapshot.wallet["wood"] ?: 0, Color(0xFFB56246))
        ResourcePill(sprites, "Oil_96.png", snapshot.wallet["oil"] ?: 0, Color(0xFFC9BFCE))
        ResourcePill(sprites, "Aluminum_96.png", snapshot.wallet["aluminum"] ?: 0, Color(0xFFD8DEE6))
        ResourcePill(sprites, "Copper_96.png", snapshot.wallet["copper"] ?: 0, Color(0xFFDE8A5A))
        ResourcePill(sprites, "Gold_96.png", snapshot.wallet["gold"] ?: 0, Color(0xFFFFD24A))
        ResourcePill(sprites, "Iron_96.png", snapshot.wallet["iron"] ?: 0, Color(0xFFB9C4CC))
        ResourcePill(sprites, "Uranium_96.png", snapshot.wallet["uranium"] ?: 0, Color(0xFF9BE15D))
        Column {
            ResourcePill(sprites, "Energy_96.png", snapshot.wallet["energy"] ?: 0, Color(0xFF7FBCA4))
            if (snapshot.energyReadyInMs > 0) {
                Text(
                    stringResource(R.string.more_in, formatMs(snapshot.energyReadyInMs)),
                    color = Color(0xFF7FBCA4),
                    style = MaterialTheme.typography.labelSmall
                )
            }
        }
        ResourcePill(sprites, "Star_60.png", snapshot.level, Color(0xFF9AC5FF))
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
    val scarlett = remember { sprites.asset("recursos", listOf("scarlett_right.png")) }
    val message = if (tutorial.text.isNotEmpty()) localize(tutorial.text) else tutorial.pausedReason.orEmpty()
    if (scarlett == null) {
        Card(colors = CardDefaults.cardColors(containerColor = Color(0xEE233C4A))) {
            Column(modifier = Modifier.padding(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("Scarlett", color = Color(0xFFFFC0A0), style = MaterialTheme.typography.labelLarge)
                Text(message, color = Color.White, style = MaterialTheme.typography.bodySmall)
                TutorialActions(tutorial, onEvent, onSkip)
            }
        }
        return
    }
    Row(modifier = Modifier.fillMaxWidth(), verticalAlignment = Alignment.Top) {
        Image(
            bitmap = scarlett,
            contentDescription = "Scarlett",
            modifier = Modifier.width(77.dp).height(104.dp)
        )
        Column(modifier = Modifier.weight(1f).padding(start = 2.dp, top = 6.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Box(
                modifier = Modifier
                    .background(Color(0xFFF7F0DA), RoundedCornerShape(10.dp))
                    .padding(8.dp)
            ) {
                Text(message, color = Color(0xFF3B2A1A), style = MaterialTheme.typography.labelSmall)
            }
            TutorialActions(tutorial, onEvent, onSkip)
        }
    }
}

@Composable
private fun TutorialActions(tutorial: TutorialSnapshot, onEvent: (String) -> Unit, onSkip: () -> Unit) {
    Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
        if (tutorial.waiting.any { it == "episode_continue" || it == "speech_popup_continue" }) {
            Button(onClick = { onEvent(if ("episode_continue" in tutorial.waiting) "episode_continue" else "speech_popup_continue") }) { Text(stringResource(R.string.continue_button)) }
        }
        if (tutorial.waiting.any { it == "task_click" }) {
            Button(onClick = { onEvent("task_click") }) { Text(stringResource(R.string.view_mission)) }
        }
        TextButton(onClick = onSkip) { Text(stringResource(R.string.skip), color = Color(0xFF3B2A1A)) }
    }
}

@Composable
private fun ClassicBottomBar(
    sprites: SpriteRepository,
    onPrevious: () -> Unit,
    onNext: () -> Unit,
    onBuild: () -> Unit,
    onStorage: () -> Unit,
    onMove: () -> Unit,
    onUnknown: () -> Unit,
    onGlobe: () -> Unit,
    modifier: Modifier = Modifier
) {
    val bar = remember { sprites.asset("recursos", listOf("bottom_bar.png")) } ?: return
    val icons = remember {
        listOf("prev", "next", "build", "storage", "move", "unknown", "globe")
            .associateWith { name -> sprites.asset("recursos", listOf("icon_$name.png")) }
    }
    BoxWithConstraints(modifier = modifier.fillMaxWidth()) {
        val containerWidth = maxWidth
        val barHeight = containerWidth * (320f / 1344f) * 0.60f
        Box(modifier = Modifier.fillMaxWidth().height(barHeight)) {
            Image(bitmap = bar, contentDescription = null, modifier = Modifier.fillMaxSize(), contentScale = ContentScale.FillBounds)
            val slotY = 0.703f
            val coin = barHeight * 0.30f
            val square = barHeight * 0.19f
            BarIcon(icons["prev"], 0.056f, slotY, square, containerWidth, barHeight, onPrevious)
            BarIcon(icons["next"], 0.733f, slotY, square, containerWidth, barHeight, onNext)
            BarIcon(icons["globe"], 0.906f, 0.681f, barHeight * 0.59f, containerWidth, barHeight, onGlobe)
            BarIcon(icons["storage"], 0.852f, 0.303f, coin, containerWidth, barHeight, onStorage)
            BarIcon(icons["move"], 0.908f, 0.253f, coin, containerWidth, barHeight, onMove)
            BarIcon(icons["unknown"], 0.952f, 0.325f, barHeight * 0.23f, containerWidth, barHeight, onUnknown)
            BarIcon(icons["build"], 0.811f, 0.563f, coin, containerWidth, barHeight, onBuild)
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
        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF1B2631)), modifier = Modifier.fillMaxSize()) {
            Column(modifier = Modifier.padding(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Row(horizontalArrangement = Arrangement.SpaceBetween, modifier = Modifier.fillMaxWidth()) {
                    Text(title, color = Color.White, style = MaterialTheme.typography.titleMedium)
                    TextButton(onClick = onClose) { Text(stringResource(R.string.close)) }
                }
                content()
            }
        }
    }
}

@Composable
private fun inventoryTabLabel(category: InventoryCategory): String {
    if (Locale.getDefault().language != "es") return category.label
    return when (category.id) {
        "land" -> stringResource(R.string.inventory_land)
        "navy" -> stringResource(R.string.inventory_sea)
        "air" -> stringResource(R.string.inventory_air)
        "buildings" -> stringResource(R.string.inventory_buildings)
        "decorations" -> stringResource(R.string.cat_decorations)
        "power-ups" -> stringResource(R.string.cat_powerups)
        "parts" -> stringResource(R.string.inventory_parts)
        "energy" -> stringResource(R.string.inventory_energy)
        "expansions" -> stringResource(R.string.inventory_expansions)
        else -> category.label
    }
}

@Composable
private fun InventoryOverlay(snapshot: Snapshot, sprites: SpriteRepository, units: List<UnitDef>, buildings: List<BuildingDef>, categories: List<InventoryCategory>, onSelectItem: (BuildingDef) -> Unit, onClose: () -> Unit) {
    val byId = remember(buildings) { buildings.associateBy { it.id } }
    fun unitMatches(category: InventoryCategory, unit: UnitDef): Boolean = category.types.any { type ->
        val tokens = unit.unitType.split(",").map { it.trim() }
        val subtypeMatch = type.name == "Buildable" && unit.kind in type.subtypes
        val ignored = type.ignoreUnitTypes.isNotBlank() && tokens.contains(type.ignoreUnitTypes)
        val unitTypeMatch = type.unitTypes.isNotBlank() && tokens.contains(type.unitTypes)
        (subtypeMatch && !ignored) || unitTypeMatch
    }
    fun itemMatches(category: InventoryCategory, def: BuildingDef): Boolean = category.types.any { type ->
        if (type.subtypes.isEmpty()) type.name == def.storeType else type.name == def.storeType && def.subtype in type.subtypes
    }
    val unitCandidates = remember(categories, units, snapshot) {
        categories.associate { category ->
            category.id to units.filter { unit ->
                unitMatches(category, unit) && ((snapshot.units[unit.id] ?: 0) > 0 || snapshot.objects.any { it.defId == unit.id })
            }
        }
    }
    val itemCandidates = remember(categories, buildings, snapshot) {
        val owned = snapshot.inventory.mapNotNull { (code, count) -> byId[code]?.let { it to count } }
        categories.associate { category -> category.id to owned.filter { itemMatches(category, it.first) } }
    }
    var tab by remember { mutableStateOf<String?>(null) }
    val effectiveTab = tab ?: categories.firstOrNull {
        unitCandidates[it.id]?.isNotEmpty() == true || itemCandidates[it.id]?.isNotEmpty() == true
    }?.id ?: categories.firstOrNull()?.id ?: ""
    Box(modifier = Modifier.fillMaxSize().background(Color(0xB31A0F08))) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(6.dp)
                .background(Color(0xFF7C4A1E), RoundedCornerShape(10.dp))
                .border(3.dp, Color(0xFFF2C96B), RoundedCornerShape(10.dp))
                .padding(8.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(Brush.verticalGradient(listOf(Color(0xFFFBEEC2), Color(0xFFF0C978))), RoundedCornerShape(8.dp))
                    .padding(vertical = 6.dp),
                contentAlignment = Alignment.Center
            ) {
                Text(
                    stringResource(R.string.inventory),
                    color = Color(0xFF7A4A21),
                    style = MaterialTheme.typography.titleLarge.copy(fontWeight = FontWeight.Bold, fontStyle = FontStyle.Italic)
                )
                Box(
                    modifier = Modifier
                        .align(Alignment.CenterEnd)
                        .padding(end = 8.dp)
                        .size(30.dp)
                        .background(Color(0xFFC0392B), RoundedCornerShape(6.dp))
                        .clickable(onClick = onClose),
                    contentAlignment = Alignment.Center
                ) {
                    Text("×", color = Color.White, style = MaterialTheme.typography.titleLarge.copy(fontWeight = FontWeight.Bold))
                }
            }
            Row(modifier = Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                categories.forEach { category ->
                    val id = category.id
                    val iconSymbol = category.icon
                    val label = inventoryTabLabel(category)
                    val tabSelected = effectiveTab == id
                    val tabIcon = remember(iconSymbol) { iconSymbol?.let { sprites.image(it) } }
                    Column(
                        modifier = Modifier
                            .width(56.dp)
                            .background(if (tabSelected) Color(0xFFF7E3B0) else Color.Transparent, RoundedCornerShape(8.dp))
                            .clickable { tab = id }
                            .padding(vertical = 4.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(2.dp)
                    ) {
                        if (tabIcon != null) {
                            Image(bitmap = tabIcon, contentDescription = label, modifier = Modifier.size(30.dp))
                        } else {
                            Text(
                                label.take(1),
                                color = if (tabSelected) Color(0xFF5A3410) else Color(0xFFF3DCA8),
                                style = MaterialTheme.typography.titleMedium.copy(fontWeight = FontWeight.Bold),
                                modifier = Modifier.size(30.dp),
                                textAlign = TextAlign.Center
                            )
                        }
                        Text(
                            label,
                            color = if (tabSelected) Color(0xFF5A3410) else Color(0xFFF3DCA8),
                            style = MaterialTheme.typography.labelSmall.copy(fontWeight = if (tabSelected) FontWeight.Bold else FontWeight.Normal),
                            maxLines = 1
                        )
                    }
                }
            }
            Box(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxWidth()
                    .background(Color(0xFF4E3016), RoundedCornerShape(8.dp))
                    .border(2.dp, Color(0xFF2E1B0C), RoundedCornerShape(8.dp))
            ) {
                val ownedUnits = unitCandidates[effectiveTab].orEmpty()
                val ownedItems = itemCandidates[effectiveTab].orEmpty()
                if (ownedUnits.isEmpty() && ownedItems.isEmpty()) {
                    Text(
                        stringResource(R.string.no_items),
                        color = Color(0xFFFBEEC2),
                        style = MaterialTheme.typography.bodyMedium,
                        modifier = Modifier.align(Alignment.Center)
                    )
                } else {
                    LazyVerticalGrid(
                        columns = GridCells.Adaptive(118.dp),
                        contentPadding = PaddingValues(6.dp),
                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                        verticalArrangement = Arrangement.spacedBy(6.dp),
                        modifier = Modifier.fillMaxSize()
                    ) {
                        items(ownedUnits, key = { "u:" + it.id }) { unit ->
                            val stored = snapshot.units[unit.id] ?: 0
                            val deployed = snapshot.objects.count { it.defId == unit.id }
                            InventoryUnitCard(
                                unit = unit, stored = stored, deployed = deployed, sprites = sprites,
                                onClick = byId[unit.id]?.let { def -> { onSelectItem(def) } }
                            )
                        }
                        items(ownedItems, key = { "i:" + it.first.id }) { (def, count) ->
                            val icon = remember(def.image) { spriteSymbol(def.image)?.let { sprites.image(it, "building") } }
                            val footerRes = when {
                                def.subtype == "consumable" -> R.string.use_in_combat
                                def.subtype == "expansion" -> R.string.use_for_expansions
                                def.subtype == "gpvpslottoken" -> R.string.use_for_global_pvp
                                def.subtype == "unitpart" -> R.string.use_in_research
                                def.subtype == "buildingpart" || def.subtype == "supportbuildingpart" -> R.string.use_in_construction
                                def.subtype == "defensepart" -> R.string.use_in_defense
                                def.subtype == "poweruppart" -> R.string.use_in_powerup_factory
                                def.subtype == "villaintoken" -> R.string.use_in_mastery
                                def.subtype == "mechpart" || def.storeType == "mechpart" -> R.string.use_mech_parts
                                def.subtype == "questpart" || def.subtype == "dronepart" || def.subtype == "FarmCampPart" || def.subtype == "volcanoPowerPart" || def.subtype == "AmityLighthousePart" || def.subtype == "VRTrainingSimulatorPart" || def.subtype == "ElementZRegeneratorPart" -> 0
                                else -> R.string.select_button
                            }
                            InventoryCard(
                                title = def.displayName.ifBlank { def.name },
                                subtitle = "×$count",
                                footer = if (footerRes != 0) stringResource(footerRes) else null,
                                icon = icon,
                                onClick = if (footerRes == R.string.select_button) { { onSelectItem(def) } } else null
                            )
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun InventoryUnitCard(unit: UnitDef, stored: Long, deployed: Int, sprites: SpriteRepository, onClick: (() -> Unit)? = null) {
    val icon = remember(unit.image) { spriteSymbol(unit.image)?.let { sprites.image(it, "unit") } }
    InventoryCard(
        title = unit.displayName.ifBlank { unit.id },
        subtitle = stringResource(R.string.strength_line, unit.strength),
        footer = if (stored == 0L && deployed > 0) {
            stringResource(R.string.all_deployed)
        } else {
            "${stringResource(R.string.in_storage, stored)} · ${stringResource(R.string.deployed, deployed)}"
        },
        icon = icon,
        onClick = onClick
    )
}

@Composable
private fun InventoryCard(title: String, subtitle: String, footer: String?, icon: androidx.compose.ui.graphics.ImageBitmap?, onClick: (() -> Unit)? = null) {
    Column(
        modifier = Modifier
            .background(Color(0xFFFEF8E7), RoundedCornerShape(8.dp))
            .border(2.dp, Color(0xFF8A5A2B), RoundedCornerShape(8.dp))
            .clickable(enabled = onClick != null) { onClick?.invoke() }
            .padding(4.dp),
        verticalArrangement = Arrangement.spacedBy(2.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Text(
            title,
            color = Color(0xFF4A2E18),
            style = MaterialTheme.typography.labelSmall.copy(fontWeight = FontWeight.Bold),
            textAlign = TextAlign.Center,
            maxLines = 2,
            modifier = Modifier.fillMaxWidth().height(28.dp)
        )
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(48.dp)
                .background(Color(0xFFFFFDF4), RoundedCornerShape(6.dp)),
            contentAlignment = Alignment.Center
        ) {
            if (icon != null) {
                Image(
                    bitmap = icon,
                    contentDescription = title,
                    modifier = Modifier.size(56.dp),
                    contentScale = ContentScale.Fit
                )
            } else {
                Text(
                    title.firstOrNull()?.toString() ?: "?",
                    color = Color(0xFF8A6A3A),
                    style = MaterialTheme.typography.headlineMedium.copy(fontWeight = FontWeight.Bold)
                )
            }
        }
        Text(
            subtitle,
            color = Color(0xFF4A2E18),
            style = MaterialTheme.typography.labelSmall,
            maxLines = 1,
            modifier = Modifier.height(16.dp)
        )
        if (footer != null) {
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(25.dp)
                    .background(Color(0xFF7C4A1E), RoundedCornerShape(6.dp)),
                contentAlignment = Alignment.Center
            ) {
                Text(
                    footer,
                    color = Color(0xFFFBEEC2),
                    style = MaterialTheme.typography.labelSmall.copy(fontWeight = FontWeight.Bold),
                    maxLines = 1
                )
            }
        }
    }
}

@Composable
private fun WorldOverlay(snapshot: Snapshot, onClose: () -> Unit) {
    OverlayCard(stringResource(R.string.map_title), onClose) {
        Text(stringResource(R.string.objects_on_island, snapshot.objects.size), color = Color(0xFFE8F0F5))
        Text(stringResource(R.string.level_xp, snapshot.level, snapshot.xp), color = Color(0xFFE8F0F5))
        Text(stringResource(R.string.active_missions, snapshot.missions.size), color = Color(0xFFE8F0F5))
        snapshot.wallet.forEach { (name, value) -> Text("$name: $value", color = Color(0xFFB7D5E8)) }
    }
}

@Composable
private fun MissionOverlay(missions: List<MissionSnapshot>, localize: (String?) -> String, onTaskClick: (MissionSnapshot) -> Unit, onClaim: (MissionSnapshot) -> Unit, onClose: () -> Unit) {
    Box(modifier = Modifier.fillMaxSize().background(Color(0x99000000)), contentAlignment = Alignment.Center) {
        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF1E2E24)), modifier = Modifier.fillMaxWidth().padding(16.dp).heightIn(max = 420.dp)) {
            Column(modifier = Modifier.padding(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Row(horizontalArrangement = Arrangement.SpaceBetween, modifier = Modifier.fillMaxWidth()) {
                    Text(stringResource(R.string.missions), color = Color.White, style = MaterialTheme.typography.titleMedium)
                    TextButton(onClick = onClose) { Text(stringResource(R.string.close)) }
                }
                Column(modifier = Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    missions.take(20).forEach { mission ->
                        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF26382C))) {
                            Column(modifier = Modifier.padding(6.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                                    Text(localize(mission.title), color = Color(0xFFF3F7FA), style = MaterialTheme.typography.labelMedium)
                                    Text(mission.status, color = Color(0xFF7FBCA4), style = MaterialTheme.typography.labelSmall)
                                    if (mission.status == "Completed") {
                                        Button(onClick = { onClaim(mission) }) { Text(stringResource(R.string.claim)) }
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
    onSelect: (BuildingDef) -> Unit,
    onClose: () -> Unit
) {
    val active = remember(categories) { mutableStateOf(categories.firstOrNull()?.id ?: "") }
    val byId = remember(buildings) { buildings.associateBy { it.id } }
    val visible = categories.firstOrNull { it.id == active.value }?.buildings?.mapNotNull { byId[it] } ?: emptyList()
    val filtered = visible
    Box(modifier = Modifier.fillMaxSize().background(Color(0xB31A0F08))) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(6.dp)
                .background(Color(0xFF7C4A1E), RoundedCornerShape(10.dp))
                .border(3.dp, Color(0xFFF2C96B), RoundedCornerShape(10.dp))
                .padding(8.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp)
        ) {
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(Brush.verticalGradient(listOf(Color(0xFFFBEEC2), Color(0xFFF0C978))), RoundedCornerShape(8.dp))
                    .padding(vertical = 6.dp),
                contentAlignment = Alignment.Center
            ) {
                Box(
                    modifier = Modifier
                        .align(Alignment.TopStart)
                        .padding(start = 6.dp, top = 2.dp)
                        .size(7.dp)
                        .background(Color(0xFF8A6A3A), CircleShape)
                )
                Box(
                    modifier = Modifier
                        .align(Alignment.BottomStart)
                        .padding(start = 6.dp, bottom = 2.dp)
                        .size(7.dp)
                        .background(Color(0xFF8A6A3A), CircleShape)
                )
                Text(
                    stringResource(R.string.build_title),
                    color = Color(0xFF7A4A21),
                    style = MaterialTheme.typography.titleLarge.copy(fontWeight = FontWeight.Bold, fontStyle = FontStyle.Italic)
                )
                Box(
                    modifier = Modifier
                        .align(Alignment.CenterEnd)
                        .padding(end = 8.dp)
                        .size(36.dp)
                        .background(Color(0xFFC0392B), RoundedCornerShape(6.dp))
                        .clickable(onClick = onClose),
                    contentAlignment = Alignment.Center
                ) {
                    Text("×", color = Color.White, style = MaterialTheme.typography.titleLarge.copy(fontWeight = FontWeight.Bold))
                }
            }
            Row(modifier = Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                categories.forEach { category ->
                    val tabSelected = category.id == active.value
                    val tabIcon = remember(category.id, category.icon) {
                        sprites.image(category.icon ?: if (category.id == "new") "GoldStar_42.png" else null)
                    }
                    Column(
                        modifier = Modifier
                            .width(56.dp)
                            .background(if (tabSelected) Color(0xFFF7E3B0) else Color.Transparent, RoundedCornerShape(8.dp))
                            .clickable { active.value = category.id }
                            .padding(vertical = 4.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(2.dp)
                    ) {
                        if (tabIcon != null) {
                            Image(bitmap = tabIcon, contentDescription = buildCategoryLabel(category), modifier = Modifier.size(30.dp))
                        } else {
                            Text(
                                buildCategoryLabel(category).take(1),
                                color = if (tabSelected) Color(0xFF5A3410) else Color(0xFFF3DCA8),
                                style = MaterialTheme.typography.titleMedium.copy(fontWeight = FontWeight.Bold),
                                modifier = Modifier.size(30.dp),
                                textAlign = TextAlign.Center
                            )
                        }
                        Text(
                            buildCategoryLabel(category),
                            color = if (tabSelected) Color(0xFF5A3410) else Color(0xFFF3DCA8),
                            style = MaterialTheme.typography.labelSmall.copy(fontWeight = if (tabSelected) FontWeight.Bold else FontWeight.Normal),
                            maxLines = 1
                        )
                    }
                }
            }
            Box(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxWidth()
                    .background(Color(0xFF4E3016), RoundedCornerShape(8.dp))
                    .border(2.dp, Color(0xFF2E1B0C), RoundedCornerShape(8.dp))
            ) {
                if (filtered.isEmpty()) {
                    Text(
                        stringResource(R.string.no_build_items),
                        color = Color(0xFFFBEEC2),
                        style = MaterialTheme.typography.bodyMedium,
                        modifier = Modifier.align(Alignment.Center)
                    )
                } else {
                    LazyVerticalGrid(
                        columns = GridCells.Adaptive(118.dp),
                        contentPadding = PaddingValues(6.dp),
                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                        verticalArrangement = Arrangement.spacedBy(6.dp),
                        modifier = Modifier.fillMaxSize()
                    ) {
                        items(filtered, key = { it.id }) { def ->
                            BuildCard(
                                def = def,
                                sprites = sprites,
                                level = level,
                                selected = selected?.id == def.id,
                                onSelect = onSelect
                            )
                        }
                    }
                }
            }
        }
    }
}

private fun spriteSymbol(image: String?): String? {
    if (image.isNullOrBlank()) return null
    return if (image.contains(".swf/")) image.substringAfter(".swf/") else image.substringAfterLast("/")
}

private fun costIconSymbol(resource: String): String? = when (resource) {
    "coins" -> "Coins_96.png"
    "wood" -> "WoodStack_04_96.png"
    "oil" -> "Oil_96.png"
    "energy" -> "Energy_96.png"
    "aluminum" -> "Aluminum_96.png"
    "copper" -> "Copper_96.png"
    "gold" -> "Gold_96.png"
    "iron" -> "Iron_96.png"
    "uranium" -> "Uranium_96.png"
    "cash" -> "EmpirePoints_60.png"
    else -> null
}

@Composable
private fun buildCategoryLabel(category: BuildCategory): String = when (category.id) {
    "new" -> stringResource(R.string.cat_new)
    "houses" -> stringResource(R.string.cat_houses)
    "military" -> stringResource(R.string.cat_military)
    "industry" -> stringResource(R.string.cat_industry)
    "government" -> stringResource(R.string.cat_government)
    "units" -> stringResource(R.string.units)
    "resources" -> stringResource(R.string.cat_resources)
    "power-ups" -> stringResource(R.string.cat_powerups)
    "decorations" -> stringResource(R.string.cat_decorations)
    "expansions" -> stringResource(R.string.cat_expansions)
    else -> category.label
}

@Composable
private fun BuildCard(def: BuildingDef, sprites: SpriteRepository, level: Int, selected: Boolean, onSelect: (BuildingDef) -> Unit) {
    val cash = def.otherCost["cash"] ?: 0L
    val levelLocked = level < def.requiredLevel
    val populationLocked = def.requiredWorkers > 0
    val locked = levelLocked || populationLocked
    val requirement = when {
        levelLocked -> stringResource(R.string.level_requirement, def.requiredLevel)
        populationLocked -> stringResource(R.string.population_requirement, def.requiredWorkers)
        else -> ""
    }
    val icon = remember(def.image) { spriteSymbol(def.image)?.let { sprites.image(it, "building") } }
    val badge = remember("EmpirePoints_60.png") { sprites.image("EmpirePoints_60.png") }
    val desaturated = remember { ColorMatrix().apply { setToSaturation(0f) } }
    val title = def.displayName.ifBlank { def.name }
    Column(
        modifier = Modifier
            .background(if (locked) Color(0xFFD9D2C0) else Color(0xFFFEF8E7), RoundedCornerShape(8.dp))
            .border(if (selected) 3.dp else 2.dp, if (selected) Color(0xFFF7B500) else Color(0xFF8A5A2B), RoundedCornerShape(8.dp))
            .padding(4.dp),
        verticalArrangement = Arrangement.spacedBy(2.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Text(
            title,
            color = Color(0xFF4A2E18),
            style = MaterialTheme.typography.labelSmall.copy(fontWeight = FontWeight.Bold),
            textAlign = TextAlign.Center,
            maxLines = 2,
            modifier = Modifier.fillMaxWidth().height(28.dp)
        )
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(48.dp)
                .background(if (locked) Color(0xFFCFC8B4) else Color(0xFFFFFDF4), RoundedCornerShape(6.dp)),
            contentAlignment = Alignment.Center
        ) {
            if (icon != null) {
                Image(
                    bitmap = icon,
                    contentDescription = title,
                    modifier = Modifier.size(56.dp),
                    contentScale = ContentScale.Fit,
                    colorFilter = if (locked) ColorFilter.colorMatrix(desaturated) else null,
                    alpha = if (locked) 0.65f else 1f
                )
            } else {
                Text(
                    title.firstOrNull()?.toString() ?: "?",
                    color = Color(0xFF8A6A3A),
                    style = MaterialTheme.typography.headlineMedium.copy(fontWeight = FontWeight.Bold)
                )
            }
        }
        Row(
            modifier = Modifier.fillMaxWidth().height(16.dp),
            horizontalArrangement = Arrangement.Center,
            verticalAlignment = Alignment.CenterVertically
        ) {
            if (!locked) {
                def.cost.filter { it.value > 0 }.forEach { amount ->
                    val symbol = costIconSymbol(amount.resource)
                    if (symbol != null) {
                        val costIcon = remember(symbol) { sprites.image(symbol) }
                        if (costIcon != null) {
                            Image(bitmap = costIcon, contentDescription = amount.resource, modifier = Modifier.size(13.dp))
                            Text(" ${amount.value}", color = Color(0xFF4A2E18), style = MaterialTheme.typography.labelSmall)
                        } else {
                            Text("${amount.resource} ${amount.value}", color = Color(0xFF4A2E18), style = MaterialTheme.typography.labelSmall)
                        }
                    } else {
                        Text("${amount.resource} ${amount.value}", color = Color(0xFF4A2E18), style = MaterialTheme.typography.labelSmall)
                    }
                }
                if (def.cost.none { it.value > 0 } && cash == 0L) {
                    Text("—", color = Color(0xFF8A6A3A), style = MaterialTheme.typography.labelSmall)
                }
            }
        }
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(25.dp)
                .background(
                    if (locked) Color(0xFF9A8B74) else if (cash > 0L) Color(0xFF7CB342) else Color(0xFFF7B500),
                    RoundedCornerShape(6.dp)
                )
                .clickable(enabled = !locked) { onSelect(def) },
            contentAlignment = Alignment.Center
        ) {
            if (locked) {
                Text(
                    requirement,
                    color = Color(0xFF4A3A28),
                    style = MaterialTheme.typography.labelSmall.copy(fontWeight = FontWeight.Bold, fontStyle = FontStyle.Italic)
                )
            } else if (cash > 0L) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Text(
                        stringResource(R.string.buy_for_cash, cash),
                        color = Color(0xFF3E2708),
                        style = MaterialTheme.typography.labelSmall.copy(fontWeight = FontWeight.Bold, fontStyle = FontStyle.Italic)
                    )
                    if (badge != null) {
                        Image(bitmap = badge, contentDescription = null, modifier = Modifier.size(14.dp).padding(start = 2.dp))
                    }
                }
            } else {
                Text(
                    stringResource(R.string.build_title),
                    color = Color(0xFF3E2708),
                    style = MaterialTheme.typography.labelSmall.copy(fontWeight = FontWeight.Bold, fontStyle = FontStyle.Italic)
                )
            }
        }
    }
}

@Composable
private fun SelectedPanel(obj: WorldObject, units: List<UnitDef>, energy: Long, avatarBusy: Boolean, onAdvanceStep: () -> Unit, onCollect: () -> Unit, onTrain: (UnitDef) -> Unit, onCollectUnit: () -> Unit, onUpgrade: () -> Unit, onRemove: () -> Unit, onRepair: () -> Unit) {
    val trainable = units.filter { it.trainer == obj.name }
        .sortedWith(compareBy({ it.requiredLevel }, { it.tier }, { it.trainMs }))
        .take(6)
    Card(colors = CardDefaults.cardColors(containerColor = Color(0xEE2A2A2A)), modifier = Modifier.width(320.dp)) {
        Column(modifier = Modifier.padding(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            if (obj.state == "Constructing" && obj.buildPhase < 3) {
                Button(
                    onClick = onAdvanceStep,
                    enabled = energy >= 1 && !avatarBusy,
                    modifier = Modifier.fillMaxWidth().height(36.dp),
                    colors = ButtonDefaults.buttonColors(
                        containerColor = Color(0xFFF7B500),
                        contentColor = Color(0xFF3E2708),
                        disabledContainerColor = Color(0xFF9A8B74),
                        disabledContentColor = Color(0xFF4A3A28)
                    )
                ) { Text(stringResource(R.string.build_title)) }
            } else {
            Text(stringResource(R.string.selected_title, obj.name, obj.code, obj.state, obj.level), color = Color.White)
            if (obj.readyInMs > 0) Text(stringResource(R.string.ready_in, formatMs(obj.readyInMs)), color = Color(0xFFFECB00))
            if (obj.pending > 0) {
                Text(stringResource(R.string.production_line, obj.pending, obj.productionResource ?: ""), color = Color(0xFF7FBCA4))
                Button(onClick = onCollect, enabled = energy >= 1 && !avatarBusy) { Text(stringResource(R.string.collect)) }
            }
            if (obj.trainingUnit != null) {
                Text(stringResource(R.string.training_line, obj.trainingUnit ?: "", formatMs(obj.trainingReadyInMs ?: 0)), color = Color(0xFF9AC5FF))
                if ((obj.trainingReadyInMs ?: 1) == 0L) Button(onClick = onCollectUnit) { Text(stringResource(R.string.claim_unit)) }
            } else if (trainable.isNotEmpty()) {
                Row(modifier = Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                    trainable.forEach { unit ->
                        Button(onClick = { onTrain(unit) }) {
                            Text("${unit.id}\n${unit.trainMsStatus} ${formatMs(unit.trainMs)}", style = MaterialTheme.typography.labelSmall)
                        }
                    }
                }
            }
            Button(onClick = onUpgrade) { Text(stringResource(R.string.upgrade)) }
            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                if (obj.damaged || obj.repairable) Button(onClick = onRepair) { Text(stringResource(R.string.repair)) }
                if (obj.removable) {
                    if (obj.damaged || (obj.productionResource == null && obj.trainingUnit == null && !obj.repairable)) {
                        Button(
                            onClick = onRemove,
                            enabled = energy >= 1 && !avatarBusy,
                            colors = ButtonDefaults.buttonColors(
                                containerColor = Color(0xFFF7B500),
                                contentColor = Color(0xFF3E2708),
                                disabledContainerColor = Color(0xFF9A8B74),
                                disabledContentColor = Color(0xFF4A3A28)
                            )
                        ) { Text(stringResource(R.string.clear_button)) }
                    } else {
                        Button(onClick = onRemove, colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF7A2E2E))) { Text(stringResource(R.string.remove)) }
                    }
                }
            }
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
