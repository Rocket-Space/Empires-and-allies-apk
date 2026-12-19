package org.raisetheempires.nativeport.render

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class DepthScenariosTest {
    private data class Sample(val name: String, val x: Float, val y: Float, val z: Float = 0f, val w: Float = 1f, val h: Float = 1f)

    private fun order(samples: List<Sample>): List<String> {
        val entries = samples.mapIndexed { index, sample ->
            DepthEntry(sample.name, IsoGeometry.depthKey(sample.x, sample.y, sample.z, sample.w, sample.h), index.toLong())
        }
        return stableDepthOrder(entries)
    }

    @Test
    fun treeBehindBuilding() {
        val result = order(
            listOf(
                Sample("tree", 10f, 10f),
                Sample("hut", 10f, 11f, w = 2f, h = 2f)
            )
        )
        assertEquals(listOf("tree", "hut"), result)
    }

    @Test
    fun characterBehindAndInFrontOfBuilding() {
        val behind = order(
            listOf(
                Sample("hut", 10f, 11f, w = 2f, h = 2f),
                Sample("unit", 10f, 12f)
            )
        )
        assertEquals(listOf("unit", "hut"), behind)
        val inFront = order(
            listOf(
                Sample("hut", 10f, 11f, w = 2f, h = 2f),
                Sample("unit", 10f, 13f)
            )
        )
        assertEquals(listOf("hut", "unit"), inFront)
    }

    @Test
    fun biggerFootprintWinsAtSameOrigin() {
        val result = order(
            listOf(
                Sample("small", 10f, 10f, w = 2f, h = 2f),
                Sample("large", 10f, 10f, w = 3f, h = 3f)
            )
        )
        assertEquals(listOf("small", "large"), result)
    }

    @Test
    fun heightDoesNotBeatFootprintAutomatically() {
        val result = order(
            listOf(
                Sample("ground", 10f, 10f),
                Sample("flying", 10f, 10f, z = 64f)
            )
        )
        assertEquals(listOf("flying", "ground"), result)
    }

    @Test
    fun overlappingSpritesKeepInsertionOrderOnTie() {
        val result = order(
            listOf(
                Sample("rock", 10f, 10f),
                Sample("tree", 10f, 10f),
                Sample("unit", 10f, 10f)
            )
        )
        assertEquals(listOf("rock", "tree", "unit"), result)
    }

    @Test
    fun largeBuildingOccludesTreeInsideItsFootprint() {
        val behind = order(
            listOf(
                Sample("tree", 12f, 12f),
                Sample("mansion", 10f, 10f, w = 4f, h = 4f)
            )
        )
        assertEquals(listOf("tree", "mansion"), behind)
        val inFront = order(
            listOf(
                Sample("tree", 13f, 13f),
                Sample("mansion", 10f, 10f, w = 4f, h = 4f)
            )
        )
        assertEquals(listOf("mansion", "tree"), inFront)
    }

    @Test
    fun keyFormulaMatchesDocumentedNumbers() {
        val oneByOne = IsoGeometry.depthKey(20f, 20f, 0f, 1f, 1f)
        val twoByTwo = IsoGeometry.depthKey(20f, 20f, 0f, 2f, 2f)
        assertEquals(1325.2548f, oneByOne, 0.01f)
        assertEquals(1370.5096f, twoByTwo, 0.01f)
        assertTrue(twoByTwo > oneByOne)
    }
}
