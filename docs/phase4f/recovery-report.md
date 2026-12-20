# Fase 4F - Informe de recuperacion

Fecha: 2026-12-20. Rama: `phase4/cdn-original-recovery`. Base: `dfe83f4` de `phase4/original-revisions-107829-109338`.

No se modifica el APK, Kotlin, Rust, JNI ni el renderizador. No se ejecuta ningun SWF, ni Ruffle, ni Flash Player, ni WebView.

## 1. Resumen

- CDN en vivo: inaccesible. Los dos hosts dan NXDOMAIN.
- Recuperado desde capturas Wayback del CDN: 3 SWF, 12 XML y 19 PNG.
- Total: 34 archivos, 34 SHA-256 unicos, registrados en `recovery/cdn/manifest.json`.
- SWF de armas o FX recuperados: 0.
- Bibliotecas de armas o FX recuperadas: 0.
- Revisiones independientes de ZGame recuperadas del CDN: 0.
- Simbolos ausentes resueltos con contenido: 21 de 610 (19 PNG + 2 simbolos presentes en un SWF recuperado).
- De los 24 FX RailGun: 0 resueltos.

## 2. Que se descargo realmente

| Tipo | Archivos | Ubicacion |
| --- | ---: | --- |
| SWF | 3 | `recovery/cdn/swf/` |
| XML de settings | 12 | `recovery/cdn/manifests/` |
| PNG | 19 | `recovery/cdn/images/` |
| Total | 34 | `recovery/cdn/` |

Cada entrada de `recovery/cdn/manifest.json` tiene: URL original, URL Wayback, timestamp, codigo HTTP, tipo MIME, tipo detectado por firma binaria, tamano, SHA-256, archivo y fecha de recuperacion.

No se almaceno ninguna respuesta HTML de error. El descargador rechaza contenido HTML o texto plano y solo acepta firmas conocidas (SWF, PNG, JPEG, GIF, ZIP, GZIP) o XML/JSON valido.

## 3. Inspeccion SWF sin ejecucion

Herramienta: `tools/phase4f/inspect_swf.py`, que reutiliza el parser estatico `tools/extract/swf.py` y anade cabecera, dimensiones y ABC. Salida completa: `recovery/cdn/references/swf-inspection.json`.

### 3.1 `586c2e8bb0c04ffbe9ffa00c94396075.swf`

| Dato | Valor |
| --- | --- |
| SHA-256 | `9c75904bbc3872e4c68540b0740c7fdccf7607e3d341ff95ea23045b86c2ee8c` |
| Tamano | 1.030.504 bytes |
| Firma / version | `CWS` (zlib) / 10 |
| Longitud declarada | 1.076.470 |
| Dimensiones | 550 x 400 px |
| FPS / frames | 24 / 3 |
| Tags | 117: 107 `DefineBitsJPEG3`, 3 `ShowFrame`, 1 `DoABC`, 1 `FileAttributes`, 1 `Metadata`, 1 `SetBackgroundColor`, 1 `DefineSceneAndFrameLabelData`, 1 `End` |
| DefineSprite | 0 |
| DefineShape | 0 |
| DefineBits | 107 |
| Simbolos | 107 |
| Clases ABC | 107, del tipo `<nombre de simbolo>::png` |
| ImportAssets | 0 |

Los simbolos son `Unit_Sea_*` (`Unit_Sea_04_*`, `Unit_Sea_AntiAir_*`, `Unit_Sea_AntiShip_*`, `Unit_Sea_Art_*`, etc.). Es una biblioteca de unidades navales.

Comparacion con los 873 SWF del repositorio (`recovery/cdn/references/recovered-vs-repo.json`):

| Archivo local | Simbolos compartidos | Jaccard | Contencion | Clasificacion |
| --- | ---: | ---: | ---: | --- |
| `assets/sol_assets_octdict/assets/game/units/Units_Sea.swf` | 105 de 107 | 0,7895 | 0,9813 | STRUCTURAL_MATCH |
| `assets/sol_assets_unknown/OLDER_Units_Sea_b564c9e60f52a5be846c68a7ba7b16da.swf` | 105 de 107 | 0,8077 | 0,9813 | STRUCTURAL_MATCH |

Los 2 simbolos que no estan en `Units_Sea.swf` son `Unit_Sea_AntiShip_Gold_Sparkles_NW_Anim.png` y `Unit_Sea_AntiShip_Gold_Sparkles_SE_Anim.png`, precisamente dos de las 610 referencias ausentes.

La comparacion de payloads de bitmap (`recovery/cdn/references/bitmap-comparison-primary.json`) da 105 simbolos compartidos y 0 payloads identicos. Por tanto no se declara equivalencia visual: es una revision estructural distinta, posiblemente reencodeada o de otra fecha.

### 3.2 `d8353e1698de6696f9f4baa6a08c2fd9.swf`

