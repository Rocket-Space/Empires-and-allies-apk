# Fase 4I - Produccion y construccion

## Datos historicos

De los 115 edificios de `gameSettings.xml`:

| Dato | Edificios |
| --- | ---: |
| Produccion historica recuperada (`$CollectingTaxesCoins` + `$MaturingDuration`) | 54 |
| Produccion sin recuperar | 61 |
| Tiempo de construccion historico explicito | 1 |
| Tiempo de construccion provisional (60 s configurable) | 114 |

Los tiempos de produccion de casas salen del XML. Para muchas estructuras de produccion el XML no contiene una duracion de contrato directa; se marcan `UNRECOVERED` y no se inventa una cifra como si fuera historica.

## Ciclo implementado

1. Colocar estructura y descontar coste.
2. Estado `Constructing` hasta `ready_at_ms`.
3. Al completarse, pasa a `Producing` o `Idle`.
4. La produccion acumula ciclos en `pending`, con capacidad opcional.
5. El jugador debe pulsar Recolectar; no se entrega automaticamente.
6. Recolectar suma al monedero y vacia `pending`.

## Persistencia

- `ready_at_ms`, `last_yield_ms` y `pending` se guardan en SQLite.
- Al reabrir, `Engine::sync(now_unix_ms)` calcula el tiempo real transcurrido.
- Un edificio no produce mientras esta en construccion o entrenamiento.

## Pruebas

- `production_accumulates_and_collects_once`.
- `production_respects_capacity`.
- `construction_must_finish_before_training`.
- `wall_clock_resumes_production`.
