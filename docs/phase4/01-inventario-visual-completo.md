# Fase 4A - Inventario visual completo

Fecha: 2026-12-19. Rama: `master`.

Fuente: `mods/gameRevision_107829_settings/assets/29oct2012/gameSettings.xml` (revisión canónica 107829) cruzada con los 873 SWF indexados del repositorio.

Herramienta: `tools/visual/build_visual_catalog.py`.

Salidas:

- `build/visual-catalog/catalog.json`
- `build/visual-catalog/unresolved.json`
- `build/visual-catalog/coverage.json`

## 1. Metodología

1. Se recorren los 5.128 elementos `items/item` de la revisión 107829.
2. De cada item se recogen todas las referencias con forma `assets/.../Archivo.swf/Simbolo`, buscando en todos los atributos y textos del árbol XML. No se depende de un único campo: aparecen `image/@url`, `additionalImage/@url`, `referenceImage/define/@value`, iconos de guitarra, fondos y demás.
3. Cada referencia se resuelve contra el índice de SWF y la tabla de símbolos `SymbolClass`/`ExportAssets` ya generada.
4. Se clasifica el tag destino leyendo el SWF: bitmap directo, `DefineSprite`, Shape, MorphShape, texto u otro.
5. Los items con `<baddie item="...">` se enlazan por **código** (no por nombre) con el item que representa al enemigo.
6. Categoría normalizada: unit, building, prop, decoration, enemy, villain, mercenary, npc, consumable, item, component, world, buildable_other, other.

No se han usado las imágenes web del paquete de investigación como sprites ni como fuente de datos.

## 2. Totales

| Métrica | Valor |
| --- | --- |
| Items | 5.128 |
| Items con al menos una referencia visual | 4.376 |
| Referencias visuales | 9.259 |
| Referencias únicas (URL) | 7.112 |
| Items con referencia resuelta directa | 3.215 |
| Items resueltos directa o por enlace (enemigos) | 3.769 |

Estados de cada referencia:

| Estado | Referencias | Significado |
| --- | --- | --- |
| `present` | 6.740 | SWF presente y símbolo exacto exportado |
| `alias_candidate` | 129 | Símbolo no exacto, pero hay un candidato con similitud >= 0,9; requiere revisión manual |
| `missing_swf` | 1.756 | El SWF declarado no existe en el repositorio |
| `missing_symbol` | 634 | El SWF existe, pero el símbolo no está exportado |

Clasificación de tags de las referencias resueltas:

| Tipo de tag | Referencias |
| --- | --- |
| Bitmap directo | 6.869 |
| `DefineSprite` | 0 |
| Shape / MorphShape | 0 |
| Texto | 0 |
| Sin resolver | 2.390 |

Hallazgo: todos los símbolos exportados por nombre a los que apunta el catálogo son bitmaps directos (`DefineBits`, `DefineBitsJPEG2`, `DefineBitsJPEG3`, `DefineBitsLossless`, `DefineBitsLossless2`). No hay ningún `DefineSprite` exportado por nombre entre las referencias resueltas. La composición de sprites del juego se hace en runtime con `additionalImages`, overlays y animaciones, no con un único símbolo compuesto exportado. La segunda pasada de la Fase 4B sigue siendo necesaria para símbolos no exportados por nombre, máscaras y timelines, pero no debe asumirse que todo lo compuesto sea un `DefineSprite`.

## 3. Cobertura por categoría

`resueltos` = items con al menos una referencia directa resuelta. `resueltos_o_vinculados` añade enemigos cuyo item enlazado está resuelto.

