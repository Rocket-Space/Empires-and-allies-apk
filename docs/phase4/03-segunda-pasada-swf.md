# Fase 4B - Segunda pasada SWF

Fecha: 2026-12-19. Rama: `master`.

Herramienta: `tools/extract/swf_render.py`.

Validación: `tools/extract/validate_swf_render.py`.

## 1. Objetivo

Recuperar arte que el extractor de bitmaps directos no reconstruye: `DefineSprite`, timelines, matrices, color transforms, máscaras y formas vectoriales. Los SWF se tratan como datos, nunca como contenido activo.

## 2. Arquitectura

| Pieza | Función |
| --- | --- |
| `Bits` | Lector de campos de bits MSB-first y campos alineados little-endian |
| `Matrix` | a, b, c, d, tx, ty con multiplicación, aplicación e inversa |
| `ColorTransform` | Multiplicación y suma por canal, incluido alfa |
| `Shape` / `ShapePath` / `ShapeLine` | Contornos de relleno y trazo con estilos |
| `DisplayEntry` | Entrada de la lista de visualización: depth, carácter, matriz, color, ratio, clipDepth, nombre |
| `Sprite` | Fotogramas completos de una timeline |
| `Document` | Bitmaps, formas, sprites, morphs, textos y nombres de un SWF |
| `Renderer` | Rasteriza formas y compone sprites de forma recursiva con caché |

## 3. Tags soportados

| Tag | Soporte |
| --- | --- |
| `DefineShape`, `DefineShape2`, `DefineShape3`, `DefineShape4` | Rellenos sólidos y degradados, trazos, estilos extendidos, edge bounds de Shape4 |
| `DefineSprite` | Timeline completa con lista de visualización por fotograma |
| `PlaceObject` | Carácter, matriz, color transform |
| `PlaceObject2` | Añadir, mover, ratio, nombre, clipDepth, color transform |
| `PlaceObject3` | Igual que PlaceObject2 para los campos usados; filtros e imagen ignorados |
| `RemoveObject`, `RemoveObject2` | Eliminar por depth |
| `ShowFrame` | Snapshot del fotograma |
| `DefineBits` + `JPEGTables` | JPEG con tabla compartida |
| `DefineBitsJPEG2` | JPEG/PNG embebido |
| `DefineBitsJPEG3` | JPEG + alfa zlib |
| `DefineBitsLossless`, `DefineBitsLossless2` | Paleta, 15 bits y 32 bits con alfa |

## 4. Transformaciones y composición

- Matriz de `PlaceObject` multiplicada por la matriz del padre.
- Rasterización afín con la inversa de la matriz para cada hijo.
- Color transform multiplicativo y aditivo por canal, incluido alfa.
- Orden de dibujo por `depth` ascendente (el orden de inserción se conserva para el snapshot del fotograma).
- Máscaras por `clipDepth`: el objeto con `clipDepth` mayor que su depth no se dibuja y su alfa recorta a los objetos con depth en `(depth, clipDepth]`.
- Reutilización de símbolos mediante caché por `(character, frame, depth)`.

## 5. Límites de seguridad

| Límite | Valor |
| --- | --- |
| Profundidad de anidamiento | 12 |
| Fotogramas por sprite | 240 |
| Tags por sprite | 200.000 |
| Píxeles por forma o transformación | 4.096 x 4.096 |

No hay ejecución de bytecode, carga de URLs, sonido ni red. La única entrada es el archivo SWF.

## 6. No soportado todavía

| Elemento | Estado |
| --- | --- |
| `DefineMorphShape`, `DefineMorphShape2` | Se detectan y se marcan; no se interpolan |
| Texto (`DefineText`, `DefineEditText`) | Se detecta; no se rasteriza, por lo que el texto no aparece |
| Relleno con bitmap | Se detecta; el área queda sin pintar |
| Degradados | Aproximación lineal; no se reproduce el foco radial exacto |
| Filtros, blend modes, `DefineScalingGrid` | Ignorados |
| Botones y sonidos | Ignorados |
| `ImportAssets` entre SWF | No resuelto |
| Timing de sprites anidados | El hijo se renderiza en el fotograma 0; no se propaga el reloj |
| Winding rule no nula | Se usa relleno par-impar |
| Unión y extremos de trazo | Se dibujan con Pillow, no con la geometría exacta de Flash |

Estos huecos se registran en el informe de validación; no se ocultan.

## 7. Uso

```bash
python3 tools/extract/validate_swf_render.py
python3 tools/extract/validate_swf_render.py --ffdec /ruta/export_ffdec
```

Salidas en `build/swf-render/validation/`: PNG por caso, GIF y hoja de la animación y `report.json`.

## 8. Hallazgo sobre la composición del juego

El catálogo de Fase 4A resolvió 6.869 referencias a símbolos exportados por nombre y **todas** apuntan a bitmaps directos. Ninguna apunta a `DefineSprite`, Shape o MorphShape exportado por nombre. La composición que sí existe (capas adicionales, overlays, animaciones) la hace el runtime con `additionalImages` y hojas de sprites.

La segunda pasada sigue siendo necesaria para los sprites internos de UI y efectos que no están exportados por nombre, y para futuras referencias que apunten a ellos, pero no debe esperarse que recupere por sí sola los 2.390 recursos no resueltos del catálogo: esos fallan por SWF ausente o símbolo ausente.
