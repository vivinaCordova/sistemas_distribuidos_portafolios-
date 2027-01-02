"""
Simulacion didactica de exclusion mutua distribuida.

No abre procesos ni usa sockets: representa el orden de las solicitudes y el
paso del tiempo para comparar los algoritmos sin depender de la red.
"""

import argparse
import math
from dataclasses import dataclass
from typing import List, Sequence, Tuple


@dataclass
class Nodo:
    """Estado de solicitudes y metricas de un nodo."""

    solicitud_en: float = 0.0
    atendidas: int = 0
    espera_total: float = 0.0
    espera_maxima: float = 0.0

    def entrar(self, ahora: float, duracion_sc: float) -> float:
        """Registra la entrada a la SC y devuelve el instante de salida."""
        espera = ahora - self.solicitud_en
        self.atendidas += 1
        self.espera_total += espera
        self.espera_maxima = max(self.espera_maxima, espera)
        return ahora + duracion_sc


@dataclass
class Ejecucion:
    """Una entrada individual de un nodo a la seccion critica."""

    numero: int
    nodo: int
    solicitud: float
    entrada: float
    salida: float


def crear_nodos(cantidad: int) -> List[Nodo]:
    # Inicialmente todos los nodos solicitan la seccion critica.
    return [Nodo() for _ in range(cantidad)]


def simular_centralizado(
    cantidad: int,
    ejecuciones: int,
    duracion_sc: float,
    inactividades: Sequence[float],
) -> Tuple[List[Nodo], List[Ejecucion]]:
    """El servidor atiende solicitudes en orden de llegada (FIFO)."""
    nodos = crear_nodos(cantidad)
    historial = []
    ahora = 0.0

    for numero in range(1, ejecuciones + 1):
        # El servidor escoge la solicitud mas antigua; el indice resuelve empates.
        elegido = min(range(cantidad), key=lambda i: (nodos[i].solicitud_en, i))
        ahora = max(ahora, nodos[elegido].solicitud_en)
        solicitud = nodos[elegido].solicitud_en
        salida = nodos[elegido].entrar(ahora, duracion_sc)
        historial.append(Ejecucion(numero, elegido, solicitud, ahora, salida))
        nodos[elegido].solicitud_en = salida + inactividades[elegido]
        ahora = salida

    return nodos, historial


def simular_ricart_agrawala(
    cantidad: int,
    ejecuciones: int,
    duracion_sc: float,
    inactividades: Sequence[float],
) -> Tuple[List[Nodo], List[Ejecucion]]:
    """Ordena solicitudes concurrentes por marca Lamport y desempata por nodo."""
    nodos = crear_nodos(cantidad)
    historial = []
    ahora = 0.0
    reloj_lamport = [0] * cantidad

    for numero in range(1, ejecuciones + 1):
        # En Ricart-Agrawala cada nodo asigna una marca al solicitar.
        # La hora simulada ordena llegadas; el reloj y el ID desempatan.
        elegido = min(
            range(cantidad), key=lambda i: (nodos[i].solicitud_en, reloj_lamport[i], i)
        )
        ahora = max(ahora, nodos[elegido].solicitud_en)
        solicitud = nodos[elegido].solicitud_en
        reloj_lamport[elegido] += 1
        salida = nodos[elegido].entrar(ahora, duracion_sc)
        historial.append(Ejecucion(numero, elegido, solicitud, ahora, salida))
        nodos[elegido].solicitud_en = salida + inactividades[elegido]
        ahora = salida

    return nodos, historial


def simular_anillo(
    cantidad: int,
    ejecuciones: int,
    duracion_sc: float,
    inactividades: Sequence[float],
    demora_token: float,
) -> Tuple[List[Nodo], List[Ejecucion]]:
    """Pasa el token en orden; el nodo entra solo si su solicitud ya esta lista."""
    nodos = crear_nodos(cantidad)
    historial = []
    ahora = 0.0
    poseedor = 0
    accesos = 0

    while accesos < ejecuciones:
        nodo = nodos[poseedor]
        if nodo.solicitud_en <= ahora:
            solicitud = nodo.solicitud_en
            salida = nodo.entrar(ahora, duracion_sc)
            historial.append(
                Ejecucion(accesos + 1, poseedor, solicitud, ahora, salida)
            )
            nodo.solicitud_en = salida + inactividades[poseedor]
            ahora = salida
            accesos += 1
        else:
            # El token sigue circulando aunque este nodo no tenga una solicitud.
            ahora += demora_token

        poseedor = (poseedor + 1) % cantidad

    return nodos, historial


