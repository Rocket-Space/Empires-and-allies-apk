package org.raisetheempires.nativeport.data

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Matrix
import android.graphics.Paint
import android.graphics.PorterDuff
import android.graphics.PorterDuffXfermode
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap

class SpriteRepository(context: Context, entries: List<SpriteEntry>, private val manifest: ResourceManifest? = null) {
    private val assets = context.assets
    private val files: Map<String, List<String>> = entries
        .filter { it.status == "extracted" && it.files.isNotEmpty() }
        .groupBy { it.symbol }
        .mapValues { (_, list) -> list.first().files }
    private val cache = HashMap<String, ImageBitmap?>()
    private val frameCache = HashMap<String, List<ImageBitmap>>()

    fun image(symbol: String?, category: String = "unknown"): ImageBitmap? {
        if (symbol == null) return null
        val names = files[symbol]
        if (names != null) {
            return cached("extracted:$symbol") { decode("extracted", names)?.asImageBitmap() }
        }
        val fallback = manifest?.resolve(symbol, category) ?: return null
        return cached("fallback:$fallback") { decodeFile(fallback)?.asImageBitmap() }
    }

    fun placeholder(category: String): ImageBitmap? {
        val path = manifest?.placeholder(category) ?: return null
        return cached("placeholder:$path") { decodeFile(path)?.asImageBitmap() }
    }

    private fun decodeFile(path: String): Bitmap? {
        val name = path.substringAfterLast('/')
        val directory = path.substringBeforeLast('/', "")
        return decode(directory, listOf(name))
    }

    fun asset(baseDir: String, names: List<String>): ImageBitmap? {
        if (names.isEmpty()) return null
        return cached("$baseDir:${names.joinToString("|")}") { decode(baseDir, names)?.asImageBitmap() }
    }

    fun frames(baseDir: String, names: List<String>, frameWidth: Int, frameHeight: Int): List<ImageBitmap> {
        if (names.isEmpty() || frameWidth <= 0 || frameHeight <= 0) return emptyList()
        val key = "$baseDir:${names.joinToString("|")}:$frameWidth:$frameHeight"
        frameCache[key]?.let { return it }
        val sheet = decode(baseDir, names) ?: return emptyList()
        val result = ArrayList<ImageBitmap>()
        val columns = sheet.width / frameWidth
        val rows = sheet.height / frameHeight
        for (row in 0 until rows) {
            for (column in 0 until columns) {
                val frame = Bitmap.createBitmap(sheet, column * frameWidth, row * frameHeight, frameWidth, frameHeight)
                result.add(frame.asImageBitmap())
            }
        }
        frameCache[key] = result
        return result
    }

    fun compose(base: Bitmap, layers: List<Layer>): Bitmap {
        if (layers.isEmpty()) return base
        val out = Bitmap.createBitmap(base.width, base.height, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(out)
        canvas.drawBitmap(base, 0f, 0f, null)
        for (layer in layers) {
            val matrix = Matrix()
            matrix.setValues(
                floatArrayOf(
                    1f, layer.skewX, layer.x,
                    layer.skewY, 1f, layer.y,
                    0f, 0f, 1f
                )
            )
            canvas.drawBitmap(layer.bitmap, matrix, Paint(Paint.ANTI_ALIAS_FLAG))
        }
        return out
    }

    fun decode(baseDir: String, names: List<String>): Bitmap? {
        val png = names.firstOrNull { it.lowercase().endsWith(".png") && !it.lowercase().endsWith(".alpha.png") }
        if (png != null) return open("$baseDir/$png")
        val jpg = names.firstOrNull { it.lowercase().endsWith(".jpg") } ?: return null
        val base = open("$baseDir/$jpg") ?: return null
        val alphaName = names.firstOrNull { it.lowercase().endsWith(".alpha.png") } ?: return base
        val alpha = open("$baseDir/$alphaName") ?: return base
        val out = Bitmap.createBitmap(base.width, base.height, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(out)
        canvas.drawBitmap(base, 0f, 0f, null)
        canvas.drawBitmap(alpha, 0f, 0f, Paint().apply { xfermode = PorterDuffXfermode(PorterDuff.Mode.DST_IN) })
        return out
    }

    private fun cached(key: String, load: () -> ImageBitmap?): ImageBitmap? {
        if (cache.containsKey(key)) return cache[key]
        val value = load()
        cache[key] = value
        return value
    }

    private fun open(name: String): Bitmap? =
        runCatching { assets.open(name).use { BitmapFactory.decodeStream(it) } }.getOrNull()

    data class Layer(
        val bitmap: Bitmap,
        val x: Float = 0f,
        val y: Float = 0f,
        val skewX: Float = 0f,
        val skewY: Float = 0f
    )
}
