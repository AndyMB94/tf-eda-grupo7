"""
benchmark.py
Prueba de eficiencia: compara cada algoritmo eficiente con su versión ingenua
midiendo el tiempo real (time.perf_counter) con volúmenes crecientes de datos.

  1. Ordenar incidencias por prioridad: burbuja / selección / inserción vs quicksort
  2. Buscar clientes por código: búsqueda lineal vs binaria (iterativa y recursiva)
  3. Clientes afectados: recorrido recursivo vs iterativo con pila

Ejecutar:  python benchmark.py            (completo, tarda ~1-2 minutos)
           python benchmark.py --rapido   (tamaños pequeños, para probar)
Resultados: carpeta resultados/ (CSV + gráficos PNG si hay matplotlib).
"""
import argparse
import csv
import os
import random
import statistics
import time

from algoritmos import (burbuja, busqueda_binaria, busqueda_binaria_recursiva,
                        busqueda_lineal, comparaciones_binaria, insercion, quicksort,
                        seleccion)
from generador_datos import generar
from modelos import Cliente, Equipo, clave_prioridad
from red import Red, clientes_afectados, clientes_afectados_iterativo

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultados")


class IncidenciaPrueba:
    """Incidencia liviana con los campos que usa la clave de prioridad."""
    __slots__ = ("nivel", "afectados", "corporativos", "numero")

    def __init__(self, numero, rnd):
        self.numero = numero
        self.nivel = rnd.randint(1, 4)
        self.afectados = rnd.randint(1, 256)
        self.corporativos = rnd.randint(0, 8)


def cronometrar(funcion, repeticiones=1):
    """Devuelve la mediana del tiempo (en segundos) de varias ejecuciones."""
    tiempos = []
    for _ in range(repeticiones):
        t0 = time.perf_counter()
        funcion()
        tiempos.append(time.perf_counter() - t0)
    return statistics.median(tiempos)


def bench_ordenamiento(tamanos_cuadraticos, tamanos_quicksort, filas):
    print("\n1) ORDENAR INCIDENCIAS POR PRIORIDAD (clave compuesta)")
    print(f"   {'n':>7} {'Burbuja':>11} {'Selección':>11} {'Inserción':>11} {'Quicksort':>11} {'Veces':>8}")
    for n in sorted(set(tamanos_cuadraticos) | set(tamanos_quicksort)):
        rnd = random.Random(n)
        base = [IncidenciaPrueba(i, rnd) for i in range(n)]
        rnd.shuffle(base)
        esperado = sorted(base, key=clave_prioridad)
        t_q = cronometrar(lambda: quicksort(base[:], clave_prioridad), repeticiones=5)
        copia = base[:]
        quicksort(copia, clave_prioridad)
        assert copia == esperado, "quicksort no ordenó bien"
        fila = {"prueba": "ordenamiento", "n": n, "quicksort_s": t_q}
        texto_b = texto_s = texto_i = veces = "-"
        if n in tamanos_cuadraticos:
            fila["burbuja_s"] = cronometrar(lambda: burbuja(base[:], clave_prioridad))
            fila["seleccion_s"] = cronometrar(lambda: seleccion(base[:], clave_prioridad))
            fila["insercion_s"] = cronometrar(lambda: insercion(base[:], clave_prioridad))
            texto_b, texto_s, texto_i = (f"{fila['burbuja_s']:.4f}s", f"{fila['seleccion_s']:.4f}s",
                                         f"{fila['insercion_s']:.4f}s")
            veces = f"{fila['burbuja_s'] / t_q:,.0f}x"
        print(f"   {n:>7,} {texto_b:>11} {texto_s:>11} {texto_i:>11} {t_q:>10.4f}s {veces:>8}")
        filas.append(fila)


def bench_busqueda(tamanos, consultas, filas):
    print(f"\n2) BUSCAR {consultas:,} CLIENTES POR CÓDIGO (arreglo ordenado)")
    print(f"   {'n':>7} {'Lineal':>11} {'Binaria':>11} {'Bin. recur.':>11} {'Veces':>8} {'Máx. comp.':>10}")
    for n in tamanos:
        arreglo = [f"C{i:06d}" for i in range(1, n + 1)]      # ya ordenado por código
        rnd = random.Random(n)
        buscados = [f"C{rnd.randint(1, int(n * 1.1)):06d}" for _ in range(consultas)]  # ~10 % no existen
        for b in buscados[:50]:
            assert busqueda_lineal(arreglo, b) == busqueda_binaria(arreglo, b) == busqueda_binaria_recursiva(arreglo, b)
        t_l = cronometrar(lambda: [busqueda_lineal(arreglo, b) for b in buscados])
        t_b = cronometrar(lambda: [busqueda_binaria(arreglo, b) for b in buscados], 5)
        t_r = cronometrar(lambda: [busqueda_binaria_recursiva(arreglo, b) for b in buscados], 5)
        print(f"   {n:>7,} {t_l:>10.4f}s {t_b:>10.4f}s {t_r:>10.4f}s {t_l / t_b:>7,.0f}x "
              f"{comparaciones_binaria(n):>10}")
        filas.append({"prueba": "busqueda", "n": n, "lineal_s": t_l, "binaria_s": t_b,
                      "binaria_recursiva_s": t_r, "max_comparaciones": comparaciones_binaria(n)})


def red_en_memoria(n_olts):
    equipos, clientes = generar(n_olts)
    red = Red()
    red.equipos = [Equipo(e["codigo"], e["tipo"], e["codigo_padre"] or None) for e in equipos]
    red.clientes = [Cliente(c["codigo"], c["nombre"], c["segmento"], c["codigo_ont"]) for c in clientes]
    red._preparar()
    return red


