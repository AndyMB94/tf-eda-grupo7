"""
modelos.py
Entidades del dominio (Equipo, Cliente, Cuadrilla, Incidencia) y la política
de priorización P1-P4 descrita en la sección 6.6 del informe.
"""
from datetime import datetime

from estructuras import Cola

# Tipos de equipo, de arriba hacia abajo en la jerarquía de la red.
OLT, SP1, SP2, ONT = "OLT", "SP1", "SP2", "ONT"
OPERATIVO, CAIDO, AFECTADO = "OPERATIVO", "CAIDO", "AFECTADO"
CORPORATIVO, RESIDENCIAL = "CORPORATIVO", "RESIDENCIAL"
PENDIENTE, ASIGNADA, CERRADA = "PENDIENTE", "ASIGNADA", "CERRADA"

NOMBRE_NIVEL = {1: "P1 Crítica", 2: "P2 Alta", 3: "P3 Media", 4: "P4 Baja"}
# Tiempos objetivo referenciales (Tabla 10 del informe), no son SLA oficiales.
TIEMPO_ASIGNAR = {1: "15 min", 2: "30 min", 3: "2 h", 4: "4 h"}
TIEMPO_REPONER = {1: "4 h", 2: "8 h", 3: "24 h", 4: "48 h"}


class Equipo:
    """Un nodo de la red: OLT, splitter primario (SP1), secundario (SP2) u ONT."""

    def __init__(self, codigo, tipo, codigo_padre=None, zona=""):
        self.codigo = codigo
        self.tipo = tipo
        self.codigo_padre = codigo_padre
        self.zona = zona
        self.estado = OPERATIVO
        self.padre = None          # referencia al Equipo padre
        self.hijos = []            # arreglo de equipos hijos
        self.cliente = None        # solo las ONT tienen un cliente

    def __repr__(self):
        return f"Equipo({self.codigo}, {self.tipo})"


class Cliente:
    def __init__(self, codigo, nombre, segmento, codigo_ont, distrito=""):
        self.codigo = codigo
        self.nombre = nombre
        self.segmento = segmento
        self.codigo_ont = codigo_ont
        self.distrito = distrito
        self.estado = OPERATIVO
        self.incidencia = None     # incidencia abierta en la que está, si hay

    def es_corporativo(self):
        return self.segmento == CORPORATIVO

    def __repr__(self):
        return f"Cliente({self.codigo})"


class Cuadrilla:
    """Equipo de técnicos de campo con su propia cola de trabajo (FIFO)."""

    def __init__(self, nombre):
        self.nombre = nombre
        self.cola_trabajo = Cola()

    def __repr__(self):
        return f"Cuadrilla({self.nombre})"


class Incidencia:
    """Agrupa en un solo registro a todos los clientes afectados por una caída."""

    def __init__(self, numero, equipo, clientes):
        self.numero = numero
        self.equipo = equipo
        self.clientes = clientes                   # arreglo de Cliente
        self.afectados = len(clientes)
        self.corporativos = sum(1 for c in clientes if c.es_corporativo())
        self.hora = datetime.now()
        self.estado = PENDIENTE
        self.cuadrilla = None
        self.nivel_base = nivel_base(equipo.tipo, self.afectados)
        self.nivel = calcular_nivel(self)

    @property
    def codigo(self):
        return f"INC-{self.numero:04d}"

    @property
    def nombre_nivel(self):
        return NOMBRE_NIVEL[self.nivel]

    def __repr__(self):
        return f"Incidencia({self.codigo}, P{self.nivel}, {self.afectados} afectados)"


# ------------------------- POLÍTICA DE PRIORIZACIÓN -------------------------

def nivel_base(tipo_equipo, afectados):
    """Regla 1 (Tabla 10): nivel según el tipo de equipo y la cantidad de afectados."""
    if tipo_equipo == OLT or afectados >= 100:
        return 1
    if tipo_equipo == SP1 or afectados >= 20:
        return 2
    if tipo_equipo == SP2 or afectados >= 2:
        return 3
    return 4


def cumple_regla_corporativa(cliente):
    """
    Regla 2: condición comercial que eleva la prioridad.
    La redactará el área responsable (contrato vigente, servicio con SLA, etc.).
    Mientras tanto, la cumple todo cliente del segmento corporativo.
    Cambiar SOLO esta función basta para aplicar la regla oficial en todo el sistema.
    """
    return cliente.es_corporativo()


def calcular_nivel(incidencia):
    """Nivel final: el nivel base sube uno si algún afectado cumple la regla corporativa."""
    nivel = incidencia.nivel_base
    for cliente in incidencia.clientes:
        if cumple_regla_corporativa(cliente):
            return max(1, nivel - 1)
    return nivel


def clave_prioridad(incidencia):
    """
    Regla 3 (desempate). Clave compuesta para quicksort, de menor a mayor:
    nivel (P1 primero), más afectados, más corporativos y, al final, la más antigua.
    El número de incidencia es único, así que nunca hay dos claves iguales.
    """
    return (incidencia.nivel, -incidencia.afectados, -incidencia.corporativos, incidencia.numero)
