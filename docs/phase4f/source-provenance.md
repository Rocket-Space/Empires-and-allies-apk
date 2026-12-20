# Fase 4F - Procedencia de las fuentes

Fecha: 2026-12-20. Rama: `phase4/cdn-original-recovery`.

Regla aplicada: un archivo no es original por su nombre. Cada archivo recuperado se clasifica por evidencia de contenido, no por la etiqueta que le puso un repositorio o un foro.

## 1. Fuentes examinadas

| Fuente | Estado | Que aporto |
| --- | --- | --- |
| Wayback CDX de `empire-zc.static.zgncdn.com` | Accesible, intermitente | 1.563 capturas: 1.555 PNG, 3 XML, 2 SWF |
| Wayback CDX de `empire-s.assets.zgncdn.com` | Accesible, intermitente | 10 capturas: 8 PNG, favicon y robots.txt con 403 |
| Wayback CDX de `empire.static.zgncdn.com` | Accesible, intermitente | 260 capturas: 12 XML, 1 SWF, imagenes de ayuda |
| Wayback CDX de `zgncdn.com` (dominio) | Accesible, intermitente | 763 SWF, casi todos FarmVille; 3 de Empires & Allies |
| `https://github.com/AcidCaos/raisetheempires` | Accesible | README del proyecto de preservacion; no publica un indice de hashes del CDN |
| `https://github.com/AcidCaos/empires-revision-history` | Clonado, commit `65e3255157d9b24040c1af5f216d05ce994f8890` | 85 archivos historicos: XML de revisiones, 13 ZGame y 1 imagen |
| `https://alterserv.com/foro/index.php?topic=112.0` | No accesible | El dominio no resuelve; Wayback no tiene captura de `topic=112.0` |
| CDN en vivo | No accesible | NXDOMAIN en ambos hosts |

Notas sobre las fuentes:

- El foro `alterserv.com` no resuelve hoy. La unica captura relacionada en Wayback es `www.alterserv.com/foros/index.php?...&topic=1121.msg8125` (2017-09-13); se descargo y no contiene menciones a Empires & Allies, `.swf`, `zgncdn` ni `RailGun`. No se guarda como recurso.
- El repositorio `raisetheempires` es la base del port local. No se encontro en su README ningun indice de hashes del CDN.
- `empires-revision-history` se clono fuera del repositorio, en `/data/data/com.termux/files/usr/tmp/opencode/phase4f-src/empires-revision-history`, solo para comparar hashes. No se copiaron sus ZGame al conjunto de recuperacion de esta fase.

## 2. Indices CDX conservados

Todos en `recovery/cdn/references/`:

| Archivo | Contenido |
| --- | --- |
| `cdx-empire-zc.json` | Indice completo del host `empire-zc` |
| `cdx-empire-s.json` | Indice completo del host `empire-s` |
| `cdx-empire-static.json` | Indice completo del host `empire.static` |
| `cdx-zgncdn-swf.json` | SWF del dominio `zgncdn.com` |
| `cdx-zgncdn-*.json` | Busquedas por nombre: `ZGame`, `Weapon_FX`, `Plant_Weapon_FX`, `Units_Moon`, `Units_Sea_03`, `Seasons_`; todas con 0 capturas |
| `cdx-alterserv-*.json` | Busquedas del foro; sin captura de `topic=112.0` |

Los indices CDX son referencias historicas, no recursos del juego.

## 3. Recuperado: 34 archivos

Todos estan en `recovery/cdn/` y registrados en `recovery/cdn/manifest.json` con URL original, URL Wayback, codigo HTTP, tipo MIME, tamano, SHA-256 y fecha.

### 3.1 SWF (3)

| SHA-256 (12) | Tamano | Captura | Archivo |
| --- | ---: | --- | --- |
| `9c75904bbc38` | 1.030.504 | 20151104122605 | `swf/586c2e8bb0c04ffbe9ffa00c94396075.swf` |
| `da150a693e59` | 178.875 | 20120128071643 | `swf/416f66daae6dffda502ece1e186e9682.swf` |
| `95cc4cd56ece` | 320.376 | 20151103224929 | `swf/d8353e1698de6696f9f4baa6a08c2fd9.swf` |

Los tres nombres son el MD5 del contenido, verificado: `md5(archivo) == nombre`. Son artefactos autenticos del CDN; su nombre de biblioteca no esta en la URL.

### 3.2 XML (12)

