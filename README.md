# Sistema de Atención de Incidencias de Red · Grupo 7

Trabajo final de **Estructuras de Datos y Algoritmos (IS207)**, UPC EPE, 2026-15.
Integrantes: Andy Ayrton Mallcco Bohorquez y Abigail Fernanda Ticlavilca Camac.

Cuando cae un equipo de la red de fibra óptica, el programa **identifica a todos los clientes
afectados (recursividad), crea una sola incidencia con nivel P1–P4 y ordena la cola de atención
(quicksort)** para que se atienda primero la falla de mayor impacto.

> Todos los datos son **ficticios**: los genera `generador_datos.py`. No se usa información real de la empresa.

## Requisitos

- Python 3.9 o superior (Tkinter viene incluido en el instalador de Windows).
- Opcional, para los gráficos: `pip install matplotlib`

## Cómo ejecutar

```bash
python generador_datos.py   # crea datos/equipos.csv y datos/clientes.csv (6 OLT, 1 536 clientes)
python gui.py               # interfaz gráfica (recomendada para la demo)
python main.py              # menú de consola (misma lógica)
python pruebas.py           # 17 pruebas automáticas
python benchmark.py         # mediciones de eficiencia (~2 min) -> resultados/
```

## Estructura del proyecto

| Archivo | Responsabilidad | Temas del curso |
|---|---|---|
| `estructuras.py` | Nodo, ListaEnlazada, Cola, ColaCircular, Pila (programadas a mano) | Unidad 2 |
| `algoritmos.py` | Burbuja, selección, inserción, quicksort; búsqueda lineal y binaria | Unidad 4 (y 3) |
| `modelos.py` | Equipo, Cliente, Cuadrilla, Incidencia y política de priorización P1–P4 | — |
| `red.py` | Carga los CSV, arma la jerarquía y recorre la red (recursivo e iterativo) | Unidad 3 |
| `sistema.py` | Lógica: reportar, priorizar, asignar, cerrar, consultar, deshacer | Todas |
| `main.py` | Menú de consola | — |
| `gui.py` | Interfaz gráfica Tkinter sobre la misma lógica | — |
| `generador_datos.py` | Genera los CSV ficticios | — |
| `benchmark.py` | Mide tiempos y genera tablas y gráficos | Unidad 4 |
| `pruebas.py` | Pruebas automáticas (comparan con las funciones de Python) | — |

La lógica (`sistema.py`) está separada de las interfaces (`main.py`, `gui.py`): ambas usan
exactamente las mismas funciones.

## Datos

- `datos/equipos.csv`: `codigo, tipo (OLT/SP1/SP2/ONT), codigo_padre, zona`
- `datos/clientes.csv`: `codigo, nombre, segmento (CORPORATIVO/RESIDENCIAL), codigo_ont, distrito`
- Forma de la red: 1 OLT → 8 SP1 → 4 SP2 → 8 ONT ⇒ 256 clientes por OLT, 32 por SP1, 8 por SP2.

## Casos de la demostración

| Equipo | Afectados | Nivel |
|---|---|---|
| `SP2-01-03-02` | 8 (1 corporativo) | P3 → sube a **P2** |
| `SP1-02-05` | 32 (8 corporativos) | P2 → sube a **P1** |
| `OLT-04` | 256 | **P1** |
| `ONT-03-01-01-01` | 1 | **P4** |

## Resultados de eficiencia (benchmark.py)

| Prueba | n | Ingenuo | Eficiente | Veces |
|---|---|---|---|---|
| Ordenar incidencias: burbuja vs quicksort | 16 000 | 24,08 s | 0,037 s | 657× |
| Buscar 1 000 clientes: lineal vs binaria | 50 000 | 0,90 s | 0,0014 s | 637× |

(Los tiempos varían según la computadora; la diferencia relativa se mantiene.)
