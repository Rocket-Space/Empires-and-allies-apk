# Recursos MVP

## 1. Definición

El MVP necesita los recursos de la isla inicial, el HUD básico y los primeros edificios y unidades. La lista se deriva de `allies/initial-island.json` y de las referencias de `gameSettings.xml` de la revisión 107829.

## 2. Isla inicial

- 507 objetos y 32 carreteras.
- 31 `itemName` distintos.
- Entre ellos: `Small Island Hut`, `Barracks 01 Damaged`, `infantry01`, `rock02`, `tree24`, `plant01`, `bush 01`.

Cada item de settings declara sus imágenes con `<image url="assets/...swf/símbolo">`. Esas URLs son la base del catálogo.

## 3. Resultado de extracción

| Métrica | Valor |
| --- | --- |
| Referencias MVP | 228 |
| Imágenes MVP distintas | 35 |
| Recursos extraídos | 220 |
| Recursos ausentes | 8 |
| Errores | 0 |
| Archivos generados | 392 |
| Tamaño de los archivos extraídos | 752.629 bytes |
| Formato JPEG3 (JPEG + alfa) | 172 |
| Formato PNG lossless | 44 |
| Formato JPEG simple | 4 |

Los archivos están en:

```text
android-native/app/src/main/assets/extracted/
  manifest.json
  <símbolo>.jpg
  <símbolo>.alpha.png
  <símbolo>.png
```

El manifiesto conserva el SWF de origen, el símbolo original, el tag id, el estado y las dimensiones cuando se conocen.

## 4. Cobertura por categoría

- Edificios y decoración de la isla inicial: cubiertos por JPEG3.
- Iconos de UI y recursos: cubiertos por mezcla de PNG y JPEG3.
- Unidades iniciales: cubiertas por JPEG3.
- Terreno y agua: pendientes. `Island3_Tileset_ENV.swf` usa formas vectoriales, no bitmaps. No se bloquea el MVP: el renderer usará un tile isométrico derivado hasta que se rasterice el tileset.
- Sonido: pendiente.

## 5. Los 8 recursos MVP ausentes

Todos pertenecen a `GeneralAssetGroup_UI.swf`:

| Símbolo | Uso |
| --- | --- |
| `Campaign03_BattleMap_62.png` | Campaña 3 |
| `Campaign03_Menu_36.png` | Campaña 3 |
| `DooberShower_48.png` | Recompensas doober |
| `Food_42.png` | Recurso/consumible |
| `GreenEnergy_01_96.png` | Energía |
| `GuitarPic_Volcano_Reskin.png` | Evento volcán |
| `LiveCombat_42.png` | Combate |
| `Star_96.png` | Progreso/estrellas |

No se crean sustitutos automáticos. El HUD puede usar texto o el icono más cercano, marcado como fallback en el manifiesto.

## 6. Reproducción

```bash
python3 tools/extract/index_assets.py
python3 tools/extract/build_catalog.py
python3 tools/extract/extract_assets.py
```

Salidas intermedias en `build/generated/` (ignorado por git) y recursos consumibles en `android-native/app/src/main/assets/extracted/`.

## 7. Limitaciones

- Solo se extraen símbolos que apuntan directamente a un tag bitmap.
- Los símbolos que son sprites compuestos requieren renderizar la línea de tiempo; se marcan como `needs_render` cuando ocurre.
- El alfa de JPEG3 se guarda como PNG en escala de grises; Android debe componerlos.
- No se extraen formas vectoriales ni audio todavía.
- La clasificación de prioridad es heurística y se documenta en el catálogo.
