# Fase 4G - Informe final

Fecha: 2026-12-20. Rama: `phase4/independent-zgame-recovery`. Base: `aacbc315f10fa60c9a54395629a0a5f9aa635e3e`.

No se modifica `master`, ni Kotlin, Rust, JNI, Gradle o el APK. No se ejecuta ningun SWF: toda la inspeccion es estatica.

## 1. Resumen ejecutivo

- Las 10 revisiones ZGame adicionales se recuperaron del repositorio `empires-revision-history` (commit `65e3255157d9b24040c1af5f216d05ce994f8890`) y las 10 son `VERIFIED_INDEPENDENT`: SHA-256 y MD5 distintos entre si y distintos de los 873 SWF locales.
- Se analizaron estaticamente 12 ZGame (las 10 nuevas mas 109338 y 107829): cabeceras, tags, simbolos, sprites, shapes, bitmaps y ABC completo (clases, metodos y bytecode).
- Las 12 revisiones no contienen ni un solo simbolo, clase o cadena `RailGun`. Los 24 FX quedan en `STRUCTURAL_CANDIDATE` por existir los simbolos base y Yellow en `Weapon_FX.swf` local; no hay ningun `EXACT_MATCH`, `FUNCTIONAL_EQUIVALENT` ni `VISUAL_EQUIVALENT`.
- Los 3 SWF de Fase 4F se inspeccionaron a fondo: 147 imagenes de simbolo extraidas (294 archivos JPEG + alpha), 40 sprites inventariados, 0 sonidos, 0 fuentes y 164 clases ABC. Los originales no se alteraron.
- Los 77 simbolos sin resolver se buscaron en las 10 revisiones ZGame, los 3 SWF recuperados, las bibliotecas locales, los XML y los manifiestos: 0 coincidencias. Siguen 77 sin resolver.
- De las 2.069 referencias SWF ausentes, 0 se recuperan; las 161 bibliotecas implicadas no aparecen ni en las cadenas del cliente. El resultado honesto es 2.069 `UNRESOLVED`.
- El indice combinado `hash:ruta` de 67 XML contiene 7.911 hashes y 7.771 rutas. Cubre 1.580 de las 1.591 URL hasheadas de Wayback. Identifica `586c2e8b` como `assets/game/units/Units_Sea.swf`.

## 2. Revisiones examinadas

Las 10 revisiones nuevas, con fechas documentadas en el README de origen cuando existen:

| Revision | Fecha | Tamano | SHA-256 (12) | Simbolos | Clases ABC |
| --- | --- | ---: | --- | ---: | ---: |
| 29603 | unknown | 1.490.049 | `80a2e8badaa7` | 271 | 1.356 |
| 30308 | unknown | 1.490.420 | `747b0ce61004` | 277 | 1.367 |
| 38706 | unknown | 1.715.177 | `53e39b88f189` | 341 | 1.553 |
| 61388 | 11 Jun 2012 | 2.071.539 | `531019333b39` | 357 | 1.894 |
| 74261 | 03 Sep 2012 | 2.220.070 | `3d5542253e72` | 383 | 2.022 |
| 78038 | 27 Sep 2012 | 2.279.926 | `50b451f8851a` | 383 | 2.066 |
| 78846 | 03 Oct 2012 | 2.280.229 | `f98a02df3f72` | 383 | 2.067 |
| 95596 | 15 Jan 2013 | 2.405.526 | `c1bae5a51826` | 393 | 2.176 |
| 96081 | 19 Jan 2013 | 2.405.997 | `2622d4d40386` | 393 | 2.176 |
| 96723 | 20 Jan 2013 | 2.406.595 | `49d02796af74` | 393 | 2.177 |

Bases: 109338 (2.470.512 bytes, 407 simbolos, 2.198 clases) y 107829 (2.470.084 bytes, 407 simbolos, 2.197 clases).

No hay duplicados: cada revision tiene SHA-256 y MD5 unicos. La evidencia de independencia es el hash distinto, el directorio de revision distinto y un SWF valido; el nombre del archivo no se usa como prueba. Detalle en `recovery/phase4g/revisions/revision_inventory.json` y `REVISION_REPORT.md`.

## 3. Archivos recuperados

| Origen | Archivos | Ubicacion |
| --- | ---: | --- |
| ZGame de `empires-revision-history` | 10 | `recovery/phase4g/revisions/originals/` |
| SWF de Fase 4F (referencia) | 3 | `recovery/cdn/swf/` |
| Extraidos de los 3 SWF | 147 imagenes + manifiesto | `recovery/phase4g/extracted/` |

Los 10 ZGame son copias byte a byte de los archivos del clon. No se transformaron. Los recursos extraidos estan separados de los originales.

## 4. Hashes y procedencia