def imprimir_resultados(
    nombre: str, nodos: Sequence[Nodo], historial: Sequence[Ejecucion]
) -> None:
    print("\n" + nombre)
    print("Ejecuciones (orden de entrada a la seccion critica):")
    print("N. | Nodo | Solicito (s) | Entro (s) | Espera (s) | Salio (s)")
    for evento in historial:
        espera = evento.entrada - evento.solicitud
        print(
            f"{evento.numero:>2} | {evento.nodo:>4} | "
            f"{evento.solicitud:>12.4f} | {evento.entrada:>9.4f} | "
            f"{espera:>10.4f} | {evento.salida:>9.4f}"
        )

    print("\nResumen por nodo:")
    print("Nodo | Accesos | Espera promedio (s) | Espera maxima (s)")
    for indice, nodo in enumerate(nodos):
        promedio = nodo.espera_total / nodo.atendidas if nodo.atendidas else 0.0
        print(
            f"{indice:>4} | {nodo.atendidas:>7} | "
            f"{promedio:>19.4f} | {nodo.espera_maxima:>15.4f}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compara exclusion mutua y el efecto del tiempo de inactividad."
    )
    parser.add_argument(
        "--algoritmo",
        choices=("todos", "centralizado", "ricart-agrawala", "anillo"),
        default="todos",
        help="Algoritmo a simular (por defecto: todos).",
    )
    parser.add_argument("--nodos", type=int, default=3, help="Cantidad de nodos.")
    parser.add_argument(
        "--ejecuciones",
        "--rondas",
        dest="ejecuciones",
        type=int,
        default=30,
        help="Numero total de entradas a la SC que se simulan (alias: --rondas).",
    )
    parser.add_argument(
        "--inactividad-agresor",
        type=float,
        default=0.0,
        help="Espera del nodo 0 antes de volver a solicitar (segundos simulados).",
    )
    parser.add_argument(
        "--inactividad-otros",
        type=float,
        default=0.25,
        help="Espera de cada nodo distinto del 0 antes de volver a solicitar.",
    )
    parser.add_argument(
        "--duracion-sc",
        type=float,
        default=0.05,
        help="Tiempo que cada nodo ocupa la seccion critica.",
    )
    parser.add_argument(
        "--demora-token",
        type=float,
        default=0.01,
        help="Demora de cada salto del token cuando no hay solicitud lista.",
    )
    args = parser.parse_args()

    if args.nodos < 2:
        parser.error("--nodos debe ser al menos 2.")
    if args.ejecuciones < 1:
        parser.error("--ejecuciones debe ser al menos 1.")
    tiempos = (
        args.inactividad_agresor,
        args.inactividad_otros,
        args.duracion_sc,
        args.demora_token,
    )
    if not all(math.isfinite(tiempo) for tiempo in tiempos):
        parser.error("Los tiempos deben ser valores finitos.")
    if min(tiempos) < 0:
        parser.error("Los tiempos no pueden ser negativos.")
    if args.demora_token == 0:
        parser.error("--demora-token debe ser mayor que cero para que avance el tiempo.")

    # Nodo 0 representa al proceso que solicita con mayor frecuencia.
    inactividades = [args.inactividad_agresor] + [
        args.inactividad_otros
    ] * (args.nodos - 1)

    simuladores = {
        "centralizado": (
            "Servidor centralizado",
            simular_centralizado,
        ),
        "ricart-agrawala": (
            "Ricart-Agrawala",
            simular_ricart_agrawala,
        ),
        "anillo": ("Anillo de token", simular_anillo),
    }
    seleccionados = (
        simuladores.keys() if args.algoritmo == "todos" else (args.algoritmo,)
    )

    for clave in seleccionados:
        nombre, simular = simuladores[clave]
        if clave == "anillo":
            resultado = simular(
                args.nodos,
                args.ejecuciones,
                args.duracion_sc,
                inactividades,
                args.demora_token,
            )
        else:
            resultado = simular(
                args.nodos, args.ejecuciones, args.duracion_sc, inactividades
            )
        nodos, historial = resultado
        imprimir_resultados(nombre, nodos, historial)



if __name__ == "__main__":
    main()