# Fase 4J - Informe final

Fecha: 2026-12-20. Rama: `phase4/android-playable-validation`. Base: `9d3806dc50e13dc886495d4dabb1dfa64bb580d5`.

No se modifica `master`. La rama se subio solo para ejecutar CI, a peticion del usuario, y se mantiene separada.

## 1. Resumen ejecutivo

- El APK Android arm64-v8a se compilo realmente en GitHub Actions: run `50688556163`, exito en 3m59s.
- APK: `app-release.apk`, 20.799.234 bytes, SHA-256 `262a8f30d894a305e556184803e91d4284dc578e0d84dd2568cf503d7efbd132`.
- El APK contiene `lib/arm64-v8a/libempires_ffi.so` y cumple la alineacion de 16 KB (ELF y ZIP).
- Las pruebas Rust (38) y las pruebas unitarias Kotlin pasan.
- El tutorial original avanza con datos reales hasta la primera pausa; los pasos de combate siguen sin implementarse.
- Las misiones soportadas suben de 616 a 983 tareas al anadir objetivos por estado.
- El sistema de mejoras de edificios funciona con 4 niveles por edificio; al no haber datos historicos, costes y tiempos se marcan PROVISIONAL.
- La interfaz usa la barra superior original de PlayerStats, la barra contextual, el boton de misiones y el marco original de dialogo de Scarlett. Se eliminaron Guardar/Cargar/+30 s.
- El APK no se pudo instalar en el dispositivo porque la app existente tiene otra firma. No se desinstalo para no borrar datos.
- RailGun: 24 candidatos estructurales, 0 recuperados. 77 simbolos y 2.069 referencias siguen pendientes.

## 2. Archivos modificados

Rust y datos:

- `native/crates/buildings/src/lib.rs`
- `native/crates/progression/src/missions.rs`
- `native/crates/progression/src/tutorial.rs`
- `native/crates/progression/src/lib.rs`
- `native/crates/sim/src/lib.rs`
- `native/crates/ffi/src/lib.rs`
- `android-native/app/src/main/assets/game-data/buildings.json`

Kotlin:

- `android-native/app/src/main/java/org/raisetheempires/nativeport/engine/NativeEngine.kt`
- `android-native/app/src/main/java/org/raisetheempires/nativeport/ui/GameScreen.kt`
- `android-native/app/src/test/java/org/raisetheempires/nativeport/data/IslandMergeTest.kt`

CI y herramientas:

- `.github/workflows/android-arm64-r8.yml`
- `tools/phase4i/build_gameplay_data.py`
- `tools/phase4i/build_resource_coverage.py`
- `recovery/phase4i/resource_coverage.json`
- `recovery/phase4i/RESOURCE_COVERAGE.md`

## 3. Sistemas implementados

- Objetivos de mision por estado: `inventoryCount`, `countPlaced`, `countState` y `countPlacements`.
- Reconciliacion de misiones tras cada comando del motor.
- Desbloqueo por arbol de misiones completado.
- Mejora de edificios con datos por nivel (`UpgradeLevel`), coste y tiempo.
- Comando JNI `nativeUpgrade` y boton Mejorar en la interfaz.
- Entrenamiento real: las unidades del catalogo se asocian a su edificio entrenador con coste y tiempo historico.
- Curva de 85 niveles de experiencia aplicada a las recompensas XP.
- Tutorial con orden de eventos corregido: compra, colocacion cliente y colocacion servidor.
- Workflow CI con validacion JNI, alineacion de 16 KB y zipalign 35.
- Barra contextual con iconos originales extraidos: Construir, Tienda, Misiones, Recolectar y Mejorar.
- Boton de Misiones con contador; el panel de misiones permanece oculto hasta pulsarlo.
- Dialogos del tutorial con retrato original de Scarlett y flecha de objetivo.
- Niveles de mejora 2 a 5 para los 115 edificios historicos, marcados `PROVISIONAL` cuando no hay dato historico.

## 4. Sistemas corregidos

- El evento `store_click` del tutorial no coincidia con `store_opened`; se corrigio el nombre.
- El orden de eventos de colocacion hacia que el tutorial saltara el paso `object_placed_client`; ahora el orden es compra, cliente, servidor.
- `WorldObject` cambio de posicion de campos y rompia `IslandMergeTest`; se usan argumentos nombrados.
- `zipalign` de build-tools 34 no soporta `-P 16`; se usa 35.
- El catalogo del motor habia perdido 1.708 entradas al regenerar buildings; se fusiono con el catalogo anterior y se conservan 1.823 entradas.
- El parser de misiones ahora reconoce objetivos de estado ademas de eventos.
- Se elimino la barra de desarrollo Guardar/Cargar/+30 s: el guardado es automatico cada 10 s y al cerrar.
- Las misiones ya no flotan sobre el mapa; se abren desde su boton.
- El tutorial se presenta como dialogo guiado de Scarlett, no como una tarjeta tecnica.

## 5. Pruebas ejecutadas

Rust (`cargo test --workspace --locked`): 38 pruebas, todas correctas.

- buildings: 6
- economy: 4
- progression: 7
- save: 5
- sim: 13
- world: 3

Prueba destacada: `real_tutorial_flow_reaches_first_pause`, que carga los datos reales (115 edificios historicos, 863 misiones, 100 pasos), coloca Barracks 01, espera la construccion, completa Q0516, entrena una unidad y llega a la primera pausa del tutorial.

Kotlin: `gradle :app:testReleaseUnitTest` ejecutado en CI, correcto.

Validador de recursos de Fase 4I: 649 comprobaciones correctas.

