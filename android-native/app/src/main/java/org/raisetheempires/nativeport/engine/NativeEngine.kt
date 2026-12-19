package org.raisetheempires.nativeport.engine

class NativeEngine(catalogJson: String, resourcesJson: String, savePath: String) : AutoCloseable {
    private var handle: Long = nativeCreate(catalogJson, resourcesJson, savePath)

    val isOpen: Boolean
        get() = handle != 0L

    fun seedIsland(islandJson: String): Int = nativeSeedIsland(handle, islandJson)

    fun place(defId: String, x: Int, y: Int): String = nativePlace(handle, defId, x, y)

    fun advance(ms: Long): String = nativeAdvance(handle, ms)

    fun collect(uid: Long): String = nativeCollect(handle, uid)

    fun snapshot(): String = nativeSnapshot(handle)

    fun save(): Boolean = nativeSave(handle)

    fun load(): Boolean = nativeLoad(handle)

    override fun close() {
        if (handle != 0L) {
            nativeDestroy(handle)
            handle = 0L
        }
    }

    private external fun nativeCreate(catalogJson: String, resourcesJson: String, savePath: String): Long

    private external fun nativeDestroy(handle: Long)

    private external fun nativeSeedIsland(handle: Long, islandJson: String): Int

    private external fun nativePlace(handle: Long, defId: String, x: Int, y: Int): String

    private external fun nativeAdvance(handle: Long, ms: Long): String

    private external fun nativeCollect(handle: Long, uid: Long): String

    private external fun nativeSnapshot(handle: Long): String

    private external fun nativeSave(handle: Long): Boolean

    private external fun nativeLoad(handle: Long): Boolean

    companion object {
        init {
            System.loadLibrary("empires_ffi")
        }
    }
}
