# Fase 3G - Rendimiento

Fecha: 2026-12-19. Rama: `master`.

Objetivo: HONOR X5c Plus, MediaTek Helio G81, Android 15, 3,7 GB de RAM.

## 1. Qué se puede medir y qué no

En este entorno no hay dispositivo ni emulador. Las métricas de FPS y RAM en el teléfono quedan pendientes de una ejecución en dispositivo. Lo que sí se ha medido: tamaño de recursos, memoria decodificada, número de draw calls visibles según viewport y zoom, y tiempo del compositor de referencia en Python.

## 2. Recursos

| Recurso | Archivos | Pesan | Memoria decodificada |
| --- | --- | --- | --- |
| Terreno (14 tiles 512x256) | 15 | 0,15 MB | 7,00 MB |
| Carreteras (18 símbolos 130x66) | 36 | 0,06 MB | 0,49 MB |
| Objetos de isla (29 símbolos) | - | - | 2,74 MB |
| Animaciones (9 hojas) | 19 | 0,50 MB | 6,03 MB |
| Metadatos JSON | 5 | 1,21 MB | - |
| Total añadido | - | ~1,92 MB | ~16,3 MB |

El APK anterior pesaba 687.630 bytes. Con estos recursos se espera un APK de unos 2,5-3 MB antes de R8.

## 3. Carga por frame

Número de elementos visibles con cámara centrada en (57,58), viewport 1080x1920:

| Zoom | Tiles de terreno visibles | Objetos visibles | Draw calls |
| --- | --- | --- | --- |
| 0,25 | 442 / 784 | 348 / 507 | 790 |
| 0,50 (por defecto) | 160 / 784 | 196 / 507 | 356 |
| 1,00 | 51 / 784 | 54 / 507 | 105 |

Con 720x1280: 273 tiles y 259 objetos a zoom 0,25; 88 y 76 a zoom 0,5; 30 y 40 a zoom 1,0.

El culling reduce el caso por defecto a la mitad. Con zoom mínimo se dibuja casi todo, que es el peor caso.

## 4. Coste de ordenación

- Objetos ordenados por clave precalculada: `O(n log n)` con `n = 507`.
- La clave no depende de la cámara: se calcula una vez al construir la escena y se guarda ordenada.
- El culling y el hit-test son `O(n)` por frame.
- No se reordena por frame salvo que cambie la lista de objetos.

No se ha medido el tiempo JVM exacto en este entorno. La ordenación de 507 enteros es despreciable frente a los 658 draw calls.

## 5. Referencia de composición

Compositor Python de referencia (`tools/render/render_island.py`), 3 ejecuciones a 1080x1920 y zoom 0,5:

```text
runs=3 mean=11.59s min=11.48s max=11.69s maxrss=444MiB
```

Es un compositor por lotes que decodifica todos los JPEG y compone 784 tiles + 32 carreteras + 505 objetos en cada ejecución. No representa el runtime de Android, pero sí el coste de decodificar y componer la escena completa.

Comando:

```bash
python3 tools/bench/island_bench.py --runs 3
```

## 6. Optimizaciones implementadas

- Caché de texturas por símbolo y por lista de archivos.
- Composición de JPEG3 (JPEG + alfa) una sola vez por símbolo.
- Composición de capas adicionales una sola vez por item.
- Recorte de hojas de animación en fotogramas cacheados.
- Clave de profundidad precalculada y lista ya ordenada.
- Culling por rectángulo de pantalla para terreno, carreteras y objetos.
- Overlays de animación solo si la escena los tiene; sin overlays no hay reloj.

## 7. Optimizaciones evaluadas y no aplicadas

| Opción | Motivo |
| --- | --- |
| Atlas de texturas | Requiere empaquetar JPEG3 con alfa; no hay benchmark que demuestre necesidad |
| Caché del terreno en un bitmap de viewport | Ahorraría draw calls estáticos, pero invalidaría en cada pan/zoom; pendiente de medir |
| Migrar a wgpu | Sin benchmark comparativo no se cambia el renderizador |
| Reducir animaciones | Solo 9 hojas y 6 MB; el culling por zoom ya existe en datos |

## 8. Protocolo de medición en dispositivo

1. Instalar el APK release en el HONOR X5c Plus.
2. `adb shell dumpsys gfxinfo org.raisetheempires.nativeport reset`.
3. Recorrer la isla durante 30 s a zoom 0,5 y 30 s a zoom 0,25.
4. `adb shell dumpsys gfxinfo org.raisetheempires.nativeport` para percentiles de frame.
5. `adb shell dumpsys meminfo org.raisetheempires.nativeport` para RAM.
6. Repetir con 0 y 507 objetos para aislar el coste de objetos.
7. Criterio de aceptación: 30 fps estables a zoom 0,5 y 24 fps a zoom 0,25, sin superar 100 MB de RAM nativa.

## 9. Estado

- Medido: recursos, memoria decodificada, draw calls por viewport, benchmark del compositor de referencia.
- Pendiente: FPS, CPU y RAM reales en el dispositivo; comparación antes/después en CI.
