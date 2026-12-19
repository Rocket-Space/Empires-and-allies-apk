# Inventario técnico de recursos

Método: recorrido recursivo del árbol de trabajo, lectura de cabeceras y etiquetas SWF con un parser propio, descompilación ActionScript con JPEXS FFDec 26.6.0 en modo consola y análisis de los XML/JSON con ElementTree.

## 1. Totales del repositorio

| Métrica | Valor |
| --- | --- |
| Archivos (sin `.git`) | 1.278 |
| Tamaño en disco | 707,7 MB (742.104.165 bytes) |
| SWF | 873 archivos, 455,65 MB |
| SWF únicos por SHA-256 | 729 |
| SWF duplicados exactos | 144 |
| Nombres de SWF distintos | 789 |

Distribución por directorio:

| Ruta | Tamaño | Papel |
| --- | --- | --- |
| `assets/` | 506,9 MB | Assets y configuración del cliente |
| `mods/` | 66,8 MB | Revisiones de settings y SWF antiguos |
| `templates/` | 52,4 MB | UI web del servidor comunitario (HTML/CSS/JS e imágenes) |
| `redist/` | 47,2 MB | Flash Player y redistribuibles de Visual C++ (no se usarán) |
| `savespack/` | 16,7 MB | `save.db` con sesiones guardadas |
| JSON raíz convertidos | 16,3 MB | `gamesettings-converted.json`, `questsettings-converted.json` |
| `allies/` | 0,8 MB | Islas de aliados en JSON |
| `test/` | 0,3 MB | Pruebas del servidor |
| `android-native/` | 0,1 MB | Bootstrap Android Kotlin + Compose |

Desglose de `assets/`:

| Ruta | Tamaño | Contenido |
| --- | --- | --- |
| `sol_assets_unknown/` | 263 MB | SWF sueltos y variantes OLDER/NEWER/SAME, muchos duplicados |
| `sol_assets_octdict/` | 177 MB | Diccionario de assets de octubre de 2012, jerarquía de juego |
| `29oct2012/` | 31 MB | `gameSettings.xml`, `questSettings.xml`, `en_US.xml` |
| `sol_assets_old/` | 18 MB | Versión antigua del diccionario |
| `32995/` | 5,8 MB | Revisión temprana de settings |
| `sol_assets_dict1_only/` | 3,4 MB | Assets presentes solo en dict1 |
| `ZGame.109338*.swf` | 12 MB | Cinco variantes del cliente principal |
| `cooking/` | 352 KB | Shared fonts, preloader y runtime |

## 2. Corpus SWF

Etiquetas SWF agregadas en los 873 archivos:

| Etiqueta | Cantidad | Uso |
| --- | --- | --- |
| `PlaceObject2` | 223.407 | Instancias en línea de tiempo |
| `ShowFrame` | 183.347 | Fotogramas de animación |
| `DefineBitsJPEG3` | 56.565 | Imágenes JPEG con canal alfa |
| `PlaceObject3` | 37.885 | Instancias con filtros/mezcla |
| `DefineSprite` | 21.186 | Películas/clips anidados |
| `DefineShape` | 10.944 | Formas vectoriales |
| `RemoveObject2` | 10.207 | Retirada de instancias |
| `DefineEditText` | 8.666 | Campos de texto |
| `DefineShape4` | 6.305 | Formas con bordes/rellenos avanzados |
| `DefineBitsLossless2` | 4.261 | PNG/BitmapData embebidos |
| `DefineShape3` | 2.624 | Formas con alfa |
| `DefineScalingGrid` | 1.926 | Layouts 9-slice |
| `FrameLabel` | 1.496 | Etiquetas de animación |
| `DefineFont3` | 1.356 | Fuentes embebidas |
| `DoABC` | 1.004 | Bytecode ActionScript 3 |
| `SymbolClass` | 860 | Clases vinculadas a símbolos |
| `DefineButton2` | 816 | Botones |
| `DefineSound` | 488 | Sonidos embebidos |
| `DefineMorphShape` | 110 | Formas morph |
| `SoundStreamHead2` | 81 | Audio en streaming |

Totales derivados:

| Recurso | Cantidad |
| --- | --- |
| Imágenes embebidas | 61.751 (56.565 JPEG3, 4.261 lossless2, 766 DefineBits, 129 JPEG2, 30 lossless) |
| Sprites | 21.186 |
| Fotogramas | 183.347 |
| Sonidos | 488 |
| Fuentes | 1.356 |
| Bloques ABC | 1.004 en 860 SWF |
| Bytecode ABC | 45.520.849 bytes en todo el corpus |

