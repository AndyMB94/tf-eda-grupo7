"""
red.py
Carga la red y los clientes desde los CSV, arma la jerarquía
OLT -> SP1 -> SP2 -> ONT -> cliente y ofrece los recorridos.

Unidad 3 del curso: recursividad (y su comparación con la versión iterativa).
"""
import csv
import os

from algoritmos import busqueda_binaria, quicksort
from estructuras import Pila
from modelos import ONT, Cliente, Equipo


def _codigo(x):
    return x.codigo


class Red:
    def __init__(self):
        self.equipos = []      # arreglo ordenado por código
        self.clientes = []     # arreglo ordenado por código

    # ------------------------------- CARGA -----------------------------------
    @classmethod
    def desde_csv(cls, carpeta):
        red = cls()
        with open(os.path.join(carpeta, "equipos.csv"), encoding="utf-8") as f:
            for fila in csv.DictReader(f):
                red.equipos.append(Equipo(fila["codigo"], fila["tipo"],
                                          fila["codigo_padre"] or None, fila.get("zona", "")))
        with open(os.path.join(carpeta, "clientes.csv"), encoding="utf-8") as f:
            for fila in csv.DictReader(f):
                red.clientes.append(Cliente(fila["codigo"], fila["nombre"], fila["segmento"],
                                            fila["codigo_ont"], fila.get("distrito", "")))
        red._preparar()
        return red

    def _preparar(self):
        """Ordena una sola vez con quicksort y enlaza la jerarquía con búsqueda binaria."""
        quicksort(self.equipos, clave=_codigo)
        quicksort(self.clientes, clave=_codigo)
        for equipo in self.equipos:
            if equipo.codigo_padre:
                padre = self.buscar_equipo(equipo.codigo_padre)
                if padre is None:
                    raise ValueError(f"El padre {equipo.codigo_padre} de {equipo.codigo} no existe")
                equipo.padre = padre
                padre.hijos.append(equipo)
        for cliente in self.clientes:
            ont = self.buscar_equipo(cliente.codigo_ont)
            if ont is None or ont.tipo != ONT:
                raise ValueError(f"La ONT {cliente.codigo_ont} del cliente {cliente.codigo} no existe")
            ont.cliente = cliente

    # ------------------------------- BÚSQUEDAS -------------------------------
    def buscar_equipo(self, codigo):
        i = busqueda_binaria(self.equipos, codigo, clave=_codigo)
        return None if i == -1 else self.equipos[i]

    def buscar_cliente(self, codigo):
        i = busqueda_binaria(self.clientes, codigo, clave=_codigo)
        return None if i == -1 else self.clientes[i]

    def olts(self):
        return [e for e in self.equipos if e.padre is None]


# ------------------------------- RECORRIDOS -----------------------------------

def clientes_afectados(equipo):
    """
    RECURSIVO. Devuelve los clientes que dependen de `equipo`.
    Caso base: el equipo es una ONT -> devuelve su cliente.
    Caso recursivo: junta los clientes de cada hijo.
    Complejidad: O(k), k = cantidad de equipos que cuelgan del equipo.
    """
    if equipo.tipo == ONT:                                   # caso base
        return [equipo.cliente] if equipo.cliente else []
    lista = []
    for hijo in equipo.hijos:                                # caso recursivo
        lista.extend(clientes_afectados(hijo))
    return lista


def clientes_afectados_iterativo(equipo):
    """ITERATIVO con una Pila propia. Mismo resultado y mismo orden O(k)."""
    lista = []
    pila = Pila()
    pila.apilar(equipo)
    while not pila.esta_vacia():
        actual = pila.desapilar()
        if actual.tipo == ONT:
            if actual.cliente:
                lista.append(actual.cliente)
        else:
            for i in range(len(actual.hijos) - 1, -1, -1):   # al revés para respetar el orden
                pila.apilar(actual.hijos[i])
    return lista


def contar_equipos(equipo):
    """RECURSIVO. Cuenta el equipo y todos los que cuelgan de él."""
    total = 1
    for hijo in equipo.hijos:
        total += contar_equipos(hijo)
    return total


def ruta_hasta_olt(equipo):
    """RECURSIVO. Ruta desde la OLT hasta el equipo: ['OLT-01', 'SP1-01-03', ...]."""
    if equipo.padre is None:                                 # caso base: llegamos a la OLT
        return [equipo.codigo]
    return ruta_hasta_olt(equipo.padre) + [equipo.codigo]


def esta_bajo_equipo_caido(equipo):
    """RECURSIVO. ¿Algún ancestro del equipo está caído?"""
    if equipo.padre is None:
        return False
    if equipo.padre.estado == "CAIDO":
        return True
    return esta_bajo_equipo_caido(equipo.padre)
