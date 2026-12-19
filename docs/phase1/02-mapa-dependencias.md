# Mapa de dependencias

## 1. Vista general

```mermaid
graph TD
    A[SWF de assets] --> B[Cliente AS3 ZGame.109338]
    C[gameSettings.xml / JSON] --> B
    D[questSettings.xml] --> B
    E[en_US.xml] --> C
    E --> D
    B <--> F[Gateway AMF - servidor Python]
    F --> G[save.db - sesiones pickle]
    G --> H[Mundo: objetos, recursos, misiones, flotas]
    C --> I[Catálogo de items, edificios, unidades, estado]
    D --> J[Árboles de misión y tareas]
    I --> H
    J --> H
    K[Islas JSON] --> H
    L[android-native] --> M[initial-island.json]
```

## 2. Cliente AS3 a SWF de assets

- El cliente principal es `assets/ZGame.109338.swf`: 2,4 MB de contenedor y 3,59 MB de ABC con 2.178 clases.
- 860 SWF declaran símbolos de enlace (`SymbolClass` o `ExportAssets`): 61.557 símbolos, 9.755 nombres únicos.
- Los SWF de assets funcionan como librerías: cada uno expone clases y bitmaps con nombre. El cliente los carga por grupos de assets (`GeneralAssetGroup_UI`, `Units_Land_Mega`, `Buildings_*`, `Quests_Icons_*`, etc.).
- `zgame/assets/` contiene 28 clases Kotlin/AS3 del puente entre el juego y los símbolos de UI.
- La resolución de un símbolo debe tener en cuenta duplicados OLDER/NEWER/SAME: el mismo nombre puede existir en varios SWF. Hace falta una política de precedencia por revisión.

## 3. Configuración a assets

Se han extraído todas las referencias con forma `assets/...swf/símbolo` de `gameSettings.xml`, `questSettings.xml` y `en_US.xml` de la revisión 107829:

| Resultado | Referencias únicas | Porcentaje |
| --- | --- | --- |
| Total | 9.851 | 100% |
| Resueltas exactas | 7.169 | 72,8% |
| Resueltas por nombre base | 3 | 0,03% |
| SWF referenciado ausente | 2.069 | 21,0% |
| Símbolo ausente en SWF presente | 610 | 6,2% |

SWF más referenciados:

| SWF | Referencias |
| --- | --- |
| `Quests_Icons_0.swf` | 2.058 |
| `Buildables_Icons_0.swf` | 1.058 |
| `Contracts_Icons_0.swf` | 928 |
| `Bldg_Buildup.swf` | 546 |
| `GeneralAssetGroup_UI.swf` | 384 |
| `Crops_Start.swf` | 361 |
| `Units_Land_Icons.swf` | 324 |
| `Units_Air_Icons.swf` | 292 |
| `Units_Sea_Icons.swf` | 290 |
| `ConsumablesUI.swf` | 267 |

SWF referenciados que no están en el repositorio (principales):

| SWF ausente | Referencias |
| --- | --- |
| `Seasons_October_2012.swf` | 250 |
| `Seasons_December_2012.swf` | 200 |
| `Seasons_November_2012.swf` | 183 |
| `Seasons_January_2013.swf` | 160 |
| `Seasons_February_2013.swf` | 160 |
| `Seasons_March_2013.swf` | 160 |
| `Units_Moon_Air.swf` | 160 |
| `Units_Sea_03.swf` | 108 |
| `Units_Air_02.swf` | 98 |
| `Units_Moon_Land.swf` | 81 |
| `Units_Land_03.swf` | 73 |
| `VolcanoPower_Icons_0.swf` | 47 |
| `Units_Land_04.swf` | 45 |
| `Seasons_April_2013.swf` | 40 |
| `Units_Air_03.swf` | 39 |
| `MegaSeries_08.swf` | 39 |
| `Campaign03_Villains.swf` | 32 |
| `MegaSeries_10.swf` | 27 |
| `MegaSeries_11.swf` | 27 |

Símbolos ausentes en SWF presentes (ejemplos): iconos de unidades T8, mega-unidades y tickets de rifa en `Buildables_Icons_1`, `Units_Air_Icons`, `Units_Land_Mega`, `Units_Sea_Icons` y `Quests_Icons_1`.

## 4. Servidor a cliente

El servidor comunitario habla AMF con el cliente a través de un gateway emulado (`.../flashservices/gateway.php`).