Categorías principales de SWF (sin duplicados de conteo):

| Categoría | Archivos | Tamaño | Uso |
| --- | --- | --- | --- |
| `assets/game` | 191 | 139,1 MB | Edificios, unidades, decoraciones, FX, terreno, sonido |
| `assets/displays` | 244 | 15,9 MB | Pantallas, diálogos, miniseries, megaseries |
| `assets/` raíz | 5 | 11,8 MB | Cliente ZGame y variantes |
| `mods/` | 9 | 7,6 MB | Revisiones de cliente |
| `assets/sound` | - | - | 218 sonidos embebidos (categoría agregada) |

## 3. Imágenes, animaciones y símbolos

- 61.751 imágenes embebidas en SWF, más 277 PNG sueltos y 1 GIF.
- 21.186 sprites con 183.347 fotogramas y 1.496 etiquetas de fotograma.
- Manifiesto de símbolos: 860 SWF declaran `SymbolClass` o `ExportAssets`; 61.557 símbolos, 9.755 nombres únicos.
- Los SWF contienen animaciones por línea de tiempo. La animación se puede reconstruir leyendo `PlaceObject2/3`, `ShowFrame`, `FrameLabel` y la matriz de transformación de cada instancia.

## 4. Audio y fuentes

- 488 sonidos `DefineSound` dentro de SWF.
- 2 MP3 sueltos: `TEMPFightingMusic.mp3` y `music_ambient.mp3`.
- 139 definiciones de sonido y 128 eventos de sonido en `gameSettings.xml`.
- 11 sonidos en `sound/ui` y 27 en `sound/game` según las categorías del diccionario.
- 1.356 fuentes `DefineFont3` embebidas, más `SharedFonts_en_US` del módulo cooking.

## 5. Código y scripts

| Componente | Métrica |
| --- | --- |
| ActionScript 3 descompilado | 2.178 clases, 334.437 líneas |
| ABC del cliente principal | 3.589.833 bytes en `ZGame.109338.swf` |
| Python del servidor | 12 módulos, 6.087 líneas |
| Python de pruebas | 4 archivos, 1.116 líneas |
| Kotlin del bootstrap Android | 4 clases, ~3,8 KB |

Clases AS3 por subsistema:

| Paquete | Clases | Líneas |
| --- | --- | --- |
| `displays/screens` | 357 | 65.706 |
| `displays/popups` | 185 | 42.700 |
| `core/managers` | 164 | 47.063 |
| `core/entities/components` | 158 | 19.672 |
| `core/gamemode` | 117 | 20.287 |
| `core/ui` | 113 | 22.092 |
| `core/worlds` | 39 | 9.223 |
| `rendering` | 25 | 4.064 |
| `zlabs/rendering` | 27 | 3.622 |
| `zgame/assets` | 28 | 982 |

Módulos Python:

| Archivo | Líneas | Responsabilidad |
| --- | --- | --- |
| `empires-server.py` | 2.846 | Gateway AMF, HTTP, sesión, login, save editor |
| `battle_engine.py` | 1.399 | Combate, flotas, consumibles, recompensas, maestría |
| `quest_engine.py` | 644 | Progreso de misiones, tareas y recompensas |
| `state_machine.py` | 303 | Estados de edificios y objetos |
| `game_settings.py` | 285 | Búsquedas en settings, energía, expansiones |
| `save_engine.py` | 190 | Sesiones, backups, validación |
| `mod_engine.py` | 155 | XML diff y JSON patch |
| `save_migration.py` | 111 | Migración de versiones de guardado |
| `logger.py` | 59 | Logging |
| `init_settings.py` | 44 | Inicialización |
| `quest_settings.py` | 42 | Lectura de questSettings |
| `language_settings.py` | 9 | Idioma |

## 6. Configuración y contenido de juego

Revisiones de datos disponibles:

| Revisión | `gameSettings` | Items | `questSettings` |
| --- | --- | --- | --- |
| `assets/29oct2012` | 7,25 MB | 3.995 | 2,49 MB |
| `assets/32995` | 2,17 MB | 1.041 | - |
| `mods/gameRevision_57372` | 4,99 MB | - | 1,15 MB |
| `mods/gameRevision_107829` | 9,21 MB | 5.128 | 1,23 MB |

La revisión 107829 es la más reciente y completa. Se toma como referencia, sin descartar las anteriores.

Contenido en la revisión 107829:

