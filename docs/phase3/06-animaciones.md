# Fase 3F - Animaciones

Fecha: 2026-12-19. Rama: `master`.

## 1. Modelo original

Las animaciones no están dentro del símbolo del edificio: son hojas de sprites descritas en `gameSettings.xml` y gestionadas por `AnimationManager`.

Cada `<image>` de la sección `animations` declara:

| Atributo | Uso |
| --- | --- |
| `name` | Clave de la animación |
| `numFrames` | Fotogramas |
| `frameWidth`, `frameHeight` | Tamaño de cada fotograma en la hoja |
| `fps` | Velocidad; `frameTime = 1 / fps` |
| `root/@position` | Punto raíz de la animación |
| `asset/@url` | Hoja de sprites (símbolo SWF) |
| `loopCount`, `doNotLoop` | Repetición |
| `randomStart` | Desfase inicial aleatorio |
| `pausable` | Se congela en modo de baja calidad |
| `useLastOffset` | Reutiliza el último offset del renderer |

`AnimationComponent` acumula tiempo, avanza el fotograma y coloca el bitmap en `anchor - root + imageOffset`. `AnimationCanvasComponent` añade los bitmaps al contenedor del objeto (índice 0 por defecto) y los activa o desactiva según visibilidad y zoom (`animationCullZoom = 0.3`).

## 2. Datos recuperados

| Métrica | Valor |
| --- | --- |
| Definiciones de animación en settings | 1.849 |
| Animaciones referenciadas por items de la isla inicial | 9 |
| Hojas extraídas | 9 |
| Hojas con error | 0 |

Las 9 animaciones son:

| Animación | Hoja | Fotogramas | FPS | Tamaño de fotograma |
| --- | --- | --- | --- | --- |
| Bldg_Bld_2x2_lvl1_Anim | 637x606 | 41 | 15 | 91x101 |
| Bldg_Bld_2x2_lvl2_Anim | 728x413 | 51 | 15 | 91x59 |
| Bldg_Bld_2x2_lvl3_Anim | 666x522 | 31 | 30 | 111x87 |
| Unit_Land_AntiTank_Infantry_Lvl01_IDLA_SW | 372x354 | 32 | 30 | 62x59 |
| Unit_Land_AntiTank_Infantry_Lvl01_RUNA_NE | 265x260 | 20 | 30 | 53x65 |
| Unit_Land_AntiTank_Infantry_Lvl01_RUNA_SW | 330x252 | 20 | 30 | 66x63 |
| Unit_Land_Art_Lvl01_IDLA_SW | 348x220 | 16 | 15 | 87x55 |
| Unit_Land_Art_Lvl01_RUNA_NE | 380x228 | 20 | 30 | 76x57 |
| Unit_Land_Art_Lvl01_RUNA_SW | 405x244 | 20 | 30 | 81x61 |

Los fps figuran en `game-data/animations.json`; el manifiesto de extracción conserva dimensiones y número de fotogramas.

## 3. Implementación nativa

- `SpriteRepository.frames` recorta la hoja en fotogramas de tamaño fijo.
- `SpriteOverlay` guarda los fotogramas, los fps y la posición `anchor - root + imageOffset`.
- `IsometricMap` avanza un reloj de 66 ms solo si la escena tiene overlays.
- `SceneRenderer` dibuja el fotograma actual después del sprite base.

La animación viaja con el objeto: no participa en el orden global de profundidad.

## 4. Lo que no se inventa

- No se crean animaciones para objetos que no las tengan.
- No se inventan secuencias de construcción: las que existen (`Bldg_Bld_2x2_lvl1..3_Anim`) se recuperan de settings, pero la imagen visible de la isla inicial es `sw`, que no las declara.
- El agua no se anima: `TilesetManager.ANIMATING_WATER = false` en el cliente original.

## 5. Límites

- El reloj de 66 ms no es exacto para todos los fps; Flash usa `frameTime` por animación.
- No se implementan `loopCount`, `doNotLoop` ni `pausable`; el overlay hace bucle.
- No se reproduce el desfase `randomStart` (todas empiezan en el fotograma 0).
- No hay sonido de animación.
- Las animaciones de estado (construcción, producción, daño) dependen de la máquina de estados y no se seleccionan todavía por estado.

## 6. Reproducción

```bash
python3 tools/convert/build_animations.py
python3 tools/extract/extract_animations.py
```
