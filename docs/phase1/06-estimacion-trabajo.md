# Estimación de trabajo por subsistema

Unidad: semanas-persona de un desarrollador senior (rango bajo-alto). No son promesas de calendario. La ejecución asistida por agente puede comprimir el calendario, pero no elimina el trabajo de extracción, validación ni pruebas.

Escenarios:

- **MVP**: una isla jugable, mapa isométrico con cámara, ~15 edificios, economía de 9 recursos, ~50 unidades, combate PvE básico, 10-20 misiones, guardado SQLite, HUD y 5 pantallas, importación de guardado.
- **v1.0 local**: todos los edificios, unidades y misiones presentes en los datos, campaña principal, mercado e inventario, PvE, progresión, UI principal y audio.
- **Paridad**: PvP, dominación, clanes, eventos, minijuegos, todas las pantallas y todo el contenido preservado.

## 1. Tabla de estimación

| # | Subsistema | MVP | v1.0 local | Paridad | Dependencias | Riesgo |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Extracción y pipeline de assets | 2-3 | 4-5 | 5-6 | - | Alto por SWF duplicados |
| 2 | Conversión y validación de datos | 1,5-2,5 | 3-4 | 4-5 | 1 | Medio |
| 3 | Núcleo del mundo, entidades y colocación | 3-4 | 5-6 | 7-9 | 2 | Medio |
| 4 | Renderizador isométrico y benchmark | 3-4 | 5-6 | 7-9 | 1, 3 | Alto |
| 5 | UI, HUD y pantallas | 3-5 | 8-10 | 18-24 | 3, 4 | Alto |
| 6 | Economía, producción y contratos | 3-4 | 5-6 | 7-9 | 3 | Medio |
| 7 | Unidades, flotas y formaciones | 2-3 | 4-5 | 6-8 | 3 | Medio |
| 8 | Combate | 4-5 | 6-7 | 8-10 | 7 | Alto |
| 9 | Misiones, campaña y episodios | 3-4 | 5-7 | 7-9 | 6, 8 | Medio |
| 10 | Guardado SQLite e importación legacy | 1,5-2 | 2-3 | 3-4 | 2 | Medio |
| 11 | Shell Android, controles y rendimiento | 2-3 | 3-4 | 4-5 | 4, 5 | Medio |
| 12 | PvP, dominación y clanes (local/IA) | 0 | 3-4 | 8-12 | 8, 9 | Alto |
| 13 | Pruebas, CI y validación | 2-3 | 4-5 | 6-8 | Todos | Medio |
| 14 | Audio y localización | 1-2 | 2-3 | 3-4 | 1 | Bajo |
| 15 | Pulido, balance y paridad | 2-3 | 4-6 | 8-10 | Todos | Alto |
| | **Total** | **33-47** | **63-81** | **101-132** |

Lectura: el MVP es alcanzable en un rango de 8-12 meses de esfuerzo de ingeniería; la paridad total es un proyecto de varios años para una persona. La UI de paridad (542 pantallas y popups) y los sistemas sociales son los mayores consumidores.

## 2. Qué incluye cada bloque

### 2.1 Extracción de assets (2-6 semanas)

Incluye: parser SWF de producción, extracción de JPEG3/JPEG2/PNG/DefineBits, sprites y líneas de tiempo, sonidos, fuentes, normalización de nombres, deduplicación, atlas, metadatos e índice por símbolo.

No incluye: decidir manualmente cada uno de los 9.755 símbolos únicos. Esa revisión es incremental y forma parte del pulido.

### 2.2 Conversión de datos (1,5-5 semanas)

Incluye: XML a JSON con esquema, validación de referencias, tablas derivadas, versión de datos, tests de integridad y documentación del esquema.

### 2.3 Núcleo del mundo (3-9 semanas)

Incluye: entidades y componentes, rejilla isométrica, ocupación por huella, colocación, movimiento, carreteras, expansiones, quadtree, consultas espaciales, serialización del mundo.

### 2.4 Renderizador (3-9 semanas)

Incluye: cámara, paneo, zoom, culling, orden isométrico, batching, animaciones, partículas básicas, benchmark de Fase 2 y migración si procede.

### 2.5 UI (3-24 semanas)

Incluye: HUD, barras de recursos, selección, tooltips, diálogos de edificio, tienda, inventario, misiones, pantalla de batalla, ajustes y pausa.

El MVP necesita 5-8 pantallas. La paridad necesita reproducir la estructura de 357 pantallas y 185 popups, aunque muchas sean variantes del mismo patrón.

### 2.6 Economía (3-9 semanas)

