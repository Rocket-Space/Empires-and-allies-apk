# Fase 4A - Reconciliación de las 1.469 unidades

Fecha: 2026-12-19. Rama: `master`.

Herramienta: `tools/visual/reconcile_units.py`.

Salida: `build/visual-catalog/unit-reconciliation.json`.

## 1. Definición del total de Fase 1

La Fase 1 reporta 1.469 unidades jugables en la revisión 107829: 579 army, 475 air y 415 navy (`docs/phase1/03-mecanicas-recuperables.md`, línea 72).

Regla que lo reproduce:

```text
items/item[@type="Buildable"] agrupados por @subtype
army 579 + air 475 + navy 415 = 1469
```

Comprobado sobre `mods/gameRevision_107829_settings/assets/29oct2012/gameSettings.xml`: el recuento vuelve a dar exactamente 1.469.

## 2. Dos conjuntos de 1.469 que no son idénticos

| Criterio | army | air | navy | sin subtype | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Por `subtype` (regla Fase 1) | 579 | 475 | 415 | 1 | 1.470 |
| Con nodo `unit` | 579 | 475 | 414 | 1 | 1.469 |

La suma de army + air + navy por subtype es 1.469 porque excluye el único Buildable sin subtype. El recuento de items con nodo `unit` también da 1.469, pero el conjunto difiere en dos miembros:

- `Player_Titan_ArmL_02` (PT11): Buildable sin `subtype`, con `unit type="artillery,land,mega"` y `unitClass="artillery"`. Entra por nodo `unit`, no por subtype.
- `Hospital Ship Clone` (SU99): Buildable `subtype="navy"` sin nodo `unit`. Entra por subtype, no por nodo `unit`.

Por eso la cifra coincide pero la lista no. Cualquier catálogo futuro debe fijar el criterio explícitamente: subtype declarado o presencia de nodo `unit`. La recomendación es conservar ambos y marcar los dos casos especiales, no forzar una única lista.

## 3. El JSON convertido no es la revisión 107829

`gamesettings-converted.json` contiene 3.990 elementos de item y 3.953 nombres únicos. Comparado con las revisiones disponibles:

| Fuente | Items | Nombres únicos | Coincidencia con el JSON |
| --- | ---: | ---: | --- |
| `assets/29oct2012/gameSettings.xml` | 3.995 | 3.953 | Exacta: los 3.953 nombres coinciden |
| `mods/gameRevision_107829_settings/.../gameSettings.xml` | 5.128 | 5.091 | Parcial: Jaccard 0,776 |
| `mods/gameRevision_57372/.../gameSettings.xml` | - | - | Parcial: Jaccard 0,663 |
| `assets/32995/gameSettings.xml` | - | - | Parcial: Jaccard 0,262 |

`gamesettings-converted.json` es la revisión **29oct2012**, no la 107829. Sus cifras del paquete de investigación no pueden reconciliar el total de Fase 1:

| Métrica | 29oct2012 (JSON convertido) | 107829 (XML canónico) |
| --- | ---: | ---: |
| Buildable | 1.366 | 1.856 |
| Buildable con nodo `unit` | 1.022 | 1.469 |
| army | 400 | 579 |
| air | 321 | 475 |
| navy | 300 | 414 |
| sin subtype con `unit` | 1 | 1 |

La diferencia se debe a contenido añadido en revisiones posteriores (unidades de temporada, campaña, Mega, PvP, NPC y variantes), no a un error de recuento.

## 4. Qué queda fuera del total de 1.469

| Grupo | Cantidad 107829 | ¿Entra en 1.469? |
| --- | ---: | --- |
| NPC con nodo `unit` | 32 | No |
| Baddies | 581 | No (referencian unidades por código) |
| Villanos | 48 | No |
| Mercenarios | 15 | No |
| Items de tipo `unit` (`free_bomb`, `buy_bomb`) | 2 | No |
| Buildable con `subtype` decoration/hook/plant/prop/reward/rock/timedBuildable | 387 | No |
| Edificios | 115 | No |
| Piezas Mega dentro de Buildable | 63 ramas Mega | Sí, ya incluidas si tienen `unit`/subtype army/air/navy |

Los Baddies no son arte propio: cada `<baddie item="...">` apunta por **código** a un item del catálogo (por ejemplo `PS1` → `pirateship01`). El catálogo visual resuelve esos enlaces y atribuye la cobertura al enemigo: 554 de los 581 Baddies tienen al menos un item enlazado resuelto.

## 5. Reglas acordadas

1. Una definición de item es una entrada; no se colapsan variantes de color, nivel, temporada, campaña, mastery o facción.
2. `subtype` y nodo `unit` son criterios distintos; se registran ambos.
3. Los enlaces `baddie/@item` se resuelven por `code`, no por `name`.
4. NPC, Baddies, villanos, mercenarios y items `unit` se catalogan por separado y no se suman al total jugable salvo que se documente.
5. Ningún total se fuerza a coincidir: si dos criterios dan el mismo número con conjuntos distintos, se explica.

## 6. Conclusión

El total de 1.469 queda reconciliado: es la suma de Buildable army + air + navy de la revisión 107829. El recuento alternativo por nodo `unit` da el mismo número por coincidencia, con dos miembros distintos documentados. El JSON convertido pertenece a otra revisión (29oct2012) y no se usa para este total.
