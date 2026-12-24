#!/usr/bin/env python3
import argparse
import json
import shutil
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "android-native/app/src/main/assets"
EXTRACTED = ASSETS / "extracted"
RECURSOS = ASSETS / "recursos"
OLD_APK_SHOT = Path("/storage/emulated/0/ MyDocuments/Screenshot_20261220_135020_org_raisetheempires_nativeport_MainActivity.jpg")
ORIGINAL_SHOT = Path("/storage/emulated/0/Download/IMG_20261220_135603.jpg")
FONT_CANDIDATES = [
    "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
    "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSansCondensed-Bold.ttf",
    "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSansCondensed.ttf",
]

UI_ITEMS = [
    ("extraido", "PlayerStats.png", "Barra superior de recursos (fondo)", "Arriba a todo ancho; el codigo dibuja una franja de 950x80 y las cifras encima", "100% del ancho; fondo actual de la barra superior", "En la CAPTURA_2 se sustituye por iconos sueltos con su cifra"),
    ("extraido", "Coins_96.png", "Icono de monedas", "Barra superior, primer icono", "96 px en el PNG; en pantalla manda el fondo PlayerStats", "Conservar: el usuario lo recuerda bien solo con el icono"),
    ("extraido", "WoodStack_04_96.png", "Icono de madera", "Barra superior, segundo icono", "96 px en el PNG", "Conservar solo con el icono"),
    ("extraido", "Oil_96.png", "Icono de petroleo", "Barra superior, tercer icono", "96 px en el PNG", "Conservar solo con el icono"),
    ("extraido", "Energy_96.png", "Icono de energia", "Barra superior, cuarto icono", "96 px en el PNG", "Conservar solo con el icono"),
    ("extraido", "Star_60.png", "Estrella de nivel", "Barra superior, extremo derecho", "60 px en el PNG real", "El codigo pide Star_96.png, que no existe en los assets; el real extraido es Star_60.png"),
    ("extraido", "TutorialPopup.png", "Dialogo de Scarlett (fondo)", "Arriba a la izquierda, sobre el terreno, durante el tutorial", "417x239 px; se estira a todo el ancho de la pantalla", "Los botones Continuar/Ver mision/Saltar son Compose, sin PNG propio"),
    ("recursos", "bottom_bar.png", "Barra inferior (fondo)", "Abajo a todo ancho, anclada al borde inferior", "Alto actual: 23,8% del ancho (53% del alto en pantalla 16:9)", "Se ve grande: en la CAPTURA_1 va al 60% de alto y los botones en consecuencia"),
    ("recursos", "icon_flag.png", "Bandera con la poblacion", "Cabecera izquierda de la barra inferior", "Caja ancha: 26% del ancho x 42% del alto de la barra", "Fondo negro pasado a transparente"),
    ("recursos", "icon_card.png", "Tarjeta de amigo (perfil)", "Primer hueco de tarjetas de la barra inferior", "42% del alto de la barra; la imagen util es estrecha", "Huecos 2 y 4 a 7 quedan vacios: aun no hay tarjetas de amigos"),
    ("recursos", "icon_prev.png", "Retroceder entre amigos (<<)", "A la izquierda de las tarjetas", "19% del alto de la barra", "En el original hay dos << apilados; aqui hay uno"),
    ("recursos", "icon_search.png", "Buscar amigos (lupa)", "Tercer hueco de tarjetas", "19% del alto de la barra", "En el original no tiene posicion fija en la barra inferior"),
    ("recursos", "icon_next.png", "Avanzar entre amigos (>>)", "A la derecha de las tarjetas", "19% del alto de la barra", "En el original hay dos >> apilados; aqui hay uno"),
    ("recursos", "icon_globe.png", "Globo terraqueo (mundo)", "Abajo a la derecha, el boton grande", "59% del alto de la barra", "Reducir junto con la barra en la CAPTURA_1"),
    ("recursos", "icon_storage.png", "Almacenamiento (cubos)", "Primer bache superior del cluster derecho", "30% del alto de la barra", "Orden original: cubos, cursor y X arriba"),
    ("recursos", "icon_move.png", "Mover estructuras (cursor)", "Segundo bache superior del cluster derecho", "30% del alto de la barra", "Orden original: cubos, cursor y X arriba"),
    ("recursos", "icon_unknown.png", "Sin funcion asignada (X roja)", "Tercer bache superior, mas pequena", "23% del alto de la barra", "En el original es la X de cancelar del cluster"),
    ("recursos", "icon_build.png", "Construccion (casco y martillo)", "Debajo de los cubos, a la izquierda del globo", "30% del alto de la barra", "Falta el boton de cascos azul/rojo: no hay PNG en recursos ni en extraidos"),
]

