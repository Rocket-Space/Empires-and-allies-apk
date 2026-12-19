# Fase 3A - El renderizador original

Fecha: 2026-12-19. Rama: `master`.

Fuente: cliente `assets/ZGame.109338.swf` descompilado con FFDec (2.178 clases AS3). No se ha ejecutado ningún SWF. Las referencias de línea corresponden a la descompilación usada para esta fase.

## 1. Resumen ejecutivo

El cliente original no ordena los objetos del mundo por `x + y`. El orden de dibujo real de la isla es:

1. Una capa de fondo con el terreno, las carreteras y el contorno de expansión.
2. Una escena isométrica con todos los objetos del mundo.
3. Una capa de primer plano para efectos y UI.

Dentro de la escena, cada objeto se ordena por una clave calculada:

```text
screenY = proyeccion_isometrica(x, y, z).y + mitad_de_la_diagonal_de_la_huella
```

Esa clave se ordena de forma ascendente (menor primero, más al fondo). La proyección isométrica del cliente es `sx = x - y`, `sy = (x + y) / 2 - z` en píxeles de mundo. La huella es la mitad de la diagonal del rectángulo `sizeX x sizeY` en píxeles de mundo. Un objeto de 1x1 suma 45,25 px; uno de 2x2 suma 90,51 px.

El renderizado no tiene oclusión por píxel ni por profundidad 3D: es un painter's algorithm con esa única clave y, para empates, el orden de la lista de hijos. Los edificios grandes y los árboles comparten la misma lista.

## 2. Escala y proyección

### 2.1 Escala del mundo

`core/ZGlobal.as`:

- `cellSize:int = 64` (línea 275). Una celda isométrica mide 64x64 píxeles de mundo.
- `cellSizeM:Number = 0.015625` (línea 277), es decir `1/64`. Se usa para escalar coordenadas a metros en el QuadTree.

`zlabs/utils/MathUtils.as`:

- `tileToWorld(x, y, z, cellSize)` multiplica las tres componentes por `cellSize` (líneas 78-81).
- `worldToTile(pt, cellSize)` divide por `cellSize` (líneas 73-76).

### 2.2 Proyección

`as3isolib/geom/transformations/DefaultIsometricTransformation.as`, `spaceToScreen` (líneas 49-64):

```text
screen.z = z
screen.y = (x + y) / 2 - z
screen.x = x - y
```

La inversa, `screenToSpace` (líneas 25-47):

```text
space.z = z
space.x = x / 2 + y + z
space.y = y - x / 2 + z
```

`as3isolib/geom/IsoMath.as` expone `isoToScreen` y `screenToIso` con esa transformación (líneas 35-59). El diamante de una celda mide 128 px de ancho y 64 px de alto: avanzar una celda en `x` mueve +64 en pantalla X y +32 en pantalla Y; avanzar en `y` mueve -64 y +32. La altura `z` resta en pantalla Y.

### 2.3 Contenedores de vista

`as3isolib/display/IsoView.as`:

- `zoomContainer` contiene a `mContainer` y se centra en `(width / 2, height / 2)` al cambiar el tamaño (líneas 450-458).
- `mContainer` es la cámara: su desplazamiento es el punto actual de la vista (`validatePosition`, líneas 217-256).
- `backgroundContainer` se inserta en el índice 0 de `mContainer` (líneas 491-499).
- `sceneContainer` contiene las escenas isométricas (líneas 68-72).
- `foregroundContainer` se añade después de las escenas (líneas 501-509).
- `centerOnPt` proyecta el punto con `IsoMath.isoToScreen` cuando `param2` es `true` (líneas 258-273).

Por tanto el orden de la vista es: fondo, escena, primer plano. El zoom es una escala uniforme del `zoomContainer`, no una proyección distinta.

## 3. Composición de la escena de la isla

`core/worlds/islandworld/factory/IslandViewFactory.as` (líneas 46-95) construye la vista:

- Crea un `IsoView` y lo centra en `cameraStartingPosition`.
- Crea la escena `gameScene` con `QuadTreeLayoutRenderer` como layout (línea 61).
- Crea `SceneImageBlitComponent` y añade a él dos elementos: el sprite de terreno (`IslandMapComponent.m_displaySprite`) y el sprite de carreteras (`RoadRendererComponent.m_roadLayout`) (líneas 62-73).
- Crea dos `QuadSpatialManager` con `QuadTree(128x128, profundidad 4)`: uno para pavimento y otro para objetos (líneas 74-84).
- Ambos gestores espaciales se registran en el mismo `QuadTreeLayoutRenderer` (líneas 79 y 83).

