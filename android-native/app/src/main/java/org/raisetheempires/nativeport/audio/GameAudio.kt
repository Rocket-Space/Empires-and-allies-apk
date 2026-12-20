package org.raisetheempires.nativeport.audio

import android.content.Context
import android.media.AudioAttributes
import android.media.MediaPlayer
import android.media.SoundPool
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.io.File

@Serializable
data class AudioEntry(
    val symbol: String = "",
    val category: String = "",
    val file: String = "",
    val source_swf: String = "",
    val sound_id: Int = 0,
    val format: String = "",
    val duration_s: Double = 0.0,
    val sha256: String = "",
    val md5: String = ""
)

class GameAudio(private val context: Context) : AutoCloseable {
    private val json = Json { ignoreUnknownKeys = true }
    private val entries: List<AudioEntry> = runCatching {
        context.assets.open("audio/manifest.json").bufferedReader().use { json.decodeFromString<List<AudioEntry>>(it.readText()) }
    }.getOrDefault(emptyList())
    private val prefs = context.getSharedPreferences("empires_audio", Context.MODE_PRIVATE)
    private val attributes = AudioAttributes.Builder()
        .setUsage(AudioAttributes.USAGE_GAME)
        .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
        .build()
    private val soundPool = SoundPool.Builder().setMaxStreams(8).setAudioAttributes(attributes).build()
    private val loaded = HashMap<String, Int>()
    private var music: MediaPlayer? = null
    private var currentMusic: String? = null

    var musicVolume: Float = prefs.getFloat("music_volume", 0.6f)
        set(value) {
            field = value.coerceIn(0f, 1f)
            music?.setVolume(field, field)
            prefs.edit().putFloat("music_volume", field).apply()
        }

    var sfxVolume: Float = prefs.getFloat("sfx_volume", 0.8f)
        set(value) {
            field = value.coerceIn(0f, 1f)
            prefs.edit().putFloat("sfx_volume", field).apply()
        }

    val musicEntries: List<AudioEntry> get() = entries.filter { it.category == "music" }

    val mainThemeMissing: Boolean get() = importedTheme() == null

    fun importedTheme(): File? {
        val external = File(context.filesDir, "audio_import/main_theme.mp3")
        if (external.exists()) return external
        val cached = assetFile("audio/import/main_theme.mp3")
        return if (cached.exists()) cached else null
    }

    fun playMusic(entry: AudioEntry) {
        if (currentMusic == entry.file) return
        stopMusic()
        val file = assetFile(entry.file)
        if (!file.exists()) return
        val player = MediaPlayer()
        player.setAudioAttributes(attributes)
        player.setDataSource(file.absolutePath)
        player.isLooping = true
        player.setVolume(musicVolume, musicVolume)
        player.prepare()
        player.start()
        music = player
        currentMusic = entry.file
    }

    fun playImportedTheme() {
        val file = importedTheme() ?: return
        if (currentMusic == file.absolutePath) return
        stopMusic()
        val player = MediaPlayer()
        player.setAudioAttributes(attributes)
        player.setDataSource(file.absolutePath)
        player.isLooping = true
        player.setVolume(musicVolume, musicVolume)
        player.prepare()
        player.start()
        music = player
        currentMusic = file.absolutePath
    }

    fun stopMusic() {
        music?.runCatching { stop(); release() }
        music = null
        currentMusic = null
    }

    fun playSfx(symbol: String) {
        val entry = entries.firstOrNull { it.symbol == symbol || it.file.endsWith("/$symbol") } ?: return
        val id = loaded.getOrPut(entry.file) {
            val file = assetFile(entry.file)
            if (!file.exists()) 0 else soundPool.load(file.absolutePath, 1)
        }
        if (id != 0) soundPool.play(id, sfxVolume, sfxVolume, 1, 0, 1f)
    }

    private fun assetFile(name: String): File {
        val target = File(context.cacheDir, "audio/$name")
        if (target.exists()) return target
        target.parentFile?.mkdirs()
        runCatching {
            context.assets.open(name).use { input -> target.outputStream().use { output -> input.copyTo(output) } }
        }
        return target
    }

    override fun close() {
        stopMusic()
        soundPool.release()
    }
}
