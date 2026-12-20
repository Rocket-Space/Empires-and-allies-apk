# Fase 4I - Evaluacion de integracion

No se integra ninguna biblioteca completa en el APK. El detalle estructurado esta en `integration_proposal.json`.

## Integracion directa

| Elemento | Estado |
| --- | --- |
| Sistema de placeholders por categoria | Conectado a `ResourceManifest`, `SpriteRepository` e `IslandSceneBuilder` |
| 7 efectos de sonido originales | Conectados a `GameAudio` (UI, recoleccion, entrenamiento, RailGun) |
| Datos de 863 misiones y 100 pasos de tutorial | Cargados por `MissionBook` y `TutorialState` en Rust |

## Adaptacion necesaria

| Elemento | Que falta |
| --- | --- |
| 19 iconos PNG exactos | Reconstruir el SWF contenedor y asignar el id de simbolo |
| 2 simbolos `Unit_Sea_AntiShip_Gold_Sparkles_*` | Mapear `SymbolClass` y extraer solo esos simbolos de la variante `Units_Sea` |

## Solo referencia historica

- `Miniseries011_Main`: sin contraparte local ni referencia ausente.
- Variante `Seasons_April` (`d8353e16`): 40/40 simbolos ya existen; solo 24/40 imagenes decodificadas coinciden.
- Las 10 revisiones ZGame: clientes anteriores a 109338, utiles para analisis pero no para sustituir el cliente.

## No compatible

- Reemplazar `Units_Sea.swf` por `586c2e8b` completo: la variante tiene 107 simbolos frente a 131 locales.
- Reemplazar `Seasons_April.swf` por `d8353e16` completo: 16 de 40 imagenes decodificadas son distintas.
- Usar una revision ZGame antigua como cliente ejecutable.

## Pendiente de verificacion

- 24 FX RailGun: solo candidatos estructurales.
- Musica principal: dos candidatos de musica de minijuego, ninguno confirmado.
- 77 simbolos sin resolver.
- 2.069 referencias SWF sin biblioteca recuperada.

## Regla

Un recurso `PLACEHOLDER` o `STRUCTURAL_CANDIDATE` nunca se presenta como recuperado. Los recursos `ORIGINAL` y `RECOVERED` tienen prioridad en el manifiesto.
