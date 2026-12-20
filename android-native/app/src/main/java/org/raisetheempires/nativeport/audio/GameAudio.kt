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
        .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
        .build()
    private val soundPool = SoundPool.Builder().setMaxStreams(8).setAudioAttributes(attributes).build()
    private val loaded = HashMap<String, Int>()
    private var music: MediaPlayer? = null
    private var currentMusic: String? = null

    var musicMuted: Boolean = prefs.getBoolean("music_muted", false)
        private set

    var sfxMuted: Boolean = prefs.getBoolean("sfx_muted", false)
        private set

    fun playMainTheme() {
        playLooping("audio/music/main_theme.mp4")
    }

    fun playBattleTheme() {
        playLooping("audio/music/battle.mp4")
    }

    private fun playLooping(name: String) {
        if (currentMusic == name) return
        stopMusic()
        val file = assetFile(name)
        if (!file.exists()) return
        val player = MediaPlayer()
        player.setAudioAttributes(attributes)
        player.setDataSource(file.absolutePath)
        player.isLooping = true
        player.setVolume(if (musicMuted) 0f else 1f, if (musicMuted) 0f else 1f)
        player.prepare()
        player.start()
        music = player
        currentMusic = name
    }

    fun toggleMusicMute() {
        musicMuted = !musicMuted
        prefs.edit().putBoolean("music_muted", musicMuted).apply()
        val volume = if (musicMuted) 0f else 1f
        music?.setVolume(volume, volume)
    }

    fun toggleSfxMute() {
        sfxMuted = !sfxMuted
        prefs.edit().putBoolean("sfx_muted", sfxMuted).apply()
    }

    fun stopMusic() {
        music?.runCatching { stop(); release() }
        music = null
        currentMusic = null
    }

    fun playSfx(symbol: String) {
        if (sfxMuted) return
        val entry = entries.firstOrNull { it.symbol == symbol || it.file.endsWith("/$symbol") } ?: return
        val id = loaded.getOrPut(entry.file) {
            val file = assetFile(entry.file)
            if (!file.exists()) 0 else soundPool.load(file.absolutePath, 1)
        }
        if (id != 0) soundPool.play(id, 1f, 1f, 1, 0, 1f)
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
