"""
pruebas.py
Pruebas automáticas: comparan cada estructura y algoritmo propio con el
resultado esperado (funciones de Python), y verifican la política y el sistema.

Ejecutar:  python pruebas.py
"""
import random
import unittest

from algoritmos import (burbuja, busqueda_binaria, busqueda_binaria_recursiva,
                        busqueda_lineal, comparaciones_binaria, insercion, quicksort,
                        seleccion)
from estructuras import Cola, ColaCircular, ListaEnlazada, Pila
from generador_datos import generar
from modelos import Cliente, Equipo, nivel_base
from red import (Red, clientes_afectados, clientes_afectados_iterativo, contar_equipos,
                 ruta_hasta_olt)
from sistema import SistemaNOC


def red_demo():
    equipos, clientes = generar(6)
    red = Red()
    red.equipos = [Equipo(e["codigo"], e["tipo"], e["codigo_padre"] or None) for e in equipos]
    red.clientes = [Cliente(c["codigo"], c["nombre"], c["segmento"], c["codigo_ont"]) for c in clientes]
    red._preparar()
    return red


class PruebasEstructuras(unittest.TestCase):
    def test_cola_fifo(self):
        c = Cola()
        for i in range(5):
            c.encolar(i)
        self.assertEqual([c.desencolar() for _ in range(5)], [0, 1, 2, 3, 4])
        self.assertTrue(c.esta_vacia())

    def test_cola_quitar_y_frente(self):
        c = Cola()
        for x in "abc":
            c.encolar(x)
        c.quitar("c")
        c.encolar_al_frente("z")
        self.assertEqual(list(c), ["z", "a", "b"])
        self.assertEqual(len(c), 3)

    def test_pila_lifo(self):
        p = Pila()
        for i in range(5):
            p.apilar(i)
        self.assertEqual([p.desapilar() for _ in range(5)], [4, 3, 2, 1, 0])
        self.assertIsNone(p.desapilar())

    def test_cola_circular_rota(self):
        cc = ColaCircular(3)
        for x in "ABC":
            cc.agregar(x)
        self.assertEqual([cc.siguiente() for _ in range(7)], list("ABCABCA"))
        cc.retroceder()
        self.assertEqual(cc.siguiente(), "A")

    def test_lista_enlazada(self):
        l = ListaEnlazada()
        for i in range(4):
            l.agregar_final(i)
        self.assertEqual(list(l), [0, 1, 2, 3])
        self.assertEqual(l.eliminar_ultimo(), 3)
        self.assertEqual(list(l), [0, 1, 2])
        self.assertEqual(len(l), 3)


class PruebasAlgoritmos(unittest.TestCase):
    def test_ordenamientos_igual_que_sorted(self):
        rnd = random.Random(1)
        for n in (0, 1, 2, 10, 200):
            datos = [rnd.randint(0, 50) for _ in range(n)]
            for algoritmo in (burbuja, seleccion, insercion, quicksort):
                self.assertEqual(algoritmo(datos[:]), sorted(datos), algoritmo.__name__)

    def test_quicksort_con_clave_y_ordenados(self):
        datos = list(range(1000))
        self.assertEqual(quicksort(datos[::-1]), datos)          # peor caso de pivote fijo
        tuplas = [(random.randint(1, 4), -random.randint(1, 99), i) for i in range(500)]
        self.assertEqual(quicksort(tuplas[:]), sorted(tuplas))

    def test_busquedas(self):
        arreglo = list(range(0, 1000, 3))
        for valor in (-1, 0, 3, 500, 501, 999, 1200):
            esperado = arreglo.index(valor) if valor in arreglo else -1
            self.assertEqual(busqueda_lineal(arreglo, valor), esperado)
            self.assertEqual(busqueda_binaria(arreglo, valor), esperado)
            self.assertEqual(busqueda_binaria_recursiva(arreglo, valor), esperado)

    def test_comparaciones_binaria(self):
        self.assertEqual(comparaciones_binaria(50000), 16)


class PruebasRedYPolitica(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.red = red_demo()

    def test_cantidad_de_afectados(self):
        self.assertEqual(len(clientes_afectados(self.red.buscar_equipo("OLT-01"))), 256)
        self.assertEqual(len(clientes_afectados(self.red.buscar_equipo("SP1-02-05"))), 32)
        self.assertEqual(len(clientes_afectados(self.red.buscar_equipo("SP2-01-03-02"))), 8)
        self.assertEqual(len(clientes_afectados(self.red.buscar_equipo("ONT-01-01-01-01"))), 1)

    def test_recursivo_igual_iterativo(self):
        for codigo in ("OLT-03", "SP1-04-02", "SP2-05-01-01"):
            e = self.red.buscar_equipo(codigo)
            self.assertEqual(clientes_afectados(e), clientes_afectados_iterativo(e))

    def test_ruta_y_conteo(self):
        e = self.red.buscar_equipo("ONT-01-03-02-05")
        self.assertEqual(ruta_hasta_olt(e), ["OLT-01", "SP1-01-03", "SP2-01-03-02", "ONT-01-03-02-05"])
        self.assertEqual(contar_equipos(self.red.buscar_equipo("OLT-01")), 1 + 8 + 32 + 256)

    def test_nivel_base(self):
        self.assertEqual(nivel_base("OLT", 1), 1)
        self.assertEqual(nivel_base("SP2", 120), 1)
        self.assertEqual(nivel_base("SP1", 5), 2)
        self.assertEqual(nivel_base("SP2", 8), 3)
        self.assertEqual(nivel_base("ONT", 1), 4)


class PruebasSistema(unittest.TestCase):
    def setUp(self):
        self.s = SistemaNOC(red_demo())

    def test_casos_de_la_demo(self):
        self.assertEqual(self.s.reportar_caida("SP2-01-03-02").dato.nivel, 2)   # P3 -> P2
        self.assertEqual(self.s.reportar_caida("SP1-02-05").dato.nivel, 1)      # P2 -> P1
        self.assertEqual(self.s.reportar_caida("OLT-04").dato.nivel, 1)
        orden = [i.equipo.codigo for i in self.s.pendientes()]
        self.assertEqual(orden, ["OLT-04", "SP1-02-05", "SP2-01-03-02"])

    def test_no_duplica_ni_acepta_invalidos(self):
        self.assertTrue(self.s.reportar_caida("SP1-02-05").ok)
        self.assertFalse(self.s.reportar_caida("SP2-02-05-01").ok)   # ya está en INC abierta
        self.assertFalse(self.s.reportar_caida("SP1-02-05").ok)      # ya caído
        self.assertFalse(self.s.reportar_caida("NO-EXISTE").ok)
        r = self.s.reportar_caida("OLT-02")                          # solo los clientes nuevos
        self.assertEqual(r.dato.afectados, 256 - 32)

    def test_ciclo_completo_y_deshacer(self):
        self.s.reportar_caida("SP2-01-03-02")
        self.s.asignar_siguiente()
        cuadrilla = self.s.asignadas()[0].cuadrilla.nombre
        self.assertTrue(self.s.cerrar_siguiente(cuadrilla).ok)
        self.assertEqual(len(self.s.historial), 1)
        self.s.deshacer()                                            # deshace CERRAR
        self.assertEqual(len(self.s.historial), 0)
        self.s.deshacer()                                            # deshace ASIGNAR
        self.assertEqual(len(self.s.pendientes()), 1)
        self.s.deshacer()                                            # deshace REPORTAR
        self.assertEqual(len(self.s.pendientes()), 0)
        self.assertEqual(self.s.red.buscar_equipo("SP2-01-03-02").estado, "OPERATIVO")
        self.assertFalse(self.s.deshacer().ok)

    def test_consulta_cliente(self):
        inc = self.s.reportar_caida("SP2-01-03-02").dato
        cliente = inc.clientes[0]
        r = self.s.consultar_cliente(cliente.codigo)
        self.assertIn("AFECTADO", r.mensaje)
        self.assertFalse(self.s.consultar_cliente("C99999").ok)


if __name__ == "__main__":
    unittest.main(verbosity=2)
