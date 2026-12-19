# Informe de mecánicas recuperables

Escala de confianza:

- **A**: lógica recuperada y datos completos, con pruebas existentes.
- **B**: lógica recuperada y datos completos, sin pruebas específicas todavía.
- **C**: datos o código parcial; requiere inferencia y validación.

## Resumen

| Subsistema | Evidencia | Confianza |
| --- | --- | --- |
| Mundo isométrico y mapa | AS3 + tileset + islas JSON + guardado 200x200 | B |
| Edificios y máquinas de estado | AS3 + 76 stateMachines + `state_machine.py` | A/B |
| Economía y producción | AS3 + settings + `game_settings.py` | B |
| Unidades y flotas | AS3 + 1.469 unidades + `battle_engine.py` | B |
| Combate | AS3 + `battle_engine.py` + 29 pruebas | A |
| Misiones y campaña | AS3 + 863 misiones + `quest_engine.py` + 6 pruebas | A/B |
| Inventario, mercado y consumibles | AS3 + 5.128 items | B |
| PvP, invasión y dominación | AS3 + 32 métodos PVP (11 reales) | C |
| Guardado y persistencia | Esquema de guardado + `save_engine.py` + migraciones | B |
| UI/HUD | 542 pantallas y popups AS3 + assets | B |
| Audio | 488 sonidos + definiciones | B |
| Localización | en_US y zh_CN | C |

## 1. Mundo isométrico y mapa

Qué se recupera:

- Rejilla isométrica con coordenadas de tile y profundidad. El mundo guardado es de 200x200 (`sizeX`, `sizeY`).
- Biblioteca `as3isolib` (14 clases en `as3isolib/display`, 7 en `core`, 6 en `graphics`, 4 en `geom`) más el renderizador propio `rendering/renderingIso` (QuadSpatialComponent, QuadTreeLayoutRenderer, SceneImageBlitComponent) y `zlabs/rendering/renderingISO`.
- Colocación de objetos: `GMObjectPlace`, `GMObjectMove`, `GMObjectMatchTerrainMove`, `GMRoadPlacementSingleClick`, `PlacementRect`, `SelectionMasker`, `GridPointer`, `UnitDefenseRangeRect`.
- Tileset: `assets/game/terrain/Island3_Tileset_ENV.swf`, declarado en `tilesets` como `Island3_TileSet`.
- Carreteras: `roads.swf`, `roadData` en el guardado y pares `x,y|x,y` en las islas JSON.
- Expansiones: `expansionData` en settings y `expansions` en el jugador.
- Propiedades y decoración: `Props.swf`, `Decorations_*.swf`.

Fuentes: AS3 del cliente, `gameSettings.xml`, `allies/*.json`, sesiones guardadas.

Validación necesaria: tamaño de tile, origen de coordenadas, orden de dibujado y reglas de ocupación deben contrastarse con capturas del juego original si existen. No se han inventado.

## 2. Edificios, entidades y máquinas de estado

Qué se recupera:

- 163 clases en `core/entities`, de las cuales 158 son componentes: `BuildingFSMComponent`, `UnitFSMComponent`, `CrewBuildingComponent`, `ProtectorComponent`, `PillageableComponent`, `PVPOccupationMarkerComponent`, `ProgressBarComponent`, `MysteryUnitMarkerComponent`, etc.
- Más de 100 estados de comportamiento en `core/entities/components/behaviors/states`: construcción, reparación, producción, investigación, mercado, farm, prisión, torre de defensa, almacén, palacio, parlamento, raffle, eventos de mundo, etc.
- 76 máquinas de estado en settings (`DefaultHouseStateMachine`, `DefaultFarmStateMachine`, `MechLabStateMachine`, `PVPMarkerStateMachine`, `QuestHookStateMachine`, `DeathMatchStateMachine`, `CampaignEntryStateMachine`, etc.).
- `state_machine.py` implementa el recorrido de estados: `clickNextState`, `autoNext`, duración `ms/s/m/h/d`, recompensas de estado (`xp`, `energy`, `cash`, `socialXp`, recursos, doobers, elementos Z), y `checkState`.
- Los 115 edificios de settings incluyen residenciales, militares, de producción, cívicos, hook, inmunidad PvP, bounty center y energy booster.

Confianza: A para el flujo básico (hay 2 pruebas de state machine), B para la mayoría de edificios especiales.

## 3. Economía, producción y contratos

Qué se recupera:

- 9 recursos: coins, oil, wood, aluminum, copper, gold, iron, uranium, energy. Con cantidad inicial, valor de moneda, precio de mercado, color de UI e iconos.
- Costes y recompensas por item (`cost` en 1.141 tareas y en items), `unitCosts` (329), `resourceContractOverrides` (18), `buildingRewards`, `visitorRewards` (336), `incentives` (39), `blackmarketItems`.
- Producción por edificio: los estados de máquina de estado definen entradas, salidas, duración y rendimiento. `game_settings.py` expone `lookup_yield`, `lookup_items_with_workers_yield`, `lookup_items_by_type`, `replenish_energy`, `unlock_expansion`.
- Contratos: `OreMineContract`, `OilContract`, `LumberContract`, `MineContract`, `ElementZContract` y sus variantes 2/3.
- Speedups (11), reward speedups, energía máxima por nivel (`energycaps`, 66) y escalado de niveles (85 niveles con `requiredXP`).
- Mercado: `market`, `marketItemFilters`, `blackMarketItems`, `buyBacks`, `priceTests`.
- Población y trabajadores: `PopulationManager`, `staticWorkers`, `staticWorkersCap`, `population` en el guardado.

Confianza: B. Las fórmulas se pueden portar, pero el balance exacto depende de la revisión de settings elegida.

## 4. Unidades, flotas y formaciones

Qué se recupera:

- 1.469 unidades jugables en la revisión 107829: 579 army, 475 air, 415 navy.
- 15 clases de unidad con relaciones de contra: antitank, artillery, tank, army_support, mega_head, mega_arm, mega_shoulder, attackship, battleship, carrier, navy_support, fighter, airsupport, bomber, air_support.
- 12 formaciones (`0_1` a `1_5`, más variantes mega).
- Codificación de flotas en cadenas `CODIGO,hp,escudo,índice,tipo` (`decode_unit_string`, `encode_unit_string`, `encode_unit_strings`, `decode_unit_count_list` en `battle_engine.py`; `Fleet`, `PlayerFleets`, `fleet/` en AS3).
- Mejoras de unidad (`upgrades`, `weapons` 103, `handle_damage_upgrades`, `handle_accurancy_upgrades`, `handle_strength_upgrades`, `handle_shield_upgrades`).
- Mercenarios (15), villanos (48), baddies (581).
- Desbloqueo y contratos de unidades (`unlockedUnits`, `unitUnlockCosts` 45, `unitUnlocks` 42, `unitBuyContractSetBonuses`).

Confianza: B. Hay pruebas de codificación/decodificación de flotas y de inicialización de batalla.

## 5. Combate

Qué se recupera:

- Cliente AS3: `core/gamemode/battle/` (49 clases), `BattleAI`, `BattleSequenceObject`, `CombatChain`, `HitValue`, selectores de enemigo y consumibles con algoritmos de sugerencia (accuracy, air strike, evasion, explosive ammo, field repairs, hunker down, missile attack, poison gas, tactical nuke).
- Servidor Python: `battle_engine.py` (1.399 líneas) con `init_battle`, `spawn_fleet`, `next_campaign_response`, `unit_roll`, `get_hit_value`, `get_combat_chain_grade`, `get_hit_chance`, `doBattleRewards`, `handle_win`, `handle_loss`, `invasion_complete`, `neighbor_repelled`, gestión de consumibles y de la IA.
- Pruebas: 29 funciones en `test/battle_test.py` (inicialización, consumibles, invasión, misiones, shrapnel, spawn de flotas, codificación, survival).
- Datos: `combatChain` (16 cadenas), `combatHitValues`, `combatRewards`, `combatDamage`, `unitClasses`, consumibles.

Confianza: A para la inicialización y el daño básico; B para habilidades especiales y PvP.

Punto delicado: el orden exacto de turnos, la IA y el RNG deben validarse contra el cliente original. Las semillas están en el guardado (`randSeedW/Z`, `rewardRandSeedW/Z`), lo que permite reproducibilidad si se identifica el algoritmo.

## 6. Misiones, campaña y episodios

Qué se recupera:

- 863 misiones y 1.795 tareas en questSettings, con 1.629 recompensas.
- Tipos de tarea con `action`: attack, oil, coins, socialXPGood, wood, rare, consumable, new, friendRepel, socialXPBad, item, seed, etc. Además hay atributos `buildButton`, `fleetType`, `unitClass`, `warehouseType`, `isPVE`, `requiresGlobalPVP`, `survivalFight`, etc.
- `quest_engine.py` (644 líneas): progreso de tareas por acción, construcción, cosecha, colocación, unidades, daño, compra, inventario, vecinos, mejoras, recompensas, sequels y activación de misiones desbloqueadas.
- `questTrees` (88), `episodes` (17), `campaigns` (3), `campaign` en el mundo y en el guardado.
- Diálogos de misión (25 referencias en questSettings, 36 misiones con `dialogs`), speeches (1.061) y conversaciones (67).
- 6 pruebas en `test/quest_test.py`.

Confianza: A/B. La estructura y las recompensas son completas; la progresión exacta de tareas especiales requiere validación.

## 7. Inventario, mercado y consumibles

