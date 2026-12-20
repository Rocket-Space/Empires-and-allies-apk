# Fase 4H - Grafo de dependencias

Aristas confirmadas: referencias del cliente, referencias de settings e ImportAssets. Aristas inferidas: nombres de simbolo compartidos entre bibliotecas.

## Totales

| Metrica | Valor |
| --- | ---: |
| Nodos | 1058 |
| Aristas | 5755 |
| Confirmadas | 2909 |
| Inferidas | 2846 |
| Raices (cliente/settings) | 24 |
| Bibliotecas ausentes | 161 |
| Ciclos | 0 |
| Simbolos compartidos | 7047 |

## Bibliotecas ausentes con mas referencias

| Biblioteca | Referencias del cliente/settings |
| --- | ---: |
| Consumables.swf | 19 |
| FontMapper_ja.swf | 12 |
| FontMapper_ko.swf | 12 |
| FontMapper_tr.swf | 12 |
| FontMapper_zh.swf | 12 |
| PU_BattleBlitzConfirm.swf | 12 |
| PU_BattleBlitzFailover.swf | 12 |
| PU_BattleBlitzOptin.swf | 12 |
| PU_Comment.swf | 12 |
| PU_Crew.swf | 12 |
| PU_DailyBonus.swf | 12 |
| PU_Defeat_Retreat.swf | 12 |
| PU_Defeat_Retreat2.swf | 12 |
| PU_DefenseTower.swf | 12 |
| PU_Episode.swf | 12 |
| PU_ExpiredPopup.swf | 12 |
| PU_FirstVictory.swf | 12 |
| PU_FlashSale.swf | 12 |
| PU_FreeGiftPack.swf | 12 |
| PU_GenericPopUp.swf | 12 |
| PU_Gift.swf | 12 |
| PU_Incentive.swf | 12 |
| PU_InviteIdle.swf | 12 |
| PU_Journal.swf | 12 |
| PU_LaborDayPack.swf | 12 |
| PU_Letter.swf | 12 |
| PU_LevelUp.swf | 12 |
| PU_ModalPopUp.swf | 12 |
| PU_ModalPopUp_BattleBlitz.swf | 12 |
| PU_NameNation.swf | 12 |

## Ciclos detectados

Ninguno.

## Limitaciones

- No hay contenido de las bibliotecas externas ausentes: sus dependencias internas no se pueden confirmar.
- Las aristas por simbolo compartido son inferidas, no una prueba de dependencia.
- El grafo Mermaid se limita a las bibliotecas mas referenciadas para que sea legible.
