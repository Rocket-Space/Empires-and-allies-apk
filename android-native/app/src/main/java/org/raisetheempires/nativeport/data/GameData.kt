package org.raisetheempires.nativeport.data

import android.content.Context
import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.util.Locale

@Serializable
data class BuildingDef(
    val id: String,
    val name: String = "",
    @SerialName("display_name") val displayName: String = "",
    val width: Int = 1,
    val height: Int = 1,
    val code: String = "",
    val subtype: String = "",
    @SerialName("store_type") val storeType: String = "",
    @SerialName("build_ms") val buildMs: Long = 0,
    @SerialName("build_ms_status") val buildMsStatus: String = "UNRECOVERED",
    val cost: List<ResourceAmount> = emptyList(),
    @SerialName("other_cost") val otherCost: Map<String, Long> = emptyMap(),
    val production: ProductionDef? = null,
    @SerialName("production_status") val productionStatus: String = "UNRECOVERED",
    @SerialName("required_level") val requiredLevel: Int = 1,
    @SerialName("required_workers") val requiredWorkers: Int = 0,
    @SerialName("produces_wood") val producesWood: Long = 0,
    @SerialName("produces_oil") val producesOil: Long = 0,
    @SerialName("produces_food") val producesFood: Long = 0,
    @SerialName("produces_rare") val producesRare: Long = 0,
    @SerialName("produces_xp") val producesXp: Long = 0,
    val image: String? = null
)

@Serializable
data class ResourceAmount(
    val resource: String = "",
    val value: Long = 0
)

@Serializable
data class ProductionDef(
    val resource: String = "",
    val amount: Long = 0,
    @SerialName("interval_ms") val intervalMs: Long = 0,
    val capacity: Long = 0
)

@Serializable
data class UnitDef(
    val id: String = "",
    @SerialName("display_name") val displayName: String = "",
    val code: String = "",
    val kind: String = "",
    @SerialName("unit_type") val unitType: String = "",
    val strength: Int = 0,
    val energy: Int = 0,
    val tier: Int = 0,
    val cost: List<ResourceAmount> = emptyList(),
    @SerialName("required_level") val requiredLevel: Int = 1,
    @SerialName("train_ms") val trainMs: Long = 0,
    @SerialName("train_ms_status") val trainMsStatus: String = "UNRECOVERED",
    val trainer: String? = null,
    val image: String? = null
)

@Serializable
data class LocalizedText(
    val text: String = "",
    val resolved: Boolean = false
)

@Serializable
data class BuildCategory(
    val id: String = "",
    val label: String = "",
    @SerialName("display_key") val displayKey: String = "",
    val icon: String? = null,
    val subtypes: List<String> = emptyList(),
    val buildings: List<String> = emptyList()
)

@Serializable
data class InventoryType(
    val name: String = "",
    val subtypes: List<String> = emptyList(),
    @SerialName("unit_types") val unitTypes: String = "",
    @SerialName("ignore_unit_types") val ignoreUnitTypes: String = ""
)

@Serializable
data class InventoryCategory(
    val id: String = "",
    val label: String = "",
    @SerialName("display_key") val displayKey: String = "",
    val icon: String? = null,
    val types: List<InventoryType> = emptyList()
)

@Serializable
data class IslandItem(
    val id: String,
    val name: String = "",
    val width: Int = 1,
    val height: Int = 1,
    val z: Float = 0f,
    val symbol: String? = null,
    val offset: String = "0,0",
    val images: List<ItemImageData> = emptyList(),
    @SerialName("additional_images") val additionalImages: List<AdditionalImageData> = emptyList(),
    val type: String? = null,
    val subtype: String? = null
)

@Serializable
data class WorldObject(
    val uid: Long = 0,
    @SerialName("def_id") val defId: String = "",
    val name: String = "",
    val code: String = "",
    val x: Int = 0,
    val y: Int = 0,
    val width: Int = 1,
    val height: Int = 1,
    val state: String = "Idle",
    val level: Int = 1,
    val pending: Long = 0,
    @SerialName("ready_in_ms") val readyInMs: Long = 0,
    @SerialName("production_resource") val productionResource: String? = null,
    @SerialName("production_amount") val productionAmount: Long? = null,
    @SerialName("training_unit") val trainingUnit: String? = null,
    @SerialName("training_ready_in_ms") val trainingReadyInMs: Long? = null,
    val removable: Boolean = true,
    val repairable: Boolean = false,
    val damaged: Boolean = false,
    @SerialName("build_phase") val buildPhase: Int = 0,
    @SerialName("build_steps_left") val buildStepsLeft: Int = 0,
    @SerialName("build_phase_steps") val buildPhaseSteps: Int = 0
)

@Serializable
data class PlacementCell(
    val x: Int = 0,
    val y: Int = 0,
    val valid: Boolean = false
)

@Serializable
data class TaskSnapshot(
    val id: String = "",
    val action: String = "",
    val description: String = "",
    val progress: Long = 0,
    val required: Long = 0,
    val completed: Boolean = false,
    val supported: Boolean = false
)

