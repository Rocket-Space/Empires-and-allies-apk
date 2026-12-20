# Fase 4C - Analisis de variantes RailGun

Fecha: 2026-12-20. Rama: `phase4/railgun-variant-analysis`.

Herramienta: `tools/visual/analyze_railgun_variants.py`.

Datos: `docs/phase4/manifests/railgun-variant-analysis.json`.

No se modifica `master`, el APK, el motor Rust, Kotlin ni el renderizador Android.

## 1. Resumen ejecutivo

| Categoria | Efectos |
| --- | ---: |
| `EXACT_MATCH` | 0 |
| `FUNCTIONAL_EQUIVALENT` | 0 |
| `VISUAL_VARIANT` | 0 |
| `CODE_GENERATED_VARIANT` | 0 |
| `STRUCTURAL_CANDIDATE` | 24 |
| `RELATED_BUT_NOT_EQUIVALENT` | 0 |
| `NOT_FOUND` | 0 |

La hipotesis 12 + 12 se confirma **solo a nivel de nombre y sufijo**: cada uno de los 24 identificadores ausentes tiene un candidato con el mismo sufijo de funcion (Fire, Hit, Miss, Air, Land, Water y direccion NE/SW). No se ha demostrado que ningun candidato sea el recurso original ni un sustituto funcional.

## 2. Las 12 correspondencias Plant_RailGun

| Ausente | Candidato | Indice | Frames | Dependencias | Clasificacion | Confianza |
| --- | --- | --- | ---: | ---: | --- | --- |
| Plant_RailGun_Fire_Air_NE | RailGun_Fire_Air_NE | Fire_Air_NE | 1 | 5 | STRUCTURAL_CANDIDATE | low |
| Plant_RailGun_Fire_Air_SW | RailGun_Fire_Air_SW | Fire_Air_SW | 1 | 5 | STRUCTURAL_CANDIDATE | low |
| Plant_RailGun_Fire_NE | RailGun_Fire_NE | Fire_NE | 1 | 5 | STRUCTURAL_CANDIDATE | low |
| Plant_RailGun_Fire_SW | RailGun_Fire_SW | Fire_SW | 1 | 5 | STRUCTURAL_CANDIDATE | low |
| Plant_RailGun_Hit_NE | RailGun_Hit_NE | Hit_NE | 30 | 3 | STRUCTURAL_CANDIDATE | low |
| Plant_RailGun_Hit_SW | RailGun_Hit_SW | Hit_SW | 30 | 3 | STRUCTURAL_CANDIDATE | low |
| Plant_RailGun_Miss_Air_NE | RailGun_Miss_Air_NE | Miss_Air_NE | 20 | 3 | STRUCTURAL_CANDIDATE | low |
| Plant_RailGun_Miss_Air_SW | RailGun_Miss_Air_SW | Miss_Air_SW | 20 | 3 | STRUCTURAL_CANDIDATE | low |
| Plant_RailGun_Miss_Land_NE | RailGun_Miss_Land_NE | Miss_Land_NE | 240 | 3 | STRUCTURAL_CANDIDATE | low |
| Plant_RailGun_Miss_Land_SW | RailGun_Miss_Land_SW | Miss_Land_SW | 240 | 3 | STRUCTURAL_CANDIDATE | low |
| Plant_RailGun_Miss_Water_NE | RailGun_Miss_Water_NE | Miss_Water_NE | 33 | 3 | STRUCTURAL_CANDIDATE | low |
| Plant_RailGun_Miss_Water_SW | RailGun_Miss_Water_SW | Miss_Water_SW | 33 | 3 | STRUCTURAL_CANDIDATE | low |

Los 12 candidatos son las variantes base `RailGun_*` de `Weapon_FX.swf`. No existe ningun `Plant_RailGun_*` renderizable. El sufijo coincide, pero el arma que lo usa es distinta: `Plant_RailGun_NE` pertenece a `MGS_FerociousFlora_Infantry`; `RailGun_NE` pertenece a las armas de otros RailGun. La similitud de nombre es 0,82-0,875.

## 3. Las 12 correspondencias RailGun_White

| Ausente | Candidato | Indice | Frames iguales | Hijos iguales | Jaccard deps | Clasificacion | Confianza |
| --- | --- | --- | --- | --- | ---: | --- | --- |
| RailGun_White_Fire_Air_NE | RailGun_Yellow_Fire_Air_NE | Fire_Air_NE | True/True | True/True | 0.0 | STRUCTURAL_CANDIDATE | medium |
| RailGun_White_Fire_Air_SW | RailGun_Yellow_Fire_Air_SW | Fire_Air_SW | True/True | True/True | 0.0 | STRUCTURAL_CANDIDATE | medium |
| RailGun_White_Fire_NE | RailGun_Yellow_Fire_NE | Fire_NE | True/True | True/True | 0.0 | STRUCTURAL_CANDIDATE | medium |
| RailGun_White_Fire_SW | RailGun_Yellow_Fire_SW | Fire_SW | True/True | True/True | 0.0 | STRUCTURAL_CANDIDATE | medium |
| RailGun_White_Hit_NE | RailGun_Yellow_Hit_NE | Hit_NE | True/True | True/True | 0.0 | STRUCTURAL_CANDIDATE | medium |
| RailGun_White_Hit_SW | RailGun_Yellow_Hit_SW | Hit_SW | True/True | True/True | 0.0 | STRUCTURAL_CANDIDATE | medium |
| RailGun_White_Miss_Air_NE | RailGun_Yellow_Miss_Air_NE | Miss_Air_NE | True/True | True/True | 0.0 | STRUCTURAL_CANDIDATE | medium |
| RailGun_White_Miss_Air_SW | RailGun_Yellow_Miss_Air_SW | Miss_Air_SW | True/True | True/True | 0.0 | STRUCTURAL_CANDIDATE | medium |
| RailGun_White_Miss_Land_NE | RailGun_Yellow_Miss_Land_NE | Miss_Land_NE | True/True | True/True | 0.0 | STRUCTURAL_CANDIDATE | medium |
| RailGun_White_Miss_Land_SW | RailGun_Yellow_Miss_Land_SW | Miss_Land_SW | True/True | True/True | 0.0 | STRUCTURAL_CANDIDATE | medium |
| RailGun_White_Miss_Water_NE | RailGun_Yellow_Miss_Water_NE | Miss_Water_NE | True/True | True/True | 0.0 | STRUCTURAL_CANDIDATE | medium |
| RailGun_White_Miss_Water_SW | RailGun_Yellow_Miss_Water_SW | Miss_Water_SW | True/True | True/True | 0.0 | STRUCTURAL_CANDIDATE | medium |

Los 12 candidatos son las variantes `RailGun_Yellow_*`. Para cada sufijo:

- El numero de fotogramas coincide entre base y amarillo.
- El numero de hijos directos coincide.
- El grafo de dependencias es **disjunto** (Jaccard 0,0): el amarillo no reutiliza ni un solo simbolo de la base; es arte paralelo.
- No hay `ColorTransform` en los hijos analizados: todos tienen multiplicadores (1,1,1) y alfa 1. El color esta horneado en las formas.
- El recurso White no existe en el repositorio, asi que no se compara su imagen.

## 4. Referencias en AS3

No existe ninguna referencia literal a `RailGun`, `RailGun_White`, `RailGun_Yellow` ni `Plant_RailGun` en las 2.178 clases descompiladas. La cadena es generica y dirigida por datos:

| core/gameobjects/UnitItem.as | UnitItem | getWeapons | Devuelve las armas declaradas en image/weapon con id, anchor, delay y target. No construye nombres de FX. |
| core/managers/weaponManager/WeaponManager.as | WeaponManager | getFiringFX / getHitFX / getWaterMissFX / getAirMissFX / getLandMissFX | Lee firingfx, hitfx, misswaterfx, missairfx y misslandfx del XML de armas. Es una búsqueda literal por id. |
| core/managers/FXManager/FXManager.as | FXManager | getFXAnim | Traduce el id de FX a su atributo anim. No aplica transformaciones de color. |
| core/managers/animationManager/AnimationManager.as | AnimationManager | getAnimation | Obtiene la hoja de sprites de la animación por nombre. |
| core/worlds/battleWorld/BattleUnit.as | BattleUnit | playWeaponEffects | Encadena weapon.id -> getFiringFX -> FXManager.getFXAnim -> animación. No selecciona variantes por nivel ni color. |
| core/entities/components/UIControllerComponent.as | UIControllerComponent | updateColorTransform | Usa ColorTransform para estados de UI (selección, protección). No interviene en FX de armas. |
| rendering/rendering2d/MovieComponent.as | MovieComponent | updateColor | Aplica color a películas 2D. No hay ninguna ruta de color para RailGun. |

Conclusion: los identificadores vienen de `gameSettings.xml` (armas y FX). El codigo solo los busca por id y no construye variantes por concatenacion, nivel ni color. Cuando el FX no existe, `FXManager.validName` registra un error y devuelve `false`; `getFXAnim` devuelve `null`. No hay fallback automatico a otro efecto.

## 5. Mejoras y niveles

| Unidad | Codigo | Tipo | Clase | Tier | Nivel requerido |
| --- | --- | --- | --- | ---: | ---: |
| MGS_FerociousFlora_Infantry | UO79 | army | antitank | 8 | 12 |
| LD_Imorath_Infantry | UO04 | army | antitank | 9 | 1 |
| Lightning_Recon_Tiger_Infantry_I | UP28 | army | antitank | 6 | 50 |
| Lightning_Beast_IFV_I | UO68 | army | tank | 6 | 50 |
| Lightning_Beast_IFV_II | UO69 | army | tank | 7 | 64 |
| Carmine_Sea_Master_Sub | UW49 | navy | attackship | 6 | 50 |

No hay ids de arma con sufijo de nivel. La misma arma y el mismo FX se comparten entre varias unidades y niveles. No se ha encontrado una tabla que seleccione `White` o `Yellow` por nivel, rareza o mejora. El color es una eleccion de arte del recurso, no una consecuencia del nivel.

## 6. Comparacion visual

Contact sheets en `docs/phase4/contact-sheets/railgun-variants/`:

- `base-page-1.png`: los 12 `RailGun_*`.
- `yellow-page-1.png`: los 12 `RailGun_Yellow_*`.
- `pairs-page-1.png`: base y amarillo lado a lado por sufijo.

El parser de Fase 4B reproduce parcialmente estos FX: varios fotogramas salen vacios o como fragmentos negros por mascaras, degradados y composiciones no soportadas. Por eso la comparacion visual no es concluyente y no se usa para declarar equivalencia. Las metricas de IoU de alfa del JSON deben leerse con esa limitacion.

## 7. Diferencias estructurales

| Metrica | Base | Amarillo |
| --- | --- | --- |
| Frames por sufijo | Igual | Igual |
| Hijos directos | Igual | Igual |
| Dependencias | Disjuntas | Disjuntas |
| Hijos rotados | 1 | 1 |
| Valores de alfa | 1,0 | 1,0 |
| Multiplicadores de color | (1,1,1) | (1,1,1) |

La ausencia de transformaciones de color y la disjuncion de dependencias descartan que el amarillo sea la base transformada en tiempo de ejecucion. Si existe una variante blanca, es otro recurso horneado por separado, no una transformacion AS3.

## 8. Clasificacion individual

