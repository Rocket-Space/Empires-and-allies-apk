# Recursos históricos encontrados (Fases 4F-4H)

Este directorio es un índice, no una copia. Los archivos están en las colecciones enlazadas para no duplicar bytes.

| Fase | Colección | Archivos | Tamaño | Manifiesto | Verificación |
| --- | --- | ---: | ---: | --- | --- |
| 4F | `recovery/cdn/` | 61 | 22 MB | `recovery/cdn/manifest.json` | `recovery/cdn/SHA256SUMS` |
| 4G | `recovery/phase4g/` | 321 | 29 MB | `recovery/phase4g/PHASE4G_FINAL_REPORT.md` | `recovery/phase4g/SHA256SUMS` |
| 4H | `recovery/phase4h/` | 69 | 11 MB | `recovery/phase4h/PHASE4H_FINAL_REPORT.md` | `recovery/phase4h/SHA256SUMS` |

## Qué se encontró

- **34 archivos originales del CDN** en 4F: 3 SWF, 12 XML de settings y 19 PNG.
- **10 revisiones ZGame independientes** en 4G, verificadas por SHA-256 y MD5.
- **37 PNG** de armas/vehículos recuperados de Wayback en 4H, verificados con `MD5(contenido) == hash de la URL`.
- **147 imágenes de símbolo** extraídas de 3 SWF, con sus hashes y dimensiones.
- **0 bibliotecas externas nuevas**: las 69 SWF descargadas de `KNDJK/EAA` eran duplicados exactos de archivos locales.

## Qué NO se encontró

- `Weapon_FX_01.swf`, `Plant_Weapon_FX.swf`, `Units_Moon_*`, `Units_Sea_03.swf` ni las `Seasons_*` de 2012-2013.
- Ningún `EXACT_MATCH` de los 24 FX RailGun: los 24 siguen siendo candidatos estructurales.
- Ninguna solución para los 77 símbolos pendientes ni para las 2.069 referencias SWF ausentes.

## Verificación

```bash
cd recovery/cdn && sha256sum -c SHA256SUMS
cd ../phase4g && sha256sum -c SHA256SUMS
cd ../phase4h && sha256sum -c SHA256SUMS
python3 tools/phase4g/validate_phase4g.py
python3 tools/phase4h/validate_phase4h.py
```

Nada de esto se ha integrado en el APK.

## Procedencia

- Fase 4F: commit `aacbc315f10fa60c9a54395629a0a5f9aa635e3e`
- Fase 4G: commit `871c9462063907fbe3bd49c2dbef7b49831e2957`
- Fase 4H: commit `00d429621064454c1a73a9d5daa780b0266411c1`
