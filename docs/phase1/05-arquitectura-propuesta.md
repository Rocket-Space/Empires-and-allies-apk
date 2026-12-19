# Arquitectura nativa propuesta

Fase: propuesta de Fase 1. La decisión de renderizado se cerrará en Fase 2 con un benchmark reproducible.

## 1. Principios y restricciones

- APK Android nativo ARM64, sin navegador, sin Flash, sin Ruffle, sin WebView como motor y sin envoltorio del cliente antiguo.
- Los SWF se procesan solo en tiempo de compilación, como fuente de recursos y datos. El APK no contiene un reproductor SWF.
- Modo local obligatorio: sin servicios externos para jugar. Red solo opcional para importar/exportar.
- Guardado persistente en SQLite.
- Orientación horizontal, controles táctiles, arranque desde el launcher.
- Cada fase compilable. Nada se marca terminado sin pruebas.

## 2. Vista de capas

```mermaid
graph TB
    subgraph Android
        A[Kotlin: Activity, Compose, input, lifecycle]
        B[SurfaceView / ANativeWindow]
    end
    subgraph Rust
        C[ffi: API tipada]
        D[sim: mundo, economía, misiones, combate]
        E[render: batcher isométrico]
        F[save: SQLite]
    end
    subgraph Build-time
        G[Extracción SWF]
        H[Conversión de datos]
        I[Importador de guardados]
    end
    A --> C
    C --> D
    C --> F
    D --> E
    B --> E
    G --> H
    H --> D
    I --> F
```

Responsabilidades:

| Capa | Responsabilidad | No debe hacer |
| --- | --- | --- |
| Kotlin | Ciclo de vida Android, permisos, entrada táctil, Compose para menús/HUD, navegación de pantallas, accesibilidad | Simular reglas de juego |
| Rust `sim` | Estado del mundo, entidades, economía, producción, misiones, combate, RNG determinista | Tocar Android ni dibujar |
| Rust `render` | Culling, orden isométrico, lotes de sprites, animación, cámara | Decidir reglas |
| Rust `save` | Esquema SQLite, migraciones, transacciones, backups | Ejecutar pickle |
| Rust `ffi` | Frontera estrecha y tipada entre Kotlin y Rust | Exponer structs internos sin necesidad |
| Herramientas | Extraer y convertir recursos, validar datos, importar guardados | Modificar los originales |

## 3. Estructura de repositorio propuesta

```text
android-native/
  app/src/main/java/org/raisetheempires/nativeport/
  app/src/main/jniLibs/arm64-v8a/
native/
  Cargo.toml
  crates/sim/
  crates/render/
  crates/save/
  crates/ffi/
tools/
  extract/
  convert/
  save_import/
docs/
```

Regla de dependencias: `ffi -> sim, save, render`; `sim -> save` solo mediante rasgos de persistencia; `render` no depende de `sim` más allá de snapshots inmutables. `save` no depende de `render`. Las herramientas no forman parte del APK.

## 4. Frontera Kotlin-Rust

Opciones:

| Opción | Ventaja | Inconveniente |
| --- | --- | --- |
| JNI manual | Control total, sin dependencias | Código repetitivo y propenso a errores |
| `jni` crate | Menos boilerplate que JNI manual | Sigue exigiendo firmas manuales |
| UniFFI | Bindings Kotlin tipados, buen testing | Más configuración de build y versión |
| Protocolo serializado | Frontera mínima, fácil de versionar | Menos tipado en tiempo de compilación |

Recomendación: UniFFI para la API de alto nivel (`load`, `tick`, `command`, `snapshot`, `save`, `exportDiagnostics`) y un canal de eventos por callback. Si UniFFI resulta problemático en Termux/CI, alternativa con `jni` y un contrato `Command`/`Event` serializado con `serde` + `bincode`.

Operaciones mínimas:

- `newGame(seed, islandId, options) -> Session`
- `loadSave(slotId) -> Session`
- `apply(command) -> Events`
- `tick(deltaMs) -> Events`
- `snapshot() -> RenderSnapshot`
- `save(slotId)`
- `importLegacy(json) -> ImportReport`
- `exportDiagnostics() -> String`

## 5. Renderizado 2D

### 5.1 Requisitos medibles

- Mapa 200x200 (40.000 tiles) con decoración, edificios, unidades y efectos.
- Zoom de 0,5x a 2x, desplazamiento libre y rotación no requerida.
- Animaciones por spritesheet a 30/60 fps.
- Orden isométrico correcto (profundidad por fila, altura y capa).
- Uso en pantalla táctil de gama media, ARM64, 1080p.

### 5.2 Opciones

| Criterio | Canvas de Android/Compose | Renderizador Rust |
| --- | --- | --- |
| Integración | Nativa en Kotlin, sencilla | Requiere ANativeWindow, GLES/wgpu y FFI |
| Iteración del mundo | Pan/zoom y drawBitmap directos | Batcher y cámara propios |
| Coste por sprite | Depende de hardware acceleration y del número de draw calls | Lotes grandes con un solo VBO/VAO |
| Threading | Limitado por UI thread si no se usa Surface | Hilo de render independiente |
| Memoria | Bitmaps gestionados por Android | Control fino de texturas y buffers |
| Depuración | Excelente con herramientas Android | Más compleja, pero testeable en host |
| APK | Menor | Mayor (wgpu/GLES y shaders) |
| Riesgo | Jank al crecer el número de sprites | Complejidad de build Android en CI |

### 5.3 Recomendación preliminar

- Menús, HUD, tooltips y diálogos: Compose.
- Mundo: empezar con Canvas sobre `SurfaceView` para el MVP, medir, y migrar a Rust si el benchmark de Fase 2 lo justifica. El objetivo del proyecto es un motor propio, no un requisito de lenguaje en el render.
- Si el benchmark muestra que Canvas mantiene 60 fps con 5.000 sprites visibles y 2x zoom, no se justifica el coste de un renderer Rust para el MVP. Si cae por debajo de 30 fps o hay jank p95 alto, se implementa el batcher Rust con OpenGL ES 3.0.

### 5.4 Benchmark de Fase 2

Escena única y reproducible:

- Mapa 200x200 con tileset real extraído.
- 5.000 sprites estáticos + 1.000 animados de 4 frames.
- Cámara en paneo continuo y zoom 0,5x/1x/2x.
- Duración 60 s por configuración, 3 repeticiones.
- Dispositivo de referencia físico ARM64 de gama media y emulador como control.
- Métricas: frame time p50/p95/p99, FPS medio, jank, draw calls, tiempo de CPU, memoria GPU y RSS, consumo energético aproximado, tamaño de APK.
- Criterio de aceptación: p95 <= 16,7 ms (60 fps) o p95 <= 33,3 ms (30 fps) con 5.000 sprites a 1080p. Se documenta el umbral elegido.
- Se publican el escenario, los datos y los resultados en `docs/phase2/`.

## 6. Coordenadas isométricas y cámara

- Tamaño de tile configurable (`tileW`, `tileH`) leído del tileset.
- Proyección:
  - `screenX = (x - y) * tileW / 2`
  - `screenY = (x + y) * tileH / 2 - z * heightStep`
- Inversa para tocar una celda:
  - `x = (screenX / (tileW/2) + screenY / (tileH/2)) / 2`
  - `y = (screenY / (tileH/2) - screenX / (tileW/2)) / 2`
- Orden de dibujo: `(x + y, z, capa, id)` ascendente. Los objetos con la misma profundidad se desempatan por capa y luego por id estable.
- Cámara: posición en coordenadas de mundo, zoom multiplicativo con límites, paneo por arrastre y `pinch` táctil. Se aplica una matriz de vista y se recorta contra el viewport.
- Culling: quadtree por chunks de 16x16 o 32x32 tiles, con consulta del rectángulo visible. Inspirado en `QuadSpatialManager`/`QuadTreeLayoutRenderer` del cliente, reimplementados.
- Rejilla de colocación: celdas ocupadas por huella (`BuildFootprintComponent`), reglas de terreno y carreteras.