| Efecto | Candidato | Clasificacion | Confianza | Justificacion |
| --- | --- | --- | --- | --- |
| Plant_RailGun_Fire_Air_NE | RailGun_Fire_Air_NE | STRUCTURAL_CANDIDATE | low | Mismo sufijo y misma funcion de animacion, pero arma distinta (Plant_RailGun frente a RailGun). No hay recurso Plant para comparar. |
| Plant_RailGun_Fire_Air_SW | RailGun_Fire_Air_SW | STRUCTURAL_CANDIDATE | low | Mismo sufijo y misma funcion de animacion, pero arma distinta (Plant_RailGun frente a RailGun). No hay recurso Plant para comparar. |
| Plant_RailGun_Fire_NE | RailGun_Fire_NE | STRUCTURAL_CANDIDATE | low | Mismo sufijo y misma funcion de animacion, pero arma distinta (Plant_RailGun frente a RailGun). No hay recurso Plant para comparar. |
| Plant_RailGun_Fire_SW | RailGun_Fire_SW | STRUCTURAL_CANDIDATE | low | Mismo sufijo y misma funcion de animacion, pero arma distinta (Plant_RailGun frente a RailGun). No hay recurso Plant para comparar. |
| Plant_RailGun_Hit_NE | RailGun_Hit_NE | STRUCTURAL_CANDIDATE | low | Mismo sufijo y misma funcion de animacion, pero arma distinta (Plant_RailGun frente a RailGun). No hay recurso Plant para comparar. |
| Plant_RailGun_Hit_SW | RailGun_Hit_SW | STRUCTURAL_CANDIDATE | low | Mismo sufijo y misma funcion de animacion, pero arma distinta (Plant_RailGun frente a RailGun). No hay recurso Plant para comparar. |
| Plant_RailGun_Miss_Air_NE | RailGun_Miss_Air_NE | STRUCTURAL_CANDIDATE | low | Mismo sufijo y misma funcion de animacion, pero arma distinta (Plant_RailGun frente a RailGun). No hay recurso Plant para comparar. |
| Plant_RailGun_Miss_Air_SW | RailGun_Miss_Air_SW | STRUCTURAL_CANDIDATE | low | Mismo sufijo y misma funcion de animacion, pero arma distinta (Plant_RailGun frente a RailGun). No hay recurso Plant para comparar. |
| Plant_RailGun_Miss_Land_NE | RailGun_Miss_Land_NE | STRUCTURAL_CANDIDATE | low | Mismo sufijo y misma funcion de animacion, pero arma distinta (Plant_RailGun frente a RailGun). No hay recurso Plant para comparar. |
| Plant_RailGun_Miss_Land_SW | RailGun_Miss_Land_SW | STRUCTURAL_CANDIDATE | low | Mismo sufijo y misma funcion de animacion, pero arma distinta (Plant_RailGun frente a RailGun). No hay recurso Plant para comparar. |
| Plant_RailGun_Miss_Water_NE | RailGun_Miss_Water_NE | STRUCTURAL_CANDIDATE | low | Mismo sufijo y misma funcion de animacion, pero arma distinta (Plant_RailGun frente a RailGun). No hay recurso Plant para comparar. |
| Plant_RailGun_Miss_Water_SW | RailGun_Miss_Water_SW | STRUCTURAL_CANDIDATE | low | Mismo sufijo y misma funcion de animacion, pero arma distinta (Plant_RailGun frente a RailGun). No hay recurso Plant para comparar. |
| RailGun_White_Fire_Air_NE | RailGun_Yellow_Fire_Air_NE | STRUCTURAL_CANDIDATE | medium | Mismo sufijo y paridad de frames/hijos con la variante base. El candidato amarillo usa arte propio, no simbolos compartidos con la base. |
| RailGun_White_Fire_Air_SW | RailGun_Yellow_Fire_Air_SW | STRUCTURAL_CANDIDATE | medium | Mismo sufijo y paridad de frames/hijos con la variante base. El candidato amarillo usa arte propio, no simbolos compartidos con la base. |
| RailGun_White_Fire_NE | RailGun_Yellow_Fire_NE | STRUCTURAL_CANDIDATE | medium | Mismo sufijo y paridad de frames/hijos con la variante base. El candidato amarillo usa arte propio, no simbolos compartidos con la base. |
| RailGun_White_Fire_SW | RailGun_Yellow_Fire_SW | STRUCTURAL_CANDIDATE | medium | Mismo sufijo y paridad de frames/hijos con la variante base. El candidato amarillo usa arte propio, no simbolos compartidos con la base. |
| RailGun_White_Hit_NE | RailGun_Yellow_Hit_NE | STRUCTURAL_CANDIDATE | medium | Mismo sufijo y paridad de frames/hijos con la variante base. El candidato amarillo usa arte propio, no simbolos compartidos con la base. |
| RailGun_White_Hit_SW | RailGun_Yellow_Hit_SW | STRUCTURAL_CANDIDATE | medium | Mismo sufijo y paridad de frames/hijos con la variante base. El candidato amarillo usa arte propio, no simbolos compartidos con la base. |
| RailGun_White_Miss_Air_NE | RailGun_Yellow_Miss_Air_NE | STRUCTURAL_CANDIDATE | medium | Mismo sufijo y paridad de frames/hijos con la variante base. El candidato amarillo usa arte propio, no simbolos compartidos con la base. |
| RailGun_White_Miss_Air_SW | RailGun_Yellow_Miss_Air_SW | STRUCTURAL_CANDIDATE | medium | Mismo sufijo y paridad de frames/hijos con la variante base. El candidato amarillo usa arte propio, no simbolos compartidos con la base. |
| RailGun_White_Miss_Land_NE | RailGun_Yellow_Miss_Land_NE | STRUCTURAL_CANDIDATE | medium | Mismo sufijo y paridad de frames/hijos con la variante base. El candidato amarillo usa arte propio, no simbolos compartidos con la base. |
| RailGun_White_Miss_Land_SW | RailGun_Yellow_Miss_Land_SW | STRUCTURAL_CANDIDATE | medium | Mismo sufijo y paridad de frames/hijos con la variante base. El candidato amarillo usa arte propio, no simbolos compartidos con la base. |
| RailGun_White_Miss_Water_NE | RailGun_Yellow_Miss_Water_NE | STRUCTURAL_CANDIDATE | medium | Mismo sufijo y paridad de frames/hijos con la variante base. El candidato amarillo usa arte propio, no simbolos compartidos con la base. |
| RailGun_White_Miss_Water_SW | RailGun_Yellow_Miss_Water_SW | STRUCTURAL_CANDIDATE | medium | Mismo sufijo y paridad de frames/hijos con la variante base. El candidato amarillo usa arte propio, no simbolos compartidos con la base. |

## 9. Limitaciones

- El recurso original de los 24 efectos no esta en el repositorio.
- No hay capturas del cliente original para comparar pixel a pixel.
- El rasterizador FX es parcial: mascaras, degradados y composiciones complejas.
- La coincidencia de sufijo no demuestra equivalencia.
- El indice global cubre 873 SWF y 729 hashes unicos, pero los SWF podados del paquete original no pueden inspeccionarse.
- No se han descargado ni usado imagenes de terceros.

## 10. Conclusion

No se puede reutilizar ningun candidato como equivalente demostrado. Los 12 `RailGun_Yellow_*` son los candidatos estructurales mas fuertes para los `RailGun_White_*`: misma funcion y mismo numero de frames, pero arte distinto y color distinto. Los 12 `RailGun_*` son solo candidatos de rol para los `Plant_RailGun_*`. Los 24 siguen sin recuperarse.

Si el objetivo es cubrir los FX ausentes, la unica opcion documentada es un fallback explicito en tiempo de ejecucion (que el cliente original no tiene) o aceptar la ausencia. No se ha creado ningun sustituto generico.
