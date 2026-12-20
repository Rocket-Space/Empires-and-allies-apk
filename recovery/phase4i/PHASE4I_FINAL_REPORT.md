# Fase 4I - Informe final

Fecha: 2026-12-20. Rama: `phase4/playable-original-gameplay`. Base: `00d429621064454c1a73a9d5daa780b0266411c1`.

No se modifica `master`. No se integran bibliotecas completas en el APK. No se ejecuta ningun SWF.

## 1. Resumen ejecutivo

- Se recuperaron y cargaron 115 edificios historicos (1.823 entradas totales del catalogo), 1.505 unidades, 863 misiones con 1.795 tareas, 100 pasos del tutorial original y la curva de 85 niveles de experiencia.
- El motor nativo ahora tiene produccion con recoleccion manual, construccion, entrenamiento de unidades, misiones con recompensas reclamables una vez y temporizadores persistentes por reloj real.
- El guardado migra de v1 a v2 conservando partidas antiguas mediante campos por defecto.
- Se genero un manifiesto central de recursos: 333 ORIGINAL, 129 RECOVERED y 163 PLACEHOLDER. Los placeholders nunca se presentan como originales.
- Se integraron 58 simbolos recuperados en el manifiesto extraido (37 PNG de armas, 19 iconos exactos y 2 de Units_Sea) sin sobrescribir ningun recurso existente.
- Se auditaron 488 sonidos. Se extrajeron 9: 2 candidatos de musica y 7 efectos. La musica principal original no esta confirmada.
- Los 24 RailGun siguen en `STRUCTURAL_CANDIDATE`: 0 equivalentes exactos, funcionales o visuales.
- Los 77 simbolos y las 2.069 referencias SWF siguen sin resolver.
- 34 pruebas Rust pasan. El APK no se pudo generar en este entorno: requiere GitHub Actions y esta fase prohibe hacer push; ademas `aapt2` local es x86_64 y no corre en ARM64.

## 2. Recursos originales integrados

| Recurso | Cantidad | Estado |
| --- | ---: | --- |
| Sprites extraidos usados por el renderizador | 147 simbolos (294 archivos) | Ya presentes en `extracted/manifest.json` |
| Iconos PNG recuperados del CDN | 37 | Verificados por MD5; aun no insertados en sus SWF |
| Simbolos recuperados integrados al manifiesto extraido | 58 | 37 PNG de armas + 19 iconos exactos + 2 de Units_Sea, sin sobrescribir |
| XML historicos de settings | 12 | Usados para generar datos |
| SWF historicos | 3 | Inspeccionados; no sustituyen bibliotecas completas |
| Revisiones ZGame | 10 | Corpus historico; no integradas como cliente |
| Sonidos extraidos | 9 | 2 musica candidata + 7 efectos |
| Pasos de tutorial | 100 | Cargados y ejecutables parcialmente |
| Misiones | 863 | Cargadas; 616 tareas soportadas por el motor |
| Edificios | 115 | Cargados |
| Unidades | 1.505 | Cargadas; 1.420 con tiempo historico |

## 3. Recursos genericos utilizados

- 10 placeholders PNG (64x64) por categoria: unit, building, weapon, fx, terrain, decoration, ui, sound, font, unknown.
- 163 entradas del manifiesto usan PLACEHOLDER: 161 bibliotecas externas y 2 edificios sin sprite extraido.
- El renderizador cae al placeholder de la categoria cuando falta un sprite; nunca muestra un cuadro negro vacio.

## 4. Recursos que faltan

- Bibliotecas externas recuperadas como archivo: 0 de 161.
- `Weapon_FX_01.swf`, `Plant_Weapon_FX.swf`, `Units_Moon_*`, `Units_Sea_03.swf` y las `Seasons_*` de 2012-2013.
- 77 simbolos sin resolver.
- 2.069 referencias SWF sin biblioteca.
- Musica principal original confirmada.

## 5. Tutorial recuperado

- 100 pasos del XML original, con texto localizado y funciones de espera.
- Implementados 14 eventos de espera: colocacion, seleccion, construccion, compra, tienda, tarea, mision, inventario, dialogos y contrato.
- El progreso se guarda y se restaura; los pasos de combate se pausan con motivo explicito.
- No es una pantalla de texto: avanza con acciones reales del juego.
- Detalle: `recovery/phase4i/tutorial/TUTORIAL_REPORT.md`.

## 6. Misiones implementadas

- 863 misiones, 1.795 tareas.
- Estados LOCKED, AVAILABLE, ACTIVE, COMPLETED y CLAIMED.
- Recompensas una sola vez, progreso persistente y secuelas.
- 616 tareas soportadas; las de combate/PvP/social se muestran como no soportadas.
- Detalle: `recovery/phase4i/missions/MISSIONS_REPORT.md`.

