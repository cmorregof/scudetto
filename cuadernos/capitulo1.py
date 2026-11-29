"""Cuentas del capítulo 1 de la guía: cuántos puntos hacen falta y cuánto varían.

Todo sale de la tabla final oficial de cada temporada completa de openfootball/italy,
armada con `simulador.tabla.tabla_oficial`, que ya resta las sanciones y aplica los
partidos de desempate registrados.

Para cada temporada hay dos maneras de medir un umbral:

* **Lo que hizo quien lo logró.** Los puntos del campeón, del cuarto y del decimoséptimo,
  que es el último que se salva.
* **Lo que habría bastado.** Un punto más que el primero que se quedó afuera: el segundo
  para el título, el quinto para el cuarto puesto y el decimoctavo para la permanencia.
  Con esos puntos se lograba el objetivo sin depender de ningún desempate.

El cuarto puesto se usa como referencia de la Champions, pero el número de plazas de la
Serie A cambió en el periodo y no está confirmado temporada por temporada. Por eso aquí
se habla de «cuarto puesto» y no de Champions.

Se corre con `python cuadernos/capitulo1.py`, que escribe `resultados/capitulo1/`.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from simulador.datos import leer_todo  # noqa: E402
from simulador.tabla import tabla_oficial  # noqa: E402

DATOS = RAIZ / "datos" / "openfootball_italy"
SALIDA = RAIZ / "resultados" / "capitulo1"
PARTIDOS_POR_TEMPORADA = 380

# Umbral: (puesto de quien lo logra, puesto del primero que queda afuera).
UMBRALES = {"titulo": (1, 2), "cuarto": (4, 5), "permanencia": (17, 18)}
NOMBRES = {"titulo": "Título", "cuarto": "Cuarto puesto", "permanencia": "Permanencia"}

ROJO, AZUL, MORADO, GRIS, FONDO = "#D7263D", "#1D4E89", "#6C4AB6", "#9AA5B1", "#FBFAF7"
COLORES = {"titulo": ROJO, "cuarto": AZUL, "permanencia": MORADO}


def tablas_finales(raiz: Path = DATOS) -> pd.DataFrame:
    """Tabla final oficial de cada temporada completa, una fila por equipo."""
    todo = leer_todo(raiz)
    filas = []
    for temporada, partidos in todo.items():
        if len(partidos) != PARTIDOS_POR_TEMPORADA or not all(p.jugado for p in partidos):
            continue
        filas.append(tabla_oficial(partidos, temporada).assign(temporada=temporada))
    return pd.concat(filas, ignore_index=True)


def umbrales_por_temporada(tablas: pd.DataFrame) -> pd.DataFrame:
    """Puntos de quien logró cada objetivo y puntos que habrían bastado, por temporada."""
    pts = tablas.pivot(index="temporada", columns="puesto", values="pts")
    salida = pd.DataFrame(index=pts.index)
    for nombre, (dentro, fuera) in UMBRALES.items():
        salida[f"{nombre}_logrado"] = pts[dentro]
        salida[f"{nombre}_bastaba"] = pts[fuera] + 1
    salida["campeon"] = tablas[tablas.puesto == 1].set_index("temporada").equipo
    return salida.reset_index()


def resumen_umbrales(umbrales: pd.DataFrame) -> pd.DataFrame:
    """Media, mediana, extremos, desviación y cambio medio de un año al siguiente."""
    filas = []
    for nombre in UMBRALES:
        for medida in ("logrado", "bastaba"):
            x = umbrales[f"{nombre}_{medida}"].to_numpy(dtype=float)
            filas.append({
                "umbral": nombre, "medida": medida, "temporadas": len(x),
                "media": x.mean(), "mediana": np.median(x), "minimo": x.min(),
                "maximo": x.max(), "desviacion": x.std(ddof=1),
                "cambio_anual_medio": np.abs(np.diff(x)).mean(),
                "cambio_anual_maximo": np.abs(np.diff(x)).max(),
            })
    return pd.DataFrame(filas)


def curva_suficiencia(umbrales: pd.DataFrame, puntos=range(20, 101)) -> pd.DataFrame:
    """Fracción de temporadas en que cada total de puntos aseguraba cada objetivo."""
    filas = []
    for x in puntos:
        fila = {"puntos": x}
        for nombre in UMBRALES:
            fila[f"p_{nombre}"] = (umbrales[f"{nombre}_bastaba"] <= x).mean()
        filas.append(fila)
    return pd.DataFrame(filas)


def puntos_por_puesto(tablas: pd.DataFrame) -> pd.DataFrame:
    """Puntos de cada puesto en las temporadas completas: mínimo, mediana y máximo."""
    g = tablas.groupby("puesto").pts
    return pd.DataFrame({"minimo": g.min(), "mediana": g.median(), "maximo": g.max(),
                         "media": g.mean()}).reset_index()


# ------------------------------------------------------------------------- figuras

def _estilo(ax):
    ax.set_facecolor(FONDO)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(GRIS)
    ax.tick_params(colors="#333333", labelsize=9)
    ax.grid(axis="y", color=GRIS, alpha=0.3, linewidth=0.6)


def _figura(ancho=8.0, alto=4.5):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(ancho, alto), dpi=110)
    fig.patch.set_facecolor(FONDO)
    _estilo(ax)
    return fig, ax


def figura_umbrales(umbrales: pd.DataFrame):
    """Puntos de quien logró cada objetivo y los que habrían bastado, temporada a temporada."""
    fig, ax = _figura()
    x = np.arange(len(umbrales))
    for nombre in UMBRALES:
        c = COLORES[nombre]
        ax.plot(x, umbrales[f"{nombre}_logrado"], "-o", color=c, lw=2, ms=4,
                label=f"{NOMBRES[nombre]}: lo que hizo quien lo logró")
        ax.plot(x, umbrales[f"{nombre}_bastaba"], "--", color=c, lw=1.2, alpha=0.8,
                label=f"{NOMBRES[nombre]}: lo que habría bastado")
    ax.set_xticks(x, [t.replace("-", "/") for t in umbrales.temporada], rotation=45, ha="right")
    ax.set_ylabel("Puntos")
    ax.set_title("Puntos de cada umbral en la Serie A", loc="left", fontsize=12)
    ax.legend(fontsize=7.5, frameon=False, ncol=3, loc="upper center",
              bbox_to_anchor=(0.5, -0.22))
    fig.tight_layout()
    return fig


def figura_suficiencia(curva: pd.DataFrame, n_temporadas: int):
    """Con cuántos puntos se aseguraba cada objetivo, en cuántas de las temporadas."""
    fig, ax = _figura()
    for nombre in UMBRALES:
        ax.step(curva.puntos, curva[f"p_{nombre}"], where="post", color=COLORES[nombre],
                lw=2, label=NOMBRES[nombre])
    ax.set_xlabel("Puntos al final de la temporada")
    ax.set_ylabel(f"Fracción de las {n_temporadas} temporadas")
    ax.set_ylim(-0.02, 1.02)
    ax.set_title("Con cuántos puntos se aseguraba cada objetivo", loc="left", fontsize=12)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    fig.tight_layout()
    return fig


def figura_puestos(por_puesto: pd.DataFrame):
    """Rango de puntos de cada puesto entre temporadas."""
    fig, ax = _figura()
    colores = [ROJO if p == 1 else AZUL if p <= 4 else MORADO if p >= 18 else GRIS
               for p in por_puesto.puesto]
    ax.vlines(por_puesto.puesto, por_puesto.minimo, por_puesto.maximo, colors=colores, lw=6,
              alpha=0.45)
    ax.scatter(por_puesto.puesto, por_puesto.mediana, color=colores, s=28, zorder=3)
    ax.set_xticks(por_puesto.puesto)
    ax.set_xlabel("Puesto final")
    ax.set_ylabel("Puntos")
    ax.set_title("Puntos de cada puesto: mínimo, mediana y máximo", loc="left", fontsize=12)
    fig.tight_layout()
    return fig


def main() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    tablas = tablas_finales()
    umbrales = umbrales_por_temporada(tablas)
    curva = curva_suficiencia(umbrales)
    por_puesto = puntos_por_puesto(tablas)
    tablas.to_csv(SALIDA / "tablas_finales.csv", index=False)
    umbrales.to_csv(SALIDA / "umbrales_por_temporada.csv", index=False)
    resumen_umbrales(umbrales).to_csv(SALIDA / "resumen_umbrales.csv", index=False)
    curva.to_csv(SALIDA / "curva_suficiencia.csv", index=False)
    por_puesto.to_csv(SALIDA / "puntos_por_puesto.csv", index=False)
    figura_umbrales(umbrales).savefig(SALIDA / "umbrales.png", facecolor=FONDO)
    figura_suficiencia(curva, len(umbrales)).savefig(SALIDA / "suficiencia.png", facecolor=FONDO)
    figura_puestos(por_puesto).savefig(SALIDA / "puestos.png", facecolor=FONDO)


if __name__ == "__main__":
    main()
