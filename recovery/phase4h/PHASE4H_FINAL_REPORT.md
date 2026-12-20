# Fase 4H - Informe final

Fecha: 2026-12-20. Rama: `phase4/external-library-recovery`. Base: `871c9462063907fbe3bd49c2dbef7b49831e2957`.

No se modifica `master`, el APK, Kotlin, Rust, JNI, Gradle, el renderizador ni el funcionamiento del juego. No se ejecuta ningun SWF.

## 1. Resumen ejecutivo

- Se auditaron las 161 bibliotecas externas del conjunto de 2.069 referencias. **0 se recuperaron**.
- Se descargaron 69 SWF del repositorio publico `KNDJK/EAA`: los 69 son duplicados exactos de archivos locales. **0 bibliotecas nuevas**.
- Se recuperaron **37 PNG** verificados por MD5 desde capturas Wayback del CDN: 36 iconos de armas/vehiculos y 1 icono RailGun.
- Los **24 FX RailGun** siguen en `STRUCTURAL_CANDIDATE`: 0 `EXACT_MATCH`, 0 funcionales, 0 visuales.
- Los **77 simbolos** restantes siguen sin resolver: 0 coincidencias en las fuentes nuevas.
- Las **2.069 referencias SWF** siguen sin recuperacion: 2.069 `UNRESOLVED`.
- El indice combinado `hash:ruta` tiene 7.911 hashes y cubre 1.580 de las 1.591 URL hasheadas de Wayback.
- Internet Archive solo aporta una copia identica de `ZGame.109338.swf`. Flashpoint declara el juego sin assets (pagina no verificable: 403).

## 2. Las 161 bibliotecas auditadas

Categorias heuristicas basadas en nombre y simbolos declarados:

| Categoria | Bibliotecas |
| --- | ---: |
| Edificios | 50 |
| Miniseries | 49 |
| Unidades | 34 |
| Desconocido | 17 |
| Eventos | 7 |
| Armas | 2 |
| Decoraciones | 1 |
| UI | 1 |

| Prioridad | Bibliotecas |
| --- | ---: |
| P0 | 86 |
| P1 | 57 |
| P2 | 18 |

La clasificacion no verifica el contenido porque no se recupero ninguna biblioteca. Detalle en `catalog/library_priorities.json` y `LIBRARY_PRIORITIES.md`.

## 3. Bibliotecas recuperadas

**Ninguna.** Las 69 bibliotecas SWF descargadas de GitHub son duplicados exactos de archivos ya presentes en el repositorio. Se registraron y se eliminaron las copias redundantes.

## 4. Bibliotecas no encontradas

- 161 de las 203 bibliotecas del catalogo de Fase 4E no tienen archivo recuperado.
- No hay `Weapon_FX_01.swf`, `Plant_Weapon_FX.swf`, `Units_Moon_*`, `Units_Sea_03.swf` ni `Seasons_*` de 2012-2013 en ninguna fuente consultada.
- Wayback no tiene ningun SWF con esos nombres en `zgncdn.com`.
- Internet Archive no tiene ningun item con esos nombres ni con los MD5 de los SWF recuperados.
- GitHub no tiene repositorios que coincidan con `Weapon_FX_01`, `Plant_Weapon_FX` o `Units_Sea_03`.

## 5. Procedencia de cada recuperacion

| Fuente | Resultado | Procedencia |
| --- | --- | --- |
| `KNDJK/EAA` (GitHub) | 69 SWF duplicados | commit `200ab8a66bbf5dd3a932faea97f3fd3d6606098e` |
| Wayback `empire-zc` / `empire.static` | 37 PNG almacenados | URL y timestamp en `recovery_manifest.json` |
| Internet Archive `EmpiresAllies` | 1 ZGame duplicado | `ZGame.109338.swf`, SHA-256 `c8ce2d78...` |
| `empires-revision-history` | 10 ZGame independientes (Fase 4G) | commit `65e3255157d9b24040c1af5f216d05ce994f8890` |
| Flashpoint | Sin assets | Pagina de Lost Games devuelve 403; no verificada directamente |
| `alterserv.com` | Sin acceso | Dominio muerto, sin captura del tema 112 |