- Cada ZGame tiene URL de origen en `raw.githubusercontent.com` (commit fijo), fecha de revision, tamano, SHA-256 y MD5 en `revision_inventory.json`.
- Cada SWF de Fase 4F tiene su SHA-256 y su URL CDN en `recovery/cdn/manifest.json`.
- Cada imagen extraida tiene el SHA-256 de su SWF de origen y el identificador de simbolo en `recovery/phase4g/extracted/manifest.json`.
- `recovery/phase4g/SHA256SUMS` contiene los hashes de los archivos de la fase.

## 5. Diferencias entre revisiones

Matriz completa: `recovery/phase4g/diff/zgame_revision_matrix.json`. Informe: `ZGAME_DIFFERENCES.md`.

Evolucion del cliente:

| Revision | Clases | Metodos | Simbolos | Sprites | Bibliotecas externas |
| --- | ---: | ---: | ---: | ---: | ---: |
| 29603 | 1.356 | 15.972 | 271 | 434 | 90 |
| 38706 | 1.553 | 18.383 | 341 | 571 | 121 |
| 61388 | 1.894 | 22.695 | 357 | 641 | 197 |
| 74261 | 2.022 | 24.169 | 383 | 672 | 239 |
| 78846 | 2.067 | 24.793 | 383 | 677 | 253 |
| 95596 | 2.176 | 26.140 | 393 | 702 | 292 |
| 96723 | 2.177 | 26.160 | 393 | 702 | 294 |
| 109338 | 2.198 | 26.388 | 407 | 741 | 310 |

Hallazgos:

- Crecimiento monotono de clientes, simbolos, sprites y bibliotecas externas entre 2011 y 2013.
- 29603 frente a 109338: 55 clases presentes solo en 29603, 897 solo en 109338, 1.192 compartidas con cambios.
- 96723 frente a 109338: 1 clase nueva, 22 eliminadas, 1.988 modificadas.
- Pares casi identicos: 95596/96081 (Jaccard 1,0), 78038/78846 (0,9995), 29603/30308 (0,9789).
- Las diferencias de metodos se miden por SHA-256 del bytecode. Un metodo "modificado" no implica cambio semantico: las revisiones fueron recompiladas.
- No aparece ninguna clase de arma RailGun. Las clases prioritarias con cambios son de Engine, Cache, Viewport, SocialNetwork, AnimatorParent y similares, no de FX de armas.

## 6. Recursos graficos extraidos

Manifiesto: `recovery/phase4g/extracted/manifest.json`.

| SWF | Imagenes | Sprites | Sonidos | Fuentes | Clases ABC |
| --- | ---: | ---: | ---: | ---: | ---: |
| Variante Units_Sea (`586c2e8b`) | 107 | 0 | 0 | 0 | 107 |
| Pantalla Miniseries011 (`416f66da`) | 0 (6 simbolos requieren render) | 40 | 0 | 0 | 17 |
| Variante Seasons_April (`d8353e16`) | 40 | 0 | 0 | 0 | 40 |
| Total | 147 | 40 | 0 | 0 | 164 |

Las 147 imagenes son simbolos; en disco ocupan 294 archivos porque cada `DefineBitsJPEG3` se exporta como JPEG y mascara alpha PNG.

No hay sonidos ni fuentes que extraer en estos tres SWF.

Comparacion de contenido decodificado (`recovery/phase4g/extracted/bitmap-content-comparison.json`):

| Recuperado | Local | Simbolos compartidos | Imagenes decodificadas identicas |
| --- | --- | ---: | ---: |
| `586c2e8b` | `Units_Sea.swf` | 105 | 105 |
| `586c2e8b` | `OLDER_Units_Sea_b564c9e6` | 105 | 105 |
| `d8353e16` | `Seasons_April.swf` | 40 | 24 |
| `d8353e16` | `OLDER_Seasons_April_4f3cba7c` | 40 | 24 |

La comparacion de payload completo de Fase 4F daba 0 identicos porque incluia el id de caracter en el hash del tag. Al decodificar la imagen, `586c2e8b` es identico en sus 105 simbolos compartidos con `Units_Sea.swf` y anade 2 simbolos ausentes. `d8353e16` solo coincide en 24 de 40.

## 7. Resultado de los 24 FX RailGun

Detalle: `recovery/phase4g/railgun/railgun_audit.json` y `RAILGUN_REPORT.md`.

| Clasificacion | FX |
| --- | ---: |
| EXACT_MATCH | 0 |
| FUNCTIONAL_EQUIVALENT | 0 |
| VISUAL_EQUIVALENT | 0 |
| STRUCTURAL_CANDIDATE | 24 |
| UNRESOLVED | 0 |

- Las 12 revisiones ZGame tienen 0 simbolos, 0 clases y 0 cadenas RailGun.
- `RailGun_*` y `RailGun_Yellow_*` existen en `Weapon_FX.swf` y variantes locales.
- No existe `Weapon_FX_01.swf` ni `Plant_Weapon_FX.swf` en el repositorio ni en el CDN archivado.
- `STRUCTURAL_CANDIDATE` no es una recuperacion: no se ha demostrado equivalencia funcional ni visual.

## 8. Resultado de los 77 simbolos

