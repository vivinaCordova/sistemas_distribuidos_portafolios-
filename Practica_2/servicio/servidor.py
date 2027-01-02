from pathlib import Path
import json
import time


CARPETA = Path(__file__).resolve().parents[1] / "comunicación"
ENTRADA = CARPETA / "entrada_servidor.txt"
SALIDA = CARPETA / "salida_servidor.txt"
INTERVALO = 0.5


def leer_registros(ruta):
    """Lee solo registros JSON completos, dejando intacto el historial."""
    try:
        contenido = ruta.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []

    registros = []
    for linea in contenido.splitlines():
        if not linea.strip():
            continue
        try:
            registro = json.loads(linea)
        except json.JSONDecodeError:
            # Puede ser la última línea mientras otro proceso la está escribiendo.
            continue
        if isinstance(registro, dict) and "id" in registro:
            registros.append(registro)
    return registros


def atender_mensajes():
    CARPETA.mkdir(parents=True, exist_ok=True)
    ENTRADA.touch(exist_ok=True)
    SALIDA.touch(exist_ok=True)

    while True:
        respuestas = {registro["id"] for registro in leer_registros(SALIDA)}
        for solicitud in leer_registros(ENTRADA):
            identificador = solicitud["id"]
            if identificador in respuestas:
                continue
            mensaje = solicitud.get("mensaje", "")
            if not isinstance(mensaje, str):
                mensaje = str(mensaje)
            respuesta = {"id": identificador, "mensaje": mensaje.upper()}
            with SALIDA.open("a", encoding="utf-8") as archivo:
                archivo.write(json.dumps(respuesta, ensure_ascii=False) + "\n")
            respuestas.add(identificador)
            print(respuesta["mensaje"], flush=True)
        time.sleep(INTERVALO)


if __name__ == "__main__":
    atender_mensajes()
