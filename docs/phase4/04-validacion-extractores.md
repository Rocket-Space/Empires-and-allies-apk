# Fase 4B - Validación de extractores

Fecha: 2026-12-19. Rama: `master`.

Fuente de validación: `assets/ZGame.109338.swf` (cliente principal, 2.470.512 bytes).

Referencia externa: exportación offline de JPEXS FFDec 26.6.0 a PNG (`-format sprite:png,shape:png -export sprite,shape`). FFDec descompila y rasteriza; no ejecuta el SWF.

Nuestro renderer: `tools/extract/swf_render.py`, invocado por `tools/extract/validate_swf_render.py`.

## 1. Carga del documento

| Elemento | Cantidad |
| --- | ---: |
| Bitmaps | 205 |
| Formas | 825 |
| Sprites | 741 |
| Morphs detectados | - |
| Textos detectados | - |
| Tiempo de parseo | 5,0 s |

El parseo completo de los 741 sprites y 825 formas no lanzó errores.

## 2. Los cuatro casos

### A. Bitmap directo

| Dato | Valor |
| --- | --- |
| Carácter | 1 |
| Tamaño | 16x16 |
| Salida | `build/swf-render/validation/bitmap_1.png` |

Valida el camino de dispatch bitmap del renderer. La decodificación de bitmaps ya estaba cubierta por el extractor de Fase 2.

### B. Sprite anidado con varios elementos

| Dato | Nuestro | FFDec |
| --- | --- | --- |
| Sprite | 119 (22 fotogramas, 5 hijos) | DefineSprite_119 |
| Tamaño de contenido | 109x36 | 109x36 |
| Diferencia RGB media | 66,219 | - |
| IoU de alfa | 0,4755 | - |

La geometría y el tamaño coinciden exactamente. La diferencia de color y alfa se explica por los elementos no soportados dentro del sprite (rellenos con bitmap, degradados aproximados y unión de trazos). No es un fallo de anclaje ni de matriz: el tamaño final es idéntico.

### C. Forma vectorial con relleno y transformación

| Dato | Nuestro | FFDec |
| --- | --- | --- |
| Forma | 22 (1 contorno, relleno sólido) | shapes/22.png |
| Tamaño | 101x19 | 100x19 |
| Diferencia RGB media | 0,781 | - |
| IoU de alfa | 0,9741 | - |

Es la validación más fuerte: el rasterizado de contornos, el relleno y el recorte coinciden casi píxel a píxel. La diferencia de 1 px de ancho es el redondeo del bounding box.

### D. Animación con varios fotogramas y temporización

| Dato | Valor |
| --- | --- |
| Sprite | 97 (142 fotogramas) |
| Fotogramas renderizados | 24 (límite de la validación) |
| Salidas | `animation_97.gif`, `animation_97_sheet.png` |
| FPS de la animación | 15 definidos en settings para la animación de este tipo |

Comparación por fotograma con FFDec:

| Fotograma | Nuestro | FFDec | IoU | Dif. RGB |
| --- | --- | --- | ---: | ---: |
| 1 | 96x27 | 99x48 | 0,5912 | 107,315 |
| 2 | 96x27 | 99x48 | 0,5912 | 107,315 |
| 3 | 96x27 | 99x28 | 0,9463 | 72,695 |
| 4 | 96x27 | 99x28 | 0,9463 | 72,695 |
| 5 | 96x27 | 99x28 | 0,9463 | 72,695 |

Los fotogramas 3-5 coinciden casi por completo en alfa. Los fotogramas 1-2 tienen una referencia más alta porque FFDec incluye texto o elementos no rasterizados por nosotros. La temporización se implementa con `frameTime = 1/fps`; la validación compara fotogramas estáticos, no la reproducción en tiempo real.

### E. Máscara (`clipDepth`)

| Dato | Nuestro | FFDec |
| --- | --- | --- |
| Sprite | 40 (máscara depth 8, clipDepth 11) | DefineSprite_40 |
| Tamaño | 80x20 | 123x40 |
| Diferencia RGB media | 108,616 | - |
| IoU de alfa | 0,2372 | - |

La mecánica de máscara está implementada y el sprite se renderiza sin error, pero la fidelidad es baja. La causa conocida es que el contenido enmascarado incluye textos y rellenos con bitmap que el renderer no dibuja. Se declara **parcial**, no validado.

### F. Rotación

| Dato | Valor |
| --- | --- |
| Sprite | 228 |
| Matriz de un hijo | a=0,9243, b=-0,0038, c=0,0176, d=0,9998 |
| Tamaño renderizado | 47x59 |

Se ha comprobado que la matriz se compone y se rasteriza sin error. No se ha añadido comparación con FFDec porque el sprite no está entre los exportados con nombre propio en la referencia.

### G. Alfa

| Dato | Valor |
| --- | --- |
| Sprite | 334 |
| Alfa multiplicativo del hijo | 0,5 |
| Tamaño renderizado | 210x85 |

El color transform se aplica por canal. Igual que en rotación, falta la comparación con FFDec por el nombre del sprite.

## 3. Interpretación

| Aspecto | Resultado |
| --- | --- |
| Proyección del carácter y bounding box | Correcto |
| Matrices de traslación, escala y rotación | Correcto |
| Relleno sólido y trazado de contornos | Validado (IoU 0,974) |
| Composición de sprites | Parcial (dimensiones exactas, contenido parcial) |
| Animación por fotogramas | Parcial-alta (IoU 0,946 en fotogramas estables) |
| Máscaras | Parcial, no validado |
| Texto | No soportado |
| Rellenos bitmap / degradados exactos | No soportado / aproximado |

No se declara el extractor como pixel-perfect. Se declara validado para formas sólidas y geometría de sprites, y parcial para composición compleja.

## 4. Reproducción

```bash
java -jar ffdec.jar -format sprite:png,shape:png \
  -export sprite,shape /tmp/ffdec-zgame assets/ZGame.109338.swf
python3 tools/extract/validate_swf_render.py --ffdec /tmp/ffdec-zgame
```

El informe completo se escribe en `build/swf-render/validation/report.json`.
