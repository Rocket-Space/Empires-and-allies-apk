# Fase 4F - Conectividad con el CDN historico

Fecha: 2026-12-20. Rama: `phase4/cdn-original-recovery`. Entorno: Termux ARM64 (Android), sin `dig`, `host`, `getent` ni `openssl`; se usaron `curl` y `socket`/`ssl` de Python 3.

No se modifica el APK, Kotlin, Rust, JNI ni el renderizador.

## 1. Dominios y URL probados

| Host | URL de prueba |
| --- | --- |
| `empire-s.assets.zgncdn.com` | `https://empire-s.assets.zgncdn.com/assets/hashed/29b81c380104894d9c085ce4ec94f841.png` |
| `empire-zc.static.zgncdn.com` | `https://empire-zc.static.zgncdn.com/assets/hashed/10dceca1d45bac78fa01a0f7d5a11cd0.png` |

Se probaron HTTP y HTTPS, con User-Agent por defecto de curl y con User-Agent de navegador:

`Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Mobile Safari/537.36`

## 2. Resolucion DNS

`socket.getaddrinfo` en Termux:

| Host | Resultado |
| --- | --- |
| `empire-s.assets.zgncdn.com` | `gaierror(7, 'No address associated with hostname')` |
| `empire-zc.static.zgncdn.com` | `gaierror(7, 'No address associated with hostname')` |

Consulta DNS over HTTPS a `dns.google` para descartar un fallo del resolutor local:

| Nombre | Tipo | Respuesta |
| --- | --- | --- |
| `zgncdn.com` | A | `Status 0`, sin respuesta A; `Authority` con SOA `ns1-232.akam.net. hostmaster.akamai.com.` |
| `zgncdn.com` | NS | `udns1.ultradns.net.`, `pdns89.ultradns.com.`, `pdns89.ultradns.org.`, `pdns89.ultradns.co.uk.`, `pdns89.ultradns.net.`, `udns2.ultradns.net.` |
| `empire-s.assets.zgncdn.com` | A / NS | `Status 3` (NXDOMAIN) |
| `empire-zc.static.zgncdn.com` | A / NS | `Status 3` (NXDOMAIN) |

Conclusion: la zona `zgncdn.com` sigue delegada, pero los dos nombres no existen en DNS. No hay direccion IP que probar.

Para descartar un fallo general de red se resolvio y descargo `example.com` (HTTP 200, IP 172.66.147.243) y se resolvio `github.com` (140.82.114.3).

## 3. Conexion HTTP y HTTPS

| URL | Esquema | User-Agent | curl exit | Codigo HTTP | IP remota |
| --- | --- | --- | ---: | ---: | --- |
| `empire-s.assets.zgncdn.com/.../29b81c...png` | HTTPS | curl | 6 | 000 | - |
| `empire-s.assets.zgncdn.com/.../29b81c...png` | HTTPS | navegador | 6 | 000 | - |
| `empire-zc.static.zgncdn.com/.../10dceca1...png` | HTTPS | curl | 6 | 000 | - |
| `empire-zc.static.zgncdn.com/.../10dceca1...png` | HTTPS | navegador | 6 | 000 | - |
| `empire-s.assets.zgncdn.com/.../29b81c...png` | HTTP | curl | 6 | 000 | - |
| `empire-zc.static.zgncdn.com/.../10dceca1...png` | HTTP | curl | 6 | 000 | - |

`curl: (6) Could not resolve host` en los seis casos.

## 4. Certificados TLS, redirecciones y respuestas

- No se pudo iniciar el handshake TLS: sin nombre resoluble no hay IP ni certificado que inspeccionar.
- No hay redirecciones que registrar: no hubo respuesta HTTP.
- No hay codigos 403/404 del CDN en vivo; el unico resultado es el fallo de resolucion.
- El CDN ya servia HTTPS en el pasado: Wayback conserva capturas HTTPS de `empire-s.assets.zgncdn.com` del 5 de febrero de 2013 y de `empire-zc.static.zgncdn.com` en HTTP/HTTPS desde 2011. Eso prueba que hubo TLS historico, pero no permite recuperar la cadena de certificados actual.

## 5. Archivos individuales y capturas historicas

Wayback CDX (consultado con `tools/phase4f/query_wayback_cdx.py`):

| Host | Capturas indexadas | Contenido |
| --- | ---: | --- |
| `empire-zc.static.zgncdn.com` | 1.563 | 1.555 PNG, 3 XML, 2 SWF, 1 favicon, 1 robots.txt, 1 directorio |
| `empire-s.assets.zgncdn.com` | 10 | 8 PNG, 1 favicon 403, 1 robots.txt 403 |
| `empire.static.zgncdn.com` | 260 | 140 PNG, 101 JPG, 12 XML, 3 sin extension, 1 PHPGZ, 1 SWF, 1 favicon, 1 robots.txt |
| `zgncdn.com` (dominio, solo SWF) | 763 | Mayoritariamente FarmVille; 3 SWF de Empires & Allies |

Las dos URL exactas del enunciado no tienen ninguna captura en Wayback:

| Hash | Nombre logico documentado en `gameSettings.xml` | Archivo local | Captura Wayback |
| --- | --- | --- | --- |
| `29b81c380104894d9c085ce4ec94f841` | `assets/game/gifts/Volcano7Black_01_96.png` | no | no |
| `10dceca1d45bac78fa01a0f7d5a11cd0` | `assets/game/feeds/MS44_MilitaryBriefingBoards_01_90.png` | no | no |

El nombre logico se obtuvo del indice `hash:ruta` de `assets/29oct2012/gameSettings.xml` y `mods/gameRevision_107829_settings/assets/29oct2012/gameSettings.xml`. El contenido no esta en el repositorio: se indexaron por MD5 los 1.005 archivos de `assets/` y `mods/` y no hay ningun archivo con esos dos MD5.

## 6. Obstaculos

1. NXDOMAIN: los hosts del CDN ya no existen en DNS.
2. Sin IP historica verificada no se puede intentar TLS ni pedir un archivo individual al CDN.
3. Las rutas son content-addressed (`/assets/hashed/<md5>.<ext>`): verificado en tres SWF, el nombre es el MD5 del contenido. Sin un indice publico de hashes no se puede pedir una biblioteca por nombre.
4. Wayback solo conserva una parte del CDN: 3 SWF de Empires & Allies, ninguno de armas/FX, y ninguna de las dos PNG del enunciado.
5. El foro `alterserv.com` tampoco resuelve hoy y no hay captura de `topic=112.0`.