| Dato | Valor |
| --- | --- |
| SHA-256 | `95cc4cd56ece62f99624689226976d507b075147c0f3a40a0bc5ddbfecd479ad` |
| Tamano | 320.376 bytes |
| Firma / version | `CWS` / 10 |
| Longitud declarada | 339.040 |
| Dimensiones | 550 x 400 px |
| FPS / frames | 24 / 1 |
| Tags | 50: 40 `DefineBitsJPEG3`, 2 `PlaceObject3`, 1 `DoABC`, 1 `FileAttributes`, 1 `Metadata`, 1 `SetBackgroundColor`, 1 `DefineSceneAndFrameLabelData`, 1 `End` |
| DefineSprite / DefineShape | 0 / 0 |
| DefineBits | 40 |
| Simbolos | 40 |
| Clases ABC | 40 |

Los simbolos son `Unit_Land_SF_*` y `Unit_Air_SF_*` (Special Forces).

| Archivo local | Simbolos compartidos | Jaccard | Contencion | Clasificacion |
| --- | ---: | ---: | ---: | --- |
| `assets/sol_assets_unknown/OLDER_Seasons_April_4f3cba7c184e49ceac85a616ede9a6b5.swf` | 40 de 40 | 1,0 | 1,0 | STRUCTURAL_MATCH |
| `assets/sol_assets_octdict/assets/game/season/Seasons_April.swf` | 40 de 40 | 0,1961 | 1,0 | STRUCTURAL_MATCH |

Los 40 simbolos existen en `Seasons_April.swf`, pero 0 payloads de bitmap son identicos. Es una variante estructural de `Seasons_April`, sin equivalencia visual demostrada.

### 3.3 `416f66daae6dffda502ece1e186e9682.swf`

| Dato | Valor |
| --- | --- |
| SHA-256 | `da150a693e5995a096fbb2943a876e8a7cf43057528545b5631ff38678e33f0f` |
| Tamano | 178.875 bytes |
| Firma / version | `CWS` / 10 |
| Longitud declarada | 209.854 |
| Dimensiones | 760 x 640 px |
| FPS / frames | 30 / 1 |
| Tags | 389: 97 `PlaceObject2`, 51 `ShowFrame`, 50 `PlaceObject3`, 41 `End`, 40 `DefineSprite`, 34 `DefineEditText`, 22 `DefineBitsJPEG3`, 18 `DefineShape`, ... |
| DefineSprite | 40 |
| DefineShape | 34 (18 `DefineShape`, 4 `DefineShape2`, 2 `DefineShape3`, 10 `DefineShape4`) |
| DefineBits | 22 |
| Simbolos | 6 |
| Clases ABC | 0; paquete `Miniseries011_Main_fla` con `PlayAgain_btn_39`, `Buy_btn3_33`, `Green_bt1_31` |

Los simbolos incluyen `fl.controls.Button`, `fl.containers.UILoader`, `fl.core.ComponentShim` y tres clases de `Miniseries011_Main_fla`. No hay ningun `Miniseries011` en el repositorio local; la mejor coincidencia local comparte solo 3 simbolos genericos `fl.*` (jaccard 0,5). Se clasifica como VISUAL_CANDIDATE/UNVERIFIED por nombre, aunque el archivo es un artefacto CDN autentico (MD5 verificado).

## 4. Manifiestos XML

Analisis: `tools/phase4f/analyze_manifests.py`; salida `recovery/cdn/references/xml-cross-reference.json`.

- 300 bibliotecas SWF distintas mencionadas en los 12 XML.
- 20 de las 203 bibliotecas ausentes de Fase 4E aparecen referenciadas: `Bldg_Buildup`, `Buildables_Icons_0`, `Buildings_Civic`, `Buildings_Diplomatic`, `Buildings_Icons`, `Buildings_Resource_Lvl02`, `Buildings_Resource_Lvl03`, `Buildings_Start`, `Contracts_Icons_0`, `Decorations_Icons`, `GeneralAssetGroup_UI`, `Props`, `Quests_Icons_0`, `Units_Air_Icons`, `Units_Land`, `Units_Land_Campaign`, `Units_Land_Icons`, `Units_Sea`, `Units_Sea_Icons`, `Villains01`.
- 12 de esas 20 son referencias documentales nuevas respecto a las 12 bibliotecas ya mencionadas por el cliente en Fase 4E.
- `Weapon_FX_01.swf`, `Plant_Weapon_FX.swf`, `Units_Moon_*`, `Units_Sea_03.swf` y las `Seasons_*` de 2012-2013 no aparecen en estos XML. Son posteriores al contenido capturado.
- RailGun: los XML mencionan 10 simbolos base en `Weapon_FX.swf` (`RailGun_Fire_NE/SW`, `Hit_NE/SW`, `Miss_Water_NE/SW`, `Miss_Land_NE/SW`, `Miss_Air_NE/SW`). Ninguno de los 24 ausentes (`Plant_RailGun_*`, `RailGun_White_*`) aparece.

