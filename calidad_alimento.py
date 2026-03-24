"""
Sistema de Control Difuso — Calidad de Alimentos
Entradas: Frescura (días), Temperatura (°C), Contaminación (%), Tipo de alimento
Salida  : Índice de Calidad (0–100)
"""

import tkinter as tk
import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl

# ── Paleta ────────────────────────────────────────────────────────────────────
BG, CARD, BORDER = "#0D1117", "#161B22", "#21262D"
ACCENT, TEXT, MUTED = "#58A6FF", "#E6EDF3", "#8B949E"
COLORES = {
    "Excelente": "#3FB950",
    "Buena": "#79C0FF",
    "Aceptable": "#D29922",
    "Deficiente": "#F85149",
    "Peligroso": "#FF0000"
}

# ── Motor difuso ──────────────────────────────────────────────────────────────
F = ctrl.Antecedent(np.arange(0, 10.1, 0.1), "frescura")
T = ctrl.Antecedent(np.arange(0, 30.1, 0.1), "temperatura")
C = ctrl.Antecedent(np.arange(0, 100.1, 0.5), "contaminacion")
TIPO = ctrl.Antecedent(np.arange(0, 10.1, 0.1), "tipo")

Q = ctrl.Consequent(np.arange(0, 100.1, 0.5), "calidad", defuzzify_method="centroid")

# ── Funciones de membresía ───────────────────────────────────────────────────
for var, names, sets in [
    (F, ["fresco","optimo","viejo","caduco"],
        [(0,0,3),(2,4,6),(5,7,9),(8,10,10)]),

    (T, ["refrigerado","fresco","ambiente","caliente"],
        [(0,0,8),(5,12,18),(15,20,25),(22,30,30)]),

    (C, ["nula","baja","media","alta","critica"],
        [(0,0,20),(10,25,40),(30,50,70),(60,80,100),(80,100,100)]),

    (Q, ["peligroso","deficiente","aceptable","buena","excelente"],
        [(0,0,25),(10,30,50),(35,55,70),(60,75,88),(80,100,100)]),
]:
    for name, pts in zip(names, sets):
        var[name] = fuzz.trimf(var.universe, list(pts))

# Tipo de alimento
TIPO["vegetal"]   = fuzz.trimf(TIPO.universe, [0, 0, 3])
TIPO["lacteo"]    = fuzz.trimf(TIPO.universe, [2, 4, 6])
TIPO["carne"]     = fuzz.trimf(TIPO.universe, [5, 7, 9])
TIPO["procesado"] = fuzz.trimf(TIPO.universe, [7, 10, 10])

# ── REGLAS (10 reglas) ───────────────────────────────────────────────────────
reglas = [

    # 🔴 Críticos
    ctrl.Rule(C["alta"] | C["critica"], Q["peligroso"]),
    ctrl.Rule(F["caduco"], Q["peligroso"]),
    ctrl.Rule(F["viejo"] & T["caliente"], Q["peligroso"]),

    # 🟠 Deficientes
    ctrl.Rule(F["viejo"] & T["ambiente"] & TIPO["carne"], Q["peligroso"]),
    ctrl.Rule(C["media"] & T["caliente"], Q["deficiente"]),

    # 🟡 Aceptables
    ctrl.Rule(F["optimo"] & T["ambiente"] & TIPO["vegetal"], Q["aceptable"]),
    ctrl.Rule(C["baja"] & T["ambiente"], Q["aceptable"]),

    # 🔵 Buenos
    ctrl.Rule(F["fresco"] & T["fresco"] & C["baja"], Q["buena"]),
    ctrl.Rule(F["optimo"] & T["refrigerado"] & TIPO["lacteo"], Q["buena"]),

    # 🟢 Excelente
    ctrl.Rule(F["fresco"] & T["refrigerado"] & C["nula"] & TIPO["vegetal"], Q["excelente"]),
]

sim = ctrl.ControlSystemSimulation(ctrl.ControlSystem(reglas))

# ── Evaluación ────────────────────────────────────────────────────────────────
def evaluar(fv, tv, cv, tipo):
    sim.input["frescura"] = float(np.clip(fv, 0, 10))
    sim.input["temperatura"] = float(np.clip(tv, 0, 30))
    sim.input["contaminacion"] = float(np.clip(cv, 0, 100))
    sim.input["tipo"] = float(np.clip(tipo, 0, 10))
    sim.compute()

    v = round(float(sim.output["calidad"]), 1)

    nivel = (
        "Excelente" if v >= 80 else
        "Buena" if v >= 60 else
        "Aceptable" if v >= 40 else
        "Deficiente" if v >= 20 else
        "Peligroso"
    )

    return v, nivel