## 6. Hashes verificados

- Los 69 SWF de GitHub tienen SHA-256 identico a un archivo local.
- Los 37 PNG almacenados cumplen `MD5(contenido) == hash de la URL`: 37 de 37.
- Los 10 ZGame de Fase 4G mantienen su SHA-256 y MD5.
- `ZGame.109338.swf` de Internet Archive tiene SHA-256 `c8ce2d78cbea4e39c4ae85cd67307d35a992cb0829c3bfedb84464dac975de96`, identico al local.

## 7. Grafo de dependencias

`dependencies/dependency_graph.json` y `dependency_graph.mmd`.

| Metrica | Valor |
| --- | ---: |
| Nodos | 1.058 |
| Aristas | 5.755 |
| Confirmadas | 2.909 |
| Inferidas | 2.846 |
| Raices (cliente/settings) | 24 |
| Bibliotecas ausentes | 161 |
| Ciclos confirmados | 0 |
| Simbolos compartidos | 7.047 |

- Aristas confirmadas: referencias del cliente, referencias de settings e `ImportAssets`.
- Aristas inferidas: simbolos compartidos entre bibliotecas, con umbral de 5 simbolos o 50% de contencion. No son prueba de dependencia.
- No se detectan ciclos entre las aristas confirmadas disponibles.
- Las dependencias internas de las bibliotecas ausentes no se pueden confirmar sin sus archivos.

## 8. Recursos graficos extraidos

`extracted/manifest.json`.

| Concepto | Total |
| --- | ---: |
| Bibliotecas con extraccion | 3 |
| Imagenes de simbolo | 147 |
| Archivos de imagen (JPEG + alpha) | 294 |
| Sprites inventariados | 40 |
| Sonidos | 0 |
| Fuentes | 0 |
| Clases ABC | 164 |
| PNG sueltos recuperados | 37 |

Las 3 bibliotecas son las recuperadas en Fase 4F/4G: variante `Units_Sea` (107 imagenes), variante `Seasons_April` (40) y pantalla `Miniseries011` (0 imagenes, 40 sprites, 17 clases).

## 9. Animaciones y sonidos

- No hay sonidos ni fuentes en los 3 SWF del CDN.
- `Miniseries011` tiene 40 `DefineSprite` con timeline; se inventarian frames e hijos, pero no se renderizan.
- Las dos bibliotecas de unidades son bitmap-only: 0 `DefineSprite`.
- No se generan fotogramas faltantes.

## 10. Resultado de los 24 RailGun

`railgun/railgun_recovery.json` y `RAILGUN_RECOVERY_REPORT.md`.

| Clasificacion | FX |
| --- | ---: |
| EXACT_MATCH | 0 |
| FUNCTIONAL_EQUIVALENT | 0 |
| VISUAL_EQUIVALENT | 0 |
| STRUCTURAL_CANDIDATE | 24 |
| UNRESOLVED | 0 |

- Las 12 revisiones ZGame tienen 0 simbolos, 0 clases y 0 cadenas RailGun.
- `RailGun_*` y `RailGun_Yellow_*` existen en `Weapon_FX.swf` local; `Plant_Weapon_FX.swf` y `Weapon_FX_01.swf` no se han recuperado.
- El indice combinado solo contiene 2 rutas RailGun: iconos `RedTitanRailgunArm`, ninguno es un FX.
- `STRUCTURAL_CANDIDATE` no es una recuperacion.

## 11. Resultado de los 77 simbolos

`missing_symbols/summary.json`.

| Estado | Simbolos |
| --- | ---: |
| FOUND_EXACT | 0 |
| FOUND_CASE_INSENSITIVE | 0 |
| FOUND_STEM | 0 |
| CLASS_REFERENCE_ONLY | 0 |
| UNRESOLVED | 77 |

Se buscaron en 12 ZGame, 3 SWF recuperados, 873 SWF locales, 67 XML historicos y los manifiestos. No se realizaron coincidencias por nombres parecidos. No se conoce el contenido original de estos simbolos, asi que no se puede comparar su hash.

