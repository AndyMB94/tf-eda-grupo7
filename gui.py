"""
gui.py
Interfaz gráfica (Tkinter) del Sistema de Atención de Incidencias.
Usa exactamente la misma lógica que el menú de consola (sistema.py).

Ejecutar:  python gui.py
"""
import os
import random
import threading
import time
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from algoritmos import (burbuja, busqueda_binaria, busqueda_binaria_con_pasos,
                        busqueda_lineal, quicksort)
from generador_datos import generar, guardar
from modelos import CAIDO, ONT, TIEMPO_ASIGNAR, TIEMPO_REPONER, clave_prioridad
from red import Red, contar_equipos, ruta_hasta_olt
from sistema import SistemaNOC

CARPETA_DATOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos")

# Paleta
NAVY, NAVY_2 = "#1F3A5F", "#2C4F7C"
FONDO, TARJETA, BORDE = "#F3F5F8", "#FFFFFF", "#DDE3EA"
TEXTO, TEXTO_2 = "#1E2A33", "#5B6B7A"
ACENTO = "#1F6FB2"
NIVEL_FONDO = {1: "#FADBD8", 2: "#FDEBD0", 3: "#FCF3CF", 4: "#EEF1F4"}
NIVEL_TEXTO = {1: "#922B21", 2: "#9C5A12", 3: "#7D6608", 4: "#4D5B66"}
ROJO, NARANJA, VERDE = "#C0392B", "#D68910", "#1E8449"
DEMO = ["SP2-01-03-02", "SP1-02-05", "OLT-04", "ONT-03-01-01-01"]