| Servicio AMF | Métodos declarados | Métodos con lógica real | Stubs |
| --- | --- | --- | --- |
| `UserService` | 79 | 14 | 65 |
| `PVPService` | 32 | 11 | 21 |
| `WorldService` | 29 | 16 | 13 |
| `ClansService` | 17 | 0 | 17 |
| `DataServicesService` | 7 | 4 | 3 |
| `RequestService` | 7 | 2 | 5 |
| `DominationModeService` | 5 | 0 | 5 |
| `VisitorService` | 4 | 3 | 1 |
| `DeathMatchService` | 4 | 0 | 4 |
| `MiniGameService` | 4 | 0 | 4 |
| `ZlingshotService` | 3 | 2 | 1 |
| `CrossPromoService` | 1 | 0 | 1 |
| `BlackMarketHelperService` | 1 | 0 | 1 |
| `FeedService` | 1 | 0 | 1 |
| `QuestSurvivalModeService` | 1 | 0 | 1 |
| `SurvivalModeService` | 1 | 0 | 1 |
| `MFSService` | 1 | 0 | 1 |
| **Total** | **196** | **52** | **144** |

Además hay 40 rutas HTTP: login, sesiones, save editor, parches de estado, assets, imagen, JS, CSS, descarga de SWF, language editor y sockets.

Dependencias internas del servidor:

- `empires-server.py` importa `battle_engine`, `quest_engine`, `state_machine`, `game_settings`, `save_engine`, `save_migration` y `mod_engine`.
- `battle_engine` usa `game_settings` y `quest_engine`.
- `state_machine` usa `quest_engine`, `game_settings` y `save_engine`.
- `quest_engine` usa `game_settings` y `quest_settings`.

## 5. Guardado a estado del juego

```mermaid
graph LR
    S[save.db sessions.data] --> P[pickle Flask]
    P --> U[user_object]
    P --> Q[quests]
    P --> B[battle]
    P --> F[fleets]
    P --> M[market]
    P --> PO[population]
    U --> UI[userInfo]
    UI --> PL[player]
    UI --> W[world]
    W --> O[objects 200x200]
    W --> R[resources, research, campaign]
    W --> RD[roadData]
    O --> IT[itemName -> gameSettings]
    Q --> QS[questSettings]
```

Dependencias clave:

- Cada objeto del mundo referencia un `itemName` que debe existir en `gameSettings`.
- Cada misión del guardado referencia un nodo de `questSettings`.
- Los estados de edificios dependen de `stateMachines` en settings y de la máquina de estados del servidor.
- Las flotas dependen de unidades y consumibles de settings.
- Las islas de `allies/*.json` usan el mismo esquema `objects`/`roads` que el mundo del guardado.

## 6. Módulo Android nativo

`android-native/` es solo un bootstrap:

- `MainActivity.kt` carga `initial-island.json` desde assets y lo pasa a Compose.
- `IslandRepository.kt` parsea `id`, `itemName` y `position`.
- `IslandScreen.kt` muestra una lista de objetos, no un mapa.
- `AndroidManifest.xml` declara una única actividad lanzadora, orientación libre.
- `build.gradle.kts` fija `arm64-v8a`, minSdk 24, targetSdk 34, R8 en release.
- No hay `gradlew` en el repositorio.
- El workflow `.github/workflows/android-arm64-r8.yml` se dispara en `main`, pero la rama por defecto del repositorio es `master`.

## 7. Duplicados y precedencia

- 144 SWF son duplicados exactos de otro archivo.
- Hay familias nombradas `OLDER_`, `NEWER_`, `SAME_`, `MAYBE_NEWER`, `MAYBEOLDER`, `OTHER_`, `UNKNOWN_` y `TOSEEWHERETOPLACE_`.
- El mismo nombre de símbolo puede aparecer en varias familias. Por ejemplo, los iconos de Buildables están en muchos SWF con recuentos distintos.
- Sin una política explícita de precedencia, la extracción puede producir recursos contradictorios. La política propuesta está en el documento de arquitectura.

## 8. Riesgos del mapa de dependencias

| Riesgo | Impacto |
| --- | --- |
| SWF ausentes por temporadas y unidades | Huecos visuales en contenido tardío |
| Símbolos ausentes en SWF presentes | Fallback necesario por nombre o placeholder |
| Revisiones mezcladas de assets y settings | Un símbolo puede tener varias versiones |
| Código AS3 descompilado no byte-exacto | Requiere validación con pruebas de comportamiento |
| `pyamf.ASObject` en guardados | El importador debe soportar el tipo o convertirlo |
| Gateway AMF parcial | PvP, clanes y eventos no tienen autoridad servidor |