NO_PNG_ITEMS = [
    ("Boton de ajustes (engranaje)", "Arriba a la derecha, circular de 40 dp. Abre los botones de musica y sonido"),
    ("Boton de musica (nota)", "Junto al engranaje cuando se abre; activa/silencia la musica que suena sola"),
    ("Boton de sonido (altavoz)", "Junto al engranaje cuando se abre; activa/silencia los efectos"),
    ("Botones del dialogo de Scarlett: Continuar, Ver mision, Saltar y su confirmacion", "Texto Compose sobre la imagen 07"),
    ("Texto de estado", "Arriba a la izquierda bajo la barra superior; muestra mensajes del motor"),
    ("Panel de objeto seleccionado: Recolectar, Reclamar unidad, Mejorar, Reparar, Remover y botones de entrenamiento", "Tarjeta Compose abajo a la izquierda al tocar un edificio"),
    ("Overlay Construir: buscador, categorias y lista de edificios", "Panel Compose que cubre la pantalla; cada edificio usa su sprite de la lista de escena con 24 dp"),
    ("Overlays Almacén, Mapa, Perfil y Misiones", "Paneles Compose de solo texto"),
    ("Botones Construir aqui y Cancelar al colocar", "Compose sobre el terreno; el marcador McMannBulldozer_96.png no existe en los assets"),
    ("Terreno, caminos y agua", "Se dibujan con el motor (Rust/Kotlin), sin un unico PNG de pantalla"),
]

BOTTOM_ITEMS = [
    ("icon_prev.png", 0.056, 0.703, 0.19, 0.19),
    ("icon_card.png", 0.134, 0.703, 0.44, 0.44),
    ("icon_search.png", 0.290, 0.703, 0.19, 0.19),
    ("icon_next.png", 0.733, 0.703, 0.19, 0.19),
    ("icon_globe.png", 0.906, 0.681, 0.59, 0.59),
    ("icon_storage.png", 0.852, 0.303, 0.30, 0.30),
    ("icon_move.png", 0.908, 0.253, 0.30, 0.30),
    ("icon_unknown.png", 0.952, 0.325, 0.23, 0.23),
    ("icon_build.png", 0.811, 0.563, 0.30, 0.30),
    ("icon_flag.png", 0.145, 0.319, 0.26, 0.42),
]


def load_extracted(symbol):
    for candidate in (symbol, f"{symbol}.png"):
        direct = EXTRACTED / candidate
        if direct.is_file():
            return Image.open(direct).convert("RGBA")
    jpg = EXTRACTED / f"{symbol}.jpg"
    if not jpg.is_file():
        return None
    image = Image.open(jpg).convert("RGB")
    alpha_path = EXTRACTED / f"{symbol}.alpha.png"
    if alpha_path.is_file():
        alpha = Image.open(alpha_path).convert("RGBA").split()[3]
        image.putalpha(alpha)
    return image


