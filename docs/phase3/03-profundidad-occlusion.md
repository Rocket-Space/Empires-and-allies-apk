# Fase 3C - Profundidad y oclusión

Fecha: 2026-12-19. Rama: `master`.

## 1. Regla original

El cliente dibuja los objetos de la isla con `QuadTreeLayoutRenderer.quickSort`:

```text
lista.sortOn("screenY", Array.NUMERIC)
```

`screenY` de cada objeto (`QuadSpatialComponent.screenY`) es:

```text
screenY = posicionIsometrica.y + 0.5 * sqrt(volume.x^2 + volume.y^2)
```

con `volume` en píxeles de mundo (`sizeX * 64`, `sizeY * 64`) y la posición isométrica calculada por `DefaultIsometricTransformation.spaceToScreen`:

```text
posicionIsometrica.x = worldX - worldY
posicionIsometrica.y = (worldX + worldY) / 2 - worldZ
```

En celdas (`world = celda * 64`), la clave queda:

```text
screenY = 32 * (x + y) - z + 32 * sqrt(w^2 + h^2)
```

- `x`, `y`: celda de origen de la huella.
- `z`: elevación en píxeles de mundo. En carga de edificios vale 0 (`BuildingEntity` usa `tileToWorld(x, y, 0)`).
- `w`, `h`: `sizeX`, `sizeY` de la huella en celdas.

El orden de dibujo es ascendente: menor `screenY` primero (más al fondo), mayor después (más adelante).

## 2. Qué implica

| Propiedad | Efecto |
| --- | --- |
| `x + y` domina | La profundidad avanza a lo largo de la diagonal de la cámara |
| Huella grande | A igual origen, suma hasta 45 px por celda de diagonal (2x2 suma 90,51; 3x3 suma 135,76) |
| `z` positivo | Resta y por tanto dibuja **antes**, es decir, detrás |
| Misma clave | Se conserva el orden de inserción (decisión propia, no documentada por AS3) |

El último punto es importante: `Array.sortOn` de AS3 no garantiza estabilidad. La reconstrucción usa un orden estable por `(clave, índice)` y lo documenta como decisión determinista. El índice es el orden del guardado o de creación del objeto.

## 3. Lo que no es la regla de profundidad

- `IsoSpatialManager.sortOnProps = ["y","x","z"]` con orden descendente se usa para *picking* (qué objeto está bajo el puntero), no para dibujar.
- `QuadTreePositionItem.distance = length + footprint` y `insertionSort` no se usan en la escena de la isla.
- `DefaultSceneLayoutRenderer` (orden topológico por AABB) pertenece a otras escenas, no a `gameScene` de la isla.
- No se ordena por el centro del sprite ni por la altura visual del bitmap.

## 4. Oclusión

No hay oclusión por píxel ni depth buffer. Es painter's algorithm puro. Consecuencias que debe reproducir el port:

- Un árbol con mayor `x + y` que un edificio se dibuja delante aunque su copa quede visualmente tapada por el edificio.
- Un edificio de huella grande se dibuja delante de objetos situados en su diagonal inferior, y detrás de los situados más allá.
- Los objetos elevados (`z > 0`) pasan detrás de los del suelo si tienen menor clave.
- Las capas internas de un mismo objeto (overlay, barra de progreso, animación) no participan en el orden global: viajan con el objeto.

`IsoSpriteComponent.setMask` existe para efectos especiales (máscaras de protegido, área, etc.), no para oclusión general.

## 5. Escenarios de prueba

Clase: `android-native/app/src/test/java/org/raisetheempires/nativeport/render/DepthScenariosTest.kt`.

| Escenario | Objetos | Claves | Orden esperado |
| --- | --- | --- | --- |
| Árbol detrás de edificio | tree (10,10) 1x1; hut (10,11) 2x2 | 685,25; 762,51 | tree, hut |
| Personaje detrás | hut (10,11) 2x2; unit (10,12) 1x1 | 762,51; 749,25 | unit, hut |
| Personaje delante | hut (10,11) 2x2; unit (10,13) 1x1 | 762,51; 781,26 | hut, unit |
| Huellas distintas, mismo origen | 2x2; 3x3 | 90,51 vs 135,76 de diagonal | 2x2, 3x3 |
| Altura | suelo z=0; volador z=64 | 685,25; 621,25 | volador, suelo |
| Solape total | rock; tree; unit en (10,10) | misma clave | orden de inserción |
| Edificio grande | tree (12,12); mansion (10,10) 4x4 | 813,25; 821,25 | tree, mansion |
| Edificio grande, árbol delante | mansion 4x4; tree (13,13) | 821,25; 877,25 | mansion, tree |

Las claves se calculan con la misma fórmula documentada. Las pruebas puras se ejecutan en JVM con `gradle :app:testReleaseUnitTest` en GitHub Actions.

## 6. Comparación con la implementación anterior

| Aspecto | Antes | Ahora |
| --- | --- | --- |
| Clave | `x + y` | `32 * (x + y) - z + 32 * sqrt(w^2 + h^2)` |
| `z` del item | elevación visual tomada de `sizeZ` | elevación real del objeto, 0 en carga |
| Desempate | `z` del item | índice de inserción |
| Huella | ignorada | `sizeX`, `sizeY` |
| Anclaje | centro del sprite | abajo-centro con `volume.y` y `offset` |

## 7. Límites de la reconstrucción

- El hit-test nativo usa la caja del sprite, no el canal alfa con umbral 200 (`pickingAlphaThreshold`). Es una aproximación: puede seleccionar un objeto en una esquina transparente.
- No se reproduce el orden inestable exacto de Flash para claves iguales; se usa un orden estable documentado.
- No se ha comparado todavía con una captura del cliente original en dispositivo; la geometría se ha derivado del código AS3 y validado con la composición reproducible de `docs/phase3/captures/isla-inicial.png`.

## 8. Sistema de capas nativo

La escena se organiza en grupos y capas (`SceneLayer.kt`):

| Grupo | Orden | Política | Capas |
| --- | --- | --- | --- |
| BACKGROUND | 0 | Orden fijo | WATER, TERRAIN, TRANSITIONS, ROADS |
| PAVING | 1 | Ordenado por profundidad | PAVING |
| WORLD | 2 | Ordenado por profundidad | ENVIRONMENT, BUILDINGS, UNITS |
| FOREGROUND | 3 | Ordenado por profundidad | EFFECTS |
| UI | 4 | Orden fijo | SELECTION, HUD |

La regla clave es que ENVIRONMENT, BUILDINGS y UNITS comparten el grupo WORLD y se ordenan juntos por `screenY`. No hay una capa rígida de "edificios encima de árboles": un árbol y un edificio se intercalan según la misma clave, igual que en el cliente original. Las capas son etiquetas semánticas para depuración y para poder mover un elemento de grupo si una escena concreta lo requiere; no imponen un orden entre sí dentro de WORLD.

PAVING va antes que WORLD porque el cliente usa dos `QuadSpatialManager` y coloca primero la lista de pavimento. BACKGROUND va debajo de todo, y UI encima.
