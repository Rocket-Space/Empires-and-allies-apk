# Fase 3E - Carreteras y decoración

Fecha: 2026-12-19. Rama: `master`.

## 1. Fuente de carreteras

| Dato | Valor |
| --- | --- |
| SWF | `assets/sol_assets_octdict/assets/game/roads/roads.swf` |
| Tamaño | 44.480 bytes |
| SHA-256 | `8e488846a518d1915a3397e18b8ab11fe96cc40ffdb692838b999ca483ed31c3` |
| Símbolos | 18: `road_X_SW.png`, 4 esquinas, 4 T, 2 rectas, 4 extremos y 3 decoraciones de ladrillo |
| Formato | 16 `DefineBitsJPEG3` + 2 `DefineBitsLossless2` |
| Tamaño de tile | 130x66 |

Manifiesto: `android-native/app/src/main/assets/roads/manifest.json`.

## 2. Modelo de datos original

Una carretera es un segmento recto entre dos celdas (`Road.as`). Se serializa como:

```text
x1,y1|x2,y2
```

`RoadTileSetManager.drawStraightLine` expande el segmento a todas las celdas intermedias. Para cada celda se calcula una máscara de vecinos en este orden:

```text
north, east, south, west
```

y se traduce a un índice de tile:

| Máscara | Índice | Símbolo |
| --- | --- | --- |
| 0000 | 0 | road_X_SW |
| 0110 | 1 | road_corner_N |
| 0011 | 2 | road_corner_W |
| 1001 | 3 | road_corner_S |
| 1100 | 4 | road_corner_E |
| 1101 | 5 | road_t_NE |
| 1110 | 6 | road_t_SE |
| 0111 | 7 | road_t_SW |
| 1011 | 8 | road_t_NW |
| 1111 | 9 | road_X_SW |
| 1010 | 10 | road_straight_SW |
| 0101 | 11 | road_straight_SE |
| 0010 | 12 | road_end_SW |
| 0001 | 13 | road_end_NW |
| 1000 | 14 | road_end_NE |
| 0100 | 15 | road_end_SE |

La tabla está duplicada en `RoadJunction.index` (Kotlin) con pruebas que recorren las 16 máscaras.

## 3. Anclaje

`RoadTileSetManager.newBitmap`:

```text
p = isoToLocal(tileX * 64, tileY * 64)
bitmap.x = p.x - 64
bitmap.y = p.y
```

El tile de 130x66 se ancla arriba-centro con un desplazamiento de 1 px respecto al centro exacto (65 - 64). Se reproduce tal cual: `RoadChunk.bounds()` usa `project(x, y).x - 32` y `project(x, y).y`.

## 4. Isla inicial

`allies/initial-island.json` contiene 32 segmentos de carretera:

- 32 celdas únicas tras expandir.
- BBox: (50,51)-(62,63).
- Distribución de uniones: 10 rectas SW, 10 rectas SE, 4 esquinas (una por orientación), 4 T (una por orientación) y 4 extremos (uno por orientación). No hay cruces.
- Todas las celdas son de una sola celda por segmento en este guardado.

El render de referencia (`docs/phase3/captures/isla-inicial.png`) muestra el conjunto como una plaza de ladrillo rojo junto a los edificios.

## 5. Capa de carreteras

En el cliente original las carreteras se añaden a `SceneImageBlitComponent` junto con el terreno: siempre están en el fondo, nunca intercaladas con edificios. La reconstrucción mantiene la capa 4 (carreteras) por encima del terreno y por debajo de la capa ordenada de objetos. Si en el futuro una carretera debe tapar un edificio, el sistema de capas permite moverla de grupo, pero no es el comportamiento original.

## 6. Decoración

`roads.swf` incluye tres tiles de decoración (`road_bricks_beige`, `pink`, `red`). Se extraen y se registran en el manifiesto. `initial-island.json` no las usa; los 32 segmentos usan las piezas de unión normales.

## 7. Objetos de la isla inicial

| Métrica | Valor |
| --- | --- |
| Objetos | 507 |
| `itemName` distintos | 31 |
| Posiciones duplicadas | 3 (`80,83`, `55,57`, `57,57`) |
| `referenceItem` no nulo | 0 |

El motor nativo (`insert_existing`) descarta 3 objetos porque su grid no permite solapamiento. El cliente original **sí** los conserva: `BuildManager.addFootprint` hace OR del tipo de construcción y apila la entidad en `m_objectMap` ordenada por `volume.z`; la validación de ocupación se usa al colocar objetos nuevos, no al cargar un guardado.

La UI nativa fusiona la lista inicial con el snapshot del motor (`mergeIslandObjects`): conserva los 507 objetos, enlaza cada objeto del motor con el primero de la lista inicial en la misma celda, y añade los objetos que solo existen en el motor (edificios colocados por el jugador). Los 3 descartados se dibujan igualmente como objetos visuales sin uid de motor; no se pueden recolectar.

## 8. Reproducción

```bash
python3 tools/extract/extract_roads.py
python3 tools/convert/build_scene_data.py
```

## 9. Pendiente

- Reproducir la animación de colocación de carreteras (`RoadTileSetManager.roadAnimation`, 100 ms por pieza). En la carga inicial no se anima.
- Validar en dispositivo que el tile de 130x66 no muestra costuras entre celdas.
- Extraer variantes de carretera de otras revisiones si aparecen diferencias.
