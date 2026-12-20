# Fase 4J - Informe de compilacion Android

## Entorno local

- Termux ARM64 en Android.
- El `aapt2` del Android SDK local es un ELF x86_64: no se puede ejecutar en ARM64.
- Termux tiene un `aapt2` nativo ARM64 (2.20-android-16.0.0_r4), pero la compilacion local completa de Gradle no se termino; se cambio a CI por indicacion del usuario.
- No se intento ejecutar ningun binario x86_64 incompatible bajo emulacion.

## CI realizada

| Dato | Valor |
| --- | --- |
| Repositorio | `Rocket-Space/Empires-and-allies-apk` |
| Rama | `phase4/android-playable-validation` |
| Commit validado | `4543a0b` |
| Workflow | `.github/workflows/android-arm64-r8.yml` |
| Run ID | `50688556163` |
| Resultado | exito |
| Duracion | 3m59s |
| JDK | 17 (Temurin) |
| Android SDK | platform 34, build-tools 34 y 35 |
| NDK | 26.1.10909125 |
| Rust target | `aarch64-linux-android` |

Pasos correctos: checkout, JDK, SDK/NDK, Rust, `cargo test --workspace --locked`, build ARM64, verificacion de alineacion de 16 KB, Gradle, `:app:assembleRelease`, validacion del APK, `:app:testReleaseUnitTest`, SHA-256 y subida del artifact.

## APK generado

| Dato | Valor |
| --- | --- |
| Artifact | `app-arm64-v8a-release` |
| Nombre | `app-release.apk` |
| Tamano | 20.799.234 bytes (19,8 MB) |
| SHA-256 | `262a8f30d894a305e556184803e91d4284dc578e0d84dd2568cf503d7efbd132` |
| Entradas ZIP | 685 |
| JNI | `lib/arm64-v8a/libempires_ffi.so` presente |
| Paginas 16 KB | verificado con `llvm-readelf` (LOAD 0x4000) y `zipalign -P 16` |

Descargado en:

`/storage/emulated/0/Empires and allies/apks/phase4j-classic-bar/app-release.apk`

No se genera AAB.

## Compatibilidad de ABI

La configuracion del proyecto solo declara `arm64-v8a`. El APK es "universal" dentro del unico ABI soportado; no incluye armeabi-v7a, x86 ni x86_64.

## Instalacion en el dispositivo

Se intento instalar con permisos de shell mediante Shizuku (`rish`), copiando el APK a `/data/local/tmp`:

`pm install --user 0 -r /data/local/tmp/empires-4j.apk`

Resultado:

`INSTALL_FAILED_UPDATE_INCOMPATIBLE: Existing package org.raisetheempires.nativeport signatures do not match newer version`

Ya existe `org.raisetheempires.nativeport` instalado en el dispositivo con otra firma. No se desinstalo porque eso borraria los datos de la app existente. Para instalar este APK hace falta:

1. Autorizacion del usuario para desinstalar la version actual, asumiendo la perdida de sus datos, o
2. Firmar el APK con la clave de la version instalada.

No se ejecutaron pruebas instrumentadas Android por este motivo.

## Workflow preparado

El workflow ya soporta:

- `workflow_dispatch`.
- Compilacion Rust ARM64 con `max-page-size=16384`.
- Verificacion de alineacion ELF de 16 KB.
- Build release con R8.
- Verificacion de que el APK contiene la biblioteca JNI.
- Verificacion de alineacion ZIP de 16 KB con zipalign 35.
- Pruebas unitarias Kotlin.
- SHA-256 y artifact del APK.

Para volver a ejecutarlo:

`gh workflow run android-arm64-r8.yml --ref phase4/android-playable-validation`