| Categoría | Cantidad |
| --- | --- |
| Items | 5.128 |
| Buildable | 1.856: army 579, air 475, navy 415, decoration 222, hook 101, plant 36, prop 8, reward 7, timedBuildable 7, rock 5 |
| Edificios | 115: residential 41, military 35, production 17, civic 16, hook 3, pvpimmunity 1, bounty 1, energy booster 1 |
| Unidades | 1.469 (army + air + navy) |
| Clases de unidad | 15 |
| Baddies | 581 |
| Villanos | 48 |
| Mercenarios | 15 |
| Consumibles | 123 |
| Recursos | 9: coins, oil, wood, aluminum, copper, gold, iron, uranium, energy |
| Niveles de jugador | 85 |
| Episodios | 17 |
| Campañas | 3 |
| Árboles de misión | 88 en settings; 863 nodos de misión en questSettings |
| Tareas de misión | 1.795 |
| Recompensas de misión | 1.629 |
| Máquinas de estado | 76 |
| Formaciones | 12 |
| Islas | 6 definidas + 1 tileset (`Island3_TileSet`) |
| FX | 253 |
| Animaciones | 1.858 |
| Sonidos declarados | 139 |
| Eventos de sonido | 128 |
| Virales | 1.375 |
| Speeches | 1.061 |
| Conversaciones | 67 |

## 7. Guardados

`savespack/save.db` (17,5 MB) contiene 11 filas en la tabla `sessions` (`id`, `session_id`, `data`, `expiry`).

| Sesión | Tamaño | Contenido |
| --- | --- | --- |
| id 6 | 7.716.438 bytes | Guardado completo, jugador nivel 75, mundo 200x200, 657 objetos, recursos editados, campo `saved` manipulado |
| id 15 | 2.034.621 bytes | Guardado completo, jugador nivel 85, mundo 200x200, 1.288 objetos, 320 itemName distintos, 180 misiones, población 6.350 |
| Resto | 25-29 bytes | Sesiones vacías o marcadores |

Formato: pickle de Python (protocolo 3) de la sesión Flask, con claves `user_object`, `quests`, `battle`, `fleets`, `population`, `market`, `save_version`, `original_save_version`, `saved_on`, `backup`, `saved`, `profilePic`. `save_version` observado: `0.08a`.

`user_object` contiene 76 claves de nivel superior. `userInfo` incluye `player`, `worldName`, `titanName`, `world`, `pvpMode`, `pvpImmunity` y `visitorEnergy`. `world` incluye `objects`, `roadData`, `islands`, `resources`, `research`, `campaign`, `fleets`, `enemies`, semillas RNG (`randSeedW/Z`, `rewardRandSeedW/Z`, `ransomRandSeedW/Z`, `scrapRandSeedW/Z`) y tamaño 200x200.

## 8. Islas y mapas

`allies/` contiene 7 JSON:

| Archivo | Tamaño | Objetos | Carreteras |
| --- | --- | --- | --- |
| `initial-island.json` | 52 KB | 507 | 32 |
| `Steele-island.json` | 172 KB | - | - |
| `TheDevs-island.json` | 514 KB | - | - |
| `Natalie-island.json` | 80 KB | - | - |
| `AcidCaos-island.json` | 68 KB | - | - |
| `MissTery-island.json` | 716 B | - | - |
| `Zuckerberg-island.json` | 729 B | - | - |

Cada objeto tiene `id`, `itemName`, `position` (`x,y,z`) y `referenceItem`. Las carreteras se serializan como pares `x,y|x,y`.

## 9. Localización

| Archivo | Tamaño | Idioma |
| --- | --- | --- |
| `assets/29oct2012/en_US.xml` | 5,38 MB | Inglés |
| `mods/gameRevision_107829_settings/assets/29oct2012/en_US.xml` | 6,75 MB | Inglés (revisión nueva) |
| `assets/32995/en_US.xml` | 1,65 MB | Inglés (revisión antigua) |
| `assets/zh_CN.xml` | 1,74 MB | Chino |

No hay más idiomas en el repositorio.

## 10. Redistribuibles excluidos

`redist/` contiene `flashplayer32_0r0_371_winpep.exe`, `vc_redist.x64.exe` y `vc_redist.x86.exe`. Quedan fuera del puerto: el objetivo es un APK nativo sin Flash ni dependencias de escritorio.

## 11. Conclusión del inventario

El material recuperable es amplio: assets visuales, audio, fuentes, configuración completa de contenido y el código ActionScript del cliente. Las carencias principales están en assets no preservados (sobre todo temporadas y unidades de alto nivel) y en la lógica autoritativa del servidor original, de la que solo existe una reimplementación parcial.
