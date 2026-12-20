# Fase 4H - Extraccion

No se han recuperado bibliotecas SWF nuevas: las 69 del repositorio KNDJK/EAA son duplicados exactos de archivos locales y se registraron sin almacenarse dos veces.
La extraccion de las 3 bibliotecas del CDN ya existe en `recovery/phase4g/extracted/`; este manifiesto la referencia con hashes y metadatos, sin duplicar los bytes.

| Biblioteca | SWF SHA-256 (12) | Simbolos | Imagenes | Sprites | Sonidos | Fuentes |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Units_Sea.swf | `9c75904bbc38` | 107 | 214 | 0 | 0 | 0 |
| Miniseries011_Main.swf | `da150a693e59` | 6 | 0 | 40 | 0 | 0 |
| Seasons_April.swf | `95cc4cd56ece` | 40 | 80 | 0 | 0 | 0 |

PNG sueltos recuperados y verificados por MD5: 37.

Cada imagen del manifiesto incluye biblioteca de origen, SHA-256 del SWF, id de simbolo, nombre logico, formato, dimensiones, alpha, dependencias y SHA-256 del archivo extraido.
