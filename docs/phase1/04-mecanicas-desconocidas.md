# Informe de mecánicas desconocidas o no recuperables

Clasificación:

- **No recuperable**: dependía de servicios externos o de contenido que ya no existe.
- **Recuperable con esfuerzo**: hay material suficiente, pero falta extracción, ingeniería inversa o validación.
- **Incierto**: hay datos, pero no se puede demostrar que sean el comportamiento original.

## 1. Backend original de Zynga

Estado: **no recuperable**.

El repositorio no contiene el código del servidor original de Empires & Allies. Contiene una reimplementación comunitaria en Flask (`empires-server.py` y módulos asociados). Esa reimplementación reproduce el protocolo AMF y muchas reglas, pero no es una fuente autoritativa del comportamiento original.

Impacto: el puerto no puede depender de un servidor original. Debe ser local y determinista.

Mitigación: usar el cliente AS3 como especificación de comportamiento y el servidor Python como segunda fuente; documentar cada discrepancia.

## 2. Gateway AMF incompleto

Estado: **recuperable con esfuerzo**.

De 196 métodos AMF declarados, 144 son stubs que devuelven una respuesta vacía (`dummy_response`).

| Servicio | Stubs | Qué queda sin lógica servidor |
| --- | --- | --- |
| `UserService` | 65 | Compras, promociones, sellos, opciones, notificaciones, energía, contratos, etc. |
| `PVPService` | 21 | Retos, listas de combate, ocupación, pillaje, inmunidad, slot machine, etc. |
| `ClansService` | 17 | Alianzas, crestas, miembros, guerras, colas, taunts |
| `WorldService` | 13 | Acciones de mundo, caminos, campaña, flotas, consumibles |
| `DominationModeService` | 5 | Chat, oponentes, carga de batalla |
| `RequestService` | 5 | Peticiones de partes y regalos |
| `DeathMatchService` | 4 | Salas, oponentes y recompensas |
| `MiniGameService` | 4 | Combustible y minijuego de bombardeo |
| `DataServicesService` | 3 | Amigos, vecinos y matchmaking |
| `CrossPromoService` | 1 | Promociones cruzadas |
| `BlackMarketHelperService` | 1 | Intercambio de partes |
| `FeedService` | 1 | Feeds |
| `QuestSurvivalModeService` | 1 | Modo supervivencia de misiones |
| `SurvivalModeService` | 1 | Modo supervivencia |
| `MFSService` | 1 | Mega fleet series |
| `ZlingshotService` | 1 | Servicio social |
| `VisitorService` | 1 | Visitas |

Impacto: los sistemas afectados pueden implementarse en local a partir del cliente AS3, pero su comportamiento autoritativo exacto es incierto.

## 3. Servicios sociales, anuncios y compras

Estado: **no recuperable en modo offline**.

- Autenticación y grafo social de Facebook (`getFriendData`, `getAppFriendIds`, feeds, regalos, visitas, chats).
- Servicios de Zynga (`ZlingshotService`, `Zasp`, promociones cruzadas).
- Publicidad (`com/zynga/ads`) y compras integradas de cash/ZCoins.
- Leaderboards y notificaciones entre jugadores.

Impacto: cualquier mecánica multijugador real o monetización queda fuera del alcance local. Se puede simular con IA o datos locales, pero no se debe afirmar que reproduce el original.

Mitigación: modo local con vecinos/IA generados a partir de los datos y guardados existentes; los servicios sociales quedan desactivados.

## 4. Live ops, eventos y contenido temporal

Estado: **recuperable parcialmente**.

Settings contiene definiciones de eventos (`worldEvents`, `promos`, `raffleSettings`, `volcanoPower`, `worldGames`, `meteoriteMining`, `deepSeaDrill`, `cyclonePower`, `nuclearPower`, `timedBuildable`, `messageOfTheDays`, 35 mensajes, sagas `megaSeriesList`), pero:

- Muchos assets de temporadas 2012-2013 no están.
- Las fechas `requiredDate` pueden haber expirado o depender de un calendario que ya no existe.
- El servidor no implementa la mayoría de eventos.

Impacto: se puede jugar el contenido permanente; el contenido temporal requiere relleno de assets y decisión de diseño.

## 5. Assets ausentes

Estado: **recuperable parcialmente**.

El cruce de referencias de la revisión 107829 arroja:

- 2.069 referencias únicas a SWF que no están en el repositorio.
- 610 referencias a símbolos que no existen en SWF presentes.

Principales SWF ausentes: `Seasons_October_2012`, `Seasons_December_2012`, `Seasons_November_2012`, `Seasons_January_2013`, `Seasons_February_2013`, `Seasons_March_2013`, `Units_Moon_Air`, `Units_Sea_03`, `Units_Air_02`, `Units_Moon_Land`, `Units_Land_03`, `VolcanoPower_Icons_0`, `Units_Land_04`, `Seasons_April_2013`, `Units_Air_03`, `MegaSeries_08`, `Campaign03_Villains`, `MegaSeries_10`, `MegaSeries_11`.

