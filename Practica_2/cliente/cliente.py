from pathlib import Path
import json
import time
import uuid


CARPETA = Path(__file__).resolve().parents[1] / "comunicación"
ENTRADA = CARPETA / "entrada_servidor.txt"
SALIDA = CARPETA / "salida_servidor.txt"
INTERVALO = 0.2


def leer_respuestas():
    try:
        contenido = SALIDA.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    respuestas = []
    for linea in contenido.splitlines():
        if not linea.strip():
            continue
        try:
            registro = json.loads(linea)
        except json.JSONDecodeError:
            continue
        if isinstance(registro, dict) and "id" in registro:
            respuestas.append(registro)
    return respuestas


def enviar_mensaje(mensaje):
    CARPETA.mkdir(parents=True, exist_ok=True)
    ENTRADA.touch(exist_ok=True)
    SALIDA.touch(exist_ok=True)
    identificador = str(uuid.uuid4())
    solicitud = {"id": identificador, "mensaje": mensaje}
    with ENTRADA.open("a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(solicitud, ensure_ascii=False) + "\n")

    while True:
        for respuesta in leer_respuestas():
            if respuesta["id"] == identificador:
                return respuesta.get("mensaje", "")
        time.sleep(INTERVALO)


if __name__ == "__main__":
    print(enviar_mensaje(input("Ingrese mensaje: ")))
