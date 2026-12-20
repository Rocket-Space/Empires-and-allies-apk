# Fase 4E - Auditoria de las revisiones originales 107829 y 109338

Fecha: 2026-12-20. Rama: `phase4/original-revisions-107829-109338`.

No se modifica `master`, el APK, el motor Rust, Kotlin ni el renderizador Android.

## 1. Identidad de los archivos

| Dato | ZGame.107829.swf | ZGame.109338.swf |
| --- | --- | --- |
| Ruta externa | `/storage/emulated/0/Empires and allies/ZGame.107829.swf` | `/storage/emulated/0/Empires and allies/ZGame.109338.swf` |
| Tamano | 2.470.084 bytes | 2.470.512 bytes |
| SHA-256 | `57c15dcaa7301b5df2d0d5d5126464d5323be7c5b7a5cbdb0e5d7dfc56dbf184` | `c8ce2d78cbea4e39c4ae85cd67307d35a992cb0829c3bfedb84464dac975de96` |
| Copia en el repositorio | `mods/gameRevision_107829_swf/assets/ZGame.109338_tracer2.swf` | `assets/ZGame.109338.swf` |
| Misma copia ya versionada | Si, por hash | Si, por hash |

El nombre del primer archivo no identifica su contenido: su hash coincide exactamente con `ZGame.109338_tracer2.swf`, no con una revision llamada 107829. No se asume revision por nombre de archivo. Ambos archivos ya existen en el repositorio por hash, asi que no se ha copiado ninguno de los dos al repo.

## 2. Cabecera y estructura SWF

| Dato | 107829 (tracer2) | 109338 |
| --- | --- | --- |
| Firma | CWS (zlib) | CWS (zlib) |
| Version | 10 | 10 |
| Longitud declarada | 4.816.754 | 4.818.511 |
| Tags totales | 15.118 | 15.118 |
| Simbolos exportados | 407 | 407 |
| Nombres de simbolo unicos | 407 | 407 |
| DefineSprite | 741 | 741 |
| Bitmaps | 205 | 205 |
| Shapes | 825 | 825 |
| Morphs | 3 | 3 |
| Textos | 244 | 244 |
| ImportAssets | 0 | 0 |

El recuento de tags es identico entre las dos revisiones. Las diferencias estan en el bytecode y en el contenido de algunos tags, no en la estructura de tags.

## 3. Cobertura AS3

La exportacion AS3 se hizo con JPEXS FFDec 26.6.0, sin ejecutar ningun SWF:

- 107829: 2.177 scripts exportados (5m40s); algunos metodos de `fl.motion` agotaron el tiempo de descompilacion, ninguno relacionado con RailGun.
- 109338: 2.178 clases del cliente ya descompilado del repositorio.

| Estado | Clases |
| --- | ---: |
| ADDED | 1 |
| REMOVED | 0 |
| MODIFIED | 1 |
| UNCHANGED | 2.176 |
| RENAMED_CANDIDATE | 0 |

- Clase nueva en 109338: `displays.screens.questTreeScreen::MiniSeries083QuestTreeScreen`.
- Clase modificada: `displays.screens.neighborScreen::UserGrid`. 107829 llama a `addVarients`; 109338 anade `pruneNeighbors` y lo usa. El conteo de funciones pasa de 63 a 64.
- No hay clases eliminadas ni renombradas.

## 4. Bibliotecas externas

| Dato | 107829 | 109338 |
| --- | ---: | ---: |
| Nombres de SWF referenciados | 338 | 338 |
| Referencias de asset completas | 96 | 96 |
| Bibliotecas anadidas | 0 | - |
| Bibliotecas eliminadas | 0 | - |

Ambas revisiones referencian exactamente el mismo conjunto de 338 bibliotecas. No hay `ImportAssets` en ninguna.

## 5. Hallazgos RailGun

| Busqueda | 107829 | 109338 |
| --- | ---: | ---: |
| Simbolos con RailGun | 0 | 0 |
| Cadenas con RailGun | 0 | 0 |
| Etiquetas de fotograma | 0 | 0 |
| Nombres de instancia | 0 | 0 |

No aparece `RailGun`, `RailGun_White`, `RailGun_Yellow` ni `Plant_RailGun` en ninguna de las dos revisiones del cliente principal. Las 8 cadenas relacionadas con armas son identicas en ambas: `FXManager`, `getFXAnim`, `getFiringFX`, `getHitFX`, `getAnimation`, `getAnimations`, `FireAndForgetAnimation` y la clase `FXManager`.

Esto confirma que los identificadores RailGun viven en los datos de settings y en las bibliotecas externas de FX, no en el cliente principal.

## 6. Los 24 FX ausentes

Todos quedan en el mismo estado dentro del cliente:

- 0 con nombre exacto.
- 0 con nombre case-insensitive.
- 0 dentro de un DefineSprite del cliente.
- 0 en bibliotecas referenciadas por el cliente: `Weapon_FX_01.swf` y `Plant_Weapon_FX.swf` no aparecen en la tabla de cadenas del cliente.
- 0 recuperables desde 107829 o 109338.

Los candidatos de la Fase 4C siguen siendo solo estructurales: `RailGun_*` para `Plant_RailGun_*` y `RailGun_Yellow_*` para `RailGun_White_*`.

| Efecto | Libreria declarada | En 109338 | En 107829 | Libreria en cliente | Candidatos 4C | Estado en cliente |
| --- | --- | --- | --- | --- | --- | --- |
| Plant_RailGun_Fire_Air_NE | Plant_Weapon_FX.swf | no | no | no | no | RailGun_Fire_Air_NE, RailGun_Fire_Air_SW |
| Plant_RailGun_Fire_Air_SW | Plant_Weapon_FX.swf | no | no | no | no | RailGun_Fire_Air_NE, RailGun_Fire_Air_SW |
| Plant_RailGun_Fire_NE | Plant_Weapon_FX.swf | no | no | no | no | RailGun_Fire_Air_NE, RailGun_Fire_NE |
| Plant_RailGun_Fire_SW | Plant_Weapon_FX.swf | no | no | no | no | RailGun_Fire_Air_SW, RailGun_Fire_NE |
| Plant_RailGun_Hit_NE | Plant_Weapon_FX.swf | no | no | no | no | RailGun_Hit_NE |
| Plant_RailGun_Hit_SW | Plant_Weapon_FX.swf | no | no | no | no | RailGun_Hit_SW |
| Plant_RailGun_Miss_Air_NE | Plant_Weapon_FX.swf | no | no | no | no | RailGun_Fire_Air_NE, RailGun_Miss_Air_NE |
| Plant_RailGun_Miss_Air_SW | Plant_Weapon_FX.swf | no | no | no | no | RailGun_Fire_Air_SW, RailGun_Miss_Air_NE |
| Plant_RailGun_Miss_Land_NE | Plant_Weapon_FX.swf | no | no | no | no | RailGun_Miss_Land_NE, RailGun_Miss_Land_SW |
| Plant_RailGun_Miss_Land_SW | Plant_Weapon_FX.swf | no | no | no | no | RailGun_Miss_Land_NE, RailGun_Miss_Land_SW |
| Plant_RailGun_Miss_Water_NE | Plant_Weapon_FX.swf | no | no | no | no | RailGun_Miss_Air_NE, RailGun_Miss_Land_NE |
| Plant_RailGun_Miss_Water_SW | Plant_Weapon_FX.swf | no | no | no | no | RailGun_Miss_Air_SW, RailGun_Miss_Land_SW |
| RailGun_White_Fire_Air_NE | Weapon_FX_01.swf | no | no | no | no | RailGun_Fire_Air_NE, RailGun_Fire_Air_SW |
| RailGun_White_Fire_Air_SW | Weapon_FX_01.swf | no | no | no | no | RailGun_Fire_Air_NE, RailGun_Fire_Air_SW |
| RailGun_White_Fire_NE | Weapon_FX_01.swf | no | no | no | no | RailGun_Fire_Air_NE, RailGun_Fire_NE |
| RailGun_White_Fire_SW | Weapon_FX_01.swf | no | no | no | no | RailGun_Fire_Air_SW, RailGun_Fire_NE |
| RailGun_White_Hit_NE | Weapon_FX_01.swf | no | no | no | no | RailGun_Fire_Air_NE, RailGun_Fire_NE |
| RailGun_White_Hit_SW | Weapon_FX_01.swf | no | no | no | no | RailGun_Fire_Air_SW, RailGun_Fire_SW |
| RailGun_White_Miss_Air_NE | Weapon_FX_01.swf | no | no | no | no | RailGun_Fire_Air_NE, RailGun_Miss_Air_NE |
| RailGun_White_Miss_Air_SW | Weapon_FX_01.swf | no | no | no | no | RailGun_Fire_Air_SW, RailGun_Miss_Air_NE |
| RailGun_White_Miss_Land_NE | Weapon_FX_01.swf | no | no | no | no | RailGun_Miss_Land_NE, RailGun_Miss_Land_SW |
| RailGun_White_Miss_Land_SW | Weapon_FX_01.swf | no | no | no | no | RailGun_Miss_Land_NE, RailGun_Miss_Land_SW |
| RailGun_White_Miss_Water_NE | Weapon_FX_01.swf | no | no | no | no | RailGun_Miss_Air_NE, RailGun_Miss_Land_NE |
| RailGun_White_Miss_Water_SW | Weapon_FX_01.swf | no | no | no | no | RailGun_Miss_Air_SW, RailGun_Miss_Land_SW |

## 7. Reconciliacion de recursos ausentes

