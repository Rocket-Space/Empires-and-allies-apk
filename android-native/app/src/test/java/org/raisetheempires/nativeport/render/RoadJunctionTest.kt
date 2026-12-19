package org.raisetheempires.nativeport.render

import org.junit.Assert.assertEquals
import org.junit.Test

class RoadJunctionTest {
    @Test
    fun encodesNeighbourBitsInOriginalOrder() {
        assertEquals("0110", RoadJunction.mask(north = false, east = true, south = true, west = false))
        assertEquals("1111", RoadJunction.mask(true, true, true, true))
        assertEquals("0000", RoadJunction.mask(false, false, false, false))
    }

    @Test
    fun mapsEveryOriginalJunction() {
        val expected = mapOf(
            "0000" to 0,
            "1111" to 9,
            "0110" to 1,
            "0011" to 2,
            "1001" to 3,
            "1100" to 4,
            "1101" to 5,
            "1110" to 6,
            "0111" to 7,
            "1011" to 8,
            "1010" to 10,
            "0101" to 11,
            "0010" to 12,
            "0001" to 13,
            "1000" to 14,
            "0100" to 15
        )
        for ((mask, index) in expected) {
            assertEquals("mask $mask", index, RoadJunction.index(mask))
        }
    }

    @Test
    fun expandsHorizontalAndVerticalSegmentsInclusively() {
        val cells = RoadJunction.expandSegments(listOf("2,5|4,5", "7,8|7,10"))
        assertEquals(
            setOf(2 to 5, 3 to 5, 4 to 5, 7 to 8, 7 to 9, 7 to 10),
            cells
        )
    }

    @Test
    fun singleCellSegment() {
        assertEquals(setOf(54 to 55), RoadJunction.expandSegments(listOf("54,55|54,55")))
    }
}