| Categoría | Items | Con refs | Resueltos | Resueltos o vinculados | Referencias | Bitmap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| unit | 1.470 | 1.470 | 917 | 917 | 4.354 | 2.653 |
| building | 115 | 115 | 114 | 114 | 662 | 657 |
| prop | 49 | 49 | 49 | 49 | 49 | 49 |
| decoration | 222 | 222 | 218 | 218 | 550 | 532 |
| enemy | 581 | 0 | 0 | 554 | 0 | 0 |
| villain | 48 | 48 | 42 | 42 | 208 | 182 |
| mercenary | 15 | 15 | 15 | 15 | 15 | 15 |
| npc | 32 | 32 | 29 | 29 | 92 | 89 |
| consumable | 123 | 116 | 114 | 114 | 230 | 226 |
| item | 84 | 65 | 65 | 65 | 328 | 328 |
| component | 1.991 | 1.991 | 1.440 | 1.440 | 2.194 | 1.645 |
| buildable_other | 115 | 113 | 73 | 73 | 198 | 114 |
| world | 111 | 6 | 5 | 5 | 13 | 13 |
| other | 172 | 134 | 134 | 134 | 366 | 366 |

## 4. Referencias no resueltas

Por categoría:

| Categoría | missing_swf | missing_symbol | alias_candidate |
| --- | ---: | ---: | ---: |
| unit | 1.312 | 389 | 108 |
| component | 351 | 198 | 2 |
| villain | 24 | 2 | 1 |
| buildable_other | 60 | 24 | 2 |
| decoration | 7 | 11 | 0 |
| npc | 0 | 3 | 14 |
| building | 2 | 3 | 1 |
| consumable | 0 | 4 | 0 |
| world | 0 | 0 | 1 |

SWF ausentes con más referencias:

| SWF | Referencias |
| --- | ---: |
| Seasons_October_2012.swf | 154 |
| Units_Moon_Air.swf | 128 |
| Seasons_November_2012.swf | 120 |
| Seasons_December_2012.swf | 118 |
| Units_Sea_03.swf | 108 |
| Seasons_February_2013.swf | 104 |
| Seasons_March_2013.swf | 104 |
| Seasons_January_2013.swf | 101 |

Símbolos ausentes en SWF presentes:

| SWF | Referencias |
| --- | ---: |
| Buildables_Icons_1.swf | 130 |
| Seasons_September_2012.swf | 90 |
| Units_Sea_02.swf | 81 |
| Units_Land_Icons.swf | 67 |
| Units_Air_Icons.swf | 56 |
| Units_Sea_Icons.swf | 52 |
| Buildings_Icons.swf | 31 |
| Units_Land_Mega.swf | 28 |

Estos faltantes coinciden con la clasificación de la Fase 2 (SWF ausente / símbolo ausente) y no se sustituyen por placeholders en el catálogo.

## 5. Unidades

| Rama | Items |
| --- | ---: |
| land | 517 |
| air | 475 |
| navy | 414 |
| mega | 63 |
| sin rama | 1 |

La rama se deduce de `unit/@type`, `subtype` y `unitClass`. Una unidad Mega cuenta como Mega aunque su `subtype` sea army. Ver la reconciliación en `02-reconciliacion-1469-unidades.md`.

## 6. Reproducción

```bash
python3 tools/visual/build_visual_catalog.py
python3 tools/visual/reconcile_units.py
```

La primera ejecución tarda varios minutos porque lee los SWF referenciados para clasificar tags. Las siguientes usan `build/visual-catalog/tag-kinds.json`.

## 7. Limitaciones

- El índice de símbolos solo contiene `SymbolClass`/`ExportAssets`; los símbolos importados con `ImportAssets` pueden aparecer como ausentes.
- Los SWF duplicados se resuelven por precedencia (`sol_assets_octdict`, `sol_assets_old`, `NEWER_`, `SAME_`, `OLDER_`, `UNKNOWN_`, `mods/`).
- `alias_candidate` es una sugerencia por similitud de nombre, no una resolución confirmada.
- La clasificación de tag cubre tags de personaje; no interpreta todavía matrices, máscaras ni timelines.
- Las imágenes web de referencia no se han descargado ni usado.