`core/worlds/islandworld/components/IslandMapComponent.as` (líneas 101-128) recorre los `islands/island` de `gameSettings.xml` y crea un `TilesetTerrain` por isla. Todos comparten `m_displaySprite`. El agua es otra "isla" más (`Island3_Water`) y se dibuja en el orden del XML.

`core/worlds/islandworld/IslandWorld.as`:

- El tamaño por defecto del mundo es 200x200 (línea 57), pero se sustituye por `sizeX/sizeY` del mundo cargado (líneas 91-95). `farmSize` en settings es 112.
- Las carreteras vienen de `roadData` (líneas 126-131).
- Los objetos se crean con `BuildingEntity.createEntity` en el orden del guardado (líneas 141-214).

## 4. Orden de profundidad

### 4.1 Orden que se usa para dibujar: `screenY`

`rendering/renderingIso/QuadTreeLayoutRenderer.as`:

- `renderScene` obtiene la lista de objetos visibles de cada `QuadSpatialManager`, la ordena y reordena los hijos del escenario con `swapChildrenAt` (líneas 54-96).
- `quickSort` es exactamente `param1.sortOn("screenY", Array.NUMERIC)` (líneas 105-108). Es un orden ascendente por clave.

`rendering/renderingIso/QuadSpatialComponent.as`:

- `screenY` devuelve `_spriteCache.y + _gridCenterPixelOffsetY` (líneas 66-69).
- `_spriteCache` es el contenedor del `IsoSprite`, cuya `y` fija `IsoDisplayObject.validatePosition` a `IsoMath.isoToScreen(x, y, z).y` (`as3isolib/core/IsoDisplayObject.as`, líneas 366-372).
- `_gridCenterPixelOffsetY = sqrt(volume.x^2 + volume.y^2) * 0.5` (líneas 60-64).

`core/entities/components/BuildingSpatialComponent.as` (líneas 14-20) pasa precisamente `sqrt(sizeX^2 + sizeY^2) * 0.5` como huella al QuadTree, en unidades de celdas. El volumen en píxeles lo fija `BuildingEntity` con `tileToWorld(sizeX, sizeY, sizeZ, cellSize)` (`entity/BuildingEntity.as`, líneas 116-119).

Clave final en píxeles de mundo, para una celda `(x, y)` y una huella `(w, h)`:

```text
screenY = (x * 64 + y * 64) / 2 - z + 0.5 * sqrt((w * 64)^2 + (h * 64)^2)
        = 32 * (x + y) - z + 32 * sqrt(w^2 + h^2)
```

Consecuencias:

- La profundidad crece con `x + y`: es la diagonal de la cámara.
- Un objeto más alto en `z` tiene menor clave y se dibuja antes (detrás). `z` en carga es 0: la altura visual de un edificio está en su bitmap y en `sizeZ`, no en la posición.
- A igual `x + y`, una huella mayor se dibuja después (delante). Es lo que evita que un edificio 2x2 quede tapado por un árbol 1x1 situado en la misma diagonal.
- No se usa el centro del sprite para ordenar.

`QuadTreePositionItem.distance` (`zlabs/utils/quadTree/QuadTreePositionItem.as`, líneas 31-34) suma `length + footprint`, pero no se usa en `quickSort`. `insertionSort` (líneas 110-129 de `QuadTreeLayoutRenderer`) ordena por `length`, pero está muerto: no se invoca. No hay que confundirlos con el orden real.

### 4.2 Empates

`Array.sortOn` de AS3 no documenta estabilidad. En la práctica, para claves iguales el orden depende del algoritmo y del orden de inserción. La reconstrucción debe elegir un orden estable y documentado: clave `screenY`, después índice de inserción en la lista de la capa. Los objetos con la misma clave conservan el orden del guardado.

### 4.3 Otro orden distinto: selección, no dibujo

`zlabs/rendering/renderingISO/IsoSpatialManager.as` declara `sortOnProps = ["y", "x", "z"]` y ordena con `Array.NUMERIC | Array.DESCENDING` (líneas 13 y 79-82). Se usa en `getIsoObjectsUnderPoint` para elegir el objeto más cercano al ratón, no para dibujar. No debe trasladarse al renderizador.

### 4.4 Orden topológico alternativo

