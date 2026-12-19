package org.raisetheempires.nativeport.render

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class IsoGeometryTest {
    private val epsilon = 0.001f

    @Test
    fun projectsCellAxesLikeTheOriginal() {
        val origin = IsoGeometry.project(0f, 0f)
        val east = IsoGeometry.project(1f, 0f)
        val south = IsoGeometry.project(0f, 1f)
        assertEquals(0f, origin.x, epsilon)
        assertEquals(0f, origin.y, epsilon)
        assertEquals(32f, east.x, epsilon)
        assertEquals(16f, east.y, epsilon)
        assertEquals(-32f, south.x, epsilon)
        assertEquals(16f, south.y, epsilon)
    }

    @Test
    fun heightLiftsOnScreenY() {
        assertEquals(-16f, IsoGeometry.project(0f, 0f, 16f).y, epsilon)
    }

    @Test
    fun unprojectRoundTrips() {
        val projected = IsoGeometry.project(12.25f, 7.5f)
        val back = IsoGeometry.unproject(projected.x, projected.y)
        assertEquals(12.25f, back.x, epsilon)
        assertEquals(7.5f, back.y, epsilon)
    }

    @Test
    fun depthGrowsAlongTheCameraDiagonal() {
        val near = IsoGeometry.depthKey(10f, 10f, 0f, 1f, 1f)
        val far = IsoGeometry.depthKey(10f, 11f, 0f, 1f, 1f)
        assertTrue(far > near)
        val side = IsoGeometry.depthKey(11f, 10f, 0f, 1f, 1f)
        assertEquals(far, side, epsilon)
    }

    @Test
    fun biggerFootprintWinsTheTie() {
        val small = IsoGeometry.depthKey(20f, 20f, 0f, 1f, 1f)
        val big = IsoGeometry.depthKey(20f, 20f, 0f, 2f, 2f)
        assertTrue(big > small)
    }

    @Test
    fun elevationMovesBehind() {
        val ground = IsoGeometry.depthKey(20f, 20f, 0f, 1f, 1f)
        val raised = IsoGeometry.depthKey(20f, 20f, 64f, 1f, 1f)
        assertTrue(raised < ground)
    }

    @Test
    fun equalKeysKeepInsertionOrder() {
        val entries = listOf(
            DepthEntry("tree", 100f, 2),
            DepthEntry("hut", 100f, 0),
            DepthEntry("unit", 100f, 1)
        )
        assertEquals(listOf("hut", "unit", "tree"), stableDepthOrder(entries))
    }

    @Test
    fun orderCombinesKeyThenIndex() {
        val entries = listOf(
            DepthEntry("front", 200f, 1),
            DepthEntry("back", 100f, 5),
            DepthEntry("tie", 200f, 0)
        )
        assertEquals(listOf("back", "tie", "front"), stableDepthOrder(entries))
    }

    @Test
    fun parsesOffsetsWithSpaces() {
        assertEquals(8f to -2f, IsoGeometry.parsePair(" 8, -2 "))
        assertEquals(0f to 0f, IsoGeometry.parsePair(null))
    }
}