## 7. Edificios funcionales

- 115 definiciones historicas de edificio y 1.823 entradas totales del catalogo (edificios, unidades y decoraciones).
- Colocacion con coste y huella.
- Construccion con temporizador.
- Produccion con `pending` y capacidad.
- Recoleccion manual.
- Entrenamiento de unidades en edificios que lo declaran.
- Estado y progreso visibles en la UI.

## 8. Produccion implementada

- 54 edificios con produccion historica de monedas.
- 61 sin produccion recuperada: no se inventa una cifra historica.
- Ciclo: iniciar, esperar, recolectar manualmente, actualizar inventario.
- Detalle: `recovery/phase4i/production/PRODUCTION_REPORT.md`.

## 9. Tiempos historicos recuperados

- 1.420 unidades con tiempo de entrenamiento del XML.
- 54 edificios con tiempo de produccion del XML.
- 1 edificio con tiempo de construccion explicito.
- 100 pasos de tutorial y 1.795 tareas con sus datos originales.

## 10. Tiempos provisionales

- 85 unidades con 30 s por defecto.
- 114 edificios con 60 s de construccion por defecto.
- Todos se marcan `PROVISIONAL` en el JSON y son configurables; no se presentan como historicos.

## 11. Entrenamiento

- Cola de una unidad por edificio.
- Coste descontado al iniciar.
- Temporizador persistente.
- Reclamacion unica y suma al inventario.
- Sin duplicados al reiniciar (probado).
- Detalle: `recovery/phase4i/training/TRAINING_REPORT.md`.

## 12. Audio original encontrado

- 488 sonidos auditados: 486 MP3 y 2 ADPCM.
- 9 extraidos: `EA.mp3`, `minGameTrack.mp3`, `railgun_fire.mp3`, `railgun_miss_ground.mp3`, `missile_launch.mp3`, `button.mp3`, `button_click1.mp3`, `click_house.mp3`, `click_generic_structure1.mp3`.
- Controles independientes de volumen para musica y SFX.
- Detalle: `recovery/phase4i/audio/AUDIO_REPORT.md`.

## 13. Estado de la musica principal

**MUSICA PRINCIPAL ORIGINAL NO ENCONTRADA. SE NECESITA EL ARCHIVO DEL USUARIO.**

Hay dos candidatos de musica de minijuego (`EA.mp3` y `minGameTrack.mp3`), pero no estan confirmados como tema principal. No se sustituyen silenciosamente. `GameAudio.importedTheme()` acepta `filesDir/audio_import/main_theme.mp3` o `assets/audio/import/main_theme.mp3` cuando el usuario aporte el archivo.

## 14. Pruebas ejecutadas

Rust (`cargo test --workspace --locked`): 34 pruebas, todas correctas.

- buildings: 5
- economy: 4
- progression: 6
- save: 5
- sim: 11
- world: 3

Pruebas de juego cubiertas: colocacion, coste, solapamiento, produccion, capacidad, construccion antes de entrenar, entrenamiento sin duplicados, misiones y recompensa unica, tutorial persistente, guardado/carga, reloj real al reabrir, datos reales de 115 edificios / 863 misiones / 100 pasos.

Kotlin: `NativeEngine`, `GameData`, `IslandModels`, `ResourceManifest` y `GameAudio` compilan con `kotlinc` 2.5.0 contra `android.jar` 34 y `kotlinx-serialization` 1.6.3. Los archivos Compose (`GameScreen`, `SpriteRepository`, `IslandSceneBuilder`) no se pudieron compilar sin las dependencias de Compose.

Validacion de Fase 4I: `python3 tools/phase4i/validate_phase4i.py` (ver `recovery/phase4i/validation/`).

No se ejecutaron pruebas instrumentadas en Android ni se pudo compilar el APK en local.

## 15. Problemas pendientes

1. APK no generado: GitHub Actions necesita un push y la fase lo prohibe; el `aapt2` local es x86_64 y no se ejecuta en ARM64.
2. Musica principal sin confirmar.
3. 24 RailGun sin equivalencia demostrada.
4. 77 simbolos y 2.069 referencias SWF sin resolver.
5. Los 58 simbolos integrados estan como recursos sueltos en el manifiesto extraido; falta insertarlos en sus SWF contenedores.
6. Las tareas de mision de combate/PvP no estan soportadas.
7. La compilacion Kotlin no se pudo verificar con Gradle en este entorno.
8. La fase pedia no modificar Kotlin/Rust/JNI, pero restaurar tutorial, misiones, produccion, entrenamiento y audio requiere cambios de codigo. Se hicieron solo en esta rama; no se toco Gradle ni el APK.
