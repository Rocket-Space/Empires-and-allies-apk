# Reglas para agentes de IA

Estas reglas se aplican a cualquier agente que trabaje en este repositorio.

## Producto y stack

- Es un port nativo de Empires & Allies para Android.
- El motor nativo se escribe en **Rust** (`native/`, crates `world`, `buildings`, `economy`, `save`, `sim`, `ffi`).
- La app Android se escribe en **Kotlin** con Jetpack Compose (`android-native/app/`).
- La frontera entre ambos es JNI (`native/crates/ffi`).
- Los datos del juego se generan con herramientas Python (`tools/`).
- No introducir otro lenguaje para el motor ni para la UI sin justificarlo en `docs/`.

## Compilación

- El objetivo es un **APK ARM64-v8a** (`arm64-v8a`, `minSdk 24`, `targetSdk 34`, `compileSdk 34`).
- La compilación se hace en **GitHub Actions**, workflow `.github/workflows/android-arm64-r8.yml`.
- El único workflow del repositorio es ese. No añadir workflows de release de Python, Windows o escritorio.
- No intentar compilar el APK en local. El entorno local es ARM64/Termux y el SDK Android x86_64 incluido no ejecuta `aapt2`.
- Para validar cambios: `git push origin master` y revisar el run con `gh run list` / `gh run view`.
- Las pruebas de Rust se ejecutan con `cargo test --workspace --locked` (directorio `native/`).
- Las pruebas de Kotlin se ejecutan con `gradle :app:testReleaseUnitTest` (directorio `android-native/`).

## Estilo de código

- **Código limpio, sin comentarios.** No escribir comentarios en Kotlin, Rust, Python, Gradle ni en ningún otro código.
- La documentación va en `docs/` o en el mensaje del commit, nunca dentro del código.
- Identificadores en inglés; documentación en español.
- Mantener el estilo y la estructura del código que ya existe.
- No dejar código muerto, imports sin usar ni variables sin usar.

## Git

- Trabajar sobre **`master`**.
- Commits pequeños, descriptivos y reversibles.
- No borrar recursos originales de `assets/`, `mods/` ni `savespack/`.
- No hacer `force push` ni reescribir historia.

## Reconstrucción

- Investigar el código AS3 descompilado antes de inventar una solución.
- No ejecutar SWF. No usar WebView ni Ruffle como motor.
- No sustituir recursos originales por placeholders sin documentarlo.
- No declarar fidelidad visual completa sin comparaciones reproducibles.
- Los recursos y datos generados deben poder reproducirse con los scripts de `tools/`.
- Mantener los identificadores originales de símbolos, tags y coordenadas.
