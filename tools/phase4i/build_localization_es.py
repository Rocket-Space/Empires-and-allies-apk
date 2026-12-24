#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "android-native/app/src/main/assets/game-data/localization.json"
DEFAULT_OUTPUT = ROOT / "android-native/app/src/main/assets/game-data/localization_es.json"

ES_TUT = {
    "tut_step03_06": "Ahora haz clic en él tres veces para terminar de construirlo.",
    "tut_step05_02": "No puedes ganar esta pelea solo. ¡Usa una mejora!",
    "tut_step05_03": "Selecciona la mejora de abajo.",
    "tut_step05_04": "¡Ahora selecciona una unidad enemiga!",
    "tut_step07_02": "Antes de entrar en batalla, deberías elegir aliados que te ayuden.",
    "tut_step07_04": "Selecciona a tu aliado para recibir ayuda.",
    "tut_stepA01_01": "Toca el retrato enemigo y luego selecciona Atacar para empezar la batalla.",
    "tut_stepA01_02": "¡Ataca a esas tropas enemigas!",
    "tut_stepA02_06": "Selecciona la Artillería de cañón para enviarla a la batalla.",
    "tut_stepA02_08": "Selecciona los Soldados cadetes para enviarlos a la batalla.",
    "tut_stepA02_10": "¡Todo listo, Comandante! Pulsa el botón «Luchar».",
    "tut_stepA02_12": "La Artillería de cañón es más fuerte contra el Tanque Vintage. Haz clic para seleccionarla.",
    "tut_stepA02_14": "¡Ahora ataca!",
    "tut_stepA02_16": "¡Impacto directo! Haz coincidir estos símbolos de clase en combate para tener más éxito.",
    "tut_stepA03_00": "Necesitamos refuerzos. Empecemos con un cuartel nuevo.",
    "tut_stepA03_02": "La general Scarlett reportando. Empecemos construyendo un cuartel nuevo.",
    "tut_stepA03_04": "Coloca los cimientos del cuartel en el suelo.",
    "tut_stepA06_02": "Haz clic en el retrato enemigo y selecciona ¡Luchar ahora! para enfrentarte al capitán Krunsch.",
    "tut_stepA06_04": "Comandante, recuerda usar los símbolos de clase como guía al elegir unidades.",
    "tut_stepA07_02": "El enemigo nunca duerme, así que sigamos reconstruyendo. Busca nuevas tareas a la izquierda.",
    "tut_stepA09_02": "Haz clic en Volver a casa cuando estés listo para dejar la isla de Steele.",
}


def main():
    parser = argparse.ArgumentParser(description="Genera localization_es.json desde localization.json")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    args = parser.parse_args()
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    for key, text in ES_TUT.items():
        if key in data:
            data[key] = {"text": text, "resolved": True}
    output = Path(args.output)
    output.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(ES_TUT)} tut_ traducidas -> {output}")


if __name__ == "__main__":
    main()
