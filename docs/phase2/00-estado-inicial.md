# Fase 2A - Estado inicial

Fecha: 2026-12-19.
Rama: `master`.
Commit base de la auditoría: `7ec933d`.
Revisión canónica de datos: `107829`.

## 1. Estado real del repositorio

- `master` está limpia y sincronizada con `origin/master`.
- La Fase 1 está publicada en `docs/phase1/`: siete documentos, 1.235 líneas.
- Solo existe una rama de trabajo (`master`) y una etiqueta remota (`nightly`).
- No hay `AGENTS.md` en el repositorio. Se han leído los MD disponibles en Fase 1.
- El árbol contiene 707,7 MB, dominados por SWF (455,65 MB) y datos de configuración.
- `android-native/` es un bootstrap mínimo: una `MainActivity`, un repositorio de isla y una pantalla Compose que lista objetos.
- No hay herramientas de extracción SWF propias en el repositorio. Lo único reutilizable del servidor para datos es `mod_engine.py` (XML diff/JSON patch) y las funciones de `game_settings.py`, que no extraen SWF.
- El cliente AS3 descompilado no se versiona en el repositorio; se regenera con FFDec cuando hace falta. La evidencia de Fase 1 está en los documentos y en los SWF originales.

Checksums de la revisión canónica usada en la auditoría:

```text
5fb68410d5bb4998915d68861be72d8061667661eff28215ff060322f99e1115  mods/gameRevision_107829_settings/assets/29oct2012/gameSettings.xml
e5872214f76b8e9c34d327a732c9aa6bd5b8933da96f53e414846ede4ced8d8d  mods/gameRevision_107829_settings/assets/29oct2012/questSettings.xml
e5624090c3b3c547222068e299b45c50bb7934d1a6d9dcff6d5a7c431a8c2bba  mods/gameRevision_107829_settings/assets/29oct2012/en_US.xml
59bd2bf1af4f4cdd6ce642aee3e59be6267b814b4fd4e8584a4282efef3e4917  allies/initial-island.json
```

## 2. Componentes existentes y reutilizables

| Componente | Estado | Reutilización |
| --- | --- | --- |
| `docs/phase1/` | Completo | Base de alcance y evidencia |
| `assets/sol_assets_octdict/` | 177 MB de SWF | Fuente principal de recursos |
| `assets/ZGame.109338.swf` | Cliente AS3 | Referencia de comportamiento |
| `mods/gameRevision_107829_settings/` | Datos canónicos | Fuente de items, misiones y balance |
| `allies/initial-island.json` | Isla inicial | Fixture del primer mapa |
| `savespack/save.db` | Dos guardados completos | Fixtures de estado y compatibilidad |
| `empires-server.py` y módulos | Servidor parcial | Referencia de reglas y protocolo |
| `test/` | 49 pruebas Python | Fixtures de combate, misiones y estado |
| `android-native/` | Bootstrap Compose | Base de la app Android |
| `templates/` | UI web | Referencia visual secundaria |
| `redist/` | Flash y VC++ | Excluido |

## 3. Problemas encontrados

| Problema | Evidencia | Estado |
| --- | --- | --- |
| El workflow Android escuchaba `main` | `.github/workflows/android-arm64-r8.yml` | Corregido a `master` en `db0fd6c` |
| `setup-android@v3` instalaba el paquete obsoleto `tools` | Run 50473313160 | Corregido con lista explícita de paquetes |
| R8 agotaba el heap en CI | Run 50473426647, `OutOfMemoryError` | Corregido con `-Xmx2048m` en `android-native/gradle.properties` |
| El APK release no está firmado | `apksigner verify`: `DOES NOT VERIFY` | Pendiente para que sea instalable |
| No hay `gradlew` en el repositorio | `android-native/` | Pendiente de decisión: wrapper propio o Gradle de CI |
| No hay integración NDK/Rust | `android-native/app/build.gradle.kts` | Pendiente en Fase 2C |
| No hay `local.properties` | Repositorio | Correcto: no debe versionarse |
| El APK actual no contiene librerías nativas | Listado del ZIP | Esperado: aún no hay Rust |
| `aapt` local no ejecuta en ARM64 | Binario x86_64 del SDK | La verificación del APK se hará en CI |
| Memoria del entorno local limitada | 3,7 GB RAM, 8 núcleos | Las compilaciones pesadas se delegan a GitHub Actions |
| Assets ausentes | 2.069 referencias | Clasificación pendiente en Fase 2B |
| Revisiones de assets mezcladas | Familias OLDER/NEWER/UNKNOWN | Política de precedencia pendiente |
| Guardados en pickle | `save.db` | Importador restringido pendiente |
| Localización limitada | en_US y zh_CN | Aceptado y documentado |

## 4. Dependencias necesarias

Toolchain de desarrollo:

| Dependencia | Versión | Estado |
| --- | --- | --- |
| JDK | 17 en CI, 21 en local | Disponible |
| Gradle | 8.7 en CI, 8.8 en caché local | Disponible |
| Android Gradle Plugin | 8.4.2 | Declarado |
| Kotlin | 1.9.24 | Declarado |
| Compose | 1.6.8, Material3 1.2.1 | Declarado |
| Android SDK | 34 | Instalado local y en CI |
| Android NDK | 26.1.10909125 local | Pendiente en CI |
| Rust | 1.100.1 local | Disponible |
| Rust target Android | `aarch64-linux-android` | Por verificar en CI |
| Python | 3.14 | Disponible |
| FFDec | 26.6.0 | Herramienta externa de referencia |

Dependencias Rust previstas (a decidir en Fase 2C):

- `serde` y `serde_json` para datos y diagnóstico.
- `rusqlite` con SQLite embebido o `sqlx` para persistencia.
- `jni` o `uniffi` para la frontera Kotlin/Rust.
- `thiserror` para errores tipados.
- `proptest` para pruebas de propiedades.
- `glow`/`wgpu` solo si el benchmark justifica render en Rust.

## 5. Decisiones técnicas pendientes

| Decisión | Opciones | Recomendación | Cuándo |
| --- | --- | --- | --- |
| Render del mundo | Canvas Kotlin / GLES Rust / wgpu | Canvas en MVP; migrar solo con benchmark | Fase 2D |
| Frontera Kotlin-Rust | JNI manual / crate `jni` / UniFFI | Prototipo JNI mínimo; UniFFI si el build lo permite | Fase 2C |
| Persistencia | SQLite en Rust / Room en Kotlin | SQLite en Rust como fuente de verdad | Fase 2G |
| Formato de datos | JSON / MessagePack | JSON en MVP; MessagePack si el tamaño duele | Fase 2C |
| Política de assets duplicados | canónico / NEWER / OLDER / hash | Canónico octdict, luego NEWER, con tabla de overrides | Fase 2B |
| Herramienta de extracción | Parser Python propio / FFDec / mixta | Python propio para bitmaps y metadatos; FFDec como referencia para vectores y timelines complejos | Fase 2B |
| Firma del APK | Debug / keystore de release | Keystore de release en secretos de CI | Fase 2K |
| Guardado inicial | Isla inicial / partida nueva | Partida nueva con isla inicial como fixture | Fase 2I |

## 6. Pruebas iniciales de compilación

Se ejecutaron en GitHub Actions, no en el dispositivo local, por indicación del usuario.

| Run | Commit | Resultado | Causa |
| --- | --- | --- | --- |
| 50473313160 | `7ec933d` | Fallo en "Set up Android SDK" (22 s) | `sdkmanager tools`: paquete inexistente |
| 50473426647 | `db0fd6c` | Fallo en `:app:minifyReleaseWithR8` (2 m 24 s) | `OutOfMemoryError: Java heap space` |
| 50473706549 | `af9d347` | Éxito (1 m 24 s) | Build release R8 completado |

Artefacto del run verde:

- Nombre: `app-arm64-v8a-release`.
- APK: `app-release-unsigned.apk`.
- Tamaño: 687.630 bytes.
- `abiFilters`: `arm64-v8a` declarado, pero el APK no contiene `lib/*.so` todavía.
- Firma: ausente (`apksigner verify` falla).
- `minSdk`: 24; `targetSdk`: 34.
- El APK incluye `initial-island.json` y las clases Compose del bootstrap.

Limitación: `aapt` del SDK local es un binario x86_64 y no se puede ejecutar en Termux ARM64. La inspección se ha hecho con `unzip -l` y `apksigner` (Java). En CI se puede añadir `aapt dump badging` cuando el APK sea firmado.

Conclusión de compilación: la base Android compila en CI. Todavía no es instalable ni contiene el motor del juego.

## 7. Diseño técnico inicial de Fase 2B (extracción)

Objetivo: producir recursos independientes del SWF, con trazabilidad y sin tocar los originales.

Entradas:

- 873 SWF de `assets/` y `mods/`.
- `gameSettings.xml`, `questSettings.xml`, `en_US.xml` de la revisión 107829.
- `allies/*.json` y los guardados de `save.db`.

Salidas propuestas:

```text
build/generated/
  manifest/swf-index.json
  manifest/symbols.json
  manifest/catalog.json
  assets/terrain/
  assets/buildings/
  assets/units/
  assets/decorations/
  assets/ui/
  assets/fx/
  audio/sfx/
  audio/music/
  atlases/
```

Etapas:

1. Índice SWF: cabecera, versión, fps, frames, etiquetas, símbolos y hash de cada archivo.
2. Deduplicación: hash SHA-256; se conserva una copia lógica y se registran todas las rutas.
3. Resolución: cruzar referencias de settings con símbolos; aplicar precedencia canónica y tabla de overrides.
4. Extracción de bitmaps: `DefineBitsJPEG3`, `DefineBitsJPEG2`, `DefineBits`, `JPEGTables`, `DefineBitsLossless2`, `DefineBitsLossless` a PNG.
5. Extracción de formas vectoriales: solo si el bitmap no cubre el recurso; se usa rasterizado en build-time.
6. Animaciones: reconstruir `DefineSprite` y su línea de tiempo; hornear frames con duración y etiquetas.
7. Audio: `DefineSound` y streams a OGG/WAV.
8. Fuentes: `DefineFont3` a TTF o atlas de glifos.
9. Atlas: empaquetado por categoría con páginas de tamaño máximo y metadatos.
10. Catálogo: identificador original, nombre, fuente, formato, dimensiones, frames, dependencias, estados de extracción y conversión, uso en el juego.
11. Validación: contar y comparar con el índice; hashes estables; ejecución idempotente.

Criterio de precedencia propuesto:

1. `assets/sol_assets_octdict/` (diccionario canónico).
2. `assets/sol_assets_old/`.
3. `assets/sol_assets_unknown/NEWER_`.
4. `assets/sol_assets_unknown/SAME_`.
5. `assets/sol_assets_unknown/OLDER_`.
6. `assets/sol_assets_unknown/UNKNOWN_`.
7. `mods/`.

La tabla de overrides manuales tiene prioridad sobre todo lo anterior y debe documentar cada excepción.

Clasificación de los 2.069 recursos ausentes:

- **Imprescindible MVP**: referenciado por la isla inicial, tutorial, HUD básico, primeros edificios y primeras unidades.
- **Primeras expansiones**: campaña inicial y desbloqueos tempranos.
- **Contenido avanzado**: niveles altos, temporadas, unidades T8, MegaSeries.
- **Secundario**: promociones, eventos, minijuegos.
- **Desconocido**: sin referencia clara.

No se crea un sustituto automático. Primero se busca el recurso en los 873 SWF; si no está, se declara el hueco y se decide.

Herramientas:

- Python 3.14 con parser propio de etiquetas SWF.
- `Pillow` para PNG y atlas.
- FFDec 26.6.0 solo como referencia externa para formas vectoriales o timelines que el parser no cubra.
- Ninguna herramienta se empaqueta en el APK.

Pruebas de 2B:

- Idempotencia: dos ejecuciones producen los mismos hashes.
- Integridad: ningún original cambia de hash.
- Cobertura: 100% de los símbolos del catálogo tienen estado (`extraído`, `convertido`, `ausente`, `fallback`).
- Muestras doradas: un terrain, un edificio, una unidad, un icono de UI y un sonido.

## 8. Diseño técnico inicial de Fase 2C (motor)

Nombre: `empires-engine`.

Workspace propuesto:

```text
native/
  Cargo.toml
  crates/
    world/       mapa, tiles, coordenadas, huellas
    economy/     recursos, costes, producción, temporizadores
    buildings/   catálogo, estados, construcción, mejoras
    units/       unidades, flotas, formaciones
    combat/      resolución de combate
    missions/    misiones, tareas, progreso, recompensas
    save/        esquema, migraciones, serialización
    sim/         fachada de simulación, tick, comandos, eventos
    ffi/         JNI/UniFFI, handle opaco
```

Reglas de dependencia:

- `world` no depende de nadie.
- `economy`, `buildings`, `units`, `missions` dependen de `world` y de tipos compartidos.
- `combat` depende de `units` y `world`.
- `sim` compone todos los dominios.
- `save` depende de los tipos serializables de `sim`/dominios, no de `ffi`.
- `ffi` depende de `sim` y `save`, nunca al revés.
- Ningún crate de dominio depende de Android, Compose, Canvas ni Activity.

Modelo de ejecución:

- Estado determinista con semilla explícita.
- Tick fijo de simulación (30 Hz) y tiempo inyectado (`now_ms`) para poder probar.
- Entrada: `Command` tipado (`PlaceBuilding`, `Upgrade`, `StartProduction`, `Collect`, `TrainUnit`, `Attack`, `AdvanceQuest`).
- Salida: `Event` tipado (`ResourceChanged`, `BuildingStateChanged`, `ProductionCompleted`, `QuestProgress`, `BattleEvent`, `UiRequest`).
- Validación de cada comando antes de mutar el estado.
- Sin relojes del sistema dentro de la lógica: los temporizadores se calculan con marcas de tiempo del estado.

Persistencia:

- `save` define structs versionados con `serde`.
- SQLite como fuente de verdad.
- Migraciones de esquema explícitas.
- Importador legacy fuera del proceso de la app.

Frontera FFI:

- `EngineHandle` opaco.
- Llamadas por comando, no por sprite.
- Snapshots compactos bajo demanda.
- Sin pasar texturas ni listas grandes por JNI en cada frame.
- Errores tipados y serializables.

MVP de 2C:

1. `world`: rejilla 200x200, coordenadas, celdas ocupadas.
2. `economy`: 9 recursos, costes y consultas.
3. `buildings`: colocar un edificio con huella y coste.
4. `sim`: tick, comandos, eventos, determinismo.
5. `save`: serializar y restaurar el estado mínimo.

No se implementan unidades, combate ni misiones hasta que esta base tenga pruebas.

Pruebas de 2C:

- Unitarias por crate.
- Integración de una secuencia `place -> pay -> save -> load -> verify`.
- Determinismo: dos ejecuciones con la misma semilla y comandos producen el mismo estado.
- Propiedades: nunca recursos negativos; nunca dos edificios en la misma celda; restaurar preserva el hash del estado.
- `cargo fmt --check`, `cargo clippy -D warnings`, `cargo test`.

## 9. Siguiente etapa

Fase 2B:

1. Implementar `tools/extract/swf_index.py` sobre el parser validado en Fase 1.
2. Generar el catálogo y clasificar los recursos ausentes.
3. Escribir `docs/phase2/01-recursos-mvp.md` y `docs/phase2/02-assets-ausentes.md`.

Fase 2C:

1. Crear el workspace `native/` con los crates vacíos y sus pruebas de humo.
2. Implementar `world` y `economy` mínimos.
3. Integrar el primer comando de construcción con guardado.

Ninguna casilla de los criterios de aceptación de Fase 2 se marca completada todavía.
