"""
generador_datos.py
Genera los archivos datos/equipos.csv y datos/clientes.csv con DATOS FICTICIOS.
No se usa ninguna información real de la empresa.

Forma de la red (GPON, como en el informe):
  1 OLT -> 8 splitters primarios (SP1) -> 4 secundarios (SP2) c/u -> 8 ONT c/u
  => 256 clientes por OLT, 32 por SP1 y 8 por SP2.

Uso:
  python generador_datos.py              # 6 OLT (1 536 clientes), para la demo
  python generador_datos.py --olts 200   # red grande para pruebas
"""
import argparse
import csv
import os
import random

SP1_POR_OLT, SP2_POR_SP1, ONT_POR_SP2 = 8, 4, 8
ZONAS = ["Miraflores", "San Isidro", "Santiago de Surco", "La Molina", "Lince",
         "Jesús María", "San Borja", "Magdalena", "Pueblo Libre", "San Miguel"]
NOMBRES = ["Lucía", "Carlos", "María", "José", "Ana", "Luis", "Rosa", "Jorge", "Carmen",
           "Miguel", "Elena", "Pedro", "Sofía", "Diego", "Valeria", "Renzo", "Paola", "Hugo"]
APELLIDOS = ["Quispe", "Flores", "Rojas", "Torres", "Ramos", "Castillo", "Vargas", "Mendoza",
             "Chávez", "Huamán", "Salazar", "Paredes", "Gutiérrez", "Campos", "Ríos", "Vega"]
EMPRESA_A = ["Comercial", "Inversiones", "Servicios", "Distribuidora", "Consultora",
             "Logística", "Industrias", "Clínica", "Colegio", "Estudio"]
EMPRESA_B = ["Andes", "Pacífico", "Horizonte", "Nova", "Altamira", "Sol de Lima",
             "Vértice", "Aurora", "Cumbre", "Alameda", "Puerto Azul", "Kallpa"]

# Casos fijos de la demostración (los mismos que cita el informe).
DEMO_SP2_UN_CORPORATIVO = "SP2-01-03-02"   # 8 clientes, 1 corporativo  -> P3 sube a P2
DEMO_SP1_OCHO_CORPORATIVOS = "SP1-02-05"   # 32 clientes, 8 corporativos -> P2 sube a P1


def generar(n_olts=6, semilla=7, prob_corporativo=0.15):
    """Devuelve (equipos, clientes) como listas de filas (diccionarios)."""
    rnd = random.Random(semilla)
    equipos, clientes = [], []
    numero_cliente = 0
    for o in range(1, n_olts + 1):
        zona = ZONAS[(o - 1) % len(ZONAS)]
        olt = f"OLT-{o:02d}"
        equipos.append({"codigo": olt, "tipo": "OLT", "codigo_padre": "", "zona": zona})
        for s1 in range(1, SP1_POR_OLT + 1):
            sp1 = f"SP1-{o:02d}-{s1:02d}"
            equipos.append({"codigo": sp1, "tipo": "SP1", "codigo_padre": olt, "zona": zona})
            for s2 in range(1, SP2_POR_SP1 + 1):
                sp2 = f"SP2-{o:02d}-{s1:02d}-{s2:02d}"
                equipos.append({"codigo": sp2, "tipo": "SP2", "codigo_padre": sp1, "zona": zona})
                for n in range(1, ONT_POR_SP2 + 1):
                    ont = f"ONT-{o:02d}-{s1:02d}-{s2:02d}-{n:02d}"
                    equipos.append({"codigo": ont, "tipo": "ONT", "codigo_padre": sp2, "zona": zona})
                    numero_cliente += 1
                    corporativo = _segmento(rnd, sp1, sp2, n, s2, prob_corporativo)
                    clientes.append({
                        "codigo": f"C{numero_cliente:05d}",
                        "nombre": _nombre(rnd, corporativo),
                        "segmento": "CORPORATIVO" if corporativo else "RESIDENCIAL",
                        "codigo_ont": ont,
                        "distrito": zona,
                    })
    return equipos, clientes


def _segmento(rnd, sp1, sp2, n, s2, prob):
    if sp2 == DEMO_SP2_UN_CORPORATIVO:
        return n == 1                              # exactamente 1 corporativo de 8
    if sp1 == DEMO_SP1_OCHO_CORPORATIVOS:
        return n <= 2                              # 2 por cada SP2 x 4 = 8 de 32
    return rnd.random() < prob


def _nombre(rnd, corporativo):
    if corporativo:
        return f"{rnd.choice(EMPRESA_A)} {rnd.choice(EMPRESA_B)} S.A.C."
    return f"{rnd.choice(NOMBRES)} {rnd.choice(APELLIDOS)} {rnd.choice(APELLIDOS)}"


def guardar(equipos, clientes, carpeta="datos"):
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, "equipos.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["codigo", "tipo", "codigo_padre", "zona"])
        w.writeheader()
        w.writerows(equipos)
    with open(os.path.join(carpeta, "clientes.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["codigo", "nombre", "segmento", "codigo_ont", "distrito"])
        w.writeheader()
        w.writerows(clientes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Genera datos ficticios de la red.")
    parser.add_argument("--olts", type=int, default=6)
    parser.add_argument("--semilla", type=int, default=7)
    parser.add_argument("--salida", default="datos")
    args = parser.parse_args()
    eq, cl = generar(args.olts, args.semilla)
    guardar(eq, cl, args.salida)
    corp = sum(1 for c in cl if c["segmento"] == "CORPORATIVO")
    print(f"Generados {len(eq)} equipos y {len(cl)} clientes ({corp} corporativos) en '{args.salida}/'.")
