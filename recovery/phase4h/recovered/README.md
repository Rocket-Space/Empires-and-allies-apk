# Recuperado en Fase 4H

## Bibliotecas SWF

Se descargaron 69 SWF del repositorio publico `KNDJK/EAA` (commit `200ab8a66bbf5dd3a932faea97f3fd3d6606098e`). Los 69 resultaron ser **duplicados exactos** de archivos ya presentes en `assets/` o `mods/`: mismo SHA-256 byte a byte. Se registraron en `recovery_manifest.json` con su hash y destino local, pero no se almacenaron dos veces.

Resultado: **0 bibliotecas SWF nuevas**.

El arbol del repositorio se conserva como evidencia en `../catalog/kndjk-eaa-tree.json`. La comparacion completa esta en `recovered_comparison.json`.

## Imagenes sueltas

Si se almacenaron 37 PNG recuperados de capturas Wayback del CDN. Cada uno cumple `MD5(contenido) == hash de la URL`. Estan en `images/` y su nombre logico procede del indice combinado `hash:ruta`.

- 36 son iconos de armas, misiles, torretas, impactos o vehiculos.
- 1 es `RedTitanRailgunArm_01_96.png`.
- Ninguno coincide por nombre con los 610 simbolos ausentes; son recursos historicos adicionales.
- `RedTitanRailgunArm_01_90.png` (`deb888dd...`) no tiene captura Wayback ni copia local.

## Fuentes

- `https://github.com/KNDJK/EAA`
- Wayback Machine, capturas de `empire-zc.static.zgncdn.com` y `empire.static.zgncdn.com`
