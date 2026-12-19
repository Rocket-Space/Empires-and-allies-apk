package org.raisetheempires.nativeport.data

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.PorterDuff
import android.graphics.PorterDuffXfermode
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap

class SpriteRepository(context: Context, entries: List<SpriteEntry>) {
    private val assets = context.assets
    private val files: Map<String, List<String>> = entries
        .filter { it.status == "extracted" && it.files.isNotEmpty() }
        .groupBy { it.symbol }
        .mapValues { (_, list) -> list.first().files }
    private val cache = HashMap<String, ImageBitmap?>()

    fun image(symbol: String?): ImageBitmap? {
        if (symbol == null) return null
        if (cache.containsKey(symbol)) return cache[symbol]
        val result = decode(symbol)
        cache[symbol] = result
        return result
    }

    private fun decode(symbol: String): ImageBitmap? {
        val names = files[symbol] ?: return null
        val png = names.firstOrNull { it.endsWith(".png") && !it.endsWith(".alpha.png") }
        if (png != null) {
            return open("extracted/$png")?.asImageBitmap()
        }
        val jpg = names.firstOrNull { it.endsWith(".jpg") } ?: return null
        val base = open("extracted/$jpg") ?: return null
        val alphaName = names.firstOrNull { it.endsWith(".alpha.png") }
        if (alphaName == null) return base.asImageBitmap()
        val alpha = open("extracted/$alphaName") ?: return base.asImageBitmap()
        val out = Bitmap.createBitmap(base.width, base.height, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(out)
        canvas.drawBitmap(base, 0f, 0f, null)
        canvas.drawBitmap(alpha, 0f, 0f, Paint().apply { xfermode = PorterDuffXfermode(PorterDuff.Mode.DST_IN) })
        return out.asImageBitmap()
    }

    private fun open(name: String): Bitmap? =
        runCatching { assets.open(name).use { BitmapFactory.decodeStream(it) } }.getOrNull()
}
