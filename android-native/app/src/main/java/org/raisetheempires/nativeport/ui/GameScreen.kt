package org.raisetheempires.nativeport.ui

import android.content.Context
import androidx.compose.foundation.Image
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.delay
import org.raisetheempires.nativeport.audio.GameAudio
import org.raisetheempires.nativeport.data.BuildingDef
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

private val PALETTE = listOf("Small Island Hut", "Farm", "Executive Mansion", "Barracks 01", "Town Hall", "Oil Derrick")

private fun formatMs(ms: Long): String {
    val seconds = (ms / 1000).coerceAtLeast(0)
    return "%02d:%02d".format(seconds / 60, seconds % 60)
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
    var musicVolume by remember { mutableFloatStateOf(audio.musicVolume) }
    var sfxVolume by remember { mutableFloatStateOf(audio.sfxVolume) }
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
                "building_placed", "construction_complete" -> audio.playSfx("click_generic_structure1.mp3")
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

    Column(modifier = Modifier.fillMaxSize().padding(8.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("Nv ${snapshot.level} XP ${snapshot.xp}", color = Color.White)
            Text("Monedas ${snapshot.wallet["coins"] ?: 0}", color = Color(0xFFFECB00))
            Text("Madera ${snapshot.wallet["wood"] ?: 0}", color = Color(0xFFB56246))
            Text("Petroleo ${snapshot.wallet["oil"] ?: 0}", color = Color(0xFFC9BFCE))
            Text("Energia ${snapshot.wallet["energy"] ?: 0}", color = Color(0xFF7FBCA4))
            Text("Objetos ${snapshot.objects.size}", color = Color.White)
        }

        ScarlettDialog(
            tutorial = snapshot.tutorial,
            sprites = sprites,
            localize = ::localize,
            onEvent = { event -> applyResult(engine.tutorialEvent(event, "")) },
            onSkip = { showSkipConfirm = true }
        )

        Box(modifier = Modifier.fillMaxWidth().weight(1f)) {
            IsometricMap(
                scene = scene,
                camera = terrain.camera,
                selectedUid = selectedUid,
                modifier = Modifier.fillMaxSize(),
                onCellTap = { x, y ->
                    val def = buildDef
                    if (def != null) applyResult(engine.place(def.id, x, y)) else selectedUid = null
                },
                onObjectTap = { obj ->
                    selectedUid = obj.uid
                    buildDef = null
                    val code = merged.selectable[obj.uid]?.code ?: ""
                    applyResult(engine.tutorialEvent("object_selected", code))
                    applyResult(engine.tutorialEvent("contract_screen_loaded", code))
                }
            )
        }

        selected?.let { obj ->
            SelectedPanel(
                obj = obj,
                units = units,
                onCollect = { applyResult(engine.collect(obj.uid)) },
                onTrain = { unit ->
                    applyResult(engine.train(obj.uid, unit.id))
                    applyResult(engine.tutorialEvent("contract_market_buy_click", unit.id))
                },
                onCollectUnit = { applyResult(engine.collectUnit(obj.uid)) },
                onUpgrade = { applyResult(engine.upgrade(obj.uid)) }
            )
        }

        if (showMissions) {
            MissionPanel(
                missions = snapshot.missions,
                localize = ::localize,
                onTaskClick = { mission -> applyResult(engine.tutorialEvent("task_click", mission.id)) },
                onClaim = { mission -> applyResult(engine.claimMission(mission.id)) }
            )
        }

        if (showBuild) {
            Row(modifier = Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                buildings.filter { it.id in PALETTE }.forEach { def ->
                    Button(
                        onClick = {
                            buildDef = def
                            status = "Colocar ${def.name}"
                            applyResult(engine.tutorialEvent("store_click", def.code))
                        },
                        colors = ButtonDefaults.buttonColors(
                            containerColor = if (buildDef?.id == def.id) Color(0xFFC9A227) else Color(0xFF2F5D43)
                        )
                    ) {
                        Text("${def.name} ${def.cost.joinToString { "${it.resource}:${it.value}" }}", style = MaterialTheme.typography.labelSmall)
                    }
                }
            }
        }

        CommandBar(
            sprites = sprites,
            missions = snapshot.missions.count { it.status == "Completed" },
            hasSelection = selected != null,
            onBuild = { showBuild = !showBuild; showMissions = false },
            onStore = { showBuild = !showBuild; showMissions = false },
            onMissions = { showMissions = !showMissions; showBuild = false },
            onCollect = { selected?.let { applyResult(engine.collect(it.uid)) } ?: run { status = "Selecciona un edificio" } },
            onUpgrade = { selected?.let { applyResult(engine.upgrade(it.uid)) } ?: run { status = "Selecciona un edificio" } }
        )

        AudioBar(
            audio = audio,
            musicVolume = musicVolume,
            sfxVolume = sfxVolume,
            onMusicVolume = { musicVolume = it; audio.musicVolume = it },
            onSfxVolume = { sfxVolume = it; audio.sfxVolume = it }
        )

        Text(status, color = Color(0xFFB7D5E8), maxLines = 2)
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
private fun ScarlettDialog(tutorial: TutorialSnapshot, sprites: SpriteRepository, localize: (String?) -> String, onEvent: (String) -> Unit, onSkip: () -> Unit) {
    if (tutorial.completed || tutorial.skipped) return
    if (!tutorial.active && tutorial.pausedReason == null) return
    val portrait = remember { sprites.image("Scarlett01_96.png") }
    Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF233C4A))) {
        Row(modifier = Modifier.padding(8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            if (portrait != null) {
                Image(bitmap = portrait, contentDescription = "Scarlett", modifier = Modifier.size(72.dp))
            }
            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("Scarlett", color = Color(0xFFFFC0A0), style = MaterialTheme.typography.labelLarge)
                if (tutorial.text.isNotEmpty()) Text(localize(tutorial.text), color = Color.White)
                if (tutorial.highlights.isNotEmpty()) Text("Objetivo: ${tutorial.highlights.joinToString()}", color = Color(0xFFFECB00))
                tutorial.pausedReason?.let { Text(it, color = Color(0xFFFFA07A)) }
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    if (tutorial.waiting.any { it == "episode_continue" || it == "speech_popup_continue" }) {
                        Button(onClick = { onEvent(if ("episode_continue" in tutorial.waiting) "episode_continue" else "speech_popup_continue") }) { Text("Continuar") }
                    }
                    if (tutorial.waiting.any { it == "task_click" }) {
                        Button(onClick = { onEvent("task_click") }) { Text("Ver mision") }
                    }
                    TextButton(onClick = onSkip) { Text("Saltar tutorial", color = Color(0xFFB7D5E8)) }
                }
            }
        }
    }
}

