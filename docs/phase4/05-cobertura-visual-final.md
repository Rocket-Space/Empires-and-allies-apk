# Fase 4B - Cobertura visual final

Fecha: 2026-12-19. Rama: `master`.

## 1. Antes y después de la segunda pasada

| Métrica | Fase 4A | Tras la segunda pasada |
| --- | ---: | ---: |
| Referencias visuales | 9.259 | 9.259 |
| Resueltas a bitmap directo | 6.740 | 6.740 |
| Alias exactos | 0 | 0 |
| Candidatas a alias | 129 | 129 |
| SWF ausente | 1.756 | 1.756 |
| Símbolo ausente | 634 | 634 |
| Referencias a `DefineSprite`/Shape/Morph exportados | 0 | 0 |

**Recursos recuperados realmente por composición: 0 referencias nuevas del catálogo.**

El motivo no es un fallo del renderer: el catálogo de Fase 4A ya demostró que todas las referencias resueltas por nombre apuntan a bitmaps directos. La segunda pasada añade la capacidad de recomponer `DefineSprite`, formas y timelines cuando una referencia apunte a ellos, pero hoy ninguna lo hace.

## 2. Capacidad validada

| Caso | Resultado |
| --- | --- |
| Forma vectorial con relleno sólido | IoU de alfa 0,9741 frente a FFDec |
| Sprite anidado | Dimensiones exactas (109x36), IoU 0,4755 |
| Animación | IoU 0,9463 en fotogramas estables |
| Máscara `clipDepth` | Implementada, IoU 0,2372, parcial no validada |
| Rotación y alfa | Renderizadas sin error |
| Efectos FX compuestos | 169 de 193 animaciones renderizadas (8.426 fotogramas) |

Detalle en `04-validacion-extractores.md`.

### 2.1 Efectos y armas

- 193 animaciones FX declaradas en settings; 253 FX y 103 armas las referencian.
- 169 son `DefineSprite` compuestos: el extractor de bitmaps directos no las recuperaba.
- Se renderizaron en GitHub Actions (run `50584077421`, rama `phase4/fx-catalog`) con el parser de esta fase: 169 animaciones, 8.426 fotogramas PNG, hojas de sprites y `meta.json` con origen, fps y root.
- 24 animaciones FX apuntan a SWF ausente y siguen marcadas como tales.
- 95 de 103 armas tienen al menos un FX renderizado; las 8 restantes dependen de FX no recuperados. En total hay 409 relaciones arma-FX, todas resolubles al id de FX.

## 3. Candidatos con evidencia técnica

- 18 referencias con estado `missing_symbol` tienen un símbolo con **nombre exacto** en otro SWF. No se aceptan automáticamente: mismo nombre no garantiza mismo recurso. Se registran como candidatos para revisión individual.
- 129 referencias son `alias_candidate` por similitud de nombre >= 0,9. Tampoco se aceptan sin evidencia adicional.
- Los SWF ausentes conservan la lista de nombres parecidos, pero no se sustituyen.

## 4. Los 8 iconos UI pendientes de Fase 3

| Símbolo | Estado en la revisión 107829 |
| --- | --- |
| Campaign03_BattleMap_62.png | No referenciado por ningún item |
| Campaign03_Menu_36.png | No referenciado por ningún item |
| DooberShower_48.png | No referenciado por ningún item |
| Food_42.png | No referenciado por ningún item |
| GreenEnergy_01_96.png | Referenciado por `energy09`; símbolo ausente en `GeneralAssetGroup_UI.swf` |
| GuitarPic_Volcano_Reskin.png | No referenciado por ningún item |
| LiveCombat_42.png | No referenciado por ningún item |
| Star_96.png | `alias_candidate` en `GeneralAssetGroup_UI.swf`; nombre exacto presente en `Contracts_Icons_0.swf` |

No se ha recuperado ninguno de forma confirmada.

## 5. Unidades

| Rama | Items | Resueltos directos |
| --- | ---: | ---: |
| land | 517 | - |
| air | 475 | - |
| navy | 414 | - |
| mega | 63 | - |
| sin rama | 1 | - |
| Total | 1.470 | 917 |

El total de 1.470 items de categoría unidad es la **unión** de los dos conjuntos de 1.469 documentados en `02-reconciliacion-1469-unidades.md`: el definido por `subtype` y el definido por nodo `unit`. Su intersección es 1.468; las diferencias son `Hospital Ship Clone` (solo subtype) y `Player_Titan_ArmL_02` (solo nodo unit). La cobertura directa es 917 de 1.470 (62,4%).

## 6. Recursos todavía ausentes

| Grupo | Referencias |
| --- | ---: |
| SWF ausente | 1.756 |
| Símbolo ausente | 634 |
| Alias candidato | 129 |
| Total no resuelto | 2.519 |

Top de SWF ausentes: `Seasons_October_2012.swf` (154), `Units_Moon_Air.swf` (128), `Seasons_November_2012.swf` (120), `Seasons_December_2012.swf` (118), `Units_Sea_03.swf` (108).