| SHA-256 (12) | Tamano | Captura | Archivo | Verificacion independiente |
| --- | ---: | --- | --- | --- |
| `6e23ecb6d28a` | 2.171.823 | 20151104115806 | `manifests/gameSettings.xml` (rev 32995) | Identico a GitHub rev 32995 |
| `c8d0099c3e7a` | 1.650.337 | 20151104130711 | `manifests/en_US.xml` (rev 32995) | Identico a GitHub rev 32995 |
| `91f7d0589d0d` | 1.713.298 | 20151104122600 | `manifests/91f7d0589d0d_en_US.xml` (rev 34181) | Identico a GitHub rev 34181 |
| `1d493861b0d0` | 1.746.419 | 20151103213249 | `manifests/1d493861b0d0_gameSettings.xml` (rev 28396) | Identico a GitHub rev 28396 |
| `656d615df3f9` | 1.746.426 | 20151104121219 | `manifests/656d615df3f9_gameSettings.xml` (rev 28513) | Identico a GitHub rev 28513 |
| `115de5a3a19b` | 1.398.131 | 20151104122244 | `manifests/115de5a3a19b_en_US.xml` (rev 29362) | Sin copia en GitHub |
| `453c23285c7e` | 1.917.862 | 20151104130400 | `manifests/453c23285c7e_gameSettings.xml` (rev 30993) | Identico a GitHub rev 30993 |
| `a5eaa6698cf2` | 1.469.238 | 20151104130403 | `manifests/a5eaa6698cf2_en_US.xml` (rev 30993) | Sin copia en GitHub |
| `17249d68725e` | 302.145 | 20151104130402 | `manifests/questSettings.xml` (rev 30993) | Identico a GitHub rev 30993 |
| `29829f213b4b` | 1.944.066 | 20151104115631 | `manifests/29829f213b4b_gameSettings.xml` (rev 31482) | La copia de GitHub es una pagina HTML de error de Wayback, no un XML valido |
| `cce1f56f5d46` | 1.077.052 | 20111023215237 | `manifests/cce1f56f5d46_gameSettings.xml` (rev 13248) | Identico a GitHub rev 13248 |
| `c28bcc7bcd62` | 1.506.584 | 20111019192953 | `manifests/c28bcc7bcd62_gameSettings.xml` (rev 25443) | Identico a GitHub rev 25443 |

Resultado: 10 de 11 XML comparables son byte a byte identicos a una copia independiente. El unico que difiere (31482) es el que en GitHub esta corrupto (HTML de error). Ninguno se integra en `master`.

### 3.3 PNG (19)

Cada PNG se descargo de una URL hasheada del CDN y se verifico: `md5(contenido) == hash de la URL`. El nombre logico procede del indice de `gameSettings.xml`.

