"""
algoritmos.py
Algoritmos de ordenamiento y búsqueda de la Unidad 4, programados a mano.

Todos reciben un parámetro `clave`: una función que extrae de cada elemento
el valor por el que se ordena o se busca (por ejemplo, el código del cliente).

- Versiones de referencia (ingenuas): burbuja, selección, inserción, búsqueda lineal.
- Versiones eficientes: quicksort, búsqueda binaria (iterativa y recursiva).
"""
import sys

# Quicksort es recursivo; subimos el límite por seguridad con arreglos grandes.
sys.setrecursionlimit(10000)


def _identidad(x):
    return x


# ----------------------------- ORDENAMIENTO ---------------------------------

def burbuja(arreglo, clave=_identidad):
    """Ordena en el lugar. O(n²): compara pares vecinos y los intercambia."""
    n = len(arreglo)
    for i in range(n - 1):
        hubo_cambio = False
        for j in range(n - 1 - i):
            if clave(arreglo[j]) > clave(arreglo[j + 1]):
                arreglo[j], arreglo[j + 1] = arreglo[j + 1], arreglo[j]
                hubo_cambio = True
        if not hubo_cambio:          # ya está ordenado
            break
    return arreglo


def seleccion(arreglo, clave=_identidad):
    """Ordena en el lugar. O(n²): busca el menor y lo pone al inicio."""
    n = len(arreglo)
    for i in range(n - 1):
        menor = i
        for j in range(i + 1, n):
            if clave(arreglo[j]) < clave(arreglo[menor]):
                menor = j
        arreglo[i], arreglo[menor] = arreglo[menor], arreglo[i]
    return arreglo


def insercion(arreglo, clave=_identidad):
    """Ordena en el lugar. O(n²) en general, casi O(n) si ya está casi ordenado."""
    for i in range(1, len(arreglo)):
        actual = arreglo[i]
        k = clave(actual)
        j = i - 1
        while j >= 0 and clave(arreglo[j]) > k:
            arreglo[j + 1] = arreglo[j]
            j -= 1
        arreglo[j + 1] = actual
    return arreglo


def _particionar(arreglo, inicio, fin, clave):
    """Partición de Hoare con pivote en el elemento central."""
    pivote = clave(arreglo[(inicio + fin) // 2])
    i, j = inicio - 1, fin + 1
    while True:
        i += 1
        while clave(arreglo[i]) < pivote:
            i += 1
        j -= 1
        while clave(arreglo[j]) > pivote:
            j -= 1
        if i >= j:
            return j
        arreglo[i], arreglo[j] = arreglo[j], arreglo[i]


def _quicksort(arreglo, inicio, fin, clave):
    if inicio >= fin:                               # caso base: 0 o 1 elemento
        return
    p = _particionar(arreglo, inicio, fin, clave)
    _quicksort(arreglo, inicio, p, clave)           # caso recursivo: mitad izquierda
    _quicksort(arreglo, p + 1, fin, clave)          # caso recursivo: mitad derecha


def quicksort(arreglo, clave=_identidad):
    """Ordena en el lugar. O(n log n) en promedio (Hoare, 1962)."""
    _quicksort(arreglo, 0, len(arreglo) - 1, clave)
    return arreglo


# ------------------------------- BÚSQUEDA -----------------------------------

def busqueda_lineal(arreglo, valor, clave=_identidad):
    """Revisa uno por uno. O(n). Devuelve la posición o -1."""
    for i in range(len(arreglo)):
        if clave(arreglo[i]) == valor:
            return i
    return -1


def busqueda_binaria(arreglo, valor, clave=_identidad):
    """Sobre un arreglo ORDENADO por `clave`. O(log n). Devuelve la posición o -1."""
    inicio, fin = 0, len(arreglo) - 1
    while inicio <= fin:
        medio = (inicio + fin) // 2                 # división entera
        k = clave(arreglo[medio])
        if k == valor:
            return medio
        if k < valor:
            inicio = medio + 1
        else:
            fin = medio - 1
    return -1


def busqueda_binaria_recursiva(arreglo, valor, clave=_identidad, inicio=0, fin=None):
    """Misma búsqueda binaria escrita de forma recursiva (para comparar)."""
    if fin is None:
        fin = len(arreglo) - 1
    if inicio > fin:                                # caso base: no está
        return -1
    medio = (inicio + fin) // 2
    k = clave(arreglo[medio])
    if k == valor:                                  # caso base: encontrado
        return medio
    if k < valor:
        return busqueda_binaria_recursiva(arreglo, valor, clave, medio + 1, fin)
    return busqueda_binaria_recursiva(arreglo, valor, clave, inicio, medio - 1)


def comparaciones_binaria(n):
    """Máximo de comparaciones de la búsqueda binaria en n elementos: ⌊log2 n⌋ + 1."""
    pasos = 0
    while n > 0:
        n //= 2
        pasos += 1
    return pasos


def busqueda_binaria_con_pasos(arreglo, valor, clave=_identidad):
    """Igual que busqueda_binaria, pero también devuelve cuántas comparaciones hizo
    (se muestra en la interfaz para explicar el algoritmo)."""
    inicio, fin, pasos = 0, len(arreglo) - 1, 0
    while inicio <= fin:
        pasos += 1
        medio = (inicio + fin) // 2
        k = clave(arreglo[medio])
        if k == valor:
            return medio, pasos
        if k < valor:
            inicio = medio + 1
        else:
            fin = medio - 1
    return -1, pasos
