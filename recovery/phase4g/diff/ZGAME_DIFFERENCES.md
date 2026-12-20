# Fase 4G - Diferencias entre revisiones ZGame

Analisis estatico con `tools/phase4g/build_zgame_matrix.py` y `tools/phase4g/abc_parser.py`.
No se ejecuta ningun SWF. Los metodos se comparan por SHA-256 de su bytecode.
Un metodo marcado como modificado tiene bytecode distinto; no implica necesariamente un cambio semantico, porque las revisiones fueron recompiladas.

## Identidad y estructura

| Revision | Fecha | Tamano | Descomprimido | SWF | Tags | Simbolos | Sprites | Shapes | DefineBits | BitsLossless | Clases ABC | Metodos ABC |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 109338 | base | 2470512 | 4818511 | 10 | 15118 | 407 | 741 | 825 | 140 | 65 | 2198 | 26388 |
| 107829 | base | 2470084 | 4816754 | 10 | 15118 | 407 | 741 | 825 | 140 | 65 | 2197 | 26375 |
| 29603 | unknown | 1490049 | 2699686 | 10 | 9211 | 271 | 434 | 415 | 69 | 55 | 1356 | 15972 |
| 30308 | unknown | 1490420 | 2703588 | 10 | 9215 | 277 | 435 | 417 | 72 | 55 | 1367 | 16003 |
| 38706 | unknown | 1715177 | 3216276 | 10 | 11703 | 341 | 571 | 549 | 76 | 59 | 1553 | 18383 |
| 61388 | 11 Jun 2012 | 2071539 | 3983244 | 10 | 12384 | 357 | 641 | 613 | 119 | 61 | 1894 | 22695 |
| 74261 | 03 Sep 2012 | 2220070 | 4298271 | 10 | 13492 | 383 | 672 | 647 | 128 | 61 | 2022 | 24169 |
| 78038 | 27 Sep 2012 | 2279926 | 4442326 | 10 | 13649 | 383 | 677 | 667 | 128 | 61 | 2066 | 24784 |
| 78846 | 03 Oct 2012 | 2280229 | 4443785 | 10 | 13649 | 383 | 677 | 667 | 128 | 61 | 2067 | 24793 |
| 95596 | 15 Jan 2013 | 2405526 | 4720735 | 10 | 14450 | 393 | 702 | 794 | 136 | 64 | 2176 | 26140 |
| 96081 | 19 Jan 2013 | 2405997 | 4721611 | 10 | 14450 | 393 | 702 | 794 | 136 | 64 | 2176 | 26146 |
| 96723 | 20 Jan 2013 | 2406595 | 4724006 | 10 | 14450 | 393 | 702 | 794 | 136 | 64 | 2177 | 26160 |

## Diferencias de clases frente a 109338

| Revision | Nuevas | Eliminadas | Modificadas | Metodos nuevos | Metodos eliminados | Metodos modificados | Clases prioritarias |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 29603 | 55 | 897 | 1192 | 10638 | 12199 | 1835 | 467 |
| 30308 | 56 | 887 | 1199 | 10635 | 12199 | 1844 | 472 |
| 38706 | 39 | 684 | 1395 | 12693 | 13936 | 1905 | 525 |
| 61388 | 20 | 324 | 1749 | 14130 | 14654 | 4019 | 711 |
| 74261 | 22 | 198 | 1869 | 13532 | 13906 | 5724 | 660 |
| 78038 | 22 | 154 | 1912 | 13283 | 13527 | 6497 | 690 |
| 78846 | 22 | 153 | 1913 | 13291 | 13535 | 6495 | 691 |
| 95596 | 1 | 23 | 1988 | 7661 | 7674 | 12405 | 598 |
| 96081 | 1 | 23 | 1987 | 7553 | 7560 | 12489 | 599 |
| 96723 | 1 | 22 | 1988 | 7538 | 7545 | 12517 | 609 |

## Bibliotecas externas SWF

| Revision | Referencias | Nuevas frente a 109338 | Eliminadas frente a 109338 |
| --- | ---: | ---: | ---: |
| 29603 | 90 | 5 | 225 |
| 30308 | 90 | 5 | 225 |
| 38706 | 121 | 5 | 194 |
| 61388 | 197 | 1 | 114 |
| 74261 | 239 | 0 | 71 |
| 78038 | 253 | 0 | 57 |
| 78846 | 253 | 0 | 57 |
| 95596 | 292 | 0 | 18 |
| 96081 | 292 | 0 | 18 |
| 96723 | 294 | 0 | 16 |

## Similitud entre revisiones