# ── Interfaz ──────────────────────────────────────────────────────────────────
root = tk.Tk()
root.title("Control Difuso — Calidad de Alimentos")
root.configure(bg=BG)
root.resizable(False, False)

tk.Label(root, text="🧪 CALIDAD DE ALIMENTOS",
         font=("Courier New", 15, "bold"),
         fg=ACCENT, bg=BG).pack(pady=(20, 2))

tk.Label(root, text="Sistema difuso · Mamdani · 10 reglas",
         font=("Courier New", 9),
         fg=MUTED, bg=BG).pack(pady=(0, 12))

tk.Frame(root, height=1, bg=BORDER).pack(fill="x", padx=24)

SLIDERS = [
    ("Frescura", 10, "días"),
    ("Temperatura", 30, "°C"),
    ("Contaminación", 100, "%"),
    ("Tipo alimento", 10, "0-vegetal / 10-procesado"),
]

vars_sl = []

lbl_num = lbl_nivel = lbl_desc = bar_canvas = res_frame = None

def actualizar(*_):
    fv = vars_sl[0].get() / 10
    tv = vars_sl[1].get() / 10
    cv = vars_sl[2].get() / 10
    tipo = vars_sl[3].get() / 10

    try:
        val, nivel = evaluar(fv, tv, cv, tipo)
    except Exception:
        return

    color = COLORES[nivel]

    lbl_num.config(text=f"{val:.0f}", fg=color)
    lbl_nivel.config(text=nivel, fg=color)

    lbl_desc.config(text={
        "Excelente":  "Producto óptimo. Apto para consumo.",
        "Buena":      "Buen estado. Consumir pronto.",
        "Aceptable":  "Calidad mínima aceptable.",
        "Deficiente": "No recomendado.",
        "Peligroso":  "⚠ No apto para consumo.",
    }[nivel])

    res_frame.config(highlightbackground=color)
    bar_canvas.delete("all")
    bar_canvas.create_rectangle(0, 0, int(340 * val / 100), 6,
                                fill=color, outline="")

for label, max_val, unit in SLIDERS:
    var = tk.IntVar(value=0)
    vars_sl.append(var)

    frame = tk.Frame(root, bg=BG)
    frame.pack(fill="x", padx=28, pady=7)

    top = tk.Frame(frame, bg=BG)
    top.pack(fill="x")

    tk.Label(top, text=label,
             font=("Courier New", 11, "bold"),
             fg=TEXT, bg=BG).pack(side="left")

    val_lbl = tk.Label(top, text=f"0 {unit}",
                       font=("Courier New", 11),
                       fg=ACCENT, bg=BG, width=12, anchor="e")
    val_lbl.pack(side="right")

    tk.Label(frame, text=unit,
             font=("Courier New", 8),
             fg=MUTED, bg=BG).pack(anchor="w")

    tk.Scale(
        frame,
        variable=var,
        from_=0,
        to=max_val * 10,
        orient="horizontal",
        showvalue=False,
        bg=BG,
        troughcolor=BORDER,
        activebackground=ACCENT,
        highlightthickness=0,
        sliderlength=18,
        bd=0,
        command=lambda v, lbl=val_lbl, u=unit:
            (lbl.config(text=f"{int(v)/10:.1f} {u}"), actualizar())
    ).pack(fill="x", pady=4)

tk.Frame(root, height=1, bg=BORDER).pack(fill="x", padx=24)

res_frame = tk.Frame(root, bg=CARD, highlightthickness=1,
                     highlightbackground=BORDER)
res_frame.pack(fill="x", padx=24, pady=12)

bar_canvas = tk.Canvas(res_frame, height=6, bg=BORDER,
                       highlightthickness=0, width=340)
bar_canvas.pack(fill="x")

inner = tk.Frame(res_frame, bg=CARD)
inner.pack(fill="x", padx=20, pady=12)

lbl_num = tk.Label(inner, text="—",
                   font=("Courier New", 36, "bold"),
                   fg=ACCENT, bg=CARD)
lbl_num.pack(side="left")

tk.Label(inner, text="/ 100",
         font=("Courier New", 13),
         fg=MUTED, bg=CARD).pack(side="left", pady=8)

lbl_nivel = tk.Label(inner, text="Mueve los sliders",
                     font=("Courier New", 13, "bold"),
                     fg=MUTED, bg=CARD)
lbl_nivel.pack(side="right")

lbl_desc = tk.Label(res_frame, text="",
                    font=("Courier New", 9),
                    fg=MUTED, bg=CARD,
                    wraplength=340)
lbl_desc.pack(pady=(0, 12))

tk.Label(root, text="defuzzificación por centroide",
         font=("Courier New", 8),
         fg=BORDER, bg=BG).pack(pady=(2, 14))

root.mainloop()