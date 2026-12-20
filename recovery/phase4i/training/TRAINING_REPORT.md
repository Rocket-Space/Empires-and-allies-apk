# Fase 4I - Entrenamiento de unidades

## Datos

De 1.505 unidades `Buildable` de la revision 107829:

| Dato | Unidades |
| --- | ---: |
| Tiempo de entrenamiento historico (`$MaturingDuration`) | 1.420 |
| Tiempo provisional (30 s configurable) | 85 |
| Con edificio entrenador documentado (`referenceName`) | 1.394 |

## Implementacion

- `BuildingDef.trains` declara unidad, coste y tiempo.
- `Command::TrainUnit` descuenta recursos, crea `TrainingJob` y pone el edificio en estado `Training`.
- El temporizador usa `finish_at_ms`, persistente.
- `Command::CollectUnit` solo entrega la unidad cuando el tiempo ha terminado.
- La unidad se guarda en el inventario del motor y no se puede reclamar dos veces.
- La cola es de una unidad por edificio en esta fase; el XML original puede tener mas capacidad, que no se ha verificado.

## Pruebas

- `training_is_not_duplicated`.
- `construction_must_finish_before_training`.