@Composable
private fun CommandBar(
    sprites: SpriteRepository,
    missions: Int,
    hasSelection: Boolean,
    onBuild: () -> Unit,
    onStore: () -> Unit,
    onMissions: () -> Unit,
    onCollect: () -> Unit,
    onUpgrade: () -> Unit
) {
    Row(modifier = Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        CommandButton(sprites, "ConstructHouse_60.png", "Construir", true, onBuild)
        CommandButton(sprites, "Store_60.png", "Tienda", true, onStore)
        CommandButton(sprites, "ClipBoard_60.png", if (missions > 0) "Misiones ($missions)" else "Misiones", true, onMissions)
        CommandButton(sprites, "BagOfCoins_01_96.png", "Recolectar", hasSelection, onCollect)
        CommandButton(sprites, "DefenseForceUpgrade_96.png", "Mejorar", hasSelection, onUpgrade)
    }
}

@Composable
private fun CommandButton(sprites: SpriteRepository, symbol: String, label: String, enabled: Boolean, onClick: () -> Unit) {
    val icon = remember(symbol) { sprites.image(symbol) }
    Button(onClick = onClick, enabled = enabled, colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF2F5D43))) {
        if (icon != null) {
            Image(bitmap = icon, contentDescription = label, modifier = Modifier.size(22.dp))
        }
        Text(" $label", style = MaterialTheme.typography.labelSmall)
    }
}

@Composable
private fun MissionPanel(missions: List<MissionSnapshot>, localize: (String?) -> String, onTaskClick: (MissionSnapshot) -> Unit, onClaim: (MissionSnapshot) -> Unit) {
    if (missions.isEmpty()) return
    Column(modifier = Modifier.fillMaxWidth().heightIn(max = 180.dp).verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(4.dp)) {
        missions.take(8).forEach { mission ->
            Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF1E2E24))) {
                Column(modifier = Modifier.padding(6.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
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

@Composable
private fun SelectedPanel(obj: WorldObject, units: List<UnitDef>, onCollect: () -> Unit, onTrain: (UnitDef) -> Unit, onCollectUnit: () -> Unit, onUpgrade: () -> Unit) {
    val trainable = units.filter { it.trainer == obj.name }
        .sortedWith(compareBy({ it.requiredLevel }, { it.tier }, { it.trainMs }))
        .take(6)
    Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF2A2A2A))) {
        Column(modifier = Modifier.padding(8.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Text("${obj.name} (${obj.code}) - ${obj.state}", color = Color.White)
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
                            Text("${unit.id} ${unit.trainMsStatus} ${formatMs(unit.trainMs)}", style = MaterialTheme.typography.labelSmall)
                        }
                    }
                }
            }
            Button(onClick = onUpgrade) { Text("Mejorar") }
        }
    }
}

@Composable
private fun AudioBar(audio: GameAudio, musicVolume: Float, sfxVolume: Float, onMusicVolume: (Float) -> Unit, onSfxVolume: (Float) -> Unit) {
    Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF1B2631))) {
        Column(modifier = Modifier.padding(6.dp), verticalArrangement = Arrangement.spacedBy(2.dp)) {
            if (audio.mainThemeMissing) {
                Text("MUSICA PRINCIPAL ORIGINAL NO ENCONTRADA. SE NECESITA EL ARCHIVO DEL USUARIO.", color = Color(0xFFFFA07A), style = MaterialTheme.typography.labelSmall)
            } else {
                Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                    Button(onClick = { audio.playImportedTheme() }) { Text("Tema importado") }
                }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                audio.musicEntries.forEach { entry ->
                    Button(onClick = { audio.playMusic(entry) }) { Text(entry.symbol, style = MaterialTheme.typography.labelSmall) }
                }
                Button(onClick = { audio.stopMusic() }) { Text("Parar") }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                Text("Musica", color = Color(0xFFB7D5E8), style = MaterialTheme.typography.labelSmall)
                Slider(value = musicVolume, onValueChange = onMusicVolume, modifier = Modifier.width(90.dp))
                Text("SFX", color = Color(0xFFB7D5E8), style = MaterialTheme.typography.labelSmall)
                Slider(value = sfxVolume, onValueChange = onSfxVolume, modifier = Modifier.width(90.dp))
            }
        }
    }
}
