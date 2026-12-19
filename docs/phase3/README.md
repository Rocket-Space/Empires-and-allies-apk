# Fase 3 - Reconstrucción visual fiel

Estado: implementación y documentación completadas; medición en dispositivo pendiente.

| Documento | Contenido |
| --- | --- |
| [01-renderizador-original.md](01-renderizador-original.md) | Clases AS3, proyección, anclajes, orden de profundidad y capas del cliente original |
| [02-tileset.md](02-tileset.md) | Extracción de `Island3_Tileset_ENV.swf`, identificadores, geometría y capas |
| [03-profundidad-occlusion.md](03-profundidad-occlusion.md) | Fórmula `screenY`, desempates, oclusión, escenarios de prueba y sistema de capas |
| [04-sprites-compuestos.md](04-sprites-compuestos.md) | Símbolos, offsets, skew, capas adicionales y animaciones superpuestas |
| [05-carreteras-y-decoracion.md](05-carreteras-y-decoracion.md) | Uniones de carretera, isla inicial, 507 objetos y los 3 solapados |
| [06-animaciones.md](06-animaciones.md) | Hojas de sprites, temporización y estado de la reproducción |
| [07-benchmarks.md](07-benchmarks.md) | Recursos, memoria, draw calls y protocolo de medición en dispositivo |
| [08-validacion-visual.md](08-validacion-visual.md) | Capturas reproducibles, registro de recursos y límites |

## Capturas

- [isla-vista-general.png](captures/isla-vista-general.png): zoom 0,25.
- [isla-inicial.png](captures/isla-inicial.png): zoom por defecto 0,5.

## Reproducción rápida

```bash
python3 tools/extract/extract_terrain.py
python3 tools/extract/extract_roads.py
python3 tools/extract/extract_animations.py
python3 tools/convert/build_scene_data.py
python3 tools/convert/build_animations.py
python3 tools/render/render_island.py --width 1080 --height 1600 --zoom 0.5 --out docs/phase3/captures/isla-inicial.png
```

Las pruebas Kotlin se ejecutan en GitHub Actions con `gradle :app:testReleaseUnitTest`.
