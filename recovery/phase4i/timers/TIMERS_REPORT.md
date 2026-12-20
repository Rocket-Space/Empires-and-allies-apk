# Fase 4I - Temporizadores persistentes

## Modelo

`Engine` guarda:

- `clock_ms`: tiempo de juego acumulado.
- `last_seen_unix_ms`: ultima marca de reloj real sincronizada.

En cada `sync(now_unix_ms)`:

1. Si no hay marca previa, se guarda y no avanza nada.
2. Si hay marca, `elapsed = now - last_seen`.
3. Se avanza el reloj de juego y los edificios con ese intervalo.
4. Se actualiza la marca.

Las actividades usan timestamps absolutos (`ready_at_ms`, `finish_at_ms`, `last_yield_ms`), no contadores que dependan de que la app este abierta.

## Cierre y reapertura

- Al guardar se sincroniza el reloj real y se escribe el estado.
- Al cargar se sincroniza inmediatamente con la hora actual.
- Las actividades terminadas se detectan en ese primer sync.
- Las recompensas se reclaman una sola vez; `pending` se vacia al recolectar y `training` se elimina al reclamar.

## Cambios de hora

Se usa `saturating_sub`: un reloj que retrocede no genera tiempo negativo ni recursos. No hay autoridad de servidor; el reloj local es una simulacion documentada y el diseno permite sustituirlo por una marca del servidor en el futuro.

## Pruebas

- `save_load_roundtrip`.
- `wall_clock_resumes_production`.
- `training_is_not_duplicated`.
- Migracion de guardado v1 a v2 con campos por defecto.
