package org.raisetheempires.nativeport.render

import kotlin.math.sqrt

data class IsoPoint(val x: Float, val y: Float)

data class DepthEntry<T>(val value: T, val key: Float, val index: Long)

object IsoGeometry {
    const val CELL = 64f

    fun project(cellX: Float, cellY: Float, z: Float = 0f): IsoPoint =
        IsoPoint((cellX - cellY) * CELL / 2f, (cellX + cellY) * CELL / 2f - z)

    fun unproject(screenX: Float, screenY: Float, originX: Float = 0f, originY: Float = 0f): IsoPoint {
        val sx = (screenX - originX) / (CELL / 2f)
        val sy = (screenY - originY) / (CELL / 2f)
        return IsoPoint((sx + sy) / 2f, (sy - sx) / 2f)
    }

    fun halfDiagonal(width: Float, height: Float): Float =
        0.5f * sqrt(width * width + height * height) * CELL

    fun depthKey(cellX: Float, cellY: Float, z: Float, footprintWidth: Float, footprintHeight: Float): Float =
        (cellX + cellY) * CELL / 2f - z + halfDiagonal(footprintWidth, footprintHeight)

    fun parsePair(raw: String?): Pair<Float, Float> {
        if (raw == null) return 0f to 0f
        val parts = raw.split(",")
        if (parts.size < 2) return 0f to 0f
        return (parts[0].trim().toFloatOrNull() ?: 0f) to (parts[1].trim().toFloatOrNull() ?: 0f)
    }
}

fun <T> stableDepthOrder(entries: List<DepthEntry<T>>): List<T> =
    entries.sortedWith(compareBy({ it.key }, { it.index })).map { it.value }
