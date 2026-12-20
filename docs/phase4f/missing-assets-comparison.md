# Fase 4F - Comparacion con los recursos ausentes

Fecha: 2026-12-20. Rama: `phase4/cdn-original-recovery`.

Base de Fase 4E (`docs/phase4/manifests/missing-resource-reconciliation.json` y `docs/phase4/08-auditoria-revisiones-107829-109338.md`):

| Conjunto | Referencias unicas |
| --- | ---: |
| SWF ausente (Fase 1) | 2.069 |
| Simbolo ausente (Fase 1) | 610 |
| FX RailGun ausentes | 24 |
| Bibliotecas ausentes | 203 |
| Total reconciliado | 2.679 |

## 1. Referencias SWF ausentes (2.069)

SWF de biblioteca recuperados del CDN que correspondan a una de las 203 bibliotecas ausentes: **0**.

Los 3 SWF recuperados no son bibliotecas ausentes:

| SWF recuperado | Mejor coincidencia local | Clasificacion |
| --- | --- | --- |
| `586c2e8b...` | `Units_Sea.swf` (105/107 simbolos, contencion 0,9813) | STRUCTURAL_MATCH |
| `d8353e16...` | `Seasons_April.swf` (40/40 simbolos, jaccard 1,0) | STRUCTURAL_MATCH |
| `416f66da...` | Ninguna `Miniseries011` local; solo 3 simbolos genericos `fl.*` | UNRELATED / UNVERIFIED |

`Units_Sea.swf` y `Seasons_April.swf` ya existen en el repositorio; no estan entre las ausentes. `Miniseries011_Main.swf` no figura en el catalogo de ausentes. Por tanto no se resuelve ninguna de las 2.069 como archivo de biblioteca.

Estado de las 2.069: 312 siguen en `EXTERNAL_LIBRARY_REFERENCED` (el cliente menciona la biblioteca, pero el archivo no esta) y 2.367 en `NOT_FOUND`. Los 3 SWF recuperados no cambian esas cifras.

## 2. Referencias de simbolo ausentes (610)

| Resolucion | Simbolos |
| --- | ---: |
| PNG exacto recuperado del CDN (MD5 verificado) | 19 |
| Simbolo presente en el SWF recuperado `586c2e8b` | 2 |
| Total distinto con evidencia de contenido | 21 |
| Sin contenido recuperado | 589 |

Los 19 PNG resuelven la imagen suelta, no reconstruyen el SWF contenedor. Los 2 simbolos del SWF `586c2e8b` estan dentro de una variante estructural de `Units_Sea`; no estan en la copia local `Units_Sea.swf`.

Los 19 PNG tienen doble evidencia: el MD5 del contenido coincide con el nombre de la URL hasheada y con el nombre logico del indice `gameSettings.xml`, que coincide a su vez con el simbolo ausente. Son EXACT_MATCH de contenido. No se declara equivalencia visual de ningun SWF.

## 3. La discrepancia de 95 simbolos de Fase 4E

La reconciliacion de 4E tenia: 610 simbolos ausentes, 460 presentes en el catalogo visual, 55 alias candidatos. Quedaban 95 sin explicar: `610 - 460 - 55 = 95`.

Los 95 estan en `recovery/cdn/references/unexplained-95.json` (entrada) y `unexplained-95-reconciliation.json` (resultado). Estado actual:

| Estado | Simbolos |
| --- | ---: |
| FOUND_IN_OTHER_LIBRARY | 3 |
| FOUND_IN_RECOVERED_SWF | 2 |
| REFERENCED_IN_HISTORICAL_MANIFEST | 13 |
| UNRESOLVED | 77 |
| Total | 95 |

### 3.1 Los 18 con evidencia

| Estado | SWF declarado / simbolo | Evidencia |
| --- | --- | --- |
| FOUND_IN_OTHER_LIBRARY | `Buildings_Icons.swf / AWC_AeronauticCradle_01_96.png` | Esta en `Buildables_Icons_0.swf` y `Quests_Icons_0.swf`; tambien recuperado como PNG exacto |
| FOUND_IN_OTHER_LIBRARY | `Contracts_Icons_0.swf / BoxOfNails_96.png` | Esta en `Buildables_Icons_0.swf`; tambien recuperado como PNG exacto |
| FOUND_IN_OTHER_LIBRARY | `GeneralAssetGroup_UI.swf / DooberShower_48.png` | Esta en `PvpGeneralAssetGroup_UI.swf` |
| FOUND_IN_RECOVERED_SWF | `Units_Sea.swf / Unit_Sea_AntiShip_Gold_Sparkles_NW_Anim.png` | Presente en `586c2e8b...swf` |
| FOUND_IN_RECOVERED_SWF | `Units_Sea.swf / Unit_Sea_AntiShip_Gold_Sparkles_SE_Anim.png` | Presente en `586c2e8b...swf` |
| REFERENCED_IN_HISTORICAL_MANIFEST | 9 simbolos de `Buildings_Civic`, `Buildings_Diplomatic`, `Buildings_Resource_Lvl02`, `Buildings_Resource_Lvl03`, `Buildings_Start` | Aparecen en 7 XML del CDN; documenta que existieron, pero el archivo no se recupero |
| REFERENCED_IN_HISTORICAL_MANIFEST | `DailyQuestAssets.swf / .png` | Referencia malformada, presente en 8 XML |
| REFERENCED_IN_HISTORICAL_MANIFEST | `GeneralAssetGroup_UI.swf / Food_42.png` | Presente en 7 XML |
| REFERENCED_IN_HISTORICAL_MANIFEST | `Quests_Icons_0.swf / BuildablesNavyResearchLab01_96.png` | Presente en `questSettings.xml` |
| REFERENCED_IN_HISTORICAL_MANIFEST | `Units_Sea.swf / Unit_Sea_AntiShip_Gold_Map_Sparkles_SW_Anim.png` | Presente en 3 XML |