CI: run `50688556163`, workflow `android-arm64-r8.yml`, conclusion success.

## 6. Resultados reales

| Resultado | Estado |
| --- | --- |
| APK arm64-v8a generado | Si, en CI |
| JNI dentro del APK | Verificado |
| Paginas de 16 KB | Verificado con `llvm-readelf` y `zipalign -P 16` |
| Tutorial con datos reales | Avanza hasta la primera pausa |
| Misiones iniciales | Motor con eventos y estados |
| Construccion y produccion | Con temporizadores persistentes |
| Entrenamiento | Con coste, tiempo y reclamacion unica |
| Guardado | Migracion v1 a v2 y persistencia |
| Instalacion en dispositivo | Fallida por firma incompatible |

## 7. Datos historicos y provisionales

| Dato | Historico | Provisional |
| --- | ---: | ---: |
| Tiempo de construccion de edificios | 1 | 114 |
| Produccion de edificios | 54 recuperada | 61 sin recuperar |
| Tiempo de entrenamiento | 1.420 unidades | 85 unidades |
| Niveles de experiencia | 85 | 0 |
| Misiones y tareas | 863 / 1.795 | 0 |
| Pasos de tutorial | 100 | 0 |
| Mejoras de edificios | 0 historicas | 460 provisionales |

Los tiempos provisionales (60 s de construccion, 30 s de entrenamiento) son configurables y estan etiquetados como `PROVISIONAL`.

## 8. Recursos originales integrados

- 58 simbolos en el manifiesto extraido: 37 iconos de armas/vehiculos, 19 iconos exactos y 2 animaciones de `Units_Sea`.
- 27 iconos de UI, recursos y retratos de Scarlett extraidos de SWF originales.
- Manifiesto central: 652 entradas (360 ORIGINAL, 129 RECOVERED, 163 PLACEHOLDER).
- 9 audios originales: `EA.mp3`, `minGameTrack.mp3`, `railgun_fire.mp3`, `railgun_miss_ground.mp3`, `missile_launch.mp3`, `button.mp3`, `button_click1.mp3`, `click_house.mp3`, `click_generic_structure1.mp3`.
- 10 revisiones ZGame independientes como corpus historico.
- 3 SWF y 12 XML del CDN historico.

## 9. Recursos pendientes

- 24 FX RailGun sin equivalencia.
- 77 simbolos sin resolver.
- 2.069 referencias SWF sin biblioteca.
- `Weapon_FX_01.swf` y `Plant_Weapon_FX.swf`.
- Musica principal original.
- 812 tareas de mision sin soporte.
- Pruebas instrumentadas Android.

## 10. Problemas encontrados

- No se puede instalar el APK sobre la app existente por firma distinta; desinstalar borraria datos.
- No hay tiempos historicos de construccion de la mayoria de edificios en `gameSettings.xml`; solo Parliament tiene datos explicitos de reconstruccion.
- No hay datos historicos de mejora: los 460 niveles se generan con una curva provisional documentada.
- El tutorial depende de sistemas de combate y PvP que no existen en el port; se pausa antes de ellos.
- La compilacion local completa con Gradle no se termino por lentitud; CI resolvio el APK real.

## 11. Limitaciones

- Las pruebas Android instrumentadas no se ejecutaron porque el APK no se pudo instalar.
- La comprobacion visual del APK en pantalla queda pendiente.
- La musica principal no esta confirmada.
- El grafo de dependencias sigue teniendo aristas inferidas.
- Las equivalencias RailGun no se declaran sin evidencia.

## 12. Estado de compilacion Android

| Dato | Valor |
| --- | --- |
| Compilado por Gradle | Si, en CI |
| Workflow | `android-arm64-r8.yml` |
| Run | `50688556163` |
| Resultado | success |
| APK | `app-release.apk` |
| Tamano | 20.799.234 bytes |
| SHA-256 | `262a8f30d894a305e556184803e91d4284dc578e0d84dd2568cf503d7efbd132` |
| ABI | arm64-v8a |
| JNI | presente |
| 16 KB | verificado |
| Instalado en dispositivo | No |

Ruta local del artifact:

`/data/data/com.termux/files/home/downloads/apks/phase4j-classic-bar/app-release.apk`

## 13. Recomendaciones para Fase 4K

1. Instalar el APK en un dispositivo o emulador limpio, o firmar con la clave de la app existente.
2. Ejecutar pruebas instrumentadas de tutorial, guardado, temporizadores y audio.
3. Implementar las tareas de mision restantes que dependan de sistemas existentes.
4. Obtener `Weapon_FX_01.swf` y `Plant_Weapon_FX.swf`.
5. Conseguir la musica principal original del usuario.
6. Completar la busqueda de tiempos historicos de construccion y mejora.

## 14. Recursos aptos para integracion

| Clase | Elementos |
| --- | --- |
| Integracion directa | 6: placeholders, SFX, misiones/tutorial, 58 simbolos recuperados, barra contextual y dialogos de Scarlett |
| Adaptacion necesaria | 3: iconos en contenedores SWF, 2 simbolos de Units_Sea y niveles de mejora |
| Solo referencia historica | 3: Miniseries011, variante Seasons_April y 10 ZGame |
| No compatible | 3: reemplazar bibliotecas completas o usar un ZGame antiguo como cliente |
| Pendiente de verificacion | 4: 24 RailGun, 77 simbolos, 2.069 referencias y RedTitanRailgunArm_01_90.png |

El detalle esta en `recovery/phase4i/integration/integration_proposal.json`.
