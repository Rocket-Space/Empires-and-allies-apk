# Fase 4 - Recuperación visual completa

Estado: Fase 4A (auditoría) y Fase 4B (segunda pasada SWF y validación) completadas. Fases 4C-4H pendientes.

| Documento | Contenido |
| --- | --- |
| [01-inventario-visual-completo.md](01-inventario-visual-completo.md) | Catálogo visual de los 5.128 items de la revisión 107829 y cobertura por categoría |
| [02-reconciliacion-1469-unidades.md](02-reconciliacion-1469-unidades.md) | Reconciliación del total de 1.469 unidades de la Fase 1 |
| [03-segunda-pasada-swf.md](03-segunda-pasada-swf.md) | Parser de sprites, timelines, matrices, máscaras y formas; límites y huecos |
| [04-validacion-extractores.md](04-validacion-extractores.md) | Los cuatro casos de validación y comparación con FFDec |
| [05-cobertura-visual-final.md](05-cobertura-visual-final.md) | Cifras antes/después, recursos recuperados, ausentes y contact sheets |
| [06-busqueda-cruzada-fx.md](06-busqueda-cruzada-fx.md) | Búsqueda de los 24 FX ausentes en todos los SWF y paquetes históricos |
| [07-analisis-variantes-railgun.md](07-analisis-variantes-railgun.md) | Correspondencia técnica de los 24 FX RailGun y clasificación final |

## Datos generados

- `build/visual-catalog/catalog.json`
- `build/visual-catalog/unresolved.json`
- `build/visual-catalog/coverage.json`
- `build/visual-catalog/unit-reconciliation.json`
- `build/visual-catalog/tag-kinds.json` (caché de clasificación de tags)
- `build/visual-catalog/contact-sheets/` (109 páginas e índice HTML)
- `docs/phase4/manifests/fx-manifest.json` (catálogo FX reproducible)
- `docs/phase4/manifests/fx-render-summary.json` (run 50584077421: 169 FX, 8.426 fotogramas)
- `docs/phase4/manifests/symbol-index.json.gz` (índice global: 873 SWF, 61.557 símbolos)
- `docs/phase4/manifests/fx-cross-search.json` (estado de los 24 FX ausentes)
- `docs/phase4/manifests/railgun-variant-analysis.json` (24 FX clasificados)
- `build/visual-catalog/fx-rendered/` (artefacto de Actions, no versionado)
- `build/swf-render/validation/report.json`

## Contact sheets

- Vista previa versionada: `docs/phase4/contact-sheets/` (primera página de cada grupo).
- Juego completo: `build/visual-catalog/contact-sheets/index.html`.

## Reproducción

```bash
python3 tools/visual/build_visual_catalog.py
python3 tools/visual/reconcile_units.py
python3 tools/extract/validate_swf_render.py
python3 tools/visual/build_contact_sheets.py --preview
python3 tools/visual/verify_fx_manifest.py --manifest docs/phase4/manifests/fx-manifest.json
```

## Reglas

- La fuente de verdad son los SWF del repositorio y `mods/gameRevision_107829_settings/assets/29oct2012/gameSettings.xml`.
- Las imágenes web del paquete de investigación son solo referencias de composición; no se usan como sprites.
- No se modifica el renderizador Android en estas fases.
