# Fase 4C previa - Búsqueda cruzada de los 24 FX ausentes

Fecha: 2026-12-20. Rama: `phase4/fx-cross-search`.

No se modifica `master`, el APK, el motor Rust ni el renderizador Android. Todo el trabajo es de auditoría y extracción offline.

## 1. Regla de evidencia

Un efecto solo puede declararse equivalente si hay evidencia técnica: identidad de nombre original, hash, dimensiones, contenido renderizado o una tabla `ImportAssets` que lo demuestre. La similitud de nombre por sí sola no es equivalencia.

`NOT_FOUND_IN_REPOSITORY` se asigna únicamente después de recorrer **todos** los SWF del repositorio, incluidas todas las carpetas de revisión y los paquetes históricos.

## 2. Metodología

1. Índice global de los 873 SWF del repositorio (`build_symbol_index.py`): ruta, SHA-256, tamaño, símbolos exportados por `SymbolClass`/`ExportAssets` con id y tipo de tag, y tablas `ImportAssets`.
2. Búsqueda de los 24 nombres en el índice: exacta y sin distinguir mayúsculas.
3. Búsqueda de familia: todos los nombres que contienen `RailGun`, con similitud `difflib` y comparación estructural sustituyendo tokens de color (`White`, `Yellow`, `Red`, ...) por `COLOR`.
4. Nombres internos: etiquetas `FrameLabel` y nombres de instancia `PlaceObject2/3` en los SWF con símbolos RailGun.
5. Sprites sin nombre exportado: cierre de dependencias hasta 5 niveles en cada `DefineSprite` no exportado y cruce con los ids de símbolos RailGun.
6. Todas las revisiones y paquetes: el índice recorre `assets/` completo (`sol_assets_octdict`, `sol_assets_old`, `sol_assets_unknown`, `sol_assets_dict1_only`, `cooking`, `32995`, `29oct2012`) y `mods/`.
7. Render de candidatos con `swf_render.py` y contact sheet.

## 3. Índice global

| Métrica | Valor |
| --- | ---: |
| SWF indexados | 873 |
| Hashes únicos | 729 |
| Símbolos exportados (id -> nombre) | 61.557 |
| Tablas `ImportAssets` | 0 |
| Bitmaps | 55.494 |
| Sprites | 5.497 |
| Textos | 34 |
| Desconocidos | 532 |
| Errores de lectura | 0 |

Carpetas: 864 SWF en `assets/`, 9 en `mods/`.

El índice completo se guarda comprimido en `docs/phase4/manifests/symbol-index.json.gz` (420 KB) y su resumen en `symbol-index-summary.json`. La versión sin comprimir (3,1 MB) está en `build/visual-catalog/symbol-index.json`.

## 4. Resultado global de la búsqueda

| Resultado | Efectos |
| --- | ---: |
| Coincidencia exacta de nombre | 0 |
| Coincidencia sin distinguir mayúsculas | 0 |
| Referencia en `ImportAssets` | 0 |
| Etiqueta de fotograma | 0 |
| Nombre de instancia | 0 |
| Dependencia de sprite sin nombre | 0 |
| Solo candidatos de familia | 24 |
| `NOT_FOUND_IN_REPOSITORY` para el identificador exacto | 24 |

Ningún efecto se declara recuperado. Los 24 tienen candidatos RailGun relacionados, pero ninguno es equivalente con evidencia.

## 5. `Weapon_FX.swf`

`assets/sol_assets_octdict/assets/game/fx/Weapon_FX.swf` contiene **24 símbolos RailGun**, todos `DefineSprite`:

- 12 variantes base: `RailGun_Fire_Air_NE/SW`, `RailGun_Fire_NE/SW`, `RailGun_Hit_NE/SW`, `RailGun_Miss_Air_NE/SW`, `RailGun_Miss_Land_NE/SW`, `RailGun_Miss_Water_NE/SW`.
- 12 variantes amarillas: `RailGun_Yellow_*` con los mismos sufijos.

No contiene variantes `RailGun_White_*` ni `Plant_RailGun_*`. En todo el repositorio hay 27 nombres RailGun únicos.

## 6. Estado individual de los 24 efectos