Qué se recupera:

- 5.128 items con `type`, `subtype`, `code`, `buyable`, `storable`, `placeable`, coste, imagen, tooltip y localización.
- Inventario del jugador (`inventory`, `InventoryList`, `ItemListInterface`, `inventoryCategories`).
- Consumibles (123): efectos de combate, `ConsumablesUI.swf`, sugerencias (`consumablesuggestions`), uso (`consume_consumables`, `apply_consumable_direct_impact`).
- Mercado, black market, buybacks, speedups, mystery crates, treasure vault, slot machine y casino.
- Almacenes por tipo: army/navy/air (`Default*WarehouseStateMachine`, `WarehouseObjectPlace`).

Confianza: B.

## 8. PvP, invasión y dominación

Qué se recupera:

- Cliente AS3: `PVPManager`, `MatchMakingManager`, `deathMatchManager`, `domination/`, `BattleDomination`, `BattleDeathMatch`, `BattleChallenge`, marcadores de ocupación, pillaje, inmunidad, repeles, espionaje.
- Servidor Python: 32 métodos `PVPService`; 11 con lógica real, 21 stubs. También `ClansService` (17 stubs), `DominationModeService` (5 stubs) y `DeathMatchService` (4 stubs).
- Datos: `pvpRewards`, `pvpInvasionFleetSizes`, `pvpOccupationLimits`, `dominance` (150 rangos), `dominanceGainWin`, `dominanceCapParticipation`, `pillageTypes` (47), `pillageRewards` (47).

Confianza: C. El cliente tiene la lógica de presentación y parte de simulación, pero la autoridad del servidor original y el matchmaking multijugador no están completos.

## 9. Guardado y persistencia

Qué se recupera:

- Esquema completo del estado de sesión a partir de dos guardados reales: `user_object` (76 claves), `userInfo` (12), `player` (decenas de claves), `world` (objetos, recursos, investigación, campaña, flotas, enemigos, semillas), `quests` (lista de 180 en un guardado), `battle`, `fleets`, `population`, `market`, `backup`, `save_version`, `original_save_version`, `saved_on`, `profilePic`.
- `save_engine.py`: lectura, validación, backup, almacenamiento de sesión y decodificación.
- `save_migration.py`: migraciones de versión, `is_0_08a_preview`, `govt_fixer`, `crew_fixer`, `zero_yield`.
- Editor de guardado web (`/save-editor`, `/patch/...`).

Confianza: B. El formato es pickle de Python, legible pero no directamente consumible desde Kotlin/Rust. Hace falta un importador restringido (nunca ejecutar pickle en el dispositivo).

## 10. Interfaz y HUD

Qué se recupera:

- 357 clases de pantallas y 185 popups en AS3.
- 113 clases en `core/ui`: menús, feedback, barras, tooltips, botones, HUD.
- Assets de UI: `GeneralAssetGroup_UI.swf`, `Hud.swf`, iconos, fuentes, marcos 9-slice.
- Sonidos de UI (11).
- La estructura de menús está en `marketmenu`, `inventoryCategories`, `buildCategories`, `leaderboards` (14), `messageOfTheDays` (35), `promos`, `episodes`.

Confianza: B para la lógica; la fidelidad visual exige extraer los sprites y reproducir el layout.

## 11. Audio

Qué se recupera:

- 488 sonidos embebidos en SWF, 2 MP3 sueltos, 139 definiciones y 128 eventos.
- Asociaciones sonido-evento en settings (`pickupSoundEvent`, `soundEvents`, `buttonSounds`).
- `SoundItem`, `zlabs/sound`.

Confianza: B. La extracción de audio es directa; la mezcla y reproducción requiere un motor de audio nativo.

## 12. Localización

Qué se recupera:

- en_US completo en varias revisiones.
- zh_CN de la revisión antigua.
- Sustituidores en `ZLocalization/Substituters`.

Confianza: C para idiomas distintos de inglés; falta material para más idiomas.

## 13. Balance y datos de juego

Qué se recupera:

- Todos los valores de la revisión 107829 y de las revisiones anteriores: costes, recompensas, XP, energía, vida de unidades, daño, cadenas, misiones, desbloqueos.
- Los JSON convertidos (`gamesettings-converted.json`, `questsettings-converted.json`) ya están listos para consumo.

Confianza: B. La duda no es la disponibilidad, sino qué revisión representa el juego "canónico". La respuesta razonable es 107829 para datos, con assets de `sol_assets_octdict` y el cliente ZGame 109338, documentando las diferencias.

## Conclusión

Se puede reconstruir el bucle de juego completo en modo local: mapa, edificios, economía, unidades, combate PvE, misiones, inventario, progresión y guardado. La fidelidad total de PvP, clanes y eventos sociales queda limitada por el servidor y los servicios externos, no por el cliente.
