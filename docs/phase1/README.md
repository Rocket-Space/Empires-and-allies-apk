# Fase 1 - Investigación del juego original

Estado: completada (documentación). No se ha iniciado la reconstrucción.

Fuente analizada: `Rocket-Space/Empires-and-allies-apk`, rama `master`, commit `d970b095156d2343b46c5c59ef96fd5f14853131` (2026-02-24).

## Alcance

Esta fase responde exclusivamente a una pregunta: qué recursos, datos, mecánicas y lógica del juego original son recuperables antes de escribir una sola línea del motor nativo.

No se ha ejecutado ningún SWF. Los SWF se han leído como contenedores de etiquetas para inventariar imágenes, sprites, sonidos, fuentes y bytecode. La descompilación ActionScript se ha hecho con JPEXS FFDec en modo consola, únicamente para obtener código fuente legible.

## Entregables

| Documento | Contenido |
| --- | --- |
| [01-inventario-recursos.md](01-inventario-recursos.md) | Inventario técnico de todo el repositorio |
| [02-mapa-dependencias.md](02-mapa-dependencias.md) | Dependencias entre cliente, assets, datos, servidor y guardado |
| [03-mecanicas-recuperables.md](03-mecanicas-recuperables.md) | Mecánicas con evidencia recuperable y su nivel de confianza |
| [04-mecanicas-desconocidas.md](04-mecanicas-desconocidas.md) | Mecánicas ausentes, incompletas o no reproducibles |
| [05-arquitectura-propuesta.md](05-arquitectura-propuesta.md) | Arquitectura Android nativa propuesta |
| [06-estimacion-trabajo.md](06-estimacion-trabajo.md) | Estimación por subsistema y plan de hitos |

## Resumen ejecutivo

- El repositorio contiene 707,7 MB y 1.278 archivos.
- Hay 873 SWF (455,65 MB; 729 únicos y 144 duplicados exactos) con 61.751 imágenes embebidas, 21.186 sprites, 488 sonidos y 1.356 fuentes.
- El cliente principal `assets/ZGame.109338.swf` contiene 3,59 MB de bytecode ABC. La descompilación produce 2.178 clases ActionScript 3 y 334.437 líneas, incluyendo mundo isométrico, edificios, economía, unidades, combate, misiones, PvP, UI y guardado.
- La configuración de contenido más reciente (`gameRevision_107829`) define 5.128 items, 1.469 unidades, 115 edificios, 863 misiones, 1.795 tareas, 76 máquinas de estado y 9 recursos.
- El servidor Python comunitario implementa 196 métodos AMF en 17 servicios. Solo 52 tienen lógica real; 144 devuelven respuestas vacías.
- Hay 11 sesiones guardadas en SQLite. Dos son guardados completos (nivel 85 y nivel 75) y permiten reconstruir el esquema de estado del jugador.
- El cruce de referencias de assets da 9.851 referencias únicas: 7.172 resueltas, 2.069 apuntan a SWF ausentes y 610 a símbolos ausentes.
- No hay AGENTS.md en este repositorio. Se han leído todos los MD disponibles: `README.md`, `FLASH.md`, `SERVERS.md`, `mods/README.md`, `build-tools/README.md` y `android-native/README.md`.

## Restricciones de diseño heredadas

La reconstrucción no usará Adobe Flash, Ruffle, ejecución de SWF, WebView como motor, envoltorio del cliente antiguo ni sustitución de mecánicas por demostraciones estáticas. Los SWF quedan limitados a fuente de recursos y datos.
