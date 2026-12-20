# Fase 4I - Misiones

## Fuente

`questSettings.xml` de la revision 107829: 863 misiones y 1.795 tareas, las mismas cifras del inventario de Fase 1.

## Datos generados

`android-native/app/src/main/assets/game-data/missions.json` conserva por mision: id, titulo, descripcion, pista, requisitos, secuelas, tareas y recompensas.

Tipos de objetivo mas frecuentes: `fight` 203, `inventoryCount` 180, `inventoryAdded` 131, `place` 113, `autoComplete` 102, `build` 89, `countPlaced` 85, `islandWin` 82, `resourceAdded` 67, `harvest` 61.

## Motor

`MissionBook` (Rust) implementa:

- Estados `Locked`, `Available`, `Active`, `Completed`, `Claimed`.
- Requisitos de nivel y de arbol de misiones.
- Objetivos con progreso y objetivo completado.
- Secuelas al completar una mision.
- Recompensas reclamables una sola vez.
- Persistencia dentro del guardado.

Las tareas que el motor puede contabilizar hoy son 616 de 1.795: `place`, `build`, `harvest`, `resourceAdded`, `inventoryAdded`, `spend`, `finishBuilding` y `autoComplete`.

Las tareas de combate, PvP, eventos sociales y estados complejos se conservan en el catalogo como `supported=false`; se muestran con la etiqueta "no soportada" y no se marcan como completadas.

## Pruebas

- `progresses_and_completes`.
- `rewards_once`.
- `level_requirement`.
- `mission_progress_and_claim_once` en el motor.
