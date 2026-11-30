"""Sondeo 4 · Figuras. Cada una se dibuja desde los archivos de `resultados/`.

Uso:
    python sondeos/umbrales/figuras.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

AQUI = Path(__file__).resolve().parent
RES, FIG = AQUI / "resultados", AQUI / "figuras"
ROJO, AZUL, MORADO, GRIS, FONDO, TINTA = "#D7263D", "#1D4E89", "#6C4AB6", "#9AA5B1", "#FBFAF7", "#1F2933"

plt.rcParams.update({
    "figure.facecolor": FONDO, "axes.facecolor": FONDO, "savefig.facecolor": FONDO,
    "font.family": "DejaVu Sans", "font.size": 10.5, "text.color": TINTA,
    "axes.edgecolor": GRIS, "axes.labelcolor": TINTA, "xtick.color": TINTA, "ytick.color": TINTA,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRIS, "grid.alpha": 0.25, "grid.linewidth": 0.6, "axes.axisbelow": True,
})


def pct(x: float) -> str:
    return f"{100 * x:.1f}".replace(".", ",") + " %"


def figura_ejemplo() -> None:
    t = pd.read_csv(RES / "ejemplo_2026-27_milan.csv")
    r = json.loads((RES / "ejemplo_2026-27_milan.json").read_text())
    real = t[t.puntos.notna()]
    fig, ax = plt.subplots(figsize=(9, 5.4))
    ax.fill_between(t.jornada, t.inferior, t.superior, color=AZUL, alpha=0.16, linewidth=0)
    ax.plot(t.jornada, t.media, color=AZUL, linewidth=2)
    ax.plot(real.jornada, real.puntos, color=ROJO, linewidth=2, marker="o", markersize=6,
            markeredgecolor=FONDO, markeredgewidth=1.2)
    u, f = r["ultima_lectura"], r["banda_final"]
    ax.annotate(f"Puntos reales\n{u['puntos']} en {r['partidos_leidos']} partidos",
                (u["jornada"], u["puntos"]), xytext=(4.2, 37), ha="left", va="center",
                arrowprops={"arrowstyle": "-", "color": GRIS, "linewidth": 0.9})
    ax.text(38.6, f["media"], f"Esperado\n{f['media']:.1f}".replace(".", ","), va="center")
    ax.text(38.6, f["superior"], f"{f['superior']}", va="center")
    ax.text(38.6, f["inferior"], f"{f['inferior']}", va="center")
    ax.text(27, 60, "Banda del 5 % al 95 %", color=TINTA, ha="right", va="center")
    ax.annotate("", (28.5, 56.5), xytext=(27.2, 59.5),
                arrowprops={"arrowstyle": "-", "color": GRIS, "linewidth": 0.9})
    ax.set_xlim(0.5, 38.5)
    ax.set_ylim(0, 82)
    ax.set_xticks([1, 5, 10, 15, 20, 25, 30, 35, 38])
    ax.set_xlabel("Jornada")
    ax.set_ylabel("Puntos acumulados")
    fig.suptitle("Milan 2026/27: doce lecturas, las doce dentro de la banda",
                 x=0.07, y=0.975, ha="left", fontsize=13.5, fontweight="bold")
    ax.set_title("Banda de pretemporada retrospectiva, calculada el 29 de noviembre de 2026 con partidos "
                 "anteriores\nal 22 de agosto. No es el pronóstico registrado. Ejemplo fuera del criterio.",
                 loc="left", fontsize=9.5, color=TINTA, pad=10)
    fig.text(0.07, 0.015, "Datos: openfootball/italy (CC0) y Wikipedia en italiano (CC BY-SA 4.0). "
             "Archivo: resultados/ejemplo_2026-27_milan.csv", fontsize=8, color=TINTA, alpha=0.75)
    fig.subplots_adjust(left=0.07, right=0.89, top=0.83, bottom=0.13)
    fig.savefig(FIG / "ejemplo_milan_2026-27.png", dpi=180)
    plt.close(fig)


def figura_agregado() -> None:
    r = json.loads((RES / "resumen.json").read_text())
    cal = pd.read_csv(RES / "calibracion_por_jornada.csv")
    m, ing = r["alarmas"]["principal"]["modelo"], r["alarmas"]["principal"]["ingenua"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 5.2), gridspec_kw={"width_ratios": [1, 1.35]})

    # Panel A: alarmas verdaderas y falsas de cada regla.
    nombres = ["Banda del modelo", "Regla ingenua"]
    for i, d in enumerate((m, ing)):
        a.bar(i, d["verdaderas"], width=0.5, color=AZUL, edgecolor=FONDO, linewidth=2)
        a.bar(i, d["falsas"], width=0.5, bottom=d["verdaderas"], color=ROJO, edgecolor=FONDO, linewidth=2)
        a.text(i, d["verdaderas"] / 2, f"{d['verdaderas']}", ha="center", va="center", color="white",
               fontweight="bold")
        a.text(i, d["verdaderas"] + d["falsas"] / 2, f"{d['falsas']}", ha="center", va="center",
               color="white", fontweight="bold")
        lo, hi = d["tasa_falsas_ic95"]
        a.text(i, d["alarmas"] + 1.5, f"Falsas: {pct(d['tasa_falsas'])}\nIC 95 %: {pct(lo)} a {pct(hi)}",
               ha="center", va="bottom", fontsize=9.5)
    a.set_xticks([0, 1], nombres)
    a.set_xlim(-0.6, 1.6)
    a.set_ylim(0, 88)
    a.set_ylabel("Alarmas en diez temporadas")
    a.grid(axis="x", visible=False)
    a.bar([0], [0], color=AZUL, label="Verdaderas: terminó por debajo de la banda final")
    a.bar([0], [0], color=ROJO, label="Falsas: terminó dentro o por encima")
    a.legend(loc="upper left", frameon=False, fontsize=8.8, handlelength=1.2, borderaxespad=0.2)
    a.set_title("Alarmas de cada regla. El criterio pedía\ncomo mucho 25 % de falsas", loc="left",
                fontsize=10.5, pad=10)

    # Panel B: cobertura por jornada.
    b.plot(cal.jornada, 100 * cal.dentro_esperado, color=MORADO, linewidth=2, linestyle=(0, (5, 2)))
    b.plot(cal.jornada, 100 * cal.dentro, color=AZUL, linewidth=2)
    b.text(38.5, 100 * cal.dentro_esperado.iloc[-1], "Esperado\npor el modelo", va="center", fontsize=9.5)
    b.text(38.5, 100 * cal.dentro.iloc[-1], "Observado", va="center", fontsize=9.5)
    b.set_xlim(1, 38)
    b.set_ylim(70, 101)
    b.set_xticks([1, 5, 10, 15, 20, 25, 30, 35, 38])
    b.set_xlabel("Jornada")
    b.set_ylabel("Lecturas dentro de la banda (%)")
    c = r["calibracion"]
    b.set_title(f"Cobertura de la banda por jornada. En conjunto, {pct(c['dentro_observado'])} observado\n"
                f"frente a {pct(c['dentro_esperado'])} esperado", loc="left", fontsize=10.5, pad=10)

    fig.suptitle("La banda falla menos que la regla ingenua, pero no pasa el criterio",
                 x=0.06, y=0.975, ha="left", fontsize=13.5, fontweight="bold")
    fig.text(0.06, 0.015, "Serie A, de 2016/17 a 2025/26, 200 pares de equipo y temporada. Datos: openfootball/italy "
             "(CC0). Archivos: resultados/resumen.json y calibracion_por_jornada.csv", fontsize=8,
             color=TINTA, alpha=0.75)
    fig.subplots_adjust(left=0.06, right=0.9, top=0.8, bottom=0.13, wspace=0.22)
    fig.savefig(FIG / "resultado_agregado.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    figura_ejemplo()
    figura_agregado()