Que una biblioteca aparezca en un XML no significa que el archivo exista: solo documenta que el juego la cargaba.

## 5. PNG recuperados

Se cruzaron las 1.591 URL hasheadas indexadas con el indice `hash:ruta` de `gameSettings.xml` (`tools/phase4f/match_archived_index.py`):

- 1.575 tienen nombre logico documentado.
- 8 ya existen en el repositorio (mismo MD5).
- 19 coinciden con simbolos ausentes y se descargaron (`tools/phase4f/build_hashed_candidates.py`).
- Los 19 se verificaron: `md5(contenido) == hash de la URL`.
- Resuelven 19 referencias de las 610: 2 de las 95 no explicadas y 17 adicionales.

No se descargaron las 1.588 PNG restantes: la prioridad eran bibliotecas SWF y no se hacen peticiones masivas.

## 6. ZGame

- Del CDN: ninguna captura de `ZGame*.swf` en `zgncdn.com` (0 resultados en CDX).
- Fuera del CDN: el repositorio `empires-revision-history` contiene 13 ZGame; 10 no estan en el repositorio local (`29603`, `30308`, `38706`, `61388`, `74261`, `78038`, `78846`, `95596`, `96081`, `96723`). No se copiaron a `recovery/cdn/` ni se integraron: no son recuperacion de CDN de esta fase.
- Revisiones independientes de ZGame recuperadas del CDN: 0.

## 7. Obstaculos

1. NXDOMAIN en `empire-s.assets.zgncdn.com` y `empire-zc.static.zgncdn.com`; sin IP no hay HTTP, TLS ni archivos individuales.
2. Rutas content-addressed por MD5: no se puede pedir una biblioteca por nombre.
3. Wayback conserva solo 3 SWF de Empires & Allies y no conserva las dos PNG del enunciado.
4. Los XML capturados son de revisiones antiguas y no incluyen las bibliotecas de FX, luna o temporadas de 2012-2013.
5. El foro `alterserv.com` esta muerto y no hay captura del tema 112.
6. Internet Archive respondio de forma intermitente con 504 y paginas "Temporarily Offline"; se reintento con espera y no se contaron esas respuestas como recursos.

## 8. Pruebas ejecutadas

```bash
python3 -c "import socket; ..."                      # DNS con getaddrinfo
curl -sS https://dns.google/resolve?name=...          # DNS over HTTPS
curl -sS -A "$UA" --max-time 25 https://...            # HTTP/HTTPS con dos UA
python3 tools/phase4f/query_wayback_cdx.py --host ...  # indices CDX
python3 tools/phase4f/recover_cdn.py --input ...       # descarga + manifiesto
python3 tools/phase4f/inspect_swf.py recovery/cdn/swf/*.swf
python3 tools/phase4f/compare_recovered.py
python3 tools/phase4f/compare_bitmaps.py --pairs ...
python3 tools/phase4f/analyze_manifests.py
python3 tools/phase4f/match_archived_index.py
python3 tools/phase4f/build_hashed_candidates.py
python3 tools/phase4f/reconcile_unexplained_95.py
```

Comprobacion de integridad de los 19 PNG: 19 correctos, 0 incorrectos (`md5(contenido) == hash de URL`).

No se ejecuto ningun SWF: el parser solo descomprime y lee tags, cabecera y ABC.

## 9. Criterios de finalizacion

1. **Dominios que responden**: ninguno de los dos en vivo. `zgncdn.com` conserva delegacion DNS, pero los subdominios dan NXDOMAIN. Wayback conserva partes de ambos.
2. **Recursos descargados**: 3 SWF, 12 XML, 19 PNG; 34 archivos con SHA-256.
3. **SWF originales verificables**: 3 como artefactos CDN (MD5 del contenido igual al nombre). Identidad logica verificada solo de forma estructural: `586c` es variante de `Units_Sea`, `d835` de `Seasons_April`, `416f` es una pantalla `Miniseries011`.
4. **Solo candidatos**: las 2 PNG del enunciado, las 1.588 PNG no descargadas y los nombres logicos de los SWF.
5. **Referencias ausentes resueltas**: 21 de 610 simbolos con evidencia de contenido; 0 de 2.069 referencias SWF como archivo de biblioteca; 0 de 24 RailGun.
6. **Biblioteca de armas o efectos**: ninguna.
7. **Revision independiente de ZGame**: ninguna desde el CDN; 9 disponibles en `empires-revision-history`, no integradas.
8. **Obstaculos**: DNS muerto, rutas hasheadas sin indice publico, archivo Wayback incompleto y foro de origen inaccesible.

## 10. Entregables

- `docs/phase4f/connectivity-report.md`
- `docs/phase4f/source-provenance.md`
- `docs/phase4f/recovery-report.md` (este documento)
- `docs/phase4f/missing-assets-comparison.md`
- `recovery/cdn/manifest.json`
- `recovery/cdn/SHA256SUMS`
- Scripts: `tools/phase4f/`
