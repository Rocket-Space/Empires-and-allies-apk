package org.raisetheempires.nativeport.data

import org.raisetheempires.nativeport.render.RenderObject

data class MergedIsland(
    val objects: List<RenderObject>,
    val selectable: Map<Long, WorldObject>
)

fun mergeIslandObjects(initial: List<GridObject>, engine: List<WorldObject>): MergedIsland {
    val pending = engine.groupBy { Triple(it.defId, it.x, it.y) }.mapValues { it.value.toMutableList() }
    val used = HashSet<Long>()
    val objects = ArrayList<RenderObject>(initial.size + engine.size)
    val selectable = HashMap<Long, WorldObject>()
    for (source in initial) {
        val key = Triple(source.itemName, source.x, source.y)
        val match = pending[key]?.firstOrNull { it.uid !in used }
        if (match != null) {
            used.add(match.uid)
            objects.add(RenderObject(match.uid, source.itemName, source.x.toFloat(), source.y.toFloat(), source.z.toFloat(), match.state))
            selectable[match.uid] = match
        } else {
            val uid = -source.id
            val visual = WorldObject(uid, source.itemName, source.itemName, source.x, source.y, 1, 1, "Idle")
            objects.add(RenderObject(uid, source.itemName, source.x.toFloat(), source.y.toFloat(), source.z.toFloat(), "Idle"))
            selectable[uid] = visual
        }
    }
    for (objectItem in engine) {
        if (objectItem.uid in used) continue
        objects.add(RenderObject(objectItem.uid, objectItem.defId, objectItem.x.toFloat(), objectItem.y.toFloat(), 0f, objectItem.state))
        selectable[objectItem.uid] = objectItem
    }
    return MergedIsland(objects, selectable)
}