Detalle: `recovery/phase4g/missing_symbols/symbol_resolution.json` y `SYMBOLS_REPORT.md`.

| Estado | Simbolos |
| --- | ---: |
| FOUND_EXACT | 0 |
| FOUND_CASE_INSENSITIVE | 0 |
| FOUND_STEM | 0 |
| CLASS_REFERENCE_ONLY | 0 |
| UNRESOLVED | 77 |

Fuentes buscadas: 12 ZGame (simbolos, clases, metodos y cadenas ABC), 3 SWF recuperados, 873 SWF locales, XML historicos y manifiestos. No se conocen las imagenes originales de estos 77 simbolos, asi que no se puede comparar su hash de contenido.

## 9. Resultado de las 2.069 referencias SWF

Detalle: `recovery/phase4g/missing_swf/swf_resolution.json` y `SWF_REPORT.md`.

| Clasificacion | Referencias |
| --- | ---: |
| RECOVERED_LIBRARY | 0 |
| RECOVERED_RESOURCE | 0 |
| REFERENCED_ONLY | 0 |
| DUPLICATE | 0 |
| STRUCTURAL_CANDIDATE | 0 |
| UNRESOLVED | 2.069 |

Las 2.069 pertenecen a 161 bibliotecas. Ninguna de esas 161 aparece en las cadenas del cliente ZGame; son contenido cargado por settings. Las 312 referencias que el cliente si menciona en Fase 4E pertenecen a otro subconjunto de las 2.679 y no se convierten en recuperaciones.

## 10. Nuevas bibliotecas encontradas

- `Miniseries011_Main`: pantalla UI historica con 17 clases y 40 sprites. No estaba en el catalogo local ni en la lista de ausentes. Se conserva como referencia; no se integra.
- `Units_Sea.swf`: el indice combinado documenta que `586c2e8b` es una revision de esta biblioteca en 28396/28513. No es una biblioteca nueva, pero confirma su identidad.
- Bibliotecas ausentes recuperadas: 0.

## 11. Limitaciones

- Las ZGame son el cliente principal (codigo, UI, timelines), no las bibliotecas de arte externas. No contienen `Weapon_FX_01.swf`, `Plant_Weapon_FX.swf`, `Units_Moon_*`, `Units_Sea_03.swf` ni `Seasons_*` de 2012-2013.
- No se renderiza ni ejecuta ningun SWF. La equivalencia visual solo se evalua por contenido de bitmap decodificado, no por animacion reproducida.
- La fecha de publicacion de las revisiones 29603, 30308 y 38706 es desconocida.
- El clon de `empires-revision-history` es externo al repositorio. Sin el, el indice combinado tendria menos XML.
- La comparacion de metodos por hash de bytecode no distingue cambios semanticos de cambios de compilacion.
- El conteo de clases ABC de 109338 es 2.198 con este parser; la auditoria de Fase 4E con FFDec conto 2.178. Es una diferencia de criterio de extraccion, no de archivo; todas las revisiones se comparan con el mismo parser.
- El parser ABC de Fase 4F tenia un error en ns_set y en los campos de trait; el parser corregido de Fase 4G da 17 clases para `416f66da` donde el JSON antiguo daba 0. Los datos de Fase 4G son los corregidos; los artefactos de Fase 4F no se reescribieron.

## 12. Recomendaciones para Fase 4H

1. Integrar solo los 2 simbolos `Unit_Sea_AntiShip_Gold_Sparkles_*` desde `586c2e8b` en `Units_Sea.swf`, mapeando antes sus ids de `SymbolClass` y sus dependencias. No reemplazar el SWF completo.
2. Reconstruir los contenedores de los 19 PNG exactos antes de integrarlos; el contenido es correcto, pero falta el symbol id y el sprite/timeline.
3. Mantener `416f66da` (Miniseries011) y los 10 ZGame como corpus historico de referencia, sin integrarlos en el APK.
4. Priorizar la busqueda externa de `Weapon_FX_01.swf` y `Plant_Weapon_FX.swf` (archivos privados, comunidades o backups) para los 24 RailGun.
5. Ampliar el indice combinado con mas XML de revisiones; ya cubre 1.580 de 1.591 hashes archivados.
6. No presentar ningun `STRUCTURAL_CANDIDATE` como equivalente hasta comparar animacion y estructura de sprite.
7. Si se reutilizan datos de Fase 4F, regenerar la inspeccion ABC con el parser corregido de Fase 4G.

## 13. Validacion

`python3 tools/phase4g/validate_phase4g.py`:

- 10 revisiones: tamano, SHA-256 y MD5 correctos; sin duplicados.
- 9 manifiestos JSON validos.
- 24 RailGun con clasificacion valida.
- 77 simbolos auditados.
- 2.069 referencias SWF inventariadas.
- 3 SWF de Fase 4F con hash presente en el manifiesto CDN.
- Imagenes extraidas existentes en disco.

No se modifico ningun archivo del APK ni del juego ejecutable.