## 7. Sprites y animaciones

- Extracción: recorrer `DefineSprite` y la línea de tiempo para reconstruir cada clip con sus `PlaceObject2/3`, `ShowFrame`, `FrameLabel` y matrices.
- Horneado: cada animación se convierte en un spritesheet con frames, offset y duración.
- Metadatos por símbolo:
  - `symbol`, `swf`, `frames[]`, `labels{}`, `anchor`, `fps`, `loop`.
- Reproducción: reloj fijo por tick, interpolación no necesaria para el original (era Flash, pero se puede conservar el frame exacto), eventos de frame para sonidos y efectos.
- Los sprites de UI 9-slice usan `DefineScalingGrid`; se guardan como márgenes en metadatos.

## 8. Gestor de recursos

- Generación en build-time: `assets/generated/index.json`, páginas de atlas (`atlas-000.png`...), audio (`ogg`/`wav`), fuentes (`ttf`/bitmap), datos (`game-data/*.json` o MessagePack).
- Índice por símbolo con hash, página, rect, offset, tamaño y origen (SWF y revisión) para trazabilidad.
- Runtime:
  - Lectura desde APK con `AssetManager`.
  - Caché LRU con presupuesto de memoria por categoría (mundo, UI, unidades).
  - Carga asíncrona con prioridades (visible > cercano > resto).
  - Liberación por referencia de escena.
- Los originales no se incluyen en el APK; quedan en el repositorio y en el pipeline. Solo se empaqueta lo convertido y licenciado para el APK de preservación.

## 9. Sistema de eventos

- Rust emite eventos tipados:
  - `WorldChanged { objectId, state }`
  - `ResourceChanged { resource, delta, total }`
  - `QuestProgress { quest, task, progress }`
  - `BattleEvent { turn, actor, target, damage, kind }`
  - `UiRequest { kind, payload }`
  - `Notification { level, code }`
- Kotlin consume un flujo por callback y actualiza Compose.
- Los comandos de entrada son igualmente tipados (`PlaceBuilding`, `MoveObject`, `StartProduction`, `Harvest`, `Attack`, `UseConsumable`, `AdvanceQuest`).
- Determinismo: tick fijo de simulación (30 Hz), cola de comandos sellada por tick y RNG por semilla. Un test puede reproducir una secuencia exacta.

## 10. Guardado SQLite

Esquema propuesto (híbrido normalizado + JSON para estructuras profundas):

```sql
meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
save_slot(id INTEGER PRIMARY KEY, name TEXT, revision INTEGER, created_at INTEGER, updated_at INTEGER, player_json TEXT, checksum TEXT);
world_object(id INTEGER PRIMARY KEY, slot INTEGER, item_name TEXT, x INTEGER, y INTEGER, z INTEGER, rotation INTEGER, state INTEGER, last_updated INTEGER, reference_json TEXT);
inventory(slot INTEGER, item_code TEXT, count INTEGER, PRIMARY KEY(slot, item_code));
quest_state(slot INTEGER, quest_name TEXT, complete INTEGER, expired INTEGER, progress_json TEXT, PRIMARY KEY(slot, quest_name));
fleet(slot INTEGER, fleet_name TEXT, type TEXT, units_json TEXT, status INTEGER, PRIMARY KEY(slot, fleet_name));
battle_state(slot INTEGER, battle_json TEXT);
settings_kv(key TEXT PRIMARY KEY, value TEXT);
migrations(version INTEGER PRIMARY KEY, applied_at INTEGER);
```

Decisiones:

