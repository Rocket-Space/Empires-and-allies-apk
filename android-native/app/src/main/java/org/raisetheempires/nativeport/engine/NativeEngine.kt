package org.raisetheempires.nativeport.engine

class NativeEngine(catalogJson: String, resourcesJson: String, missionsJson: String, tutorialJson: String, levelsJson: String, savePath: String) : AutoCloseable {
    private var handle: Long = nativeCreate(catalogJson, resourcesJson, missionsJson, tutorialJson, levelsJson, savePath)

    val isOpen: Boolean
        get() = handle != 0L

    fun seedIsland(islandJson: String): Int = nativeSeedIsland(handle, islandJson)

    fun place(defId: String, x: Int, y: Int): String = nativePlace(handle, defId, x, y)

    fun advance(ms: Long): String = nativeAdvance(handle, ms)

    fun sync(nowUnixMs: Long): String = nativeSync(handle, nowUnixMs)

    fun collect(uid: Long): String = nativeCollect(handle, uid)

    fun avatarAction(uid: Long, action: String): String = nativeAvatarAction(handle, uid, action)

    fun train(uid: Long, unitId: String): String = nativeTrain(handle, uid, unitId)

    fun collectUnit(uid: Long): String = nativeCollectUnit(handle, uid)

    fun upgrade(uid: Long): String = nativeUpgrade(handle, uid)

    fun preview(defId: String, x: Int, y: Int): String = nativePreview(handle, defId, x, y)

    fun remove(uid: Long): String = nativeRemove(handle, uid)

    fun repair(uid: Long): String = nativeRepair(handle, uid)

    fun move(uid: Long, x: Int, y: Int): String = nativeMove(handle, uid, x, y)

    fun missionEvent(action: String, targets: List<String>, amount: Long): String =
        nativeMissionEvent(handle, action, targets.joinToString("|"), amount)

    fun claimMission(missionId: String): String = nativeClaimMission(handle, missionId)

    fun tutorialEvent(event: String, param: String): String = nativeTutorialEvent(handle, event, param)

    fun skipTutorial(): String = nativeSkipTutorial(handle)

    fun snapshot(): String = nativeSnapshot(handle)

    fun save(): Boolean = nativeSave(handle)

    fun load(): Boolean = nativeLoad(handle)

    override fun close() {
        if (handle != 0L) {
            nativeDestroy(handle)
            handle = 0L
        }
    }

    private external fun nativeCreate(catalogJson: String, resourcesJson: String, missionsJson: String, tutorialJson: String, levelsJson: String, savePath: String): Long

    private external fun nativeDestroy(handle: Long)

    private external fun nativeSeedIsland(handle: Long, islandJson: String): Int

    private external fun nativePlace(handle: Long, defId: String, x: Int, y: Int): String

    private external fun nativeAdvance(handle: Long, ms: Long): String

    private external fun nativeSync(handle: Long, nowUnixMs: Long): String

    private external fun nativeCollect(handle: Long, uid: Long): String

    private external fun nativeAvatarAction(handle: Long, uid: Long, action: String): String

    private external fun nativeTrain(handle: Long, uid: Long, unitId: String): String

    private external fun nativeCollectUnit(handle: Long, uid: Long): String

    private external fun nativeUpgrade(handle: Long, uid: Long): String

    private external fun nativePreview(handle: Long, defId: String, x: Int, y: Int): String

    private external fun nativeRemove(handle: Long, uid: Long): String

    private external fun nativeRepair(handle: Long, uid: Long): String

    private external fun nativeMove(handle: Long, uid: Long, x: Int, y: Int): String

    private external fun nativeMissionEvent(handle: Long, action: String, targets: String, amount: Long): String

    private external fun nativeClaimMission(handle: Long, missionId: String): String

    private external fun nativeTutorialEvent(handle: Long, event: String, param: String): String

    private external fun nativeSkipTutorial(handle: Long): String

    private external fun nativeSnapshot(handle: Long): String

    private external fun nativeSave(handle: Long): Boolean

    private external fun nativeLoad(handle: Long): Boolean

    companion object {
        init {
            System.loadLibrary("empires_ffi")
        }
    }
}
