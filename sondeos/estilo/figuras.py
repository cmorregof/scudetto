"""Figuras del sondeo 1. Lee sondeos/estilo/resultados/ y escribe ahí dos PNG."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

R = Path(__file__).parent / "resultados"
ROJO, AZUL, MORADO, GRIS, FONDO, TINTA = "#D7263D", "#1D4E89", "#6C4AB6", "#9AA5B1", "#FBFAF7", "#22272E"
FUENTE = "Datos: StatsBomb Open Data. Barcelona, liga española, 2005/06 a 2020/21."

plt.rcParams.update({
    "figure.facecolor": FONDO, "axes.facecolor": FONDO, "savefig.facecolor": FONDO,
    "axes.edgecolor": GRIS, "axes.labelcolor": TINTA, "xtick.color": TINTA, "ytick.color": TINTA,
    "text.color": TINTA, "font.size": 11, "axes.spines.top": False, "axes.spines.right": False,
})


def figura_distancias() -> None:
    pares = pd.read_csv(R / "pares_consecutivos.csv")
    c = pd.read_csv(R / "distancias_c_jugadores_distintos.csv")
    b = np.concatenate([pares.d_b_t, pares.d_b_t1])
    series = [
        ("(b) Mismo jugador, misma temporada", b, GRIS),
        ("(a) Mismo jugador, temporadas consecutivas", pares.d_a_mitades.values, ROJO),
        ("(c) Jugadores distintos, misma posición", c.d_c_mitades[c.misma_posicion].values, MORADO),
        ("(c) Jugadores distintos, todos", c.d_c_mitades.values, AZUL),
    ]
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    bins = np.linspace(0, 2.6, 53)
    for nombre, x, col in series:
        ax.hist(x, bins=bins, density=True, histtype="stepfilled", color=col, alpha=0.16)
        ax.hist(x, bins=bins, density=True, histtype="step", color=col, lw=1.8,
                label=f"{nombre} · mediana {np.median(x):.2f} · n = {len(x)}")
        ax.axvline(np.median(x), color=col, lw=1, ls=":")
    ax.set_xlim(0, 2.6)
    ax.set_xlabel("Distancia de estilo entre mitades de temporada (desviaciones estándar por rasgo)")
    ax.set_ylabel("Densidad")
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.legend(frameon=False, loc="upper right", fontsize=10)
    ax.set_title("De un año al siguiente un jugador se mueve un poco más que el ruido,\n"
                 "y mucho menos que la distancia a un compañero de su misma posición",
                 loc="left", fontsize=13, fontweight="bold")
    fig.text(0.012, 0.012, FUENTE + " Todas las distancias usan medias temporadas, para igualar el ruido.",
             fontsize=8.5, color="#5B6470")
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    fig.savefig(R / "fig1_distancias.png", dpi=170)
    plt.close(fig)


def figura_modelo() -> None:
    res = json.loads((R / "resumen.json").read_text())
    m, comp = res["modelo"], res["comprobaciones_no_declaradas_de_antemano"]
    filas = [
        ("Placebo: partidos alternos\nde una misma temporada", comp["placebo_cuartos_alternos"], GRIS),
        ("Con cambio de posición principal", m["con_cambio_de_posicion"], MORADO),
        ("Sin cambio de posición principal", m["sin_cambio_de_posicion"], AZUL),
        ("Centrado por temporada", m["centrado_por_temporada"], AZUL),
        ("Principal", m["principal"], ROJO),
    ]
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1.25, 1]})
    for y, (nombre, e, col) in enumerate(filas):
        lo, hi = e["R_ic95"]
        ax.plot([lo, hi], [y, y], color=col, lw=3, solid_capstyle="round")
        ax.plot(e["R"], y, "o", color=col, ms=8)
        ax.text(hi + 0.08, y, f"{e['R']:.2f}  [{lo:.2f}, {hi:.2f}]  ·  {e['n_pares']} pares",
                va="center", fontsize=9.5)
    ax.axvline(0, color=TINTA, lw=1.2)
    ax.text(0.03, len(filas) - 0.45, "solo ruido", fontsize=9.5, color=TINTA, va="center")
    ax.set_yticks(range(len(filas)), [f[0] for f in filas])
    ax.set_ylim(-0.6, len(filas) - 0.2)
    ax.set_xlim(-0.4, 6.4)
    ax.set_xlabel("R = varianza de cambio real / varianza de ruido de una temporada")
    ax.set_title("La razón queda lejos de cero", loc="left", fontsize=13, fontweight="bold")
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)

    d = comp["por_desfase_en_temporadas"]
    L = np.array([int(k) for k in d])
    s = np.array([d[k]["sigma2_eta"] for k in d])
    lo = np.array([d[k]["sigma2_eta_ic95"][0] for k in d]); hi = np.array([d[k]["sigma2_eta_ic95"][1] for k in d])
    ax2.plot([0, 4.3], [0, 4.3 * s[0]], color=GRIS, lw=1.5, ls="--")
    ax2.text(0.25, 6.9, "línea discontinua:\nlo que predice una\ncaminata aleatoria", color="#5B6470", fontsize=9.5)
    ax2.vlines(L, lo, hi, color=ROJO, lw=3)
    ax2.plot(L, s, "o", color=ROJO, ms=8)
    for l, v, k in zip(L, s, d):
        ax2.text(l + 0.1, v - 0.35, f"{d[k]['n_pares']} pares", fontsize=9, color="#5B6470")
    ax2.set_xticks(L)
    ax2.set_xlim(0, 4.7); ax2.set_ylim(0, 8.2)
    ax2.set_xlabel("Temporadas de separación")
    ax2.set_ylabel("Varianza de cambio real (suma de 20 rasgos)")
    ax2.set_title("El cambio se acumula con los años", loc="left", fontsize=13, fontweight="bold")
    fig.text(0.012, 0.012, FUENTE + " Intervalos del 95 % por bootstrap sobre jugadores.",
             fontsize=8.5, color="#5B6470")
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    fig.savefig(R / "fig2_modelo.png", dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    figura_distancias()
    figura_modelo()