| Efecto | SWF declarado | Exacto | Import | Misma estructura, otro color | Mejor candidato | Estado |
| --- | --- | ---: | ---: | --- | --- | --- |
| Plant_RailGun_Fire_Air_NE | Plant_Weapon_FX.swf | 0 | 0 | - | RailGun_Fire_Air_NE (0.864) | CANDIDATES_ONLY |
| Plant_RailGun_Fire_Air_SW | Plant_Weapon_FX.swf | 0 | 0 | - | RailGun_Fire_Air_SW (0.864) | CANDIDATES_ONLY |
| Plant_RailGun_Fire_NE | Plant_Weapon_FX.swf | 0 | 0 | - | RailGun_Fire_NE (0.833) | CANDIDATES_ONLY |
| Plant_RailGun_Fire_SW | Plant_Weapon_FX.swf | 0 | 0 | - | RailGun_Fire_SW (0.833) | CANDIDATES_ONLY |
| Plant_RailGun_Hit_NE | Plant_Weapon_FX.swf | 0 | 0 | - | RailGun_Hit_NE (0.824) | CANDIDATES_ONLY |
| Plant_RailGun_Hit_SW | Plant_Weapon_FX.swf | 0 | 0 | - | RailGun_Hit_SW (0.824) | CANDIDATES_ONLY |
| Plant_RailGun_Miss_Air_NE | Plant_Weapon_FX.swf | 0 | 0 | - | RailGun_Miss_Air_NE (0.864) | CANDIDATES_ONLY |
| Plant_RailGun_Miss_Air_SW | Plant_Weapon_FX.swf | 0 | 0 | - | RailGun_Miss_Air_SW (0.864) | CANDIDATES_ONLY |
| Plant_RailGun_Miss_Land_NE | Plant_Weapon_FX.swf | 0 | 0 | - | RailGun_Miss_Land_NE (0.870) | CANDIDATES_ONLY |
| Plant_RailGun_Miss_Land_SW | Plant_Weapon_FX.swf | 0 | 0 | - | RailGun_Miss_Land_SW (0.870) | CANDIDATES_ONLY |
| Plant_RailGun_Miss_Water_NE | Plant_Weapon_FX.swf | 0 | 0 | - | RailGun_Miss_Water_NE (0.875) | CANDIDATES_ONLY |
| Plant_RailGun_Miss_Water_SW | Plant_Weapon_FX.swf | 0 | 0 | - | RailGun_Miss_Water_SW (0.875) | CANDIDATES_ONLY |
| RailGun_White_Fire_Air_NE | Weapon_FX_01.swf | 0 | 0 | RailGun_Yellow_Fire_Air_NE | RailGun_Fire_Air_NE (0.864) | CANDIDATES_ONLY |
| RailGun_White_Fire_Air_SW | Weapon_FX_01.swf | 0 | 0 | RailGun_Yellow_Fire_Air_SW | RailGun_Fire_Air_SW (0.864) | CANDIDATES_ONLY |
| RailGun_White_Fire_NE | Weapon_FX_01.swf | 0 | 0 | RailGun_Yellow_Fire_NE | RailGun_Fire_NE (0.833) | CANDIDATES_ONLY |
| RailGun_White_Fire_SW | Weapon_FX_01.swf | 0 | 0 | RailGun_Yellow_Fire_SW | RailGun_Fire_SW (0.833) | CANDIDATES_ONLY |
| RailGun_White_Hit_NE | Weapon_FX_01.swf | 0 | 0 | RailGun_Yellow_Hit_NE | RailGun_Hit_NE (0.824) | CANDIDATES_ONLY |
| RailGun_White_Hit_SW | Weapon_FX_01.swf | 0 | 0 | RailGun_Yellow_Hit_SW | RailGun_Hit_SW (0.824) | CANDIDATES_ONLY |
| RailGun_White_Miss_Air_NE | Weapon_FX_01.swf | 0 | 0 | RailGun_Yellow_Miss_Air_NE | RailGun_Miss_Air_NE (0.864) | CANDIDATES_ONLY |
| RailGun_White_Miss_Air_SW | Weapon_FX_01.swf | 0 | 0 | RailGun_Yellow_Miss_Air_SW | RailGun_Miss_Air_SW (0.864) | CANDIDATES_ONLY |
| RailGun_White_Miss_Land_NE | Weapon_FX_01.swf | 0 | 0 | RailGun_Yellow_Miss_Land_NE | RailGun_Miss_Land_NE (0.870) | CANDIDATES_ONLY |
| RailGun_White_Miss_Land_SW | Weapon_FX_01.swf | 0 | 0 | RailGun_Yellow_Miss_Land_SW | RailGun_Miss_Land_SW (0.870) | CANDIDATES_ONLY |
| RailGun_White_Miss_Water_NE | Weapon_FX_01.swf | 0 | 0 | RailGun_Yellow_Miss_Water_NE | RailGun_Miss_Water_NE (0.875) | CANDIDATES_ONLY |
| RailGun_White_Miss_Water_SW | Weapon_FX_01.swf | 0 | 0 | RailGun_Yellow_Miss_Water_SW | RailGun_Miss_Water_SW (0.875) | CANDIDATES_ONLY |