| Revision | Revision mas cercana | Jaccard de clases | Metodos identicos | Metodos cambiados |
| --- | --- | ---: | ---: | ---: |
| 29603 | 30308 | 0.9789 | 1920 | 8041 |
| 30308 | 29603 | 0.9789 | 1920 | 8041 |
| 38706 | 30308 | 0.8216 | 1339 | 2236 |
| 61388 | 74261 | 0.9215 | 1902 | 4434 |
| 74261 | 78038 | 0.9749 | 2312 | 8227 |
| 78038 | 78846 | 0.9995 | 6861 | 13387 |
| 78846 | 78038 | 0.9995 | 6861 | 13387 |
| 95596 | 96081 | 1.0 | 5907 | 14175 |
| 96081 | 95596 | 1.0 | 5907 | 14175 |
| 96723 | 95596 | 0.9995 | 5850 | 13077 |
| 109338 | 107829 | 0.9995 | 5259 | 15313 |
| 107829 | 109338 | 0.9995 | 5259 | 15313 |

## Hallazgos

- **29603**: 55 clases nuevas, 897 eliminadas, 1192 modificadas. Prioridad: AssetGroupTooltip, Engine.Classes::AMFConnection, Engine.Classes::SocialNetwork, Engine.Classes::Viewport, Engine.Helpers::IntVector2, Engine.Helpers::Vector3, Engine.Managers::ProcessManager, Engine.Managers::StatsManager.
- **30308**: 56 clases nuevas, 887 eliminadas, 1199 modificadas. Prioridad: AnimatorParent, AssetGroupTooltip, Engine.Classes::AMFConnection, Engine.Classes::IdleTaskQueue, Engine.Classes::SocialNetwork, Engine.Classes::Viewport, Engine.Helpers::IntVector2, Engine.Helpers::Vector3.
- **38706**: 39 clases nuevas, 684 eliminadas, 1395 modificadas. Prioridad: AnimatorParent, Cache.Classes::ZCacheClient, Cache.Interfaces::IZCache, Engine.Classes::AMFConnection, Engine.Classes::IdleTaskQueue, Engine.Classes::SocialNetwork, Engine.Classes::Viewport, Engine.Classes::ZEngineOptions.
- **61388**: 20 clases nuevas, 324 eliminadas, 1749 modificadas. Prioridad: AnimatorParent, Cache.Classes::ZCacheClient, Cache.Interfaces::IZCache, Engine.Classes::AMFConnection, Engine.Classes::SocialNetwork, Engine.Classes::Viewport, Engine.Helpers::IntVector2, Engine.Helpers::Vector3.
- **74261**: 22 clases nuevas, 198 eliminadas, 1869 modificadas. Prioridad: AnimatorParent, Cache.Classes::ZCacheClient, Engine.Classes::AMFConnection, Engine.Classes::SNAPISocialNetwork, Engine.Classes::SocialNetwork, Engine.Classes::Viewport, Engine.Helpers::IntVector2, Engine.Helpers::Vector3.
- **78038**: 22 clases nuevas, 154 eliminadas, 1912 modificadas. Prioridad: AnimatorParent, Cache.Classes::ZCacheClient, Engine.Classes::AMFConnection, Engine.Classes::SNAPISocialNetwork, Engine.Classes::SocialNetwork, Engine.Classes::Viewport, Engine.Helpers::IntVector2, Engine.Helpers::Vector3.
- **78846**: 22 clases nuevas, 153 eliminadas, 1913 modificadas. Prioridad: AnimatorParent, Cache.Classes::ZCacheClient, Engine.Classes::AMFConnection, Engine.Classes::SNAPISocialNetwork, Engine.Classes::SocialNetwork, Engine.Classes::Viewport, Engine.Helpers::IntVector2, Engine.Helpers::Vector3.
- **95596**: 1 clases nuevas, 23 eliminadas, 1988 modificadas. Prioridad: AnimatorParent, Cache.Classes::ZCacheClient, Engine.Classes::AMFConnection, Engine.Classes::SocialNetwork, Engine.Classes::Viewport, Engine.Helpers::IntVector2, Engine.Helpers::Vector3, Engine.Managers::ErrorManager.
- **96081**: 1 clases nuevas, 23 eliminadas, 1987 modificadas. Prioridad: AnimatorParent, AssetGroupTooltip, Cache.Classes::ZCacheClient, Engine.Classes::AMFConnection, Engine.Classes::SocialNetwork, Engine.Classes::Viewport, Engine.Helpers::IntVector2, Engine.Helpers::Vector3.
- **96723**: 1 clases nuevas, 22 eliminadas, 1988 modificadas. Prioridad: AnimatorParent, AssetGroupTooltip, Cache.Classes::ZCacheClient, Engine.Classes::AMFConnection, Engine.Classes::SocialNetwork, Engine.Classes::Viewport, Engine.Helpers::IntVector2, Engine.Helpers::Vector3.
