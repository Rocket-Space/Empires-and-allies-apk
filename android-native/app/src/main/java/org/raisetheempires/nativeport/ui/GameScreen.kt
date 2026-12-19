package org.raisetheempires.nativeport.ui

import android.content.Context
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.weight
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.delay
import org.raisetheempires.nativeport.data.BuildingDef
import org.raisetheempires.nativeport.data.GameData
import org.raisetheempires.nativeport.data.Snapshot
import org.raisetheempires.nativeport.data.SpriteRepository
import org.raisetheempires.nativeport.data.WorldObject
import org.raisetheempires.nativeport.engine.NativeEngine
import java.io.File

private val PALETTE = listOf("Small Island Hut", "Farm", "Executive Mansion", "Barracks 01", "Town Hall", "Oil Derrick")

@Composable
fun GameScreen(context: Context) {
    val data = remember { GameData(context) }
    val sprites = remember { SpriteRepository(context, data.sprites()) }
    val islandItems = remember { data.islandItems().associateBy { it.id } }
    val buildings = remember { data.buildings() }
    val engine = remember {
        NativeEngine(
            data.read("game-data/buildings.json"),
            data.read("game-data/resources.json"),
            File(context.filesDir, "empires.db").absolutePath
        )
    }
    var snapshot by remember { mutableStateOf(Snapshot()) }
    var selected by remember { mutableStateOf<WorldObject?>(null) }
    var buildDef by remember { mutableStateOf<BuildingDef?>(null) }
    var status by remember { mutableStateOf("Iniciando") }

    fun refresh() {
        snapshot = data.snapshot(engine.snapshot())
        selected = selected?.let { old -> snapshot.objects.firstOrNull { it.uid == old.uid } }
    }

    fun run(raw: String) {
        val events = data.events(raw)
        val rejected = events.firstOrNull { it.type == "rejected" }
        status = rejected?.reason ?: events.firstOrNull()?.type ?: status
        refresh()
    }

    LaunchedEffect(Unit) {
        if (data.snapshot(engine.snapshot()).objects.isEmpty()) {
            val placed = engine.seedIsland(data.read("initial-island.json"))
            status = "Isla inicial: $placed objetos"
        }
        refresh()
        var ticks = 0
        while (true) {
            delay(1000)
            engine.advance(1000)
            refresh()
            ticks += 1
            if (ticks % 10 == 0) engine.save()
        }
    }

    DisposableEffect(Unit) {
        onDispose {
            engine.save()
            engine.close()
        }
    }

    Column(modifier = Modifier.fillMaxSize().padding(8.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            Text("Monedas ${snapshot.wallet["coins"] ?: 0}", color = Color(0xFFFECB00))
            Text("Madera ${snapshot.wallet["wood"] ?: 0}", color = Color(0xFFB56246))
            Text("Petróleo ${snapshot.wallet["oil"] ?: 0}", color = Color(0xFFC9BFCE))
            Text("Energía ${snapshot.wallet["energy"] ?: 0}", color = Color(0xFF7FBCA4))
            Text("Objetos ${snapshot.objects.size}", color = Color.White)
        }
        IsometricMap(
            objects = snapshot.objects,
            islandItems = islandItems,
            sprites = sprites,
            selectedUid = selected?.uid,
            modifier = Modifier.fillMaxWidth().weight(1f),
            onCellTap = { x, y ->
                val def = buildDef
                if (def != null) run(engine.place(def.id, x, y)) else selected = null
            },
            onObjectTap = {
                selected = it
                buildDef = null
            }
        )
        Row(modifier = Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            buildings.filter { it.id in PALETTE }.forEach { def ->
                Button(
                    onClick = { buildDef = def; status = "Colocar ${def.name}" },
                    colors = ButtonDefaults.buttonColors(
                        containerColor = if (buildDef?.id == def.id) Color(0xFFC9A227) else Color(0xFF2F5D43)
                    )
                ) { Text(def.name, style = MaterialTheme.typography.labelSmall) }
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = { status = if (engine.save()) "Guardado" else "Error al guardar" }) { Text("Guardar") }
            Button(onClick = {
                status = if (engine.load()) "Cargado" else "Sin guardado"
                refresh()
            }) { Text("Cargar") }
            Button(onClick = { selected?.let { run(engine.collect(it.uid)) } ?: run { status = "Selecciona un edificio" } }) { Text("Recolectar") }
            Button(onClick = { run(engine.advance(30_000)) }) { Text("+30 s") }
        }
        Text(status, color = Color(0xFFB7D5E8))
    }
}
