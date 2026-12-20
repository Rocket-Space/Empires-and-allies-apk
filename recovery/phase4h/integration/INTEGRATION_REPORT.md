# Fase 4H - Evaluacion de integracion

No se integra nada en el APK en esta fase.

## 1. Integracion directa

Ninguno.

## 2. Adaptacion necesaria

- **Unit_Sea_AntiShip_Gold_Sparkles_NW_Anim.png y Unit_Sea_AntiShip_Gold_Sparkles_SE_Anim.png**
  - origin: recovery/cdn/swf/586c2e8bb0c04ffbe9ffa00c94396075.swf
  - revision: hash index 28396/28513: Units_Sea.swf
  - hash: 9c75904bbc3872e4c68540b0740c7fdccf7607e3d341ff95ea23045b86c2ee8c
  - symbol_id: pendiente de mapear con SymbolClass
  - dependencies: Units_Sea.swf; 105/105 imagenes compartidas identicas
  - compatibility: Alta a nivel de simbolo; no reemplazar el SWF completo
  - completes: 2 de las 610 referencias de simbolo
- **37 iconos de armas/vehiculos recuperados y verificados por MD5**
  - origin: Wayback Machine, capturas de empire-zc/empire.static
  - revision: 2011-2014
  - hash: MD5 igual al nombre hasheado de la URL
  - symbol_id: conocido por el indice hash:ruta; el id interno del SWF contenedor no
  - dependencies: bibliotecas de iconos declaradas en gameSettings
  - compatibility: El contenido es exacto; requiere reconstruir el contenedor SWF
  - completes: Ninguno de los 610 simbolos ausentes por nombre; son recursos historicos adicionales

## 3. Solo referencia historica

- **Miniseries011_Main**
  - hash: da150a693e5995a096fbb2943a876e8a7cf43057528545b5631ff38678e33f0f
  - reason: No hay Miniseries011 en el repositorio ni referencia ausente que lo pida
- **Variante Seasons_April**
  - hash: 95cc4cd56ece62f99624689226976d507b075147c0f3a40a0bc5ddbfecd479ad
  - reason: 40/40 simbolos ya existen en Seasons_April; solo 24/40 imagenes identicas
- **10 revisiones ZGame**
  - hash: ver revision_inventory.json
  - reason: Son clientes historicos anteriores a 109338; no sustituyen al cliente actual

## 4. No compatible

- **Reemplazar Units_Sea.swf por 586c2e8b completo**
  - reason: La copia recuperada tiene 107 simbolos frente a 131 locales; faltarian 26 simbolos
- **Reemplazar Seasons_April.swf por d8353e16 completo**
  - reason: Solo 24 de 40 imagenes decodificadas coinciden
- **Usar una revision ZGame como cliente ejecutable**
  - reason: Son versiones anteriores y el cliente actual es 109338

## 5. Pendiente de verificacion

- **24 FX RailGun**
  - count: 24
  - reason: Solo hay candidatos estructurales; faltan Plant_Weapon_FX.swf y Weapon_FX_01.swf
- **77 simbolos sin resolver**
  - count: 77
  - reason: Sin coincidencia en ZGame, SWF recuperados, bibliotecas locales, XML ni manifiestos
- **2.069 referencias SWF**
  - count: 2069
  - reason: Ninguna biblioteca recuperada
- **RedTitanRailgunArm_01_90.png**
  - count: 1
  - reason: Hash documentado pero sin captura Wayback ni copia local

## Regla

Ningun recurso se copia al APK, a `master` ni a una biblioteca existente. La propuesta solo documenta compatibilidad y evidencia.
