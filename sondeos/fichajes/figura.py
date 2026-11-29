"""Figura del sondeo: tasa de llegadas que funcionan por franja de edad, con su intervalo."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RES = Path(__file__).resolve().parent / "resultados"
ROJO, AZUL, GRIS, FONDO = "#D7263D", "#1D4E89", "#9AA5B1", "#FBFAF7"

with open(RES / "tasas_base.csv", newline="") as f:
    filas = [r for r in csv.DictReader(f) if r["ambito"] == "todas, 2014 a 2024"]
edad = [r for r in filas if r["grupo"].startswith("edad: ") and r["grupo"] != "edad: sin dato"]
base = float(next(r for r in filas if r["grupo"] == "todas")["tasa"])

fig, ax = plt.subplots(figsize=(7, 4), facecolor=FONDO)
ax.set_facecolor(FONDO)
x = range(len(edad))
t = [100 * float(r["tasa"]) for r in edad]
lo = [100 * (float(r["tasa"]) - float(r["ic95_bajo"])) for r in edad]
hi = [100 * (float(r["ic95_alto"]) - float(r["tasa"])) for r in edad]
ax.axhline(100 * base, color=GRIS, lw=1.2, ls="--")
ax.text(-0.35, 100 * base + 0.8, f"todas: {100 * base:.1f} %", color=GRIS, ha="left", fontsize=9)
ax.errorbar(x, t, yerr=[lo, hi], fmt="o", color=AZUL, ecolor=AZUL, elinewidth=1.5, capsize=3, markersize=7)
for i, r in enumerate(edad):
    ax.text(i + 0.08, t[i] + 0.6, f"{t[i]:.1f} %", color=AZUL, fontsize=9)
    ax.text(i, -3.2, f"n = {r['llegadas']}", color=GRIS, ha="center", fontsize=8)
ax.set_xticks(list(x), [r["grupo"].replace("edad: ", "") for r in edad])
ax.set_ylim(-5, 42)
ax.set_xlabel("Edad al 1 de julio del verano de llegada")
ax.set_ylabel("Llegadas que funcionaron (%)")
ax.set_title("Serie A, llegadas de verano de 2014 a 2024\ntitular en la mitad de los partidos de liga en dos temporadas", fontsize=10, loc="left")
for lado in ("top", "right"):
    ax.spines[lado].set_visible(False)
fig.text(0.01, 0.01, "Datos: Wikipedia en inglés (CC BY-SA 4.0) y Wikidata (CC0). Intervalo de Wilson del 95 %. Cobertura parcial desde 2021.",
         fontsize=7, color=GRIS)
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(RES / "tasa_por_edad.png", dpi=160, facecolor=FONDO)