Se cruzaron los manifiestos de Fase 4A, el catalogo original de Fase 1 y los 24 FX. Tras deduplicar por `(swf, simbolo)`:

| Conjunto | Referencias unicas | Relacion |
| --- | ---: | --- |
| Fase 1, SWF ausente | 2.069 | Base original |
| Catalogo visual, SWF ausente | 1.439 | Subconjunto de las 2.069 |
| Solo en Fase 1 | 630 | Otras fuentes (quests, en_US) |
| Fase 1, simbolo ausente | 610 | Base original |
| Catalogo visual, simbolo ausente | 460 | Subconjunto de las 610 |
| Catalogo visual, alias candidato | 55 | Subconjunto de las 610 |
| FX RailGun ausentes | 24 | Subconjunto de las 2.069 de SWF ausente |
| Total unico reconciliado | 2.679 | Union de todos |

Resultado del cruce con las dos revisiones del cliente:

| Estado | Referencias unicas |
| --- | ---: |
| EMBEDDED_IN_CLIENT | 0 |
| EXTERNAL_LIBRARY_REFERENCED | 312 |
| AS3_REFERENCE_ONLY | 0 |
| OTHER_IDENTIFIER_CANDIDATE | 0 |
| NOT_FOUND | 2.367 |

`EXTERNAL_LIBRARY_REFERENCED` significa que el nombre del SWF aparece en el cliente, no que el recurso este recuperado. Las 12 bibliotecas mencionadas por el cliente que agrupan esas 312 referencias son: `Buildables_Icons_0`, `Buildables_Icons_1`, `Buildings_Icons`, `Contracts_Icons_0`, `DailyQuestAssets`, `GeneralAssetGroup_UI`, `Quests_Icons_0`, `Quests_Icons_1`, `Units_Air_Icons`, `Units_Land_Icons`, `Units_Land_Mega` y `Units_Sea_Icons`.

Ninguna de las dos revisiones contiene el arte de esos recursos: el cliente principal es codigo y UI, y carga las bibliotecas externas por URL desde settings.

## 8. Referencias que se resuelven y que no

- Resueltas como recurso embebido: 0.
- Resueltas por nombre de biblioteca en el cliente: 312 (solo identifican la biblioteca; el archivo sigue ausente).
- Sin resolucion: 2.367.
- De los 24 RailGun: 0 resueltos, 24 sin biblioteca mencionada en el cliente.

## 9. Limitaciones

- El analisis no ejecuta AS3: la busqueda de cadenas es estatica sobre el ABC descomprimido.
- Las cadenas construidas dinamicamente en runtime no aparecen como literales. No se ha encontrado codigo que construya nombres RailGun en el cliente.
- FFDec agoto el tiempo en algunos metodos de `fl.motion`; no afectan a las clases RailGun.
- No se tienen las bibliotecas externas de FX; el cliente solo las referencia.
- La comparacion de clases usa el conteo de funciones por clase, no el diff de cuerpos completos; la diferencia de UserGrid se verifico a mano.

## 10. Respuestas

1. **109338 contiene recursos que no estaban en 107829?** Una clase nueva (`MiniSeries083QuestTreeScreen`) y una clase modificada (`UserGrid`). Ningun simbolo, tag o biblioteca nueva.
2. **Aparece alguno de los 24 FX RailGun?** No, en ninguna de las dos revisiones.
3. **Se resuelve alguna referencia de los 2.069 originales?** Como recurso, no. 1.439 estan tambien en el catalogo visual y 312 pertenecen a bibliotecas que el cliente menciona, pero los archivos siguen ausentes.
4. **Se resuelve alguna de las 1.756 referencias del catalogo posterior?** No. Son 1.439 unicas, todas dentro de las 2.069, y ninguna esta embebida en el cliente.
5. **Hay nuevos nombres de bibliotecas externas?** No. 107829 y 109338 referencian las mismas 338 bibliotecas.
6. **Que recursos podemos recuperar realmente?** De estas dos revisiones, ninguno nuevo: no contienen arte de unidades, FX ni edificios. Aportan la tabla exacta de bibliotecas externas y confirman que el arte ausente es externo.
7. **Que archivos adicionales necesitariamos?** Las bibliotecas externas que contienen los recursos ausentes. Las prioritarias son `Weapon_FX_01.swf`, `Plant_Weapon_FX.swf`, las de temporada (`Seasons_*`), unidades de luna (`Units_Moon_*`), `Units_Sea_03.swf` y las 203 bibliotecas listadas en `missing-resource-reconciliation.json`.

## 11. Reproduccion

```bash
python3 tools/visual/audit_original_revisions.py
python3 tools/visual/reconcile_missing_resources.py
```

Manifiestos:

- `docs/phase4/manifests/revision-107829.json`
- `docs/phase4/manifests/revision-109338.json`
- `docs/phase4/manifests/revision-diff-107829-109338.json`
- `docs/phase4/manifests/missing-resource-reconciliation.json`