`as3isolib/display/renderers/DefaultSceneLayoutRenderer.as` (líneas 28-129) implementa otro sistema: detecta solapamientos AABB en espacio isométrico `(x, y, z, width, length, height)` y hace un orden topológico con `place()`. La escena de la isla no lo usa (usa `QuadTreeLayoutRenderer`), pero sí otras escenas. Es útil como referencia de oclusión entre volúmenes: dos objetos se consideran solapados si sus cajas isométricas se intersecan; para huellas idénticas en la misma posición, el más alto se dibuja después (líneas 84-90).

### 4.5 Qué significa para la oclusión

No hay máscaras de oclusión generales. El único `mask` que aparece es el de efectos especiales (`setMask` en `IsoSpriteComponent`, líneas 241-260). Un árbol detrás de un edificio se resuelve solo por `screenY`; si el árbol está en una fila con mayor `x + y` que el edificio, se dibujará delante aunque visualmente parezca detrás. Es el comportamiento original y así debe reproducirse, documentando el caso.

## 5. Capas reales del cliente

| Orden | Contenedor / pieza | Contenido | Evidencia |
| --- | --- | --- | --- |
| 1 | `IsoView.backgroundContainer` | Terreno (`IslandMapComponent.m_displaySprite`), carreteras (`RoadRendererComponent.m_roadLayout`), contorno de expansión (`m_expansionSprite`) | `IsoView.as` 491-499; `IslandViewFactory.as` 62-73; `IslandMapComponent.as` 60-63 |
| 2 | `IsoView.sceneContainer` → `gameScene` | Un `IsoSprite` por objeto del mundo, ordenado por `screenY` | `IslandViewFactory.as` 61; `QuadTreeLayoutRenderer.as` 54-96 |
| 2a | Hijos internos de cada `IsoSprite` | Gráficos base (bitmap), luego capas overlay (`sprites`), luego animaciones en el índice 0 | `IsoSpriteRenderer.as` 82-98; `IsoSpriteComponent.as` 297-360; `AnimationCanvasComponent.as` 149-181 |
| 3 | `IsoView.foregroundContainer` | Efectos y elementos por delante de la escena | `IsoView.as` 501-509 |
| 4 | `IsoView.maskShape`, `borderShape` | Recorte y borde de pantalla, fuera del zoom | `IsoView.as` 74-78 |
| 5 | HUD / menús | Capas 2D del juego | `core/ui`, `ViewManager` |

Dentro de la escena hay dos listas espaciales: pavimento (`area1`) y objetos (`area2`). En `QuadTreeLayoutRenderer.renderScene` se ordena y coloca primero la lista de pavimento y después la de objetos (el índice de destino acumula `_loc3_ += _loc5_`, líneas 61-89). Por eso el pavimento siempre queda debajo de los objetos, aunque su `screenY` sea mayor. Es el único caso de "capa rígida" del original y hay que conservarlo.

## 6. Sprites, símbolos y anclajes

### 6.1 Anclaje del bitmap

`zlabs/rendering/renderingISO/IsoSpriteRenderer.as`:

- `getCurrentFrame` elige el símbolo por índice de sprite y dirección (`getFrame(spriteIndex, direction)`) (líneas 47-58).
- `updateDisplayObjectTransform` calcula la matriz de dibujo (líneas 119-130):

```text
imageOffset.x = -bitmap.width / 2 + item.offset.x
imageOffset.y = -bitmap.height + volume.y + item.offset.y
```

- `onImageUpdated` dibuja el bitmap en `IsoSprite.container.graphics` con esa matriz (líneas 82-98).

El contenedor del objeto está en la proyección de `(x, y, z)`. Por tanto el bitmap se ancla abajo-centro, desplazado `volume.y` (la profundidad de la huella) y el `offset` del XML. No se centra el sprite en la celda.

### 6.2 Composición de capas

`rendering/rendering2d/GameArtComponent.as`:

- `itemImage` recibe la imagen base y las `additionalImages` (líneas 104-132).
- `buildImage` dibuja la base y luego cada capa adicional con una `Matrix` trasladada y con `b`/`c` iguales a la inclinación (`skew`) (líneas 187-252).
- Las capas adicionales se anclan abajo (`y = base.height - layer.height`) más su offset (línea 223).

No hay que asumir un PNG por símbolo: un objeto puede ser una base más varias capas, y las capas pueden tener sesgo.

### 6.3 Direcciones y hojas de sprites

`zlabs/rendering/rendering2D/spritesheet/SpriteContainerComponent.as`:

- `getFrame(frame, direction)` elige el fotograma bruto por dirección (líneas 76-120).
- `generateFrameNotes` asigna `RawFrame = directionIndex * frameCount + frame` (líneas 157-178).