## 12. Resultado de las 2.069 referencias

`missing_swf/summary.json`.

| Clasificacion | Referencias |
| --- | ---: |
| RECOVERED_LIBRARY | 0 |
| RECOVERED_RESOURCE | 0 |
| REFERENCED_ONLY | 0 |
| DUPLICATE | 0 |
| STRUCTURAL_CANDIDATE | 0 |
| UNRESOLVED | 2.069 |

Las 2.069 pertenecen a 161 bibliotecas que no aparecen en las cadenas del cliente. Las 312 referencias `EXTERNAL_LIBRARY_REFERENCED` de Fase 4E son otro subconjunto del total de 2.679.

## 13. Cobertura visual actualizada

`final/coverage_report.json` y `COVERAGE_REPORT.md`.

| Categoria | Base | Recuperado en 4H | Comparable |
| --- | ---: | ---: | --- |
| Tipos de unidad | 1.469 | 147 imagenes de 2 bibliotecas; 2 simbolos nuevos | no |
| Edificios | 115 | 0 | si |
| Animaciones FX declaradas | 193 | 0 bibliotecas FX; 24 RailGun ausentes | si |
| Fuentes | 1.356 | 0 | si |
| Sonidos | 488 | 0 | si |
| Sprites | 21.186 | 40 definiciones de Miniseries011 | no |

No se calcula un porcentaje global: los inventarios usan claves distintas y no se suman.

## 14. Recursos aptos para integracion

`integration/integration_proposal.json` y `INTEGRATION_REPORT.md`.

| Clase | Elementos |
| --- | --- |
| Integracion directa | 0 |
| Adaptacion necesaria | 2 grupos: 2 simbolos de `Units_Sea` y 37 iconos PNG |
| Solo referencia historica | 3: Miniseries011, variante Seasons_April y 10 ZGame |
| No compatible | 3: reemplazar bibliotecas completas o usar un ZGame antiguo como cliente |
| Pendiente de verificacion | 4: 24 RailGun, 77 simbolos, 2.069 referencias y `RedTitanRailgunArm_01_90.png` |

Ningun recurso se integra en el APK en esta fase.

## 15. Limitaciones

- Las bibliotecas externas no estan disponibles en ninguna fuente publica consultada.
- Los repositorios de preservacion encontrados contienen solo el cliente o duplicados de lo que ya tenemos.
- Wayback conserva 3 SWF de Empires & Allies en todo `zgncdn.com`; los demas no estan.
- Las rutas son content-addressed por MD5: sin el contenido o un indice completo no se puede pedir un archivo por nombre.
- La pagina de Flashpoint devuelve 403; su afirmacion de "missing all assets" procede de un resultado de busqueda, no de una verificacion directa.
- Las revisiones ZGame son clientes completos, no bibliotecas de arte. No contienen RailGun.
- La clasificacion de las 161 bibliotecas es heuristica por nombre y simbolos; no se vio su contenido.
- El grafo infiere relaciones por simbolos compartidos; esas aristas no son dependencias confirmadas.

## 16. Recomendaciones para Fase 4I

1. No seguir insistiendo en el CDN muerto ni en los mismos indices Wayback: el rendimiento decreciente es claro.
2. Buscar archivos privados o backups de jugadores/desarrolladores para `Weapon_FX_01.swf` y `Plant_Weapon_FX.swf`; sin esas bibliotecas los 24 RailGun no se pueden cerrar.
3. Reconstruir los contenedores de los 37 PNG y de los 2 simbolos `Units_Sea` antes de integrar.
4. Mantener `Miniseries011` y los 10 ZGame como corpus historico, no como contenido ejecutable.
5. Usar el indice combinado `hash:ruta` para identificar futuros archivos hasheados; cubre 1.580 de 1.591 capturas.
6. No declarar equivalencia visual sin comparar la animacion completa, no solo bitmaps estaticos.
7. Si se retoma la extraccion, validar cada SWF con cabecera, MD5 de la ruta e inventario de simbolos antes de usarlo.