| SHA-256 (12) | MD5 / archivo | Nombre logico documentado | Referencia ausente que resuelve |
| --- | --- | --- | --- |
| `55f611413b90` | `a0c835b2` | `assets/game/gifts/Monkey01_96.png` | `Buildables_Icons_0.swf / Monkey01_96.png` |
| `214c39b473b7` | `5d65d11a` | `assets/game/gifts/AWC_AeronauticCradle_01_96.png` | `Buildings_Icons.swf / AWC_AeronauticCradle_01_96.png` |
| `c9ba88986e0e` | `ab94568b` | `assets/game/gifts/BoxOfNails_96.png` | `Contracts_Icons_0.swf / BoxOfNails_96.png` |
| `92e37480eee9` | `cb22cc4a` | `assets/game/gifts/BombDisposalRobot_01_96.png` | `MegaSeries_07.swf / BombDisposalRobot_01_96.png` |
| `d62b8c59e62a` | `e1af52c1` | `assets/game/gifts/MGS07_BombSquad_01_96.png` | `MegaSeries_07.swf / MGS07_BombSquad_01_96.png` |
| `7201f5fe8e5f` | `dbb4d9be` | `assets/game/gifts/MS52_BombDisposalSuit_01_96.png` | `MiniSeries_52.swf / MS52_BombDisposalSuit_01_96.png` |
| `bdeb58142caf` | `d1ee79de` | `assets/game/gifts/MS52_CarrierPigeon_01_96.png` | `MiniSeries_52.swf / MS52_CarrierPigeon_01_96.png` |
| `46ba821a242d` | `0bb0ff36` | `assets/game/gifts/MS52_RemoteDetonators_01_96.png` | `MiniSeries_52.swf / MS52_RemoteDetonators_01_96.png` |
| `e35a460797f8` | `89ec31bf` | `assets/game/gifts/MS54_BootCampCadenceSong_01_96.png` | `MiniSeries_54.swf / MS54_BootCampCadenceSong_01_96.png` |
| `c78ccc27efbc` | `a79e67a2` | `assets/game/gifts/MS54_DisciplinaryRuler_01_96.png` | `MiniSeries_54.swf / MS54_DisciplinaryRuler_01_96.png` |
| `bd043c889453` | `2f64bffc` | `assets/game/gifts/MS57_Bug_01_96.png` | `MiniSeries_57.swf / MS57_Bug_01_96.png` |
| `c2db98983402` | `e662dc3f` | `assets/game/gifts/MS57_CircuitTester_01_96.png` | `MiniSeries_57.swf / MS57_CircuitTester_01_96.png` |
| `ba970a30f052` | `be37253d` | `assets/game/gifts/MS58_Lifejackets_01_96.png` | `MiniSeries_58.swf / MS58_Lifejackets_01_96.png` |
| `8f24ce6f7a9a` | `38c70120` | `assets/game/gifts/MS58_SpecialOpsGroundTeam_01_96.png` | `MiniSeries_58.swf / MS58_SpecialOpsGroundTeam_01_96.png` |
| `75b7c9ee1f6a` | `c9ab06f5` | `assets/game/gifts/LE52_EvacuationExperts_01_96.png` | `Quests_TimedQuest_0.swf / LE52_EvacuationExperts_01_96.png` |
| `24de97772bcd` | `3170c0fe` | `assets/game/gifts/Parachutes_01_96.png` | `Quests_TimedQuest_0.swf / Parachutes_01_96.png` |
| `a1f68aa645f6` | `c7385591` | `assets/game/gifts/PocketKnives_01_96.png` | `Quests_TimedQuest_0.swf / PocketKnives_01_96.png` |
| `c8b9eac91b9d` | `1333c810` | `assets/game/gifts/Unit_Air_Swedish_Gripen_Fighter_SW_icon.png` | `Units_Air_Icons.swf / Unit_Air_Swedish_Gripen_Fighter_SW_icon.png` |
| `dec8176d8f40` | `b10e2c94` | `assets/game/gifts/Unit_Land_AntiTank_Infantry_Lvl02_SW_Icon.png` | `Units_Land.swf / Unit_Land_AntiTank_Infantry_Lvl02_SW_Icon.png` |

Un mismo MD5 puede tener varios nombres logicos segun la revision del indice. Por ejemplo `c9ab06f5` figura como `LE52_EvacuationExperts_01_96.png` en la revision que usa `Quests_TimedQuest_0.swf` y como `MS22_EvacuationTeam_01_96.png` en otra. Eso indica reutilizacion de contenido, no identidad por nombre.

## 4. Referencias historicas (no recuperadas)

- 1.591 URL hasheadas en los indices CDX: 1.588 PNG y 3 SWF. 1.575 tienen nombre logico en el indice `hash:ruta`; 8 PNG ya existen en el repositorio por MD5.
- 13 ZGame en el repositorio de revisiones; 10 no estan en el repositorio local. Son referencias historicas de otra fuente, no CDN.
- Las 2.069 referencias SWF ausentes y las 610 de simbolos de Fase 1.

## 5. Candidatos no verificados

- `https://empire-s.assets.zgncdn.com/assets/hashed/29b81c380104894d9c085ce4ec94f841.png` y `https://empire-zc.static.zgncdn.com/assets/hashed/10dceca1d45bac78fa01a0f7d5a11cd0.png`: sin DNS, sin captura Wayback y sin archivo local. Solo esta documentado su nombre logico. Estado: UNVERIFIED.
- Las 1.588 PNG hasheadas de Wayback no descargadas: existen como capturas indexadas, pero no se bajo su contenido masivo. Solo se descargaron las 19 que resuelven simbolos ausentes.
- Los nombres de biblioteca de los 3 SWF: su contenido es verificado, su nombre logico es una inferencia estructural (seccion D de `recovery-report.md`).

## 6. Regla de separacion aplicada

| Clase | Ubicacion |
| --- | --- |
| Archivos recuperados | `recovery/cdn/swf/`, `recovery/cdn/images/`, `recovery/cdn/manifests/` |
| Referencias historicas | `recovery/cdn/references/` |
| Candidatos no verificados | `recovery/cdn/references/candidates*.json` y la seccion 5 de este documento |

Nada se ha copiado a `master` ni al `master` de otro repositorio.
