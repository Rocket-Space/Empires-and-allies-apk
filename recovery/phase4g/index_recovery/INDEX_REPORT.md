# Fase 4G - Recuperacion de indices historicos

XML escaneados: 67. Lineas `hash:ruta`: 116270. Hashes unicos: 7911. Rutas logicas unicas: 7771.

Fuentes: XML locales de `assets/` y `mods/`, mas los XML del clon de `empires-revision-history` (commit `65e3255157d9b24040c1af5f216d05ce994f8890`).

## Cobertura de las URL hasheadas de Wayback

- URL hasheadas indexadas: 1591.
- Con nombre logico en el indice combinado: 1580.
- Sin nombre logico: 11.

## SWF recuperados en Fase 4F

| MD5 | Nombre logico en el indice |
| --- | --- |
| `586c2e8bb0c04ffbe9ffa00c94396075` | assets/game/units/Units_Sea.swf |
| `416f66daae6dffda502ece1e186e9682` | no documentado |
| `d8353e1698de6696f9f4baa6a08c2fd9` | no documentado |

## Lo que no existe

- No hay indice publico que relacione los nombres de bibliotecas externas ausentes con hashes, salvo las entradas parciales de los XML.
- No hay capturas Wayback de `Weapon_FX_01.swf`, `Plant_Weapon_FX.swf`, `Units_Moon_*`, `Units_Sea_03.swf` ni `Seasons_*` de 2012-2013.
- No hay capturas de `ZGame*.swf` en los hosts `zgncdn.com`.
- El CDN ya no responde y no se repiten consultas NXDOMAIN.

## Indice de los 3 SWF del CDN

Solo `586c2e8b` aparece en el indice combinado, como `assets/game/units/Units_Sea.swf` en las revisiones 28396 y 28513. Los otros dos no aparecen en ningun XML.
