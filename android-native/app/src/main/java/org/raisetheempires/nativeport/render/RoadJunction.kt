package org.raisetheempires.nativeport.render

object RoadJunction {
    fun mask(north: Boolean, east: Boolean, south: Boolean, west: Boolean): String =
        "${if (north) 1 else 0}${if (east) 1 else 0}${if (south) 1 else 0}${if (west) 1 else 0}"

    fun index(mask: String): Int = when (mask) {
        "0000" -> 0
        "1111" -> 9
        "0110" -> 1
        "0011" -> 2
        "1001" -> 3
        "1100" -> 4
        "1101" -> 5
        "1110" -> 6
        "0111" -> 7
        "1011" -> 8
        "1010" -> 10
        "0101" -> 11
        "0010" -> 12
        "0001" -> 13
        "1000" -> 14
        "0100" -> 15
        else -> 0
    }

    fun expandSegments(segments: List<String>): Set<Pair<Int, Int>> {
        val cells = LinkedHashSet<Pair<Int, Int>>()
        for (segment in segments) {
            val ends = segment.split("|")
            if (ends.size != 2) continue
            val (x1, y1) = parseCell(ends[0]) ?: continue
            val (x2, y2) = parseCell(ends[1]) ?: continue
            if (x1 == x2) {
                for (y in minOf(y1, y2)..maxOf(y1, y2)) cells.add(x1 to y)
            } else if (y1 == y2) {
                for (x in minOf(x1, x2)..maxOf(x1, x2)) cells.add(x to y1)
            }
        }
        return cells
    }

    private fun parseCell(raw: String): Pair<Int, Int>? {
        val parts = raw.split(",")
        if (parts.size < 2) return null
        val x = parts[0].trim().toIntOrNull() ?: return null
        val y = parts[1].trim().toIntOrNull() ?: return null
        return x to y
    }
}
