package org.raisetheempires.nativeport.data

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class IslandMergeTest {
    private val initial = listOf(
        GridObject(1, "tree", 5, 5, 0),
        GridObject(2, "tree", 5, 5, 0),
        GridObject(3, "hut", 10, 10, 0)
    )

    @Test
    fun keepsEveryInitialObject() {
        val engine = listOf(WorldObject(uid = 7, defId = "tree", name = "tree", x = 5, y = 5, width = 1, height = 1))
        val merged = mergeIslandObjects(initial, engine)
        assertEquals(3, merged.objects.size)
        assertEquals(setOf(7L, -2L, -3L), merged.objects.map { it.uid }.toSet())
    }

    @Test
    fun linksFirstEngineMatchToFirstInitialObject() {
        val engine = listOf(WorldObject(uid = 7, defId = "tree", name = "tree", x = 5, y = 5, width = 1, height = 1))
        val merged = mergeIslandObjects(initial, engine)
        assertEquals(7L, merged.objects.first { it.itemId == "tree" }.uid)
        assertTrue(merged.selectable.containsKey(-2L))
    }

    @Test
    fun keepsEngineOnlyObjects() {
        val engine = listOf(WorldObject(uid = 9, defId = "Farm", name = "Farm", x = 20, y = 21, width = 2, height = 2))
        val merged = mergeIslandObjects(initial, engine)
        assertEquals(4, merged.objects.size)
        assertTrue(merged.objects.any { it.uid == 9L })
    }

    @Test
    fun doesNotReuseOneEngineObjectTwice() {
        val engine = listOf(WorldObject(uid = 7, defId = "tree", name = "tree", x = 5, y = 5, width = 1, height = 1))
        val merged = mergeIslandObjects(initial, engine)
        assertEquals(1, merged.objects.count { it.uid == 7L })
    }
}