### 3.2 Los 77 sin resolver

No se encontro coincidencia exacta, case-insensitive, por prefijo razonable, en el repositorio, en los SWF recuperados ni en los XML. Distribucion por biblioteca declarada:

| Biblioteca | Simbolos sin resolver |
| --- | ---: |
| `Seasons_September_2012.swf` | 30 |
| `Quests_Icons_1.swf` | 14 |
| `Quests_MS_0.swf` | 6 |
| `Units_Air_LD_01.swf` | 6 |
| `GeneralAssetGroup_UI.swf` | 4 |
| `Units_Air_01.swf` | 4 |
| `Units_Sea_LD_01.swf` | 4 |
| `Buildables_Icons_1.swf` | 2 |
| `Buildings_Civic.swf` | 1 |
| `DailyQuestAssets.swf` | 1 |
| `Decorations_06.swf` | 1 |
| `Quests_Icons_0.swf` | 1 |
| `Units_Air_Icons.swf` | 1 |
| `Units_Land_01.swf` | 1 |
| `Units_Land_Campaign.swf` | 1 |

Los candidatos por prefijo (por ejemplo `MGS07_Mist_01.png` frente a otros `MGS07_*`) comparten familia de nombres pero no contenido; no se cuentan como coincidencia.

## 4. Los 24 FX RailGun

Resueltos: **0 de 24**.

- En los XML recuperados solo aparecen 10 simbolos base de `Weapon_FX.swf` (`RailGun_Fire_NE/SW`, `Hit_NE/SW`, `Miss_Water_NE/SW`, `Miss_Land_NE/SW`, `Miss_Air_NE/SW`).
- Ninguno de los 24 ausentes (`Plant_RailGun_*` de `Plant_Weapon_FX.swf` y `RailGun_White_*` de `Weapon_FX_01.swf`) aparece en los XML, en los SWF recuperados ni en el indice CDX.
- No hay captura de `Weapon_FX_01.swf`, `Plant_Weapon_FX.swf` ni `Weapon_FX.swf` en `zgncdn.com`.

## 5. Bibliotecas ausentes (203)

| Resultado | Bibliotecas |
| --- | ---: |
| Recuperadas como archivo SWF desde el CDN | 0 |
| Referenciadas en los XML historicos recuperados | 20 |
| De esas 20, ya mencionadas por el cliente en 4E | 8 |
| Solo documentadas por XML (nuevas referencias documentales) | 12 |
| Sin ninguna referencia nueva | 183 |

Las 20 referenciadas por XML: `Bldg_Buildup`, `Buildables_Icons_0`, `Buildings_Civic`, `Buildings_Diplomatic`, `Buildings_Icons`, `Buildings_Resource_Lvl02`, `Buildings_Resource_Lvl03`, `Buildings_Start`, `Contracts_Icons_0`, `Decorations_Icons`, `GeneralAssetGroup_UI`, `Props`, `Quests_Icons_0`, `Units_Air_Icons`, `Units_Land`, `Units_Land_Campaign`, `Units_Land_Icons`, `Units_Sea`, `Units_Sea_Icons`, `Villains01`.

## 6. Clasificacion solicitada

| Clase | Casos en esta fase |
| --- | --- |
| EXACT_MATCH | 19 PNG: MD5 del contenido igual al hash de la URL y al nombre logico del simbolo ausente |
| SAME_FILE_DIFFERENT_NAME | 0 entre los 3 SWF; no hay hashes exactos en el repositorio |
| STRUCTURAL_MATCH | `586c2e8b` con `Units_Sea.swf` y `OLDER_Units_Sea`; `d8353e16` con `Seasons_April.swf` y sus variantes |
| VISUAL_CANDIDATE | `416f66da` frente a dialogos locales con simbolos `fl.*` genericos; no hay equivalencia |
| UNRELATED | Ningun caso confirmado entre los SWF; `416f66da` no tiene biblioteca local equivalente |
| UNVERIFIED | Las 2 PNG del enunciado; los nombres logicos de los SWF; las 1.588 PNG no descargadas |

No se declara `VISUAL_MATCH` de ningun SWF: la comparacion de payloads de bitmap da 0 identicos en 105 simbolos compartidos para `586c2e8b` y 0 en 40 para `d8353e16`.

## 7. Que haria falta para resolver el resto

- Las bibliotecas SWF originales (`Weapon_FX_01.swf`, `Plant_Weapon_FX.swf`, `Seasons_*`, `Units_Moon_*`, `Units_Sea_03.swf`, etc.). No estan en el CDN archivado.
- Un indice publico `hash:ruta` completo del CDN para poder pedir por MD5 las bibliotecas que faltan. El indice local de `gameSettings.xml` no incluye los tres SWF recuperados ni las bibliotecas de FX.
- Capturas Wayback adicionales de las URL hasheadas de esas bibliotecas. Hoy solo hay 3 SWF de Empires & Allies en todo `zgncdn.com`.
