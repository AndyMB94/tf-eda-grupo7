"""
sistema.py
Lógica del sistema (la "capa de negocio"). La usan por igual el menú de consola
(main.py) y la interfaz gráfica (gui.py).

Flujo principal (Figura 6 del informe): reportar la caída de un equipo.
"""
import time
from datetime import datetime

from algoritmos import quicksort
from estructuras import Cola, ColaCircular, ListaEnlazada, Pila
from modelos import (AFECTADO, ASIGNADA, CAIDO, CERRADA, OPERATIVO, PENDIENTE,
                     Cuadrilla, Incidencia, clave_prioridad)
from red import clientes_afectados, ruta_hasta_olt

REPORTAR, ASIGNAR, CERRAR = "REPORTAR", "ASIGNAR", "CERRAR"


def _clientes(n, sufijo=""):
    if n == 1:
        return f"1 cliente{' ' + sufijo if sufijo else ''}"
    return f"{n} clientes{' ' + sufijo + 's' if sufijo else ''}"


class Resultado:
    """Respuesta de cada operación: si salió bien, el mensaje y el tiempo que tomó."""

    def __init__(self, ok, mensaje, dato=None, tiempo_ms=0.0):
        self.ok = ok
        self.mensaje = mensaje
        self.dato = dato
        self.tiempo_ms = tiempo_ms


def _cronometrado(funcion):
    """Mide cuánto tarda cada operación (se muestra en la interfaz)."""
    def envoltura(self, *args, **kwargs):
        t0 = time.perf_counter()
        resultado = funcion(self, *args, **kwargs)
        resultado.tiempo_ms = (time.perf_counter() - t0) * 1000
        self._registrar(resultado.mensaje, resultado.ok)
        return resultado
    envoltura.__name__ = funcion.__name__
    envoltura.__doc__ = funcion.__doc__
    return envoltura


class SistemaNOC:
    def __init__(self, red, nombres_cuadrillas=("Cuadrilla A", "Cuadrilla B", "Cuadrilla C")):
        self.red = red
        self.cola_atencion = Cola()                         # incidencias pendientes
        self.cuadrillas = ColaCircular(len(nombres_cuadrillas))
        for nombre in nombres_cuadrillas:
            self.cuadrillas.agregar(Cuadrilla(nombre))
        self.historial = ListaEnlazada()                    # incidencias cerradas
        self.acciones = Pila()                              # para deshacer
        self.contador = 0
        self.bitacora = []                                  # mensajes para mostrar

    def _registrar(self, mensaje, ok=True):
        self.bitacora.append((datetime.now().strftime("%H:%M:%S"), mensaje, ok))

    # --------------------------- REPORTAR UNA CAÍDA --------------------------
    @_cronometrado
    def reportar_caida(self, codigo):
        """Algoritmo central: buscar, validar, recorrer, filtrar, crear, priorizar."""
        codigo = codigo.strip().upper()
        equipo = self.red.buscar_equipo(codigo)                     # búsqueda binaria
        if equipo is None:
            return Resultado(False, f"El equipo {codigo} no existe.")
        if equipo.estado == CAIDO:
            return Resultado(False, f"El equipo {codigo} ya está reportado como caído.")

        afectados = clientes_afectados(equipo)                      # recursividad
        nuevos = [c for c in afectados if c.incidencia is None]
        if not nuevos:
            abierta = afectados[0].incidencia.codigo if afectados else "-"
            return Resultado(False, f"Los clientes de {codigo} ya están en una incidencia "
                                    f"abierta ({abierta}). No se crea un duplicado.")

        self.contador += 1
        incidencia = Incidencia(self.contador, equipo, nuevos)       # nivel P1-P4
        equipo.estado = CAIDO
        for cliente in nuevos:
            cliente.estado = AFECTADO
            cliente.incidencia = incidencia
        self.cola_atencion.encolar(incidencia)                      # cola
        self.reordenar_pendientes()                                 # quicksort
        self.acciones.apilar((REPORTAR, incidencia, None))          # pila
        return Resultado(True, f"{incidencia.codigo} creada: {equipo.codigo} con "
                               f"{_clientes(incidencia.afectados, 'afectado')}, "
                               f"{incidencia.nombre_nivel}.", incidencia)

    def reordenar_pendientes(self):
        """Vacía la cola en un arreglo, lo ordena con quicksort y lo vuelve a encolar."""
        arreglo = self.cola_atencion.vaciar_en_arreglo()
        quicksort(arreglo, clave=clave_prioridad)
        for incidencia in arreglo:
            self.cola_atencion.encolar(incidencia)

    # --------------------------- ASIGNAR Y CERRAR ----------------------------
    @_cronometrado
    def asignar_siguiente(self):
        """La incidencia más grave pasa a la cuadrilla de turno (cola circular)."""
        if self.cola_atencion.esta_vacia():
            return Resultado(False, "No hay incidencias pendientes.")
        incidencia = self.cola_atencion.desencolar()
        cuadrilla = self.cuadrillas.siguiente()
        cuadrilla.cola_trabajo.encolar(incidencia)
        incidencia.estado = ASIGNADA
        incidencia.cuadrilla = cuadrilla
        self.acciones.apilar((ASIGNAR, incidencia, cuadrilla))
        return Resultado(True, f"{incidencia.codigo} ({incidencia.nombre_nivel}) asignada "
                               f"a {cuadrilla.nombre}.", incidencia)

    @_cronometrado
    def cerrar_siguiente(self, nombre_cuadrilla):
        """La cuadrilla cierra la incidencia que tiene al frente de su cola."""
        cuadrilla = self.buscar_cuadrilla(nombre_cuadrilla)
        if cuadrilla is None:
            return Resultado(False, f"No existe la cuadrilla {nombre_cuadrilla}.")
        incidencia = cuadrilla.cola_trabajo.desencolar()
        if incidencia is None:
            return Resultado(False, f"{cuadrilla.nombre} no tiene incidencias asignadas.")
        incidencia.estado = CERRADA
        incidencia.hora_cierre = datetime.now()
        self._restablecer(incidencia)
        self.historial.agregar_final(incidencia)                    # lista enlazada
        self.acciones.apilar((CERRAR, incidencia, cuadrilla))
        return Resultado(True, f"{incidencia.codigo} cerrada por {cuadrilla.nombre}: "
                               f"{_clientes(incidencia.afectados)} con servicio restablecido.",
                         incidencia)

    # ------------------------------- DESHACER --------------------------------
    @_cronometrado
    def deshacer(self):
        """Revierte la última acción del operador (la de la cima de la pila)."""
        accion = self.acciones.desapilar()
        if accion is None:
            return Resultado(False, "No hay acciones para deshacer.")
        tipo, incidencia, cuadrilla = accion
        if tipo == REPORTAR:
            self.cola_atencion.quitar(incidencia)
            self._restablecer(incidencia)
            texto = f"se anuló el reporte de {incidencia.codigo}"
        elif tipo == ASIGNAR:
            cuadrilla.cola_trabajo.quitar(incidencia)
            self.cuadrillas.retroceder()
            incidencia.estado = PENDIENTE
            incidencia.cuadrilla = None
            self.cola_atencion.encolar(incidencia)
            self.reordenar_pendientes()
            texto = f"{incidencia.codigo} vuelve a la cola de atención"
        else:  # CERRAR
            self.historial.eliminar_ultimo()
            cuadrilla.cola_trabajo.encolar_al_frente(incidencia)
            incidencia.estado = ASIGNADA
            incidencia.equipo.estado = CAIDO
            for cliente in incidencia.clientes:
                cliente.estado = AFECTADO
                cliente.incidencia = incidencia
            texto = f"{incidencia.codigo} vuelve a {cuadrilla.nombre}"
        return Resultado(True, f"Deshacer {tipo}: {texto}.", incidencia)

    def _restablecer(self, incidencia):
        incidencia.equipo.estado = OPERATIVO
        for cliente in incidencia.clientes:
            cliente.estado = OPERATIVO
            cliente.incidencia = None

    # ------------------------------- CONSULTAS -------------------------------
    @_cronometrado
    def consultar_cliente(self, codigo):
        """Soporte Técnico ubica a un cliente con búsqueda binaria."""
        codigo = codigo.strip().upper()
        cliente = self.red.buscar_cliente(codigo)
        if cliente is None:
            return Resultado(False, f"El cliente {codigo} no existe.")
        if cliente.incidencia is None:
            return Resultado(True, f"{cliente.codigo} ({cliente.nombre}): servicio operativo.",
                             cliente)
        inc = cliente.incidencia
        quien = inc.cuadrilla.nombre if inc.cuadrilla else "en cola de atención"
        return Resultado(True, f"{cliente.codigo} ({cliente.nombre}): AFECTADO por "
                               f"{inc.codigo}, {inc.nombre_nivel}, {quien}.", cliente)

    def ruta(self, codigo):
        equipo = self.red.buscar_equipo(codigo.strip().upper())
        return None if equipo is None else ruta_hasta_olt(equipo)

    def buscar_cuadrilla(self, nombre):
        for cuadrilla in self.cuadrillas:
            if cuadrilla.nombre.lower() == nombre.strip().lower():
                return cuadrilla
        return None

    def pendientes(self):
        return list(self.cola_atencion)

    def asignadas(self):
        return [inc for c in self.cuadrillas for inc in c.cola_trabajo]

    def cerradas(self):
        return list(self.historial)