`core/gameobjects/GameItem.as` define las direcciones `["sw","nw","ne","se","w","n","e","s"]` (línea 125) y carga cada `<image name="...">` con su `url`, `offset`, `skew` y animaciones (líneas 342-432).

### 6.4 Escala de imagen

`GameItem.imageScale` y `ZGlobal.cellSize` intervienen en la escala final del símbolo. El bitmap se dibuja a tamaño nativo dentro del contenedor isométrico; el zoom de la vista es el que escala todo el mundo.

## 7. Terreno y tileset

`core/tilemap/TilesetTerrain.as`:

- Cada `<tile pos="px,py" type="...">` de una isla crea un `TileImage` y datos de construcción (líneas 72-87).
- La posición `pos` está en unidades de 4 celdas: `Island.createBoundingRect` multiplica `pos` por 4 (`core/worlds/islandworld/components/Island.as`, líneas 98-125).

`core/tilemap/TileImage.as` (líneas 92-113) ancla cada bitmap:

```text
sizeFactor = mapSize / (bitmap.height / cellSize)
pt = (sizeFactor - 1 - pos.y - sizeFactor, pos.x) * (bitmap.width, bitmap.height)
screen = IsoMath.screenToIso(pt)
bitmap.x = screen.x
bitmap.y = screen.y * 0.5 - cellSize * 2
```

Con `Island3_Tileset_ENV.swf` (bitmaps de 512x256), `mapSize = 112` y `cellSize = 64`, la fórmula equivale a:

```text
bitmap.x = project(4*pos.x, 4*pos.y).x - bitmap.width / 2
bitmap.y = project(4*pos.x, 4*pos.y).y
```

Es decir, el bitmap se ancla arriba-centro en la esquina superior del bloque de 4x4 celdas. El tileset `Island3_TileSet` de la revisión 107829 tiene 14 símbolos `Beach0001..Beach0014`; el XML declara además un patrón `data` de 16 valores (L/W/N) por tile que se escribe en el mapa de construcción (`Tileset.loadBuildData`, `Tileset.as` líneas 165-193; `TilesetManager.populateBuildData`, líneas 67-90).

`core/tilemap/TileAnimation.as` y `Tileset.as` (líneas 90-163) generan la animación del agua con un shader solo si `TilesetManager.ANIMATING_WATER` es `true`. En la revisión analizada vale `false` (línea 13), así que el agua es estática.

## 8. Carreteras

`rendering/road/RoadTileSetManager.as`:

- Las carreteras son segmentos rectos entre celdas (`Road.as`, líneas 20-35 y 142-145).
- Cada segmento se rasteriza en celdas con `drawStraightLine` (líneas 60-103).
- Para cada celda se calcula una máscara de vecinos:

```text
bits = String(north) + String(east) + String(south) + String(west)
```

- `junctionCheck` traduce esa máscara a uno de 16 índices (líneas 549-593): 0 básico, 1-4 esquinas, 5-8 T, 9 cruce, 10-11 rectas, 12-15 extremos.
- `onRoadLoaded` asocia cada índice con su símbolo del SWF (líneas 164-209).
- `newBitmap` coloca cada tile en `isoToLocal(tile * cellSize)` con `x -= cellSize` (mitad del ancho de 128) y `y` sin desplazar (líneas 822-831). El tile se ancla arriba-centro igual que el terreno.

Las carreteras se dibujan en `m_roadLayout`, que es un elemento del fondo blitteado. Nunca se intercalan con los edificios: siempre están detrás.

## 9. Ocupación, huellas y objetos solapados

`core/managers/BuildManager.as`:

- `addFootprint` (líneas 320-345) no rechaza un objeto si la celda ya está ocupada. Hace OR del tipo de construcción y añade la entidad a `m_objectMap` ordenada por `volume.z` (de mayor a menor). Es decir, en carga los objetos se apilan.
- `m_objectMap` permite varios objetos por celda.
- La validación de ocupación se aplica a colocaciones nuevas (`isValidForBuild`, `validatePlacement`), no a la carga del guardado.
- `modifyPosForPlacement` (líneas 633-651) desplaza +1 celda en `x` e `y` cuando la huella es impar en ambos ejes y la dirección no es SW. Esto afecta a edificios 3x3.

Consecuencia: el motor nativo actual usa un `HashSet` de celdas ocupadas y descarta 3 objetos de `initial-island.json` (posiciones duplicadas `80,83`, `55,57`, `57,57`). El cliente original no los descarta. La representación visual debe conservar los 507.

## 10. Animaciones

`core/managers/animationManager/Animation.as`:

- Cada `<image>` de la sección `animations` define `fps`, `numFrames`, `frameWidth`, `frameHeight`, `root/@position`, `loopCount`, `doNotLoop`, `randomStart`, `pausable` y `asset/@url` (líneas 37-69).
- `frameTime = 1 / fps` (líneas 91-94).
- Los fotogramas se recortan de una hoja de sprites con `FixedSizeDivider` (líneas 71-79) y se obtienen con `getData(frame)` (líneas 147-155).

`rendering/rendering2d/AnimationComponent.as`:

- Acumula tiempo y avanza fotogramas (líneas 207-249).
- La posición del bitmap es el ancla menos `rootPoint` (líneas 168-170) más el último offset del renderer base (líneas 270-282).
- `randomStart` desfasa animaciones en bucle; `pausable` permite congelarlas en modo de baja calidad.

`core/managers/animationManager/AnimationManager.as` carga las animaciones desde settings y las culla por zoom (`animationCullZoom = 0.3`).

## 11. Diferencias con el renderizador nativo actual

`android-native/app/src/main/java/org/raisetheempires/nativeport/ui/IsometricMap.kt` (estado previo a esta fase):

| Aspecto | Cliente original | Implementación actual |
| --- | --- | --- |
| Profundidad | `screenY + mitad diagonal huella`, ascendente | `compareBy(x + y, item.z)` |
| `z` del item | Altura del volumen (`sizeZ`), no elevación | Se usa como elevación en pantalla |
| Anclaje | Abajo-centro: `-w/2 + offset.x`, `-h + sizeY*64 + offset.y` | Centro: `anchor - (w/2, h - tileH/2)` |
| Terreno | Tileset original anclado arriba-centro | Diamantes verdes genéricos |
| Carreteras | Capa de fondo con 16 variantes de unión | No se dibujan |
| Capas | Fondo, escena ordenada, primer plano | Una sola lista |
| Sprites | Base + capas adicionales con offset/skew | Un solo PNG por símbolo |
| Animaciones | Hojas de sprites con fps y rootPoint | No hay |

Esta tabla es la razón de la Fase 3: no basta con cambiar colores, hay que cambiar el modelo de escena, el anclaje y los datos que lo alimentan.

## 12. Decisiones de reconstrucción derivadas

1. Proyección: `sx = (x - y) * 32`, `sy = (x + y) * 16 - z` para celdas (equivalente a `cellSize = 64`).
2. Profundidad: `32 * (x + y) - z + 32 * sqrt(w^2 + h^2)` para objetos, con desempate estable por índice.
3. Las carreteras y el terreno van en capas de fondo; los objetos en una capa ordenada; la selección y el HUD, encima.
4. El pavimento, si existe, precede a los objetos.
5. El anclaje de objetos es abajo-centro con `volume.y` y `offset`.
6. Las capas adicionales de un sprite se componen con su offset y su skew.
7. No se descartan objetos del mapa inicial por solapamiento: el original los apila y ordena por `z` de volumen.
8. Las animaciones se recuperan de las hojas de sprites de settings, no se inventan.

## 13. Clases de referencia

| Función | Clases |
| --- | --- |
| Proyección | `DefaultIsometricTransformation`, `IsoMath`, `Pt` |
| Escala | `ZGlobal`, `MathUtils` |
| Vista y cámara | `IsoView`, `IsoViewComponent` |
| Escena y capas | `IsoScene`, `IsoContainer`, `IsoSprite`, `QuadSpatialManager`, `QuadTreeLayoutRenderer` |
| Profundidad | `QuadTreeLayoutRenderer`, `QuadSpatialComponent`, `QuadTreePositionItem`, `BuildingSpatialComponent` |
| Objetos | `BuildingEntity`, `IsoSpriteComponent`, `IsoSpriteRenderer`, `IsoGameSprite` |
| Sprites compuestos | `GameArtComponent`, `SpriteContainerComponent`, `SpriteSheetComponent`, `ZGameSpriteSheetComponent`, `GameItem`, `ItemImage` |
| Terreno | `IslandMapComponent`, `TilesetTerrain`, `TileImage`, `Tileset`, `TilesetManager`, `TileAnimation`, `Island` |
| Carreteras | `Road`, `RoadTileSetManager`, `RoadRendererComponent` |
| Animación | `AnimationManager`, `Animation`, `AnimationComponent`, `AnimationCanvasComponent` |
| Ocupación | `BuildManager`, `BuildFootprintComponent` |
| Blit de fondo | `SceneImageBlitComponent`, `BackgroundScroller` |