Incluye: recursos, costes, producción, recolección, energía, speedups, contratos, mercado, almacenes, población y XP/niveles.

### 2.7 Unidades y flotas (2-8 semanas)

Incluye: catálogo, codificación de flotas, formación, desbloqueo, mejoras, mercenarios y villanos.

### 2.8 Combate (4-10 semanas)

Incluye: inicialización, turnos, cadenas, daño, crítico, escudo, consumibles, IA, recompensas, invasión, supervivencia y pruebas de regresión con los fixtures existentes.

### 2.9 Misiones (3-9 semanas)

Incluye: árboles, tareas, progreso, recompensas, sequels, campaña, episodios, diálogos y protección contra regresiones.

### 2.10 Guardado (1,5-4 semanas)

Incluye: esquema SQLite, migraciones, autoguardado, backup, importación de pickle a JSON y exportación de diagnóstico.

### 2.11 Android (2-5 semanas)

Incluye: launcher, orientación, ciclo de vida, entrada táctil, permisos mínimos, integración JNI/UniFFI, empaquetado del APK y firma.

### 2.12 PvP/dominación/clanes (0-12 semanas)

En MVP no entra. En v1.0 puede haber un PvP local contra flotas de IA. La paridad real requiere datos de otros jugadores o una simulación muy cuidada; por eso el rango alto.

### 2.13 Pruebas y CI (2-8 semanas)

Incluye: tests Rust, tests Kotlin, tests Python de datos, golden tests de simulación, benchmark, workflow de release y verificación del APK.

### 2.14 Audio y localización (1-4 semanas)

Incluye: extracción de audio, mezcla, reproducción, UI de idioma, inglés y español propio del puerto, y carga de en_US/zh_CN cuando aplique.

### 2.15 Pulido (2-10 semanas)

Incluye: balance, corrección de fidelidad, rendimiento, memoria, energía, accesibilidad y revisión visual.

## 3. Plan de hitos

| Hito | Entregable | Criterio de aceptación |
| --- | --- | --- |
| M0 | Fase 1 | Documentos revisados y datos trazables |
| M1 | Fase 2: benchmark y ADR | Canvas frente a Rust decidido con números publicados |
| M2 | Pipeline v1 y catálogo | Extracción reproducible; 100% de items validados |
| M3 | Visor isométrico | Isla inicial a 60 fps con cámara y zoom |
| M4 | Construcción y economía | Colocar, mejorar, producir, recolectar y guardar |
| M5 | Unidades y combate | Batalla PvE completa con recompensas |
| M6 | Misiones y progresión | Cadena de misiones jugable de principio a fin |
| M7 | UI MVP | HUD, tienda, inventario y batalla usables en táctil |
| M8 | APK MVP | Instala y arranca en ARM64, guarda y recupera partida |
| M9 | v1.0 local | Contenido permanente completo y estable |
| M10 | Paridad por lotes | PvP, clanes, eventos y pantallas restantes |

Cada hito termina con pruebas y un commit verificable. Ningún hito se declara cerrado por tener solo una demo visual.

## 4. Ruta crítica

```text
Extracción -> Datos -> Mundo -> Render -> Combate -> Misiones -> UI -> APK
                         \-> Guardado -> Importación legacy
```

Los cuellos de botella son:

1. La extracción fiable de sprites y animaciones.
2. La semántica exacta del combate y de las máquinas de estado.
3. La UI, especialmente en paridad.
4. La validación de guardados importados.

## 5. Factores que mueven la estimación

| Factor | Efecto |
| --- | --- |
| Assets ausentes (2.069 referencias) | +10-20% en contenido y UI |
| Artefactos de descompilación AS3 | +10-15% en validación |
| Migración de Canvas a Rust | +15% si ocurre tarde |
| PvP/clanes/eventos reales | +30-50% sobre v1.0 |
| Solo inglés frente a multiidioma | -2 a -4 semanas |
| Guardado importado solo offline | -1 semana |
| Pruebas en dispositivo físico | +2-3 semanas |

## 6. Fuera de estimación

- Trabajo legal o de licencias.
- Distribución en tiendas.
- Soporte de múltiples dispositivos más allá del de referencia.
- Reconstrucción de contenido que nunca se preservó.
- Traducción profesional a idiomas que no están en el repositorio.

## 7. Recomendación

Atacar primero el MVP: extracción, mundo, render, economía, combate PvE, misiones y guardado. Después ampliar contenido y UI. El PvP y los clanes deben esperar a que el bucle local sea estable y divertido; de lo contrario se estará puliendo una capa social sobre una base incompleta.