def bench_recursion(olts_por_prueba, filas):
    print("\n3) CLIENTES AFECTADOS POR LA CAÍDA DE CADA OLT: recursivo vs iterativo")
    print(f"   {'OLT':>5} {'Clientes':>9} {'Recursivo':>11} {'Iterativo':>11}")
    for n_olts in olts_por_prueba:
        red = red_en_memoria(n_olts)
        olts = red.olts()
        assert all(clientes_afectados(o) == clientes_afectados_iterativo(o) for o in olts[:3])
        t_r = cronometrar(lambda: [clientes_afectados(o) for o in olts], 5)
        t_i = cronometrar(lambda: [clientes_afectados_iterativo(o) for o in olts], 5)
        print(f"   {n_olts:>5} {len(red.clientes):>9,} {t_r:>10.4f}s {t_i:>10.4f}s")
        filas.append({"prueba": "recursion", "n": len(red.clientes), "recursivo_s": t_r,
                      "iterativo_s": t_i})


def guardar_csv(filas):
    os.makedirs(CARPETA, exist_ok=True)
    columnas = []
    for f in filas:
        for k in f:
            if k not in columnas:
                columnas.append(k)
    ruta = os.path.join(CARPETA, "benchmark.csv")
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columnas)
        w.writeheader()
        w.writerows(filas)
    print(f"\nResultados guardados en {ruta}")


def graficar(filas):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("(matplotlib no está instalado: no se generan gráficos)")
        return
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
                         "axes.spines.top": False, "axes.spines.right": False})
    colores = {"ingenuo": "#C0392B", "ingenuo2": "#E67E22", "ingenuo3": "#B7950B",
               "eficiente": "#1F6FB2", "eficiente2": "#5DADE2"}

    orden = [f for f in filas if f["prueba"] == "ordenamiento" and "burbuja_s" in f]
    if orden:
        fig, ax = plt.subplots(figsize=(8, 4.6))
        n = [f["n"] for f in orden]
        ax.plot(n, [f["burbuja_s"] for f in orden], "o-", color=colores["ingenuo"], label="Burbuja O(n²)")
        ax.plot(n, [f["seleccion_s"] for f in orden], "o-", color=colores["ingenuo2"], label="Selección O(n²)")
        ax.plot(n, [f["insercion_s"] for f in orden], "o-", color=colores["ingenuo3"], label="Inserción O(n²)")
        ax.plot(n, [f["quicksort_s"] for f in orden], "o-", color=colores["eficiente"], lw=2.5,
                label="Quicksort O(n log n)")
        ax.set_title("Ordenar incidencias por prioridad: tiempo según la cantidad", loc="left", weight="bold")
        ax.set_xlabel("Cantidad de incidencias (n)")
        ax.set_ylabel("Tiempo (segundos)")
        ax.grid(axis="y", alpha=0.3)
        ax.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(os.path.join(CARPETA, "grafico_ordenamiento.png"), dpi=200)
        plt.close(fig)

    busq = [f for f in filas if f["prueba"] == "busqueda"]
    if busq:
        fig, ax = plt.subplots(figsize=(8, 4.6))
        n = [f["n"] for f in busq]
        ax.plot(n, [f["lineal_s"] for f in busq], "o-", color=colores["ingenuo"], label="Búsqueda lineal O(n)")
        ax.plot(n, [f["binaria_s"] for f in busq], "o-", color=colores["eficiente"], lw=2.5,
                label="Búsqueda binaria O(log n)")
        ax.set_title("Buscar 1 000 clientes por código: tiempo según la cantidad", loc="left", weight="bold")
        ax.set_xlabel("Cantidad de clientes (n)")
        ax.set_ylabel("Tiempo total (segundos)")
        ax.grid(axis="y", alpha=0.3)
        ax.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(os.path.join(CARPETA, "grafico_busqueda.png"), dpi=200)
        plt.close(fig)

    rec = [f for f in filas if f["prueba"] == "recursion"]
    if rec:
        fig, ax = plt.subplots(figsize=(8, 4.6))
        n = [f["n"] for f in rec]
        ax.plot(n, [f["recursivo_s"] for f in rec], "o-", color=colores["eficiente"], lw=2.5, label="Recursivo")
        ax.plot(n, [f["iterativo_s"] for f in rec], "o-", color=colores["eficiente2"], label="Iterativo con pila")
        ax.set_title("Clientes afectados: recursivo vs iterativo (ambos O(n))", loc="left", weight="bold")
        ax.set_xlabel("Cantidad de clientes en la red")
        ax.set_ylabel("Tiempo (segundos)")
        ax.grid(axis="y", alpha=0.3)
        ax.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(os.path.join(CARPETA, "grafico_recursion.png"), dpi=200)
        plt.close(fig)
    print(f"Gráficos guardados en {CARPETA}/")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rapido", action="store_true", help="tamaños pequeños")
    args = parser.parse_args()
    filas = []
    if args.rapido:
        bench_ordenamiento([200, 500, 1000], [200, 500, 1000, 5000], filas)
        bench_busqueda([1000, 5000, 10000], 200, filas)
        bench_recursion([4, 16], filas)
    else:
        bench_ordenamiento([1000, 2000, 4000, 8000, 16000], [1000, 2000, 4000, 8000, 16000, 50000], filas)
        bench_busqueda([1000, 5000, 10000, 25000, 50000], 1000, filas)
        bench_recursion([10, 50, 100, 200], filas)
    guardar_csv(filas)
    graficar(filas)