Impacto: huecos visuales en contenido tardío y en unidades de alto nivel. No bloquea el bucle principal.

Mitigación: fallback por nombre, placeholders documentados y uso de versiones OLDER/NEWER equivalentes cuando existan.

## 6. Revisiones mezcladas de assets

Estado: **incierto**.

Hay familias `OLDER_`, `NEWER_`, `SAME_`, `MAYBE_NEWER`, `MAYBEOLDER`, `OTHER_`, `UNKNOWN_` y `TOSEEWHERETOPLACE_`. No hay un manifiesto oficial de qué revisión corresponde a cada símbolo.

Impacto: un mismo icono o animación puede tener varias versiones. Elegir mal produce diferencias visuales o de comportamiento.

Mitigación: política de precedencia explícita y pruebas visuales por símbolo.

## 7. SWF dudosos o modificados

Estado: **incierto**.

Nombres como `UNKNOWN_UNK_...`, `MAYBE_NEWER_...`, `TOSEEWHERETOPLACE_...`, `different_...`, `SAME_...` indican que la colección se mezcló a mano. Además hay SWF con metadatos vacíos o nombres de clase corruptos.

Impacto: no se puede garantizar que cada asset sea de la revisión canónica.

## 8. Formato de guardado

Estado: **recuperable con esfuerzo**.

- El guardado es un pickle de Python (protocolo 3) de una sesión Flask.
- Una de las dos sesiones grandes incluye un objeto `pyamf.ASObject`, que el importador nativo debe convertir.
- Las dos sesiones grandes tienen indicios de edición: recursos a ~90.000 de cada tipo y el campo `saved` con `edited` repetido. No son necesariamente partidas "limpias".
- No hay un esquema formal del guardado; el esquema se ha inferido de las claves.

Impacto: el puerto no debe ejecutar pickle. Necesita un importador restringido y una validación de tipos.

## 9. Localización

Estado: **parcialmente recuperable**.

Solo hay inglés (varias revisiones) y chino. Cualquier otro idioma del juego original no está.

Impacto: el puerto puede ser en inglés o español, pero no reproducirá todos los idiomas originales.

## 10. Fidelidad de la descompilación ActionScript

Estado: **incierto**.

FFDec reconstruye el código a partir del bytecode. El resultado es legible y muy completo, pero puede contener artefactos en nombres generados, construcciones con `goto`, bloques `try/catch` o clases anónimas.

Impacto: una regla puede parecer distinta por un artefacto de descompilación.

Mitigación: validar cada fórmula con los datos de settings y con pruebas de comportamiento; contrastar con el servidor Python cuando exista lógica duplicada.

## 11. RNG y balance canónico

Estado: **incierto**.

- El guardado contiene varias semillas, pero no se ha confirmado el algoritmo exacto de cada tirada.
- Existen varias revisiones de balance (57372, 107829, 29oct2012, 32995). No hay una declaración oficial de cuál era la última.
- Algunos valores pudieron cambiar por experimentos (`ExperimentModifiers`, `pricetests`, `variants`).

Impacto: el "juego original" no tiene un único balance demostrable.

Mitigación: fijar una revisión canónica (107829 por ser la mayor), hacer el balance configurable y documentar la elección.

## 12. Contenido eliminado o descargado en streaming

Estado: **no recuperable si no está en el repositorio**.

El cliente cargaba assets por grupos desde un CDN (`empire-s.assets.zgncdn.com`). Lo que no se preservó no está. No hay forma de reconstruirlo desde el código salvo aproximarlo con otro asset.

## 13. Reglas de juego no documentadas

Estado: **recuperable con esfuerzo**.

Reglas como el orden exacto de turnos de combate, la IA enemiga, el redondeo de recompensas, la ocupación de parcelas, el límite de población o la interacción entre misiones y estados están en el código, pero no hay documentación de diseño. Deben extraerse, probarse y contrastarse.

## 14. Lo que no bloquea la reconstrucción

El bucle principal (mapa, edificios, economía, unidades, combate PvE, misiones, inventario, progresión y guardado) tiene material suficiente. Los bloqueos reales son:

1. Falta de assets de temporadas y niveles altos.
2. Falta de lógica autoritativa para PvP, clanes y eventos.
3. Necesidad de validar la semántica del código descompilado.
4. Necesidad de un importador de guardados pickle.

## 15. Decisiones pendientes para el usuario

- Confirmar la revisión canónica: 107829 (recomendada) frente a 29oct2012 o 57372.
- Confirmar si el objetivo es un modo local completo o también PvP/alianzas simulados.
- Confirmar si se prioriza inglés o español para la interfaz.
- Confirmar si se aceptan placeholders visuales para los 2.069 assets ausentes.
