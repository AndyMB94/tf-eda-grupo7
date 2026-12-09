"""
main.py
Menú de consola del Sistema de Atención de Incidencias (usa la lógica de sistema.py).

Ejecutar:  python main.py
"""
import os
import sys

from generador_datos import generar, guardar
from red import Red, contar_equipos
from sistema import SistemaNOC

CARPETA_DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos")
LINEA = "─" * 78


def preparar_datos():
    if not os.path.exists(os.path.join(CARPETA_DATOS, "equipos.csv")):
        print("No hay datos: generando la red ficticia...")
        guardar(*generar(), carpeta=CARPETA_DATOS)
    return Red.desde_csv(CARPETA_DATOS)


def mostrar_resultado(r):
    marca = "✔" if r.ok else "✖"
    print(f"\n  {marca} {r.mensaje}   ({r.tiempo_ms:.3f} ms)")


def tabla_incidencias(incidencias, titulo):
    print(f"\n  {titulo}")
    print("  " + LINEA)
    if not incidencias:
        print("  (vacío)")
        return
    print(f"  {'#':>2}  {'Incidencia':<10} {'Nivel':<11} {'Equipo':<17} {'Afect.':>6} "
          f"{'Corp.':>5}  {'Estado':<9} {'Cuadrilla':<11}")
    for i, inc in enumerate(incidencias, 1):
        cuad = inc.cuadrilla.nombre if inc.cuadrilla else "-"
        print(f"  {i:>2}  {inc.codigo:<10} {inc.nombre_nivel:<11} {inc.equipo.codigo:<17} "
              f"{inc.afectados:>6} {inc.corporativos:>5}  {inc.estado:<9} {cuad:<11}")


def menu():
    red = preparar_datos()
    sistema = SistemaNOC(red)
    print(LINEA)
    print("  SISTEMA DE ATENCIÓN DE INCIDENCIAS · Fiberlux Tech (datos ficticios)")
    print(f"  Red cargada: {len(red.equipos)} equipos, {len(red.clientes)} clientes, "
          f"{len(red.olts())} OLT")
    print(LINEA)
    opciones = {
        "1": "Reportar la caída de un equipo",
        "2": "Ver cola de atención (priorizada)",
        "3": "Asignar la siguiente incidencia a la cuadrilla de turno",
        "4": "Cerrar incidencia de una cuadrilla",
        "5": "Consultar un cliente",
        "6": "Ver cuadrillas",
        "7": "Ver historial de incidencias cerradas",
        "8": "Deshacer la última acción",
        "9": "Ver ruta de un equipo hasta su OLT",
        "0": "Salir",
    }
    while True:
        print()
        for k, v in opciones.items():
            print(f"  [{k}] {v}")
        op = input("\n  Opción: ").strip()
        if op == "1":
            mostrar_resultado(sistema.reportar_caida(input("  Código del equipo caído: ")))
            tabla_incidencias(sistema.pendientes(), "COLA DE ATENCIÓN")
        elif op == "2":
            tabla_incidencias(sistema.pendientes(), "COLA DE ATENCIÓN")
        elif op == "3":
            mostrar_resultado(sistema.asignar_siguiente())
        elif op == "4":
            nombres = ", ".join(c.nombre for c in sistema.cuadrillas)
            mostrar_resultado(sistema.cerrar_siguiente(input(f"  Cuadrilla ({nombres}): ")))
        elif op == "5":
            mostrar_resultado(sistema.consultar_cliente(input("  Código del cliente (ej. C00073): ")))
        elif op == "6":
            turno = sistema.cuadrillas.ver_turno()
            for c in sistema.cuadrillas:
                marca = "  ← turno" if c is turno else ""
                tabla_incidencias(list(c.cola_trabajo), f"{c.nombre.upper()}{marca}")
        elif op == "7":
            tabla_incidencias(sistema.cerradas(), "HISTORIAL (lista enlazada)")
        elif op == "8":
            mostrar_resultado(sistema.deshacer())
        elif op == "9":
            codigo = input("  Código del equipo: ")
            ruta = sistema.ruta(codigo)
            if ruta is None:
                print("\n  ✖ El equipo no existe.")
            else:
                equipo = red.buscar_equipo(codigo.strip().upper())
                print("\n  " + "  →  ".join(ruta))
                print(f"  Equipos que cuelgan de él (incluido): {contar_equipos(equipo)}")
        elif op == "0":
            print("  Hasta luego.")
            break
        else:
            print("  Opción no válida.")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")   # tildes y símbolos en Windows
    menu()