def _n(cantidad, palabra):
    return f"{cantidad} {palabra}" if cantidad == 1 else f"{cantidad:,} {palabra}s"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sistema de Atención de Incidencias · NOC · Grupo 7")
        ancho, alto = self.winfo_screenwidth(), self.winfo_screenheight()
        self.geometry(f"{min(1500, ancho - 40)}x{min(900, alto - 80)}+10+10")
        self.minsize(1100, 680)
        try:
            self.state("zoomed")          # maximizada en Windows
        except tk.TclError:
            pass
        self.configure(bg=FONDO)
        self._fuentes()
        self._estilos()

        if not os.path.exists(os.path.join(CARPETA_DATOS, "equipos.csv")):
            guardar(*generar(), carpeta=CARPETA_DATOS)
        self.red = Red.desde_csv(CARPETA_DATOS)
        self.sistema = SistemaNOC(self.red)

        self._encabezado()
        self._barra_estado()
        self.nb = ttk.Notebook(self, style="App.TNotebook")
        self.nb.pack(fill="both", expand=True, padx=16, pady=(8, 0))
        self._pestana_operacion()
        self._pestana_red()
        self._pestana_eficiencia()
        self._pestana_bitacora()
        self.bind_all("<Control-z>", lambda e: self.deshacer())
        self.refrescar()

    # ------------------------------------------------------------ estilo ----
    def _fuentes(self):
        familias = set(tkfont.families())
        base = next((f for f in ("Segoe UI", "Inter", "Helvetica Neue", "DejaVu Sans")
                     if f in familias), "TkDefaultFont")
        mono = next((f for f in ("Consolas", "Cascadia Mono", "DejaVu Sans Mono")
                     if f in familias), "TkFixedFont")
        self.f = {
            "titulo": (base, 17, "bold"), "sub": (base, 10), "h2": (base, 12, "bold"),
            "txt": (base, 10), "txt_b": (base, 10, "bold"), "chico": (base, 9),
            "kpi": (base, 20, "bold"), "mono": (mono, 10),
        }

    def _estilos(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=FONDO, foreground=TEXTO, font=self.f["txt"])
        s.configure("Tarjeta.TFrame", background=TARJETA)
        s.configure("TLabel", background=TARJETA)
        s.configure("Fondo.TLabel", background=FONDO)
        s.configure("H2.TLabel", background=TARJETA, font=self.f["h2"])
        s.configure("Sub.TLabel", background=TARJETA, foreground=TEXTO_2, font=self.f["chico"])
        s.configure("App.TNotebook", background=FONDO, borderwidth=0)
        s.configure("App.TNotebook.Tab", padding=(18, 8), font=self.f["txt_b"],
                    background="#E4E9EF", foreground=TEXTO_2, borderwidth=0)
        s.map("App.TNotebook.Tab", background=[("selected", TARJETA)],
              foreground=[("selected", NAVY)])
        s.configure("Primario.TButton", font=self.f["txt_b"], foreground="white",
                    background=ACENTO, borderwidth=0, padding=(12, 7))
        s.map("Primario.TButton", background=[("active", "#185A91"), ("pressed", "#134A78")])
        s.configure("Secundario.TButton", font=self.f["txt"], background="#E8EEF5",
                    foreground=NAVY, borderwidth=0, padding=(10, 6))
        s.map("Secundario.TButton", background=[("active", "#D6E2EF")])
        s.configure("Chip.TButton", font=self.f["chico"], background="#EEF3F8",
                    foreground=ACENTO, borderwidth=0, padding=(8, 3))
        s.map("Chip.TButton", background=[("active", "#DCE8F4")])
        s.configure("Treeview", background=TARJETA, fieldbackground=TARJETA, rowheight=26,
                    borderwidth=0, font=self.f["txt"])
        s.configure("Treeview.Heading", background="#EEF1F5", foreground=TEXTO_2,
                    font=self.f["txt_b"], borderwidth=0, padding=(6, 5))
        s.map("Treeview", background=[("selected", "#CFE2F3")], foreground=[("selected", TEXTO)])
        s.configure("TEntry", padding=6)
        s.configure("TCombobox", padding=5)

    def _tarjeta(self, padre, titulo, subtitulo=None):
        marco = tk.Frame(padre, bg=TARJETA, highlightbackground=BORDE, highlightcolor=BORDE,
                         highlightthickness=1)
        cuerpo = ttk.Frame(marco, style="Tarjeta.TFrame", padding=(14, 10))
        cuerpo.pack(fill="both", expand=True)
        ttk.Label(cuerpo, text=titulo, style="H2.TLabel").pack(anchor="w")
        if subtitulo:
            ttk.Label(cuerpo, text=subtitulo, style="Sub.TLabel").pack(anchor="w", pady=(0, 6))
        return marco, cuerpo

    # -------------------------------------------------------- encabezado ----
    def _encabezado(self):
        barra = tk.Frame(self, bg=NAVY, height=86)
        barra.pack(fill="x")
        izq = tk.Frame(barra, bg=NAVY)
        izq.pack(side="left", padx=20, pady=12)
        tk.Label(izq, text="Sistema de Atención de Incidencias", bg=NAVY, fg="white",
                 font=self.f["titulo"]).pack(anchor="w")
        tk.Label(izq, text=f"NOC · Fiberlux Tech (datos ficticios)  ·  Red: "
                           f"{len(self.red.olts())} OLT, {len(self.red.equipos):,} equipos, "
                           f"{len(self.red.clientes):,} clientes",
                 bg=NAVY, fg="#B9C7D8", font=self.f["sub"]).pack(anchor="w")
        der = tk.Frame(barra, bg=NAVY)
        der.pack(side="right", padx=16, pady=12)
        self.kpis = {}
        for clave, texto in (("pend", "Pendientes"), ("asig", "Asignadas"),
                             ("cerr", "Cerradas"), ("afec", "Clientes sin servicio")):
            caja = tk.Frame(der, bg=NAVY_2, padx=16, pady=6)
            caja.pack(side="left", padx=5)
            v = tk.Label(caja, text="0", bg=NAVY_2, fg="white", font=self.f["kpi"])
            v.pack()
            tk.Label(caja, text=texto, bg=NAVY_2, fg="#B9C7D8", font=self.f["chico"]).pack()
            self.kpis[clave] = v

    # --------------------------------------------------- pestaña operación ----
    def _pestana_operacion(self):
        tab = ttk.Frame(self.nb, padding=12)
        self.nb.add(tab, text="  Operación  ")
        tab.columnconfigure(1, weight=1)
        tab.rowconfigure(0, weight=1)

        # --- columna izquierda: acciones
        izq = ttk.Frame(tab)
        izq.grid(row=0, column=0, sticky="ns", padx=(0, 12))

        m, c = self._tarjeta(izq, "1. Reportar caída", "El operador ingresa el código del equipo")
        m.pack(fill="x", pady=(0, 10))
        fila = ttk.Frame(c, style="Tarjeta.TFrame")
        fila.pack(fill="x")
        self.ent_equipo = ttk.Entry(fila, width=20, font=self.f["mono"])
        self.ent_equipo.pack(side="left", fill="x", expand=True)
        self.ent_equipo.bind("<Return>", lambda e: self.reportar())
        ttk.Button(fila, text="Reportar", style="Primario.TButton",
                   command=self.reportar).pack(side="left", padx=(8, 0))
        chips = ttk.Frame(c, style="Tarjeta.TFrame")
        chips.pack(fill="x", pady=(8, 0))
        for i, cod in enumerate(DEMO):
            ttk.Button(chips, text=cod, style="Chip.TButton",
                       command=lambda x=cod: self._usar_codigo(x)).grid(
                row=i // 2, column=i % 2, sticky="w", padx=(0, 6), pady=2)

        m, c = self._tarjeta(izq, "2. Atender", "Turnos entre cuadrillas con cola circular")
        m.pack(fill="x", pady=(0, 10))
        ttk.Button(c, text="Asignar la más grave  →  cuadrilla de turno", style="Primario.TButton",
                   command=self.asignar).pack(fill="x")
        fila = ttk.Frame(c, style="Tarjeta.TFrame")
        fila.pack(fill="x", pady=(8, 0))
        self.cmb_cuadrilla = ttk.Combobox(fila, state="readonly", width=14,
                                          values=[q.nombre for q in self.sistema.cuadrillas])
        self.cmb_cuadrilla.current(0)
        self.cmb_cuadrilla.pack(side="left", fill="x", expand=True)
        ttk.Button(fila, text="Cerrar incidencia", style="Secundario.TButton",
                   command=self.cerrar).pack(side="left", padx=(8, 0))
        ttk.Button(c, text="↶  Deshacer última acción  (Ctrl+Z)", style="Secundario.TButton",
                   command=self.deshacer).pack(fill="x", pady=(8, 0))

        m, c = self._tarjeta(izq, "3. Consultar cliente", "Soporte Técnico: búsqueda binaria")
        m.pack(fill="x", pady=(0, 10))
        fila = ttk.Frame(c, style="Tarjeta.TFrame")
        fila.pack(fill="x")
        self.ent_cliente = ttk.Entry(fila, width=14, font=self.f["mono"])
        self.ent_cliente.pack(side="left", fill="x", expand=True)
        self.ent_cliente.bind("<Return>", lambda e: self.consultar())
        ttk.Button(fila, text="Buscar", style="Secundario.TButton",
                   command=self.consultar).pack(side="left", padx=(8, 0))
        self.lbl_cliente = tk.Label(c, text="", bg=TARJETA, fg=TEXTO, font=self.f["txt"],
                                    justify="left", anchor="w", wraplength=280)
        self.lbl_cliente.pack(fill="x", pady=(8, 0))


        # --- centro: cola priorizada + detalle
        centro = ttk.Frame(tab)
        centro.grid(row=0, column=1, sticky="nsew")
        centro.rowconfigure(0, weight=3)
        centro.rowconfigure(1, weight=2)
        centro.columnconfigure(0, weight=1)

        m, c = self._tarjeta(centro, "Cola de atención",
                             "Ordenada con quicksort: nivel → más afectados → más corporativos → más antigua")
        m.grid(row=0, column=0, sticky="nsew", pady=(0, 10))
        cols = ("pos", "inc", "nivel", "equipo", "afect", "corp", "hora", "obj")
        self.tv_cola = ttk.Treeview(c, columns=cols, show="headings", height=8)
        for col, txt, w, anc in (("pos", "#", 32, "center"), ("inc", "Incidencia", 86, "w"),
                                 ("nivel", "Nivel", 92, "w"), ("equipo", "Equipo caído", 132, "w"),
                                 ("afect", "Afectados", 82, "center"), ("corp", "Corp.", 50, "center"),
                                 ("hora", "Hora", 70, "center"), ("obj", "Objetivo", 110, "center")):
            self.tv_cola.heading(col, text=txt)
            self.tv_cola.column(col, width=w, anchor=anc, stretch=col in ("equipo", "obj"))
        for n in range(1, 5):
            self.tv_cola.tag_configure(f"p{n}", background=NIVEL_FONDO[n], foreground=NIVEL_TEXTO[n])
        self.tv_cola.pack(fill="both", expand=True)
        self.tv_cola.bind("<<TreeviewSelect>>", lambda e: self._mostrar_detalle())

        m, c = self._tarjeta(centro, "Detalle de la incidencia", "Selecciona una incidencia")
        m.grid(row=1, column=0, sticky="nsew")
        self.lbl_detalle = tk.Label(c, text="—", bg=TARJETA, fg=TEXTO, font=self.f["txt"],
                                    justify="left", anchor="w")
        self.lbl_detalle.pack(fill="x")
        self.lbl_ruta = tk.Label(c, text="", bg=TARJETA, fg=ACENTO, font=self.f["mono"], anchor="w")
        self.lbl_ruta.pack(fill="x", pady=(2, 6))
        self.tv_clientes = ttk.Treeview(c, columns=("cod", "nom", "seg", "ont"), show="headings", height=5)
        for col, txt, w in (("cod", "Cliente", 80), ("nom", "Nombre", 260),
                            ("seg", "Segmento", 110), ("ont", "ONT", 160)):
            self.tv_clientes.heading(col, text=txt)
            self.tv_clientes.column(col, width=w, anchor="w")
        self.tv_clientes.tag_configure("corp", foreground=ROJO)
        self.tv_clientes.pack(fill="both", expand=True)

        # --- derecha: cuadrillas
        der = ttk.Frame(tab)
        der.grid(row=0, column=2, sticky="ns", padx=(12, 0))
        m, c = self._tarjeta(der, "Conceptos del curso aplicados", "Qué estructura resolvió la última acción")
        m.pack(fill="both", expand=True, pady=(0, 10))
        self.txt_conceptos = tk.Text(c, height=12, width=40, bg=TARJETA, relief="flat",
                                     font=self.f["chico"], wrap="word", fg=TEXTO,
                                     highlightthickness=0, borderwidth=0)
        self.txt_conceptos.pack(fill="both", expand=True)
        self.txt_conceptos.tag_configure("t", font=self.f["txt_b"], foreground=ACENTO, spacing1=8)
        self.txt_conceptos.tag_configure("m", foreground=TEXTO_2)
        self._conceptos([("Cómo usar", "Reporta un equipo caído (puedes usar los códigos de ejemplo). "
                                       "Aquí verás qué estructura de datos y qué algoritmo resolvió cada paso.")])

        m, c = self._tarjeta(der, "Cuadrillas de campo", "Cada una atiende su cola (FIFO)")
        m.pack(fill="x")
        self.paneles_cuadrilla = []
        for q in self.sistema.cuadrillas:
            cab = tk.Label(c, text=q.nombre, bg=TARJETA, fg=NAVY, font=self.f["txt_b"], anchor="w")
            cab.pack(fill="x", pady=(4, 1))
            lb = tk.Listbox(c, height=3, width=34, relief="flat", bg="#F7F9FB", font=self.f["chico"],
                            highlightthickness=1, highlightbackground=BORDE, activestyle="none")
            lb.pack(fill="x")
            self.paneles_cuadrilla.append((q, cab, lb))
        tk.Label(c, text="Historial (lista enlazada)", bg=TARJETA, fg=NAVY,
                 font=self.f["txt_b"], anchor="w").pack(fill="x", pady=(8, 1))
        self.lb_historial = tk.Listbox(c, height=4, width=34, relief="flat", bg="#F7F9FB",
                                       font=self.f["chico"], highlightthickness=1,
                                       highlightbackground=BORDE, activestyle="none")
        self.lb_historial.pack(fill="both", expand=True)

    # -------------------------------------------------------- pestaña red ----
    def _pestana_red(self):
        tab = ttk.Frame(self.nb, padding=12)
        self.nb.add(tab, text="  Red (jerarquía)  ")
        m, c = self._tarjeta(tab, "Jerarquía de la red: OLT → splitter primario → splitter secundario → ONT",
                             "Rojo: equipo caído · Naranja: cliente sin servicio. La función recursiva recorre esta jerarquía.")
        m.pack(fill="both", expand=True)
        fila = ttk.Frame(c, style="Tarjeta.TFrame")
        fila.pack(fill="x", pady=(0, 8))
        ttk.Label(fila, text="Ir a equipo:").pack(side="left")
        self.ent_ir = ttk.Entry(fila, width=22, font=self.f["mono"])
        self.ent_ir.pack(side="left", padx=8)
        self.ent_ir.bind("<Return>", lambda e: self._ir_a_equipo())
        ttk.Button(fila, text="Buscar y expandir ruta", style="Secundario.TButton",
                   command=self._ir_a_equipo).pack(side="left")
        self.lbl_ir = ttk.Label(fila, text="", style="Sub.TLabel")
        self.lbl_ir.pack(side="left", padx=12)
        marco = ttk.Frame(c, style="Tarjeta.TFrame")
        marco.pack(fill="both", expand=True)
        self.tv_red = ttk.Treeview(marco, columns=("tipo", "estado", "detalle"), height=20)
        self.tv_red.heading("#0", text="Equipo")
        self.tv_red.column("#0", width=300)
        for col, txt, w in (("tipo", "Tipo", 90), ("estado", "Estado", 120), ("detalle", "Detalle", 520)):
            self.tv_red.heading(col, text=txt)
            self.tv_red.column(col, width=w, anchor="w")
        self.tv_red.tag_configure("caido", foreground="white", background=ROJO)
        self.tv_red.tag_configure("afectado", foreground="#7E4A00", background="#FBE3C2")
        sb = ttk.Scrollbar(marco, orient="vertical", command=self.tv_red.yview)
        self.tv_red.configure(yscrollcommand=sb.set)
        self.tv_red.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        nombres = {"OLT": "OLT (nodo)", "SP1": "Splitter 1.°", "SP2": "Splitter 2.°", "ONT": "ONT"}
        self._tipo_txt = nombres
        for olt in self.red.olts():
            self._insertar_rama("", olt)

    def _insertar_rama(self, padre_id, equipo):
        """Inserta recursivamente el equipo y sus hijos en el árbol visual."""
        self.tv_red.insert(padre_id, "end", iid=equipo.codigo, text=equipo.codigo,
                           values=(self._tipo_txt[equipo.tipo], "Operativo", self._detalle_equipo(equipo)))
        for hijo in equipo.hijos:
            self._insertar_rama(equipo.codigo, hijo)

    def _detalle_equipo(self, e):
        if e.tipo == ONT and e.cliente:
            c = e.cliente
            return f"{c.codigo} · {c.nombre} · {c.segmento.lower()}"
        n = contar_equipos(e) - 1
        return f"{e.zona} · {n} equipos debajo"

    def _ir_a_equipo(self):
        codigo = self.ent_ir.get().strip().upper()
        t0 = time.perf_counter()
        pos, pasos = busqueda_binaria_con_pasos(self.red.equipos, codigo, clave=lambda e: e.codigo)
        if pos == -1:
            self.lbl_ir.configure(text=f"No existe ({pasos} comparaciones)")
            return
        ruta = ruta_hasta_olt(self.red.equipos[pos])
        ms = (time.perf_counter() - t0) * 1000
        for cod in ruta[:-1]:
            self.tv_red.item(cod, open=True)
        self.tv_red.selection_set(codigo)
        self.tv_red.see(codigo)
        self.lbl_ir.configure(text=f"Búsqueda binaria: {pasos} comparaciones entre "
                                   f"{len(self.red.equipos):,} equipos · ruta recursiva "
                                   f"{' → '.join(ruta)} · {ms:.2f} ms")

    # ------------------------------------------------- pestaña eficiencia ----
    def _pestana_eficiencia(self):
        tab = ttk.Frame(self.nb, padding=12)
        self.nb.add(tab, text="  Eficiencia  ")
        m, c = self._tarjeta(tab, "Prueba de eficiencia en vivo",
                             "Mismos datos para ambos algoritmos · tiempo medido con time.perf_counter()")
        m.pack(fill="both", expand=True)
        fila = ttk.Frame(c, style="Tarjeta.TFrame")
        fila.pack(fill="x", pady=(0, 8))
        self.btn_bench = ttk.Button(fila, text="▶  Ejecutar comparación", style="Primario.TButton",
                                    command=self._lanzar_benchmark)
        self.btn_bench.pack(side="left")
        self.lbl_bench = ttk.Label(fila, text="Burbuja vs quicksort · búsqueda lineal vs binaria",
                                   style="Sub.TLabel")
        self.lbl_bench.pack(side="left", padx=12)
        self.marco_graf = ttk.Frame(c, style="Tarjeta.TFrame")
        self.marco_graf.pack(fill="both", expand=True)
        self.tv_bench = ttk.Treeview(c, columns=("prueba", "n", "ingenuo", "eficiente", "veces"),
                                     show="headings", height=8)
        for col, txt, w in (("prueba", "Prueba", 320), ("n", "n", 90), ("ingenuo", "Versión ingenua", 160),
                            ("eficiente", "Versión eficiente", 160), ("veces", "Veces más rápido", 150)):
            self.tv_bench.heading(col, text=txt)
            self.tv_bench.column(col, width=w, anchor="center" if col != "prueba" else "w")
        self.tv_bench.pack(fill="x", pady=(8, 0))

    def _lanzar_benchmark(self):
        self.btn_bench.state(["disabled"])
        self.lbl_bench.configure(text="Midiendo… (unos segundos)")
        for i in self.tv_bench.get_children():
            self.tv_bench.delete(i)
        threading.Thread(target=self._benchmark, daemon=True).start()

    def _benchmark(self):
        rnd = random.Random(3)
        orden, busq = [], []
        for n in (500, 1000, 2000, 3000):
            datos = [(rnd.randint(1, 4), -rnd.randint(1, 256), -rnd.randint(0, 8), i) for i in range(n)]
            rnd.shuffle(datos)
            t0 = time.perf_counter(); burbuja(datos[:]); tb = time.perf_counter() - t0
            t0 = time.perf_counter(); quicksort(datos[:]); tq = time.perf_counter() - t0
            orden.append((n, tb, tq))
            self.after(0, self._fila_bench, "Ordenar incidencias (burbuja vs quicksort)", n, tb, tq)
        for n in (5000, 20000, 50000):
            arreglo = [f"C{i:06d}" for i in range(1, n + 1)]
            buscados = [f"C{rnd.randint(1, n):06d}" for _ in range(500)]
            t0 = time.perf_counter(); [busqueda_lineal(arreglo, b) for b in buscados]; tl = time.perf_counter() - t0
            t0 = time.perf_counter(); [busqueda_binaria(arreglo, b) for b in buscados]; tbi = time.perf_counter() - t0
            busq.append((n, tl, tbi))
            self.after(0, self._fila_bench, "Buscar 500 clientes (lineal vs binaria)", n, tl, tbi)
        self.after(0, self._dibujar_bench, orden, busq)

    def _fila_bench(self, prueba, n, ti, te):
        self.tv_bench.insert("", "end", values=(prueba, f"{n:,}", f"{ti * 1000:,.1f} ms",
                                                f"{te * 1000:,.2f} ms", f"{ti / te:,.0f}×"))

    def _dibujar_bench(self, orden, busq):
        self.btn_bench.state(["!disabled"])
        self.lbl_bench.configure(text="Listo. La diferencia crece con n: O(n²) vs O(n log n) y O(n) vs O(log n).")
        for w in self.marco_graf.winfo_children():
            w.destroy()
        try:
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            from matplotlib.figure import Figure
        except ImportError:
            ttk.Label(self.marco_graf, text="(Instala matplotlib para ver los gráficos)").pack()
            return
        fig = Figure(figsize=(11, 3.4), dpi=100)
        fig.patch.set_facecolor(TARJETA)
        for i, (datos, titulo, ing, efi) in enumerate((
                (orden, "Ordenar incidencias", "Burbuja O(n²)", "Quicksort O(n log n)"),
                (busq, "Buscar 500 clientes", "Lineal O(n)", "Binaria O(log n)"))):
            ax = fig.add_subplot(1, 2, i + 1)
            n = [d[0] for d in datos]
            ax.plot(n, [d[1] * 1000 for d in datos], "o-", color=ROJO, label=ing)
            ax.plot(n, [d[2] * 1000 for d in datos], "o-", color=ACENTO, lw=2.5, label=efi)
            ax.set_title(titulo, loc="left", fontsize=11, fontweight="bold", color=TEXTO)
            ax.set_xlabel("n")
            ax.set_ylabel("ms")
            ax.spines[["top", "right"]].set_visible(False)
            ax.grid(axis="y", alpha=0.3)
            ax.legend(frameon=False, fontsize=9)
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, master=self.marco_graf)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    # -------------------------------------------------- pestaña bitácora ----
    def _pestana_bitacora(self):
        tab = ttk.Frame(self.nb, padding=12)
        self.nb.add(tab, text="  Bitácora  ")
        m, c = self._tarjeta(tab, "Bitácora de operaciones", "Cada acción del operador, con su resultado")
        m.pack(fill="both", expand=True)
        self.tv_log = ttk.Treeview(c, columns=("hora", "res", "msg"), show="headings")
        for col, txt, w in (("hora", "Hora", 90), ("res", "Resultado", 90), ("msg", "Mensaje", 900)):
            self.tv_log.heading(col, text=txt)
            self.tv_log.column(col, width=w, anchor="w" if col == "msg" else "center")
        self.tv_log.tag_configure("error", foreground=ROJO)
        self.tv_log.pack(fill="both", expand=True)

    # ------------------------------------------------------ barra estado ----
    def _barra_estado(self):
        barra = tk.Frame(self, bg=TARJETA, highlightbackground=BORDE, highlightcolor=BORDE,
                         highlightthickness=1)
        barra.pack(fill="x", side="bottom", padx=16, pady=10)
        self.lbl_estado = tk.Label(barra, text="Listo. Ingresa el código de un equipo caído.",
                                   bg=TARJETA, fg=TEXTO, font=self.f["txt"], anchor="w", padx=12, pady=8)
        self.lbl_estado.pack(side="left", fill="x", expand=True)
        self.lbl_tiempo = tk.Label(barra, text="", bg=TARJETA, fg=TEXTO_2, font=self.f["mono"], padx=12)
        self.lbl_tiempo.pack(side="right")

    # ----------------------------------------------------------- acciones ----
    def _usar_codigo(self, codigo):
        self.ent_equipo.delete(0, "end")
        self.ent_equipo.insert(0, codigo)
        self.ent_equipo.focus_set()

    def reportar(self):
        codigo = self.ent_equipo.get().strip().upper()
        if not codigo:
            return
        n_pend = len(self.sistema.pendientes())
        _, pasos = busqueda_binaria_con_pasos(self.red.equipos, codigo, clave=lambda e: e.codigo)
        r = self.sistema.reportar_caida(codigo)
        self._estado(r)
        if r.ok:
            inc = r.dato
            visitados = contar_equipos(inc.equipo)
            pos = self.sistema.pendientes().index(inc) + 1
            self._conceptos([
                ("Búsqueda binaria", f"{codigo} ubicado en {pasos} comparaciones ({len(self.red.equipos):,} equipos)."),
                ("Recursividad", f"Recorrió {_n(visitados, 'equipo')} desde {codigo} y halló "
                                 f"{_n(inc.afectados, 'cliente')} (caso base: ONT)."),
                ("Política P1–P4", f"Nivel base P{inc.nivel_base}"
                                   + (f" → sube a P{inc.nivel} por {_n(inc.corporativos, 'corporativo')}."
                                      if inc.nivel != inc.nivel_base else " (sin cambio).")),
                ("Cola + quicksort", f"Cola de {n_pend + 1} reordenada: queda en la posición {pos}."),
                ("Pila", f"REPORTAR apilado para poder deshacerlo ({len(self.sistema.acciones)} en la pila)."),
            ])
            self.ent_equipo.delete(0, "end")
            self.refrescar(seleccionar=inc)
        else:
            self._conceptos([("Validación", r.mensaje)])
            self.refrescar()

    def asignar(self):
        turno = self.sistema.cuadrillas.ver_turno()
        r = self.sistema.asignar_siguiente()
        self._estado(r)
        if r.ok:
            sig = self.sistema.cuadrillas.ver_turno()
            self._conceptos([
                ("Cola (FIFO)", f"Se desencoló la más grave: {r.dato.codigo} ({r.dato.nombre_nivel})."),
                ("Cola circular", f"Turno de {turno.nombre}; el turno pasa a {sig.nombre} sin mover elementos."),
                ("Pila", "Acción ASIGNAR apilada."),
            ])
        self.refrescar()

    def cerrar(self):
        r = self.sistema.cerrar_siguiente(self.cmb_cuadrilla.get())
        self._estado(r)
        if r.ok:
            self._conceptos([
                ("Cola (FIFO)", f"{self.cmb_cuadrilla.get()} atendió el frente de su cola: {r.dato.codigo}."),
                ("Lista enlazada", f"Insertada al final del historial en O(1) ({len(self.sistema.historial)} cerradas)."),
                ("Pila", "Acción CERRAR apilada."),
            ])
        self.refrescar()

    def deshacer(self):
        cima = self.sistema.acciones.ver_cima()
        r = self.sistema.deshacer()
        self._estado(r)
        if r.ok:
            self._conceptos([("Pila (LIFO)", f"Se desapiló la última acción ({cima[0]}) y se revirtió: {r.mensaje}")])
        self.refrescar()

    def consultar(self):
        codigo = self.ent_cliente.get().strip().upper()
        if not codigo:
            return
        _, pasos = busqueda_binaria_con_pasos(self.red.clientes, codigo, clave=lambda c: c.codigo)
        r = self.sistema.consultar_cliente(codigo)
        self._estado(r)
        color = VERDE if r.ok and "operativo" in r.mensaje else (NARANJA if r.ok else ROJO)
        self.lbl_cliente.configure(text=r.mensaje, fg=color)
        self._conceptos([("Búsqueda binaria", f"{pasos} comparaciones entre {len(self.red.clientes):,} clientes "
                                              f"(la lineal haría hasta {len(self.red.clientes):,}).")])
        self.refrescar()

    # ------------------------------------------------------- refresco UI ----
    def _estado(self, r):
        self.lbl_estado.configure(text=("✔  " if r.ok else "✖  ") + r.mensaje, fg=TEXTO if r.ok else ROJO)
        self.lbl_tiempo.configure(text=f"{r.tiempo_ms:.3f} ms")

    def _conceptos(self, lineas):
        t = self.txt_conceptos
        t.configure(state="normal")
        t.delete("1.0", "end")
        for titulo, texto in lineas:
            t.insert("end", f"{titulo}\n", "t")
            t.insert("end", f"{texto}\n", "m")
        t.configure(state="disabled")

    def refrescar(self, seleccionar=None):
        pend = self.sistema.pendientes()
        self.tv_cola.delete(*self.tv_cola.get_children())
        for i, inc in enumerate(pend, 1):
            self.tv_cola.insert("", "end", iid=inc.codigo, tags=(f"p{inc.nivel}",), values=(
                i, inc.codigo, inc.nombre_nivel, inc.equipo.codigo, inc.afectados, inc.corporativos,
                inc.hora.strftime("%H:%M:%S"), f"{TIEMPO_ASIGNAR[inc.nivel]} / {TIEMPO_REPONER[inc.nivel]}"))
        if seleccionar is not None and seleccionar.codigo in self.tv_cola.get_children():
            self.tv_cola.selection_set(seleccionar.codigo)
        elif not pend:
            self._mostrar_detalle()

        turno = self.sistema.cuadrillas.ver_turno()
        for q, cab, lb in self.paneles_cuadrilla:
            cab.configure(text=f"{q.nombre}   {'◀ turno' if q is turno else ''}")
            lb.delete(0, "end")
            for inc in q.cola_trabajo:
                lb.insert("end", f" {inc.codigo} · P{inc.nivel} · {inc.equipo.codigo} ({inc.afectados})")
        self.lb_historial.delete(0, "end")
        for inc in self.sistema.cerradas():
            self.lb_historial.insert("end", f" {inc.codigo} · {inc.equipo.codigo} · {inc.afectados} cl.")

        afectados = sum(inc.afectados for inc in pend) + sum(inc.afectados for inc in self.sistema.asignadas())
        self.kpis["pend"].configure(text=str(len(pend)))
        self.kpis["asig"].configure(text=str(len(self.sistema.asignadas())))
        self.kpis["cerr"].configure(text=str(len(self.sistema.historial)))
        self.kpis["afec"].configure(text=f"{afectados:,}")
        self._refrescar_red()
        self._refrescar_log()

    def _refrescar_red(self):
        for e in self.red.equipos:
            if e.estado == CAIDO:
                estado, tag = "CAÍDO", ("caido",)
            elif e.tipo == ONT and e.cliente and e.cliente.incidencia is not None:
                estado, tag = f"Sin servicio ({e.cliente.incidencia.codigo})", ("afectado",)
            else:
                estado, tag = "Operativo", ()
            self.tv_red.item(e.codigo, tags=tag)
            self.tv_red.set(e.codigo, "estado", estado)

    def _refrescar_log(self):
        self.tv_log.delete(*self.tv_log.get_children())
        for hora, msg, ok in reversed(self.sistema.bitacora):
            self.tv_log.insert("", "end", values=(hora, "OK" if ok else "Aviso", msg),
                               tags=() if ok else ("error",))

    def _mostrar_detalle(self):
        sel = self.tv_cola.selection()
        self.tv_clientes.delete(*self.tv_clientes.get_children())
        if not sel:
            self.lbl_detalle.configure(text="—")
            self.lbl_ruta.configure(text="")
            return
        inc = next(i for i in self.sistema.pendientes() if i.codigo == sel[0])
        self.lbl_detalle.configure(text=f"{inc.codigo} · {inc.nombre_nivel} · {_n(inc.afectados, 'afectado')} "
                                        f"({_n(inc.corporativos, 'corporativo')}) · nivel base P{inc.nivel_base}")
        self.lbl_ruta.configure(text="Ruta: " + "  →  ".join(ruta_hasta_olt(inc.equipo)))
        for c in inc.clientes:
            self.tv_clientes.insert("", "end", values=(c.codigo, c.nombre, c.segmento.title(), c.codigo_ont),
                                    tags=("corp",) if c.es_corporativo() else ())


if __name__ == "__main__":
    App().mainloop()