def font(size):
    for candidate in FONT_CANDIDATES:
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def base_canvas():
    canvas = Image.new("RGBA", (1600, 720), (46, 78, 52, 255))
    if OLD_APK_SHOT.is_file():
        shot = Image.open(OLD_APK_SHOT).convert("RGB")
        crop = shot.crop((800, 245, 1525, 465))
        canvas.paste(crop, ((1600 - crop.width) // 2, 215))
    return canvas


def draw_bottom_bar(canvas, scale):
    width = canvas.width
    bar_height = int(width * 320 / 1344 * scale)
    top = canvas.height - bar_height
    bar = Image.open(RECURSOS / "bottom_bar.png").convert("RGBA").resize((width, bar_height), Image.LANCZOS)
    canvas.alpha_composite(bar, (0, top))
    for name, x_fraction, y_fraction, width_fraction, height_fraction in BOTTOM_ITEMS:
        icon = Image.open(RECURSOS / name).convert("RGBA")
        if name == "icon_flag.png":
            box_w, box_h = int(width * width_fraction), int(bar_height * height_fraction)
        else:
            box_w = box_h = int(bar_height * width_fraction)
        icon = icon.resize((box_w, box_h), Image.LANCZOS)
        cx, cy = int(width * x_fraction), top + int(bar_height * y_fraction)
        canvas.alpha_composite(icon, (cx - box_w // 2, cy - box_h // 2))
    return canvas


def label(canvas, text, box):
    draw = ImageDraw.Draw(canvas)
    draw.rectangle(box, fill=(10, 18, 24, 220))
    draw.text((box[0] + 14, box[1] + 10), text, font=font(30), fill=(255, 255, 255, 255))


def capture_one():
    canvas = draw_bottom_bar(base_canvas(), 0.60)
    label(canvas, "PROPUESTA 1 - barra inferior al 60% (botones en consecuencia)", (20, 16, 1080, 66))
    return canvas


def capture_two():
    canvas = draw_bottom_bar(base_canvas(), 1.0)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((20, 16, 1060, 92), radius=18, fill=(16, 24, 32, 225))
    items = [
        ("Coins_96.png", "4700", (255, 203, 0, 255)),
        ("WoodStack_04_96.png", "80", (222, 128, 84, 255)),
        ("Oil_96.png", "30", (201, 191, 206, 255)),
        ("Energy_96.png", "0", (127, 190, 164, 255)),
        ("Star_60.png", "Nv 1", (154, 197, 255, 255)),
    ]
    x = 44
    for symbol, value, color in items:
        icon = load_extracted(symbol).resize((48, 48), Image.LANCZOS)
        canvas.alpha_composite(icon, (int(x), 30))
        draw.text((x + 58, 38), value, font=font(36), fill=color)
        x += 58 + int(draw.textlength(value, font=font(36))) + 42
    label(canvas, "PROPUESTA 2 - arriba solo icono y cifra, sin fondo ni cajas", (20, 104, 1020, 154))
    return canvas


def main():
    parser = argparse.ArgumentParser(description="Inventario numerado de elementos en pantalla y capturas de propuesta")
    parser.add_argument("output", nargs="?", default="/storage/emulated/0/Empires and allies/review/elementos-en-pantalla-numerados")
    args = parser.parse_args()
    out = Path(args.output)
    out.mkdir(parents=True, exist_ok=True)

    rows = []
    number = 0
    for kind, file_name, name, where, scale, note in UI_ITEMS:
        number += 1
        copied = f"{number:02d}_{Path(file_name).stem}.png"
        if kind == "recursos":
            shutil.copyfile(RECURSOS / file_name, out / copied)
        else:
            image = load_extracted(file_name)
            if image is None:
                rows.append((number, name, copied + " (NO ENCONTRADO)", where, scale, note))
                continue
            image.save(out / copied)
        rows.append((number, name, copied, where, scale, note))

    scene = ROOT / "recovery/visual-ai/scene-graph-sample.json"
    elements = json.loads(scene.read_text(encoding="utf-8"))["elements"]
    counts = Counter(e["resource"]["symbol"] for e in elements if e["resource"]["symbol"])
    for symbol, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
        number += 1
        copied = f"{number:02d}_{Path(symbol).stem}.png"
        image = load_extracted(symbol)
        if image is None:
            rows.append((number, f"Objeto de escena {symbol}", copied + " (NO ENCONTRADO)", "Isla inicial", f"{count} instancias en la muestra de 507", "Sin fichero extraido usable"))
            continue
        image.save(out / copied)
        rows.append((number, f"Objeto de escena {symbol}", copied, "Isla inicial", f"{count} instancias en la muestra de 507", "Sprite del terreno/edificio tal cual se dibuja"))

    capture_one().convert("RGB").save(out / "CAPTURA_1_barra_inferior_pequena.png")
    capture_two().convert("RGB").save(out / "CAPTURA_2_barra_superior_solo_icono.png")
    if ORIGINAL_SHOT.is_file():
        shutil.copyfile(ORIGINAL_SHOT, out / "REF_original.jpg")
    if OLD_APK_SHOT.is_file():
        shutil.copyfile(OLD_APK_SHOT, out / "REF_apk_anterior.jpg")

    lines = [
        "# Elementos en pantalla, numerados",
        "",
        "Carpeta de revision: cada numero es un PNG para decir que quitar o hacer mas pequeno.",
        "Las CAPTURA_1 y CAPTURA_2 son vistas previas montadas con los assets reales (sin dispositivo emparejado no hay captura nueva del APK).",
        "",
        "| Num. | Elemento | Copia PNG | Donde se ve | Escala actual | Nota |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for number, name, copied, where, scale, note in rows:
        lines.append(f"| {number:02d} | {name} | {copied} | {where} | {scale} | {note} |")
    lines += ["", "## Sin PNG propio (Compose/texto en el codigo)", ""]
    for name, where in NO_PNG_ITEMS:
        lines.append(f"- {name}: {where}.")
    lines += [
        "",
        "## Capturas de propuesta",
        "",
        "- CAPTURA_1_barra_inferior_pequena.png: barra inferior y botones al 60% de alto, anclada abajo a todo ancho.",
        "- CAPTURA_2_barra_superior_solo_icono.png: arriba solo icono y cifra sobre fondo oscuro simple, sin el fondo PlayerStats ni las cajas claras sobre los numeros; la barra inferior se deja a escala actual para comparar.",
        "- REF_original.jpg: captura original de referencia. REF_apk_anterior.jpg: captura anterior del APK.",
        "",
    ]
    text = "\n".join(lines)
    (out / "00_INDICE.md").write_text(text, encoding="utf-8")
    (out / "00_INDICE.txt").write_text(text, encoding="utf-8")
    print(f"elementos={number} carpeta={out}")


if __name__ == "__main__":
    main()
