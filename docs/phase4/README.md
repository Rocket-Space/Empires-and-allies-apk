# Fase 4 - Recuperación visual completa

Estado: Fase 4A completada (auditoría de cobertura). Fases 4B-4H pendientes.

| Documento | Contenido |
| --- | --- |
| [01-inventario-visual-completo.md](01-inventario-visual-completo.md) | Catálogo visual de los 5.128 items de la revisión 107829 y cobertura por categoría |
| [02-reconciliacion-1469-unidades.md](02-reconciliacion-1469-unidades.md) | Reconciliación del total de 1.469 unidades de la Fase 1 |

## Datos generados

- `build/visual-catalog/catalog.json`
- `build/visual-catalog/unresolved.json`
- `build/visual-catalog/coverage.json`
- `build/visual-catalog/unit-reconciliation.json`
- `build/visual-catalog/tag-kinds.json` (caché de clasificación de tags)

## Reproducción

```bash
python3 tools/visual/build_visual_catalog.py
python3 tools/visual/reconcile_units.py
```

## Reglas

- La fuente de verdad son los SWF del repositorio y `mods/gameRevision_107829_settings/assets/29oct2012/gameSettings.xml`.
- Las imágenes web del paquete de investigación son solo referencias de composición; no se usan como sprites.
- No se modifica el renderizador en la Fase 4A.