Top de símbolos ausentes en SWF presentes: `Buildables_Icons_1.swf` (130), `Seasons_September_2012.swf` (90), `Units_Sea_02.swf` (81), `Units_Land_Icons.swf` (67), `Units_Air_Icons.swf` (56).

## 7. Contact sheets

Generador: `tools/visual/build_contact_sheets.py`.

- Salida completa: `build/visual-catalog/contact-sheets/` (ignorado por git).
- Índice HTML con filtro por grupo: `build/visual-catalog/contact-sheets/index.html`.
- Vista previa versionada: `docs/phase4/contact-sheets/` con la primera página de cada grupo.
- Grupos: unidades por rama, Mega, enemigos, villanos, mercenarios, NPC, edificios, props, decoración, consumibles, terreno, carreteras y animaciones.
- Generados: 18 grupos y 109 páginas. Unit-land 18, unit-air 16, unit-navy 14, unit-mega 3, unit-none 1, enemy 20, building 4, consumable 5, decoration 8, mercenary 1, npc 2, prop 2, roads 1, terrain 1, animations 1, villain 2, fx 6, weapons 4.
- Cada celda muestra el sprite o el motivo de ausencia, nombre, código y subclase.
- Escala uniforme por celda de 176x176; no se deforma el sprite.

## 8. Manifiestos y errores

- `build/visual-catalog/catalog.json`: 5.128 items y todas sus referencias.
- `build/visual-catalog/unresolved.json`: 2.519 referencias no resueltas con estado y candidatos.
- `build/visual-catalog/coverage.json`: cobertura por categoría.
- `build/swf-render/validation/report.json`: los cuatro casos, máscara, rotación y alfa con métricas.
- `docs/phase4/manifests/fx-manifest.json`: 193 animaciones FX, 253 FX y 103 armas con estado de extracción, regenerable desde settings.
- `docs/phase4/manifests/fx-render-summary.json`: resumen del run 50584077421, con los 169 FX renderizados, sus fotogramas y los 24 ausentes.
- `build/visual-catalog/fx-rendered/`: 8.426 fotogramas y hojas de los 169 FX compuestos recuperados (artefacto de Actions, no versionado).
- `android-native/app/src/main/assets/terrain/manifest.json`, `roads/manifest.json`, `animations/manifest.json`: recursos de la isla con tag, hash y dimensiones.

No se oculta ningún error: los fallos de parseo se reportan con excepción y las limitaciones del renderer están listadas en `03-segunda-pasada-swf.md`.

## 9. Conclusión

La segunda pasada está implementada, probada y validada para geometría vectorial sólida. No ha aumentado la cobertura del catálogo porque los huecos restantes son archivos ausentes, símbolos ausentes o alias sin confirmar, no sprites compuestos. El siguiente paso (Fase 4C) es generar los catálogos completos y revisar los candidatos con evidencia técnica, sin inventar recursos.

## 10. Consolidación en master

Integrado desde `phase4/fx-catalog` sin merge completo:

| Archivo | Motivo |
| --- | --- |
| `tools/visual/render_fx_catalog.py` | Rasteriza los FX compuestos por lotes con límites de memoria |
| `tools/visual/verify_fx_manifest.py` | Verifica manifiesto, metadatos, ausentes y relaciones arma-FX |
| `tools/visual/build_contact_sheets.py` | Añade grupos FX/armas y filtro `--groups` |
| `tools/visual/extract_fx_catalog.py` | Corrige la separación de campos FX y valores múltiples |
| `docs/phase4/manifests/fx-manifest.json` | Manifiesto reproducible del catálogo FX |
| `docs/phase4/manifests/fx-render-summary.json` | Trazabilidad del run y de los FX renderizados |
| `docs/phase4/contact-sheets/fx-page-*.png` | 6 páginas de contact sheet FX (208 KB) |
| `docs/phase4/contact-sheets/weapons-page-*.png` | 4 páginas de contact sheet de armas (208 KB) |
| `docs/phase4/05-cobertura-visual-final.md` | Este documento |

Excluido deliberadamente:

| Excluido | Motivo |
| --- | --- |
| `.github/workflows/fx-catalog.yml` | Workflow temporal de rama; master conserva solo el de Android |
| 8.426 PNG individuales de FX | Artefacto reproducible de GitHub Actions (104 MB) |
| 99 páginas restantes de contact sheets | Generadas en `build/`; se conservan las vistas previas |

El commit exacto del run original es `4248df81c044b805bf437ee23bf2a1c9f1c1f84b`. El workflow terminó en verde en 7m21s.

Limitación conocida: el manifiesto del artefacto se generó antes de corregir la separación de campos FX; su mapa de armas incluye valores como `hitDelay` y valores múltiples sin separar. El manifiesto permanente corregido resuelve las 409 relaciones y no reproduce ese defecto. Los fotogramas renderizados no se ven afectados.
