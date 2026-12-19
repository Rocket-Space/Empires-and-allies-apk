# Fase 3D - Sprites compuestos

Fecha: 2026-12-19. Rama: `master`.

## 1. Modelo original

Un objeto del mundo no es un PNG. Es un `IsoSprite` con:

1. Un contenedor isométrico posicionado en `(x, y, z)`.
2. Un bitmap base dibujado en `container.graphics` con una matriz de anclaje.
3. Una lista de capas overlay (`IsoSprite.sprites`).
4. Animaciones añadidas como hijos del contenedor.

Referencias: `IsoSpriteComponent.as` (297-360), `IsoSpriteRenderer.as` (82-98), `GameArtComponent.as` (187-252), `IsoSprite.as` (71-112).

## 2. Símbolo, no archivo

Las URLs de settings tienen la forma:

```text
assets/game/props/Props.swf/Prop_ScaryTree_01_SW.png
```

El nombre del símbolo (`Prop_ScaryTree_01_SW.png`) es la clave dentro del SWF. El proyecto resuelve ese símbolo con la tabla `SymbolClass` del SWF y conserva el `tag_id` en el manifiesto de extracción. Un mismo símbolo puede ser:

- Un `DefineBits` / `DefineBitsJPEG2` / `DefineBitsJPEG3` / `DefineBitsLossless2` (bitmap directo).
- Un `DefineSprite` con varios hijos y fotogramas (composición con línea de tiempo).

El extractor actual cubre el primer caso. El segundo se marca `needs_render` y no se sustituye por un PNG inventado.

## 3. Anclaje del sprite base

`IsoSpriteRenderer.updateDisplayObjectTransform`:

```text
imageOffset.x = -bitmap.width / 2 + image.offset.x
imageOffset.y = -bitmap.height + volume.y + image.offset.y
```

- `volume.y = sizeY * 64`.
- `image.offset` viene del atributo `offset` del XML del item.
- El bitmap se ancla abajo-centro, no en el centro.
- La posición del contenedor es la proyección de `(x, y, z)`.

En la reconstrucción: `IslandSceneBuilder.buildSprite`.

## 4. Capas adicionales

`GameArtComponent.itemImage` guarda la imagen base y la lista `additionalImages`. `buildImage` dibuja la base y después cada capa:

```text
layer.x = additional.offset.x
layer.y = base.height - layer.height + additional.offset.y
matrix.b = additional.skew.y
matrix.c = additional.skew.x
```

Es decir, las capas se anclan abajo y comparten el tamaño del lienzo base. `skew` no es rotación: es una matriz de inclinación.

En la reconstrucción, `SpriteRepository.compose` recibe la base y las capas, aplica `Matrix.setSkew(skewX, skewY)` y `postTranslate`, y devuelve un único `Bitmap` compuesto. Se hace una vez por item y se cachea.

## 5. Animaciones superpuestas

Cada `<image>` puede declarar `<animation name="..." anchorPoint="..."/>`. La animación se define en la sección `animations` de settings con:

- `fps`, `numFrames`, `frameWidth`, `frameHeight`.
- `root/@position`.
- `asset/@url` (hoja de sprites).
- `loopCount`, `doNotLoop`, `randomStart`, `pausable`, `useLastOffset`.

`AnimationComponent`:

```text
posicion = anchorPoint - rootPoint
bitmap.x = posicion.x + imageOffset.x
bitmap.y = posicion.y + imageOffset.y
frameTime = 1 / fps
```

En la reconstrucción, `SpriteOverlay` guarda los fotogramas recortados de la hoja, los fps y la posición `anchor - root + imageOffset`. El renderer dibuja el fotograma correspondiente al tiempo actual después del sprite base.

## 6. Direcciones

`GameItem.DIRECTION_NAMES = ["sw","nw","ne","se","w","n","e","s"]`. `SpriteContainerComponent.getFrame(frame, direction)` mapea dirección y fotograma a un índice bruto:

```text
raw = directionIndex * frameCount + frame
```

La isla inicial usa sobre todo `sw`; se conserva la lista completa de imágenes de cada item para poder elegir otra dirección.

## 7. Estado actual

| Pieza | Estado |
| --- | --- |
| Bitmap base por símbolo | Recuperado de 228 referencias MVP: 220 extraídas, 8 ausentes |
| Offset de imagen | Recuperado de settings y aplicado |
| `volume.y` en el anclaje | Aplicado |
| Capas adicionales con offset/skew | Implementado en compilación de escena |
| Animaciones con hoja de sprites | Recuperadas 9 animaciones usadas por la isla inicial |
| Símbolos `DefineSprite` | Pendiente: requieren renderizar la línea de tiempo |
| Máscaras de efectos | Pendiente: se usan en UI/estados, no en la isla inicial |
| Direcciones múltiples | Datos conservados; el render elige `sw` |

Las 8 referencias ausentes son iconos de UI de `GeneralAssetGroup_UI.swf`; no afectan al terreno ni a los objetos de la isla.

## 8. Límites

- El alfa JPEG3 se compone en tiempo de carga con `PorterDuff.DST_IN`.
- Un símbolo que sea un `DefineSprite` no se puede exportar con el extractor de bitmaps; se documenta como hueco.
- El orden de las capas adicionales es el del XML, no el de un atlas.
- La animación usa un reloj de 66 ms por defecto; no reproduce con exactitud el `frameTime` de Flash para todos los fps, es una aproximación por frame de pantalla.
