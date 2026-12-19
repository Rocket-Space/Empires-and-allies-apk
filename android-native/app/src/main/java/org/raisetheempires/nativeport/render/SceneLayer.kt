package org.raisetheempires.nativeport.render

enum class LayerGroup(val order: Int, val sorted: Boolean) {
    BACKGROUND(0, false),
    PAVING(1, true),
    WORLD(2, true),
    FOREGROUND(3, true),
    UI(4, false)
}

enum class SceneLayer(val group: LayerGroup, val order: Int) {
    WATER(LayerGroup.BACKGROUND, 0),
    TERRAIN(LayerGroup.BACKGROUND, 1),
    TRANSITIONS(LayerGroup.BACKGROUND, 2),
    ROADS(LayerGroup.BACKGROUND, 3),
    PAVING(LayerGroup.PAVING, 4),
    ENVIRONMENT(LayerGroup.WORLD, 5),
    BUILDINGS(LayerGroup.WORLD, 5),
    UNITS(LayerGroup.WORLD, 5),
    EFFECTS(LayerGroup.FOREGROUND, 6),
    SELECTION(LayerGroup.UI, 7),
    HUD(LayerGroup.UI, 8)
}
