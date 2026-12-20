# Fase 4I - Tutorial

## Fuente

- `gameSettings.xml` de la revision 107829, seccion `<tutorial>`.
- Clases AS3 originales `core.managers.tutorialManager.TutorialManager`, `TutorialStep`, `init.PostInit.DoStartTutorial`, exportadas estaticamente con FFDec desde `ZGame.109338.swf` (sin ejecutar el SWF).

## Datos

- 100 pasos extraidos en `android-native/app/src/main/assets/game-data/tutorial.json`.
- Cada paso conserva id, texto, `validatePlacement`, `combatStep` y funciones (`waitFor*`, `progressStep`, `pauseTutorial`, `arrowTarget`, etc.).
- El texto se resuelve con 4.779 claves de `en_US.xml` en `localization.json`.

## Implementacion

`TutorialState` (Rust) guarda indice, estado activo, completado, omitido y motivo de pausa dentro de la partida.

Eventos de espera soportados por el motor:

`object_placed`, `object_placed_client`, `object_selected`, `object_built`, `build_complete`, `market_buy_click`, `store_opened`, `task_click`, `quest_completion`, `inventory_click`, `speech_popup_continue`, `episode_continue`, `contract_screen_loaded`, `contract_market_buy_click`.

La UI emite esos eventos con acciones reales: colocar edificio, tocar objeto, abrir la paleta, entrenar unidad, pulsar una tarea de mision o el boton Continuar.

## Limites

- Los pasos de combate/PvP se pausan con motivo explicito; no se inventan.
- El boton Saltar pide confirmacion y persiste la decision.
- El progreso se conserva al cerrar y reabrir porque vive en el guardado SQLite.

## Pruebas

- Rust: `tutorial_persists_and_advances`.
- Rust: `pauses_at_combat`.
- Validacion de datos reales: 100 pasos cargan desde el JSON.