- `rusqlite` con SQLite embebido en Rust, WAL, transacciones y backups.
- Migraciones versionadas y reversibles cuando sea posible.
- Autoguardado cada N segundos y en `onPause`/`onStop`.
- Dos slots: activo y backup.
- Importación legacy: herramienta Python que lee el pickle con un unpickler restringido y escribe JSON; la app importa el JSON. Nunca se ejecuta pickle en el dispositivo.
- Exportación de diagnóstico en JSON legible.

## 11. Datos de juego

- Se parte de `gameSettings.xml`, `questSettings.xml` y `en_US.xml` de la revisión canónica (propuesta: 107829).
- Conversión a JSON con esquema validado (o MessagePack para reducir tamaño).
- Tablas derivadas: items, unidades, edificios, misiones, tareas, recompensas, máquinas de estado, formaciones, sonidos, episodios.
- Validaciones en build:
  - Todo `itemName` de las islas y guardados existe.
  - Toda recompensa referencia un item existente.
  - Toda tarea tiene un tipo manejado o queda marcada como no soportada.
  - Todo asset referenciado por la UI tiene entrada en el índice o fallback declarado.

## 12. Android

- `MainActivity` con `SurfaceView` para el mundo y capas Compose para HUD/menús.
- Orientación horizontal forzada (`sensorLandscape` o `landscape` según preferencia).
- Controles táctiles: tap para seleccionar, arrastre para mover cámara, pinch para zoom, long-press para detalles, botones de HUD de tamaño mínimo 48 dp.
- Back: cierra el diálogo superior; si no hay diálogo, pausa.
- Lifecycle: guardar al pausar, liberar texturas al perder foco.
- Almacenamiento: files dir de la app; sin permisos externos.
- Accesibilidad: escalado de texto y contraste en Compose.
- Sin dependencias de red obligatorias.

## 13. CI/CD

Estado actual:

- `.github/workflows/python-app.yml`: instala dependencias y ejecuta pruebas Python en push/PR.
- `.github/workflows/android-arm64-r8.yml`: construye el APK release ARM64 con R8, pero se dispara en `main` y el repositorio usa `master`.

Propuesta para Fase 6:

- Disparar en `master` y en tags.
- Job Python: tests + validación de datos.
- Job Rust: `cargo fmt --check`, `cargo clippy -D warnings`, `cargo test`, build `aarch64-linux-android` con NDK.
- Job Android: `gradle :app:assembleRelease`, firma desde secretos, verificación de APK con `apksigner` y `aapt`.
- Artefacto: APK release + informe de tamaño + resultados de pruebas.
- Caché de Gradle, Cargo y NDK.
- Benchmark de render en job separado y no bloqueante al principio, bloqueante cuando haya umbral.

## 14. Riesgos y mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
| --- | --- | --- | --- |
| Semántica AS3 no exacta | Media | Alto | Pruebas con fixtures y doble implementación Python/Rust |
| Assets ausentes | Alta | Medio | Fallback y placeholders documentados |
| Render lento en Canvas | Media | Alto | Benchmark temprano y plan de migración a Rust |
| Importación de guardados frágil | Media | Medio | Unpickler restringido, validación y migración versionada |
| Complejidad de build Rust+Android en Termux/CI | Media | Alto | Contenedor de CI reproducible, `cargo-ndk`, caché |
| Frontera Kotlin-Rust inestable | Media | Medio | API estrecha, versionada y con tests de contrato |
| Revisión canónica discutida | Alta | Medio | Configuración versionada y selección documentada |
| Tamaño de APK | Media | Medio | Atlases comprimidos, formatos de audio adecuados, R8, assets por categoría |

## 15. Decisiones que corresponden a Fase 2

- Canvas frente a Rust, con benchmark y umbral.
- UniFFI frente a JNI manual, con prueba de build en CI.
- JSON frente a MessagePack para datos.
- Un slot de guardado frente a varios.
- Alcance exacto del MVP frente a paridad completa.

Ninguna de estas decisiones se da por cerrada en este documento.
