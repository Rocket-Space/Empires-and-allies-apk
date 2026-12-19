# Assets ausentes

Fuente: catálogo generado desde `tools/extract/build_catalog.py` sobre 9.855 referencias únicas de la revisión 107829.

## 1. Totales

| Estado | Referencias |
| --- | --- |
| Presentes exactas | 7.174 |
| Presentes por nombre base | 2 |
| SWF referenciado ausente | 2.069 |
| Símbolo ausente en SWF presente | 610 |
| Total | 9.855 |

## 2. Clasificación por prioridad

SWF ausente:

| Prioridad | Referencias |
| --- | --- |
| Avanzado | 1.246 |
| Desconocido | 803 |
| Expansión | 19 |
| Secundario | 1 |

Símbolo ausente:

| Prioridad | Referencias |
| --- | --- |
| Desconocido | 372 |
| Avanzado | 225 |
| MVP | 8 |
| Secundario | 4 |
| Expansión | 1 |

## 3. SWF ausentes principales

| Referencias | Prioridad | SWF |
| --- | --- | --- |
| 200 | Avanzado | `Seasons_October_2012.swf` |
| 160 | Avanzado | `Seasons_December_2012.swf` |
| 144 | Avanzado | `Seasons_November_2012.swf` |
| 128 | Avanzado | `Seasons_February_2013.swf` |
| 128 | Avanzado | `Seasons_January_2013.swf` |
| 128 | Avanzado | `Seasons_March_2013.swf` |
| 62 | Avanzado | `Units_Air_02.swf` |
| 60 | Avanzado | `Units_Sea_03.swf` |
| 53 | Desconocido | `Units_Land_03.swf` |
| 47 | Desconocido | `VolcanoPower_Icons_0.swf` |
| 32 | Avanzado | `Seasons_April_2013.swf` |
| 32 | Avanzado | `Units_Moon_Air.swf` |
| 25 | Avanzado | `Units_Air_03.swf` |
| 24 | Desconocido | `Campaign03_Villains.swf` |
| 24 | Avanzado | `Units_Land_05.swf` |

## 4. SWF presentes con símbolos ausentes

| Símbolos ausentes | SWF |
| --- | --- |
| 125 | `Buildables_Icons_1.swf` |
| 120 | `Seasons_September_2012.swf` |
| 39 | `Units_Sea_02.swf` |
| 38 | `Units_Land_Icons.swf` |
| 37 | `Units_Air_Icons.swf` |
| 36 | `Units_Sea_Icons.swf` |
| 34 | `Buildings_Icons.swf` |
| 25 | `Quests_TimedQuest_0.swf` |
| 17 | `Units_Sea.swf` |
| 15 | `Quests_Icons_1.swf` |

## 5. Política de resolución

Precedencia propuesta:

1. `assets/sol_assets_octdict/`
2. `assets/sol_assets_old/`
3. `NEWER_`
4. `SAME_`
5. `OLDER_`
6. `UNKNOWN_`
7. `mods/`

Los overrides manuales van en una tabla documentada y tienen prioridad sobre la precedencia.

## 6. Impacto

- No bloquea el MVP: los únicos 8 recursos MVP ausentes son iconos de UI y tienen fallback.
- Afecta sobre todo contenido avanzado: temporadas, unidades de nivel alto, MegaSeries y campañas tardías.
- Los assets ausentes no se sustituyen automáticamente. Se busca primero en los 873 SWF; si no existe, se declara el hueco.

## 7. Pendiente

- Revisar manualmente los 5.745 recursos de prioridad desconocida.
- Cruzar los huecos con capturas o documentación externa del juego.
- Decidir qué huecos aceptan placeholder y cuáles se dejan fuera del MVP.
