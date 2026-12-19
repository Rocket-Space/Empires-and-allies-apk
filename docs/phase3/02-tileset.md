# Fase 3B - Tileset original

Fecha: 2026-12-19. Rama: `master`.

## 1. Fuente

| Dato | Valor |
| --- | --- |
| SWF | `assets/sol_assets_octdict/assets/game/terrain/Island3_Tileset_ENV.swf` |
| Tamaño | 148.074 bytes |
| Versión SWF | 10, 1 fotograma, 32 fps |
| SHA-256 | `b4aac9cbfa21ad3a65c0179bfc606b7f6f6eea6f6e77893d977a58a38953b9c5` |
| Tileset lógico | `Island3_TileSet` (`gameSettings.xml`) |
| Símbolos | 15: `Beach0001.png` ... `Beach0014.png` y `terrain_mask.png` |
| Tipos de tile usados por las islas | 14 (`Beach0001` ... `Beach0014`) |

Corrección respecto a la Fase 2: el tileset **no** usa formas vectoriales. Sus 14 tiles son bitmaps embebidos de 512x256 (13 `DefineBits` JPEG, 1 `DefineBitsJPEG3` para `Beach0005`, 1 `DefineBitsLossless2` para `terrain_mask`). No hay `DefineShape` en este SWF. La afirmación anterior de `docs/phase2/01-recursos-mvp.md` ("usa formas vectoriales") era incorrecta.

## 2. Identificadores originales conservados

Cada tile conserva:

- Nombre de símbolo original (`Beach0003.png`).
- SWF de origen.
- `tag_id` del carácter en el SWF (1 a 15).
- SHA-256 del SWF.
- Patrón `data` de 16 valores L/W/N declarado en `gameSettings.xml`.
- Ancho y alto del bitmap.

Manifiesto: `android-native/app/src/main/assets/terrain/manifest.json`.

Los archivos se escriben con el nombre del símbolo saneado:

```text
android-native/app/src/main/assets/terrain/Island3_TileSet/
  Beach0001.png.jpg
  ...
  Beach0005.png.jpg
  Beach0005.png.alpha.png
  Beach0014.png.jpg
```

No se renombra el símbolo a "grass" ni "water": el identificador original es la única forma de cruzarlo con settings y con el mapa de construcción.

## 3. Correspondencia símbolo - tag

| Símbolo | tag_id | Tipo de bitmap |
| --- | --- | --- |
| Beach0001.png | 15 | JPEG |
| Beach0002.png | 14 | JPEG |
| Beach0003.png | 13 | JPEG |
| Beach0004.png | 12 | JPEG |
| Beach0005.png | 11 | JPEG3 (JPEG + alfa) |
| Beach0006.png | 10 | JPEG |
| Beach0007.png | 9 | JPEG |
| Beach0008.png | 8 | JPEG |
| Beach0009.png | 7 | JPEG |
| Beach0010.png | 6 | JPEG |
| Beach0011.png | 5 | JPEG |
| Beach0012.png | 4 | JPEG |
| Beach0013.png | 3 | JPEG |
| Beach0014.png | 2 | JPEG |
| terrain_mask.png | 1 | Lossless2 |

`Beach0005` es el único tile con transparencia. El alfa se guarda como PNG RGBA en blanco con canal alfa, igual que el resto de JPEG3 del proyecto. Los demás tiles son opacos.

## 4. Geometría del tile

- Cada bitmap mide 512x256.
- Cada `pos` del XML de islas avanza 4 celdas (`Island.createBoundingRect` multiplica por 4).
- Un bloque de 4x4 celdas proyecta exactamente 512x256 píxeles: ancho `2 * 4 * 64 = 512`, alto `4 * 32 = 256`.
- El ancla original es arriba-centro: la esquina superior del bloque de 4x4 cae en el vértice superior del diamante del bitmap.

Fórmula de colocación:

```text
topLeft = project(4 * pos.x, 4 * pos.y)
bitmap.x = topLeft.x - bitmap.width / 2
bitmap.y = topLeft.y
```

Equivale a la fórmula AS3 de `TileImage.onTileAnimationLoaded` con `mapSize = 112`, `cellSize = 64` y bitmaps de 512x256.

## 5. Islas y agua

`gameSettings.xml` define 6 islas con el mismo tileset:

| Isla | Código | Tiles | BBox en unidades de 4 celdas | Avatar |
| --- | --- | --- | --- | --- |
| Island3_01 | I01 | 53 | (10,10)-(17,17) | 56,56 |
| Island3_02 | I02 | 61 | (16,13)-(25,24) | 92,67 |
| Island3_03 | I03 | 61 | (12,3)-(23,12) | 58,18 |
| Island3_04 | I04 | 52 | (3,2)-(10,11) | 30,22 |
| Island3_05 | I05 | 68 | (3,13)-(14,24) | 29,76 |
| Island3_Water | I17 | 489 | (0,0)-(27,27) | - |

Total: 784 tiles sobre un mapa de 112x112 celdas (`farmSize = 112`).

El agua (`Beach0014`) cubre el mapa completo salvo los bloques ocupados por islas. El cliente original la declara al final del XML y la dibuja después del terreno. En la reconstrucción nativa el agua va en la capa de fondo (capa 1 del modelo pedido) y el terreno encima (capa 2). Es una desviación deliberada del orden XML: evita que los rectángulos de agua opacos recorten la espuma y la arena de las islas.

Evidencia del problema de orden: se han medido 204 solapamientos AABB entre tiles de tierra y tiles de agua. En una muestra de 1.836 píxeles de esas intersecciones, 175 difieren de forma significativa entre el tile de isla y el tile de agua. Dibujar el agua después sobrescribe espuma y borde costero.

## 6. Recorte por diamante: experimento descartado

Se probó a recortar cada tile a su diamante de 4x4 celdas para eliminar solapamientos. El resultado muestra costuras de diamante visibles en agua y tierra, porque los bordes de cada bitmap no coinciden exactamente al cortar. Se conserva como opción de depuración (`--clip-tiles`), pero el render por defecto dibuja el rectángulo completo, que es lo que hace el cliente original y lo que mejor continuidad visual produce con los solapamientos.

## 7. Capas del tileset

| Capa nativa | Contenido del tileset |
| --- | --- |
| 1. Fondo y agua | `Island3_Water` (489 tiles `Beach0014`) |
| 2. Terreno | Islas 01-05, tiles `Beach0001..Beach0013` |
| 3. Transiciones y bordes | Incluidas en los propios tiles de playa; el patrón L/W/N se conserva en el manifiesto |
| 4. Carreteras | SWF aparte (`roads.swf`), ver `05-carreteras-y-decoracion.md` |
| 5. Elementos ambientales | Objetos de la isla, capa ordenada |
| 6. Edificios / 7. Unidades | Misma capa ordenada, por `screenY` |

El patrón L/W/N de cada tile se guarda porque el cliente lo usa para el mapa de construcción (`TilesetManager.populateBuildData`). La representación visual no lo necesita, pero la lógica jugable sí.

## 8. Reproducción

```bash
python3 tools/extract/extract_terrain.py
python3 tools/convert/build_scene_data.py
```

Dependencias: solo Python estándar para la extracción.

## 9. Pendiente

- Animar el agua si se decide activar `ANIMATING_WATER`. En el original vale `false`, por lo que no hay animación recuperable del agua.
- Extraer `terrain_mask.png` si se implementa el shader de agua; hoy se conserva en el manifiesto del SWF pero no se usa.
- Validar en dispositivo la nitidez de los JPEG a distintos zooms.
