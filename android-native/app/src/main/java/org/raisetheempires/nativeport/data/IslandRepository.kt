package org.raisetheempires.nativeport.data

import android.content.Context
import kotlinx.serialization.json.Json

class IslandRepository(private val context: Context) {
    private val json = Json {
        ignoreUnknownKeys = true
    }

    fun loadIsland(): IslandData {
        val raw = context.assets.open("initial-island.json").bufferedReader().use { it.readText() }
        return json.decodeFromString<IslandData>(raw)
    }

    fun loadInitialIsland(): List<GridObject> = loadIsland().objects.mapNotNull { obj ->
        val parts = obj.position.split(",")
        if (parts.size != 3) {
            null
        } else {
            GridObject(
                id = obj.id,
                itemName = obj.itemName,
                x = parts[0].trim().toIntOrNull() ?: return@mapNotNull null,
                y = parts[1].trim().toIntOrNull() ?: return@mapNotNull null,
                z = parts[2].trim().toIntOrNull() ?: 0
            )
        }
    }
}
