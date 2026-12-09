"""
estructuras.py
Estructuras de datos del curso, programadas a mano (sin deque, dict ni list
como estructura principal): Nodo, ListaEnlazada, Cola, ColaCircular y Pila.

Unidad 2 del curso: listas, colas (simple y circular) y pilas.
"""


class Nodo:
    """Nodo simple: guarda un dato y la referencia al siguiente nodo."""

    def __init__(self, dato):
        self.dato = dato
        self.siguiente = None


# ---------------------------------------------------------------------------
# Lista enlazada simple
# Uso en la solución: historial de incidencias cerradas.
# ---------------------------------------------------------------------------
class ListaEnlazada:
    def __init__(self):
        self.cabeza = None
        self.cola = None          # referencia al último nodo: insertar al final es O(1)
        self._tamano = 0

    def agregar_final(self, dato):
        """Inserta al final en O(1) gracias a la referencia al último nodo."""
        nuevo = Nodo(dato)
        if self.cabeza is None:
            self.cabeza = nuevo
        else:
            self.cola.siguiente = nuevo
        self.cola = nuevo
        self._tamano += 1

    def eliminar_ultimo(self):
        """Quita y devuelve el último elemento. O(n): hay que llegar al penúltimo."""
        if self.cabeza is None:
            return None
        if self.cabeza is self.cola:
            dato = self.cabeza.dato
            self.cabeza = self.cola = None
            self._tamano = 0
            return dato
        actual = self.cabeza
        while actual.siguiente is not self.cola:
            actual = actual.siguiente
        dato = self.cola.dato
        actual.siguiente = None
        self.cola = actual
        self._tamano -= 1
        return dato

    def esta_vacia(self):
        return self.cabeza is None

    def __len__(self):
        return self._tamano

    def __iter__(self):
        """Recorre la lista desde la cabeza: O(n)."""
        actual = self.cabeza
        while actual is not None:
            yield actual.dato
            actual = actual.siguiente


# ---------------------------------------------------------------------------
# Cola simple (FIFO) con nodos enlazados
# Uso: cola de atención y cola de trabajo de cada cuadrilla.
# ---------------------------------------------------------------------------
class Cola:
    def __init__(self):
        self.frente = None
        self.final = None
        self._tamano = 0

    def encolar(self, dato):
        """Agrega al final. O(1)."""
        nuevo = Nodo(dato)
        if self.final is None:
            self.frente = nuevo
        else:
            self.final.siguiente = nuevo
        self.final = nuevo
        self._tamano += 1

    def encolar_al_frente(self, dato):
        """Agrega al frente (se usa al deshacer el cierre de una incidencia). O(1)."""
        nuevo = Nodo(dato)
        nuevo.siguiente = self.frente
        self.frente = nuevo
        if self.final is None:
            self.final = nuevo
        self._tamano += 1

    def desencolar(self):
        """Saca el elemento del frente. O(1)."""
        if self.frente is None:
            return None
        dato = self.frente.dato
        self.frente = self.frente.siguiente
        if self.frente is None:
            self.final = None
        self._tamano -= 1
        return dato

    def ver_frente(self):
        return None if self.frente is None else self.frente.dato

    def quitar(self, dato):
        """Quita un elemento específico (se usa al deshacer). O(n)."""
        anterior, actual = None, self.frente
        while actual is not None:
            if actual.dato == dato:
                if anterior is None:
                    self.frente = actual.siguiente
                else:
                    anterior.siguiente = actual.siguiente
                if actual is self.final:
                    self.final = anterior
                self._tamano -= 1
                return True
            anterior, actual = actual, actual.siguiente
        return False

    def vaciar_en_arreglo(self):
        """Desencola todo y lo devuelve en un arreglo (para ordenarlo con quicksort)."""
        arreglo = []
        while not self.esta_vacia():
            arreglo.append(self.desencolar())
        return arreglo

    def esta_vacia(self):
        return self.frente is None

    def __len__(self):
        return self._tamano

    def __iter__(self):
        actual = self.frente
        while actual is not None:
            yield actual.dato
            actual = actual.siguiente


# ---------------------------------------------------------------------------
# Cola circular sobre un arreglo de tamaño fijo
# Uso: ronda de turnos entre cuadrillas. El índice "turno" avanza y vuelve
# al inicio con el operador módulo, sin mover ningún elemento.
# ---------------------------------------------------------------------------
class ColaCircular:
    def __init__(self, capacidad):
        self.datos = [None] * capacidad
        self.capacidad = capacidad
        self.cantidad = 0
        self.turno = 0            # índice del elemento al que le toca

    def agregar(self, dato):
        if self.cantidad == self.capacidad:
            raise OverflowError("La cola circular está llena")
        self.datos[(self.turno + self.cantidad) % self.capacidad] = dato
        self.cantidad += 1

    def siguiente(self):
        """Devuelve el elemento de turno y avanza el turno. O(1)."""
        if self.cantidad == 0:
            return None
        dato = self.datos[self.turno]
        self.turno = (self.turno + 1) % self.cantidad
        return dato

    def retroceder(self):
        """Devuelve el turno una posición (se usa al deshacer una asignación)."""
        if self.cantidad:
            self.turno = (self.turno - 1) % self.cantidad

    def ver_turno(self):
        return None if self.cantidad == 0 else self.datos[self.turno]

    def __len__(self):
        return self.cantidad

    def __iter__(self):
        for i in range(self.cantidad):
            yield self.datos[i]


# ---------------------------------------------------------------------------
# Pila (LIFO) con nodos enlazados
# Uso: acciones del operador para "deshacer" y recorrido iterativo de la red.
# ---------------------------------------------------------------------------
class Pila:
    def __init__(self):
        self.cima = None
        self._tamano = 0

    def apilar(self, dato):
        """Coloca en la cima. O(1)."""
        nuevo = Nodo(dato)
        nuevo.siguiente = self.cima
        self.cima = nuevo
        self._tamano += 1

    def desapilar(self):
        """Saca el elemento de la cima. O(1)."""
        if self.cima is None:
            return None
        dato = self.cima.dato
        self.cima = self.cima.siguiente
        self._tamano -= 1
        return dato

    def ver_cima(self):
        return None if self.cima is None else self.cima.dato

    def esta_vacia(self):
        return self.cima is None

    def __len__(self):
        return self._tamano

    def __iter__(self):
        actual = self.cima
        while actual is not None:
            yield actual.dato
            actual = actual.siguiente