@Serializable
data class RewardSnapshot(
    val kind: String = "",
    val count: Long = 0,
    val item: String = ""
)

@Serializable
data class MissionSnapshot(
    val id: String = "",
    val title: String = "",
    val status: String = "Locked",
    val tasks: List<TaskSnapshot> = emptyList(),
    val rewards: List<RewardSnapshot> = emptyList()
)

@Serializable
data class TutorialSnapshot(
    val index: Int = 0,
    @SerialName("step_id") val stepId: String = "",
    val text: String = "",
    val active: Boolean = false,
    val completed: Boolean = false,
    val skipped: Boolean = false,
    @SerialName("paused_reason") val pausedReason: String? = null,
    val waiting: List<String> = emptyList(),
    val highlights: List<String> = emptyList()
)

@Serializable
data class AvatarSnapshot(
    val x: Float = 56f,
    val y: Float = 56f,
    val dir: String = "SW",
    val moving: Boolean = false,
    val acting: Boolean = false,
    @SerialName("action_kind") val actionKind: String = "",
    @SerialName("target_x") val targetX: Int = 0,
    @SerialName("target_y") val targetY: Int = 0,
    val progress: Float = 0f,
    val phase: Int = 0
)

@Serializable
data class Snapshot(
    @SerialName("clock_ms") val clockMs: Long = 0,
    val level: Long = 1,
    val xp: Long = 0,
    val wallet: Map<String, Long> = emptyMap(),
    val units: Map<String, Long> = emptyMap(),
    val inventory: Map<String, Long> = emptyMap(),
    val missions: List<MissionSnapshot> = emptyList(),
    val tutorial: TutorialSnapshot = TutorialSnapshot(),
    val objects: List<WorldObject> = emptyList(),
    val expansions: List<Int> = emptyList(),
    val avatar: AvatarSnapshot = AvatarSnapshot(),
    @SerialName("energy_ready_in_ms") val energyReadyInMs: Long = 0
)

@Serializable
data class GameEvent(
    val type: String = "",
    val reason: String? = null,
    val resource: String? = null,
    val amount: Long? = null,
    val uid: Long? = null,
    @SerialName("unit_id") val unitId: String? = null,
    val count: Long? = null,
    @SerialName("mission_id") val missionId: String? = null,
    val status: String? = null,
    val index: Int? = null,
    @SerialName("step_id") val stepId: String? = null,
    val text: String? = null,
    @SerialName("paused_reason") val pausedReason: String? = null,
    val pending: Long? = null,
    @SerialName("ready_in_ms") val readyInMs: Long? = null,
    @SerialName("def_id") val defId: String? = null,
    val width: Int? = null,
    val height: Int? = null,
    val cells: List<PlacementCell> = emptyList()
)

@Serializable
data class LevelDef(
    val level: Int = 0,
    @SerialName("required_xp") val requiredXp: Long = 0
)

@Serializable
data class SpriteEntry(
    val swf: String = "",
    val symbol: String = "",
    val status: String = "",
    val files: List<String> = emptyList()
)

class GameData(private val context: Context) {
    private val json = Json { ignoreUnknownKeys = true }

    fun read(name: String): String =
        context.assets.open(name).bufferedReader().use { it.readText() }

    fun buildings(): List<BuildingDef> = json.decodeFromString(read("game-data/buildings.json"))

    fun islandItems(): List<IslandItem> = json.decodeFromString(read("game-data/island-items.json"))

    fun sprites(): List<SpriteEntry> = json.decodeFromString(read("extracted/manifest.json"))

    fun terrain(): TerrainData = json.decodeFromString(read("game-data/terrain.json"))

    fun roads(): RoadData = json.decodeFromString(read("game-data/roads.json"))

    fun animations(): Map<String, AnimationDef> = json.decodeFromString(read("game-data/animations.json"))

    fun animationAssets(): Map<String, AnimationAsset> = json.decodeFromString(read("animations/manifest.json"))

    fun snapshot(raw: String): Snapshot = json.decodeFromString(raw)

    fun events(raw: String): List<GameEvent> = json.decodeFromString(raw)

    fun units(): List<UnitDef> = json.decodeFromString(read("game-data/units.json"))

    fun missionsJson(): String = read("game-data/missions.json")

    fun tutorialJson(): String = read("game-data/tutorial.json")

    fun buildCategories(): List<BuildCategory> = json.decodeFromString(read("game-data/build_categories.json"))

    fun inventoryCategories(): List<InventoryCategory> = json.decodeFromString(read("game-data/inventory_categories.json"))

    fun levels(): List<LevelDef> = json.decodeFromString(read("game-data/levels.json"))

    fun localization(): Map<String, LocalizedText> {
        val file = if (Locale.getDefault().language == "es") "game-data/localization_es.json" else "game-data/localization.json"
        return json.decodeFromString(read(file))
    }
}
