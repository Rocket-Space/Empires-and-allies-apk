# Fase 3H - Validación visual

Fecha: 2026-12-19. Rama: `master`.

## 1. Captura reproducible

```bash
python3 tools/render/render_island.py \
  --width 1080 --height 1600 --zoom 0.25 \
  --out docs/phase3/captures/isla-vista-general.png
python3 tools/render/render_island.py \
  --width 1080 --height 1600 --zoom 0.5 \
  --out docs/phase3/captures/isla-inicial.png
```

Resultados: `docs/phase3/captures/isla-vista-general.png` (zoom mínimo, mapa completo) e `isla-inicial.png` (zoom por defecto).

Composición: 784 tiles de terreno, 32 celdas de carretera y 505 objetos con sprite (507 objetos totales; 2 unidades sin símbolo resuelto). Cámara centrada en `cameraStartingPosition = (57,58)`, zoom por defecto `0.5` (`zoomValues = 1.0,0.5,0.25`, índice 1).

El renderizador de referencia usa las mismas fórmulas que el código Kotlin: proyección, anclaje y clave de profundidad.

## 2. Qué se compara

| Criterio | Cómo se valida | Estado |
| --- | --- | --- |
| Posiciones | Objetos, terreno y carreteras comparten el sistema de celdas de settings | Validado con la captura: los edificios se agrupan en la plaza y las carreteras coinciden |
| Escalas | 64 px por celda, zoom uniforme | Validado: los tiles de 4x4 celdas miden 512x256 y encajan sin escalas distintas |
| Proporciones | Bitmaps originales sin reescalado por objeto | Validado: no se redimensiona cada sprite, solo el zoom de la vista |
| Colores | JPEG/PNG originales, sin paleta propia | Validado: no hay sustitutos de color |
| Capas | Agua, terreno, carreteras, objetos, selección | Validado por el modelo de escena |
| Profundidad | Clave `screenY` documentada y probada | Pruebas JVM en CI |
| Apariencia de edificios | Símbolo base + capas + overlay | Base recuperada; 2 unidades sin símbolo |
| Terreno | Tileset original `Beach0001..0014` | 14/14 recuperados |

## 3. Registro de recursos

### Recuperados

| Recurso | Cantidad | Fuente |
| --- | --- | --- |
| Tiles de terreno | 14 | `Island3_Tileset_ENV.swf` |
| Tiles de carretera | 16 uniones + 3 decoraciones | `roads.swf` |
| Símbolos de objetos MVP | 220 de 228 referencias | varios SWF |
| Hojas de animación de la isla | 9 | varios SWF |
| Metadatos de islas | 6 islas, 784 tiles | `gameSettings.xml` |
| Carreteras iniciales | 32 segmentos | `initial-island.json` |
| Objetos iniciales | 507 | `initial-island.json` |

### Provisionales o pendientes

| Hueco | Cantidad | Tratamiento |
| --- | --- | --- |
| Iconos UI MVP ausentes | 8 | Fallback de texto o icono cercano, ya documentado en Fase 2 |
| Unidades de la isla sin símbolo | 2 (`infantry01`, `vehicle11`) | Placeholder isométrico |
| Símbolos `DefineSprite` | Según catálogo | Se marcan `needs_render`; no se sustituyen |
| Animación de agua | 1 | El original la tiene desactivada |
| Animaciones de estado | - | Solo se reproduce el overlay declarado por la imagen elegida |
| Captura del cliente original | - | No hay captura del juego en el repositorio para comparación pixel a pixel |

## 4. Observaciones de la captura

- Validación de coordenadas: los 507 objetos y las 32 celdas de carretera caen dentro de celdas de tierra definidas por las islas de `gameSettings` (0 fuera). Es una comprobación objetiva de que la interpretación `pos * 4` y las coordenadas de guardado son correctas.
- La silueta de las cinco islas coincide con los datos de `gameSettings`: el agua rodea los bloques, y las playas aparecen en los bordes declarados.
- El grupo de edificios y la plaza de ladrillo se sitúan alrededor de (54-62, 51-63), coherente con las carreteras y la cámara.
- Los árboles y rocas se distribuyen por las islas sin desplazamientos sistemáticos.
- Se aprecian costuras rectangulares tenues entre tiles de terreno. Son consecuencia de que cada tile es un recorte rectangular de 512x256 con contenido prerenderizado y solapamientos parciales; el recorte por diamante empeora el resultado (ver `02-tileset.md`).
- No se observan objetos invertidos ni sprites anclados por el centro.

## 5. Comparación con la implementación anterior

La versión anterior dibujaba diamantes verdes y objetos centrados. La nueva dibuja el tileset original, las carreteras y los objetos con anclaje abajo-centro. La diferencia es cualitativa y está documentada en la captura; no hay una referencia del cliente original en el repositorio para calcular una métrica de diferencia de imagen.

## 6. Validación pendiente en dispositivo

1. Abrir la app en el HONOR X5c Plus.
2. Comparar la captura del dispositivo con `isla-inicial.png`.
3. Verificar que el zoom 0,25 y 1,0 no rompen el culling ni el anclaje.
4. Verificar selección de objetos y colocación de un edificio nuevo.
5. Adjuntar captura a esta fase cuando esté disponible.

## 7. Conclusión

La geometría, el tileset, las carreteras y la mayoría de los sprites de la isla inicial están recuperados de los datos originales. La fidelidad se apoya en el código AS3 documentado y en una captura reproducible. No se declara fidelidad visual completa: faltan las 2 unidades, 8 iconos UI y la comparación en dispositivo.
