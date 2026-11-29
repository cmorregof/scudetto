"""Figura del README: RPS de cada modelo con su intervalo del 95 %.

Lee resultados/validacion/metricas.csv y, si existe, resultados/prueba/metricas.csv, que
pasa a ser el panel principal. Guarda docs/figuras/comparacion_modelos.png.

Uso:
    conda run -n scudetto python herramientas/figura_readme.py
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "app"))
import comun  # noqa: E402  Nombres, grupos y paleta de la aplicación.

SALIDA = RAIZ / "docs" / "figuras" / "comparacion_modelos.png"


def panel(carpeta: Path, papel: str) -> dict | None:
    metricas = comun.leer_csv(carpeta / "metricas.csv")
    if metricas is None:
        return None
    meta = json.loads((carpeta / "meta.json").read_text())
    hiper = comun.leer_json(carpeta / "hiperparametros.json") or meta.get("hiperparametros")
    return {"metricas": metricas, "hiper": hiper,
            "titulo": f"{papel} season {comun.temporada(meta['temporada'])}"}


def main() -> None:
    paneles = [p for p in (panel(RAIZ / "resultados" / "prueba", "Test"),
                           panel(RAIZ / "resultados" / "validacion", "Validation")) if p]
    if paneles[0]["titulo"].startswith("Test"):
        paneles[0]["titulo"] += " (main result, measured once)"
    orden = list(paneles[0]["metricas"].sort_values("rps", ascending=False).modelo)

    plt.rcParams.update({"font.size": 10, "axes.edgecolor": comun.GRIS, "axes.labelcolor": comun.TEXTO,
                         "xtick.color": comun.TEXTO, "ytick.color": comun.TEXTO, "text.color": comun.TEXTO})
    fig, ejes = plt.subplots(1, len(paneles), figsize=(4.6 * len(paneles) + 1.6, 3.9), sharey=True, sharex=True,
                             facecolor=comun.FONDO, squeeze=False)
    for eje, p in zip(ejes[0], paneles):
        m = p["metricas"].set_index("modelo").loc[[x for x in orden if x in set(p["metricas"].modelo)]]
        y = range(len(m))
        colores = [comun.COLOR_GRUPO[comun.grupo(x)] for x in m.index]
        eje.set_facecolor(comun.FONDO)
        eje.hlines(y, m.rps_inf, m.rps_sup, colors=colores, linewidth=2.4)
        eje.scatter(m.rps, y, c=colores, s=46, zorder=3)
        eje.set_yticks(list(y), [comun.nombre(x, p["hiper"]) for x in m.index])
        eje.set_title(p["titulo"], fontsize=10.5, loc="left")
        eje.set_xlabel("Ranked probability score (lower is better)")
        eje.grid(axis="x", color=comun.GRIS, alpha=0.35, linewidth=0.7)
        for lado in ("top", "right", "left"):
            eje.spines[lado].set_visible(False)
        eje.tick_params(axis="y", length=0)
    fig.text(0.01, 0.01, "Red marks the main model, purple the average of three models and gray the naive baseline. "
             "Bars are 95 % intervals "
             "from a bootstrap over rounds. Source: resultados/*/metricas.csv",
             fontsize=8, color=comun.GRIS)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(SALIDA, dpi=170, facecolor=comun.FONDO)
    print(SALIDA.relative_to(RAIZ))


if __name__ == "__main__":
    main()