Lectura:

- Los 12 `Plant_RailGun_*` no tienen variante de color con la misma estructura. El candidato más cercano es la variante base `RailGun_*` (similitud 0,82-0,88), que no es equivalente.
- Los 12 `RailGun_White_*` tienen cada uno 4 candidatos con la misma estructura y otro color, todos `RailGun_Yellow_*`. La estructura coincide; el color no. No se declaran equivalentes.
- Ninguno aparece en tablas de importación, etiquetas, nombres de instancia o dependencias de sprites sin nombre.

## 7. Paquetes históricos

La búsqueda no se limita a la ruta declarada. Recorre los 873 SWF de todas las carpetas, incluidas las copias antiguas y las versiones con hash del nombre. Ningún `Plant_RailGun_*` ni `RailGun_White_*` aparece como nombre exportado en ninguna revisión.

## 8. Render de candidatos

Contact sheet: `docs/phase4/contact-sheets/fx-candidates-page-1.png`.

Se renderizan los 24 símbolos RailGun disponibles en `Weapon_FX.swf` (12 base y 12 amarillos). Varios salen vacíos o parciales porque son composiciones con máscaras, degradados y rellenos bitmap que el rasterizador aún no reproduce completos. No se usa ese render para declarar equivalencia: sirve para comprobar que los candidatos existen y son sprites compuestos distintos del objetivo.

## 9. Discrepancia 94 vs 95 armas

Valor correcto: **95 armas** con al menos un FX renderizado.

- El manifiesto del artefacto original guardaba relaciones de arma sin separar valores compuestos. Por ejemplo `ElementZ_SmokeScreen` tenía `"ElementZ_SmokeScreen_Hit,BuffEvasiveCast"` como un único valor, que no coincide con ningún id de FX.
- Al separar por comas y filtrar solo campos `*fx`, `ElementZ_SmokeScreen` resuelve `ElementZ_SmokeScreen_Hit`, que sí está renderizado, y pasa de 94 a 95.
- El manifiesto permanente tiene 409 relaciones arma-FX, todas resolubles. El contact sheet de armas se regeneró con el mapa corregido y muestra 95 armas con FX renderizado.

## 10. Entregables

| Archivo | Contenido |
| --- | --- |
| `docs/phase4/06-busqueda-cruzada-fx.md` | Este documento |
| `docs/phase4/manifests/fx-cross-search.json` | Resultado completo por efecto |
| `docs/phase4/manifests/symbol-index.json.gz` | Índice global de símbolos |
| `docs/phase4/manifests/symbol-index-summary.json` | Resumen del índice |
| `docs/phase4/contact-sheets/fx-candidates-page-1.png` | Candidatos RailGun renderizados |
| `build/visual-catalog/fx-cross-search.json` | Copia de trabajo |
| `build/visual-catalog/symbol-index.json` | Índice sin comprimir |

## 11. Reproducción

```bash
python3 tools/visual/build_symbol_index.py
python3 tools/visual/cross_search_fx.py
python3 tools/visual/build_fx_candidate_sheets.py
```

## 12. Limitaciones

- No hay imágenes de referencia del cliente original para comparar píxel a píxel los FX objetivo.
- El rasterizador no reproduce todavía todas las máscaras, degradados y rellenos complejos de los sprites FX.
- La ausencia de `ImportAssets` en todos los SWF disponibles significa que no hay evidencia de dependencia cruzada que pueda rescatar los nombres ausentes.
- Los candidatos amarillos comparten estructura con los blancos, pero el color es una diferencia visual real.

## 13. Conclusión

Tras inspeccionar los 873 SWF y 729 hashes únicos, los 24 efectos no aparecen con su identificador original en ningún paquete disponible. Existen candidatos de la familia RailGun, incluidos variantes de la misma estructura y distinto color, pero no hay evidencia técnica suficiente para declararlos equivalentes. Los 24 quedan con estado exacto `NOT_FOUND_IN_REPOSITORY` y candidatos documentados, sin sustitución automática.
