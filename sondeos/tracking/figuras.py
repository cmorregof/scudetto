"""Figuras del sondeo 3: un caso del contrafactual y la distribución de la reducción.

El caso es, por regla, la situación de la muestra de 30 con mayor reducción.

Uso:
    python -m sondeos.tracking.figuras
"""
from __future__ import annotations

import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from sondeos.tracking.contrafactual import NOMBRES, PASO, SALIDA, analizables, vectores
from sondeos.tracking.esquema import MUESTRA
from tracking.confiabilidad import zona_de_avance
from tracking.control import control_del_campo
from tracking.datos import cargar_partido
from tracking.figuras import AZUL, FONDO, GRIS, MORADO, NOTA_DATOS, ROJO, TINTA, estilo
from tracking.velocidades import velocidad_suavizada

FIGURAS = SALIDA / "figuras"
MORADOS = LinearSegmentedColormap.from_list("fondo_morado", [FONDO, MORADO])


def _coma(v: float, dec: int = 1) -> str:
    return f"{v:.{dec}f}".replace(".", ",")


def figura_caso():
    casos = [json.loads(p.read_text()) for p in sorted(MUESTRA.glob("*.json"))]
    s = max(casos, key=lambda c: c["reduccion"])
    mid, eid = s["id"].split(":")
    df = analizables()
    fila = df[(df["match_id"] == int(mid)) & (df["event_id"] == eid)].iloc[0]
    p = cargar_partido(int(mid))
    f = int(fila.frame)
    xy = p.xy[f].astype(float)
    vel = velocidad_suavizada(p)[f].astype(float)
    det = (p.detectado & p.presente)[f]
    pres = p.presente[f]
    jp, jd = p.indice(int(fila.poseedor_id)), p.indice(int(fila.defensor_id))
    eq = p.jugadores["equipo"].to_numpy()
    atacante = eq == eq[jp]
    portero = p.jugadores["es_portero"].to_numpy(bool)
    sent = int(fila.sentido_att)
    zona = zona_de_avance(xy[jp], sent, p.largo, p.ancho)
    bal = p.cuadros[["balon_x", "balon_y"]].to_numpy()[f]
    ia, idf = np.flatnonzero(atacante & pres), np.flatnonzero(~atacante & pres)

    def control(pos):
        return control_del_campo(zona, bal, pos[ia], vel[ia], pos[idf], vel[idf],
                                 portero_def=portero[idf])[0]

    nuevo = xy.copy()
    nuevo[jd] = xy[jd] + PASO * vectores(sent)[int(fila.dir_optima)]
    c0, c1 = control(xy), control(nuevo)
    assert abs(c0.mean() - fila.espacio_original) < 1e-5 and abs(c1.mean() - fila.espacio_minimo) < 1e-5

    estilo()
    from matplotlib.collections import PatchCollection
    from matplotlib.lines import Line2D
    from matplotlib.patches import Rectangle
    x0, x1 = zona[:, 0].min() - 13, zona[:, 0].max() + 3
    y0, y1 = zona[:, 1].min() - 3, zona[:, 1].max() + 4
    if sent < 0:
        x0, x1 = zona[:, 0].min() - 3, zona[:, 0].max() + 13
    alto = 5.0 * (y1 - y0) / (x1 - x0)
    fig = plt.figure(figsize=(11.5, alto + 2.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[alto, 0.12], hspace=0.12, wspace=0.06,
                          left=0.04, right=0.96, top=1 - 1.15 / (alto + 2.6), bottom=1.1 / (alto + 2.6))
    ejes = [fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])]
    titulos = [f"Como fue: el equipo del poseedor controla el {_coma(100 * c0.mean())} % de la zona",
               f"Con el defensor 2 m más allá: {_coma(100 * c1.mean())} %"]
    for ax, c, pos, tit in zip(ejes, (c0, c1), (xy, nuevo), titulos):
        m = PatchCollection([Rectangle((x - 1, y - 1), 2, 2) for x, y in zona], cmap=MORADOS,
                            edgecolor=FONDO, linewidth=0.4, zorder=1)
        m.set_array(c)
        m.set_clim(0, 1)
        ax.add_collection(m)
        for idx, color in ((ia, AZUL), (idf, ROJO)):
            d = idx[det[idx]]
            e = idx[~det[idx]]
            ax.scatter(pos[d, 0], pos[d, 1], s=120, color=color, edgecolor=FONDO, lw=1.5, zorder=4)
            ax.scatter(pos[e, 0], pos[e, 1], s=120, facecolor=FONDO, edgecolor=color, lw=1.5, zorder=4)
        ax.scatter(*pos[jp], s=330, facecolor="none", edgecolor=TINTA, lw=1.6, zorder=5)
        ax.set_title(tit, loc="left")
        L, A = p.largo / 2, p.ancho / 2
        ax.plot([-L, L, L, -L, -L], [-A, -A, A, A, -A], color=GRIS, lw=1.0, zorder=2)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.set_aspect("equal")
        ax.grid(False)
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
    lado = -1 if sent > 0 else 1          # las etiquetas van del lado contrario a la zona
    al = "right" if sent > 0 else "left"
    ejes[1].scatter(*xy[jd], s=120, facecolor="none", edgecolor=ROJO, lw=1.2, ls=":", zorder=4)
    ejes[1].annotate("", xy=nuevo[jd], xytext=xy[jd], zorder=6,
                     arrowprops=dict(arrowstyle="-|>", color=TINTA, lw=1.8, shrinkA=5, shrinkB=5))
    kw = dict(textcoords="offset points", fontsize=9.5, ha=al, va="center",
              arrowprops=dict(arrowstyle="-", color=TINTA, lw=0.6, shrinkB=8))
    ejes[0].annotate(f"{s['poseedor']['nombre']}, con el balón", xy=xy[jp], xytext=(lado * 30, 18), **kw)
    ejes[0].annotate(f"{s['defensor']['nombre']}, a {_coma(s['distancia_poseedor_defensor_m'])} m",
                     xy=xy[jd], xytext=(lado * 30, -4), **kw)
    ejes[1].annotate("2 m " + s["direccion_optima"].replace(" y la banda", "\ny la banda"),
                     xy=nuevo[jd], xytext=(-lado * 34, -30), **{**kw, "ha": "left" if al == "right" else "right"},
                     bbox=dict(facecolor=FONDO, edgecolor="none", pad=2.5, alpha=0.92))
    flecha = "→" if sent > 0 else "←"
    ejes[0].text(x0 + 0.5, y0 + 0.8, f"{s['poseedor']['equipo']} ataca {flecha}", fontsize=9, color=TINTA)
    marcas = [Line2D([], [], marker="o", ls="", color=AZUL, ms=9, label=s["poseedor"]["equipo"]),
              Line2D([], [], marker="o", ls="", color=ROJO, ms=9, label=s["defensor"]["equipo"]),
              Line2D([], [], marker="o", ls="", mfc=FONDO, mec=GRIS, mew=1.5, ms=9,
                     label="posición extrapolada (sin relleno)"),
              Line2D([], [], color=GRIS, lw=1.0, label="borde de la cancha")]
    fig.legend(handles=marcas, loc="upper left", bbox_to_anchor=(0.035, 1 - 0.42 / (alto + 2.6)),
               ncol=4, fontsize=9, handletextpad=0.3, columnspacing=1.6)
    cax = fig.add_subplot(gs[1, :])
    cb = fig.colorbar(m, cax=cax, orientation="horizontal")
    cb.set_label("Control del equipo del poseedor en cada punto de su zona de avance (0 a 1)")
    cb.outline.set_visible(False)
    cax.grid(False)
    fig.suptitle(f"Un paso del defensor más cercano y el espacio del poseedor · minuto {s['minuto']}, "
                 f"{s['partido']['equipo_local']} contra {s['partido']['equipo_visitante']}",
                 x=0.04, y=0.995, ha="left", va="top", fontsize=12.5, fontweight="bold")
    fig.text(0.04, 0.012, "Solo se mueve un jugador y nadie responde. Es lo que mide el modelo de control del "
             "campo, no lo que el jugador debía hacer.\n" + NOTA_DATOS + " Caso: la mayor reducción de la muestra fija de 30.",
             fontsize=8.5, color=TINTA, va="bottom")
    FIGURAS.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURAS / "contrafactual_caso.png", dpi=160)
    plt.close(fig)


def figura_distribucion():
    df = analizables()
    estilo()
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 4.8), gridspec_kw={"width_ratios": [1, 1.15]})
    r = 100 * df["reduccion"]
    bordes = np.arange(-1, 10.01, 0.25)
    a.hist(r.clip(upper=9.99), bins=bordes, color=MORADO, edgecolor=FONDO, lw=0.6)
    med = r.median()
    a.axvline(med, color=TINTA, lw=1)
    a.text(med + 0.15, a.get_ylim()[1] * 0.93, f"mediana {_coma(med)} puntos", fontsize=9)
    a.set_xlabel("Reducción del espacio del poseedor, en puntos porcentuales de su zona")
    a.set_ylabel("Situaciones")
    a.set_title("Cuánto baja el espacio con el mejor de los ocho pasos", loc="left")
    a.text(9.9, a.get_ylim()[1] * 0.12, "9,75 o más", fontsize=8, ha="right", color=TINTA)
    a.grid(axis="x", visible=False)

    frac = [100 * (df["direccion_optima"] == n).mean() for n in NOMBRES]
    cortos = ["hacia su portería", "su portería y banda izquierda", "banda izquierda",
              "portería rival y banda izquierda", "hacia la portería rival",
              "portería rival y banda derecha", "banda derecha", "su portería y banda derecha"]
    orden = np.argsort(frac)
    b.barh(np.arange(8), np.array(frac)[orden], color=AZUL, height=0.62)
    b.set_yticks(np.arange(8), [cortos[i] for i in orden])
    for y, i in enumerate(orden):
        b.text(frac[i] + 0.4, y, f"{_coma(frac[i])} %", va="center", fontsize=9)
    b.set_xlim(0, max(frac) * 1.15)
    b.set_xlabel("Porcentaje de las situaciones")
    b.set_title("Dirección que deja menos espacio al poseedor", loc="left")
    b.set_ylabel("Vista desde el equipo que defiende")
    b.grid(axis="y", visible=False)
    fig.text(0.01, -0.03, f"{len(df):,} situaciones".replace(",", ".") + " con los jugadores relevantes detectados. "
             "El mínimo de ocho opciones casi siempre baja algo: el promedio de las ocho da "
             f"{_coma(-100 * df['reduccion_media_direcciones'].mean())} puntos más de espacio.\n"
             + NOTA_DATOS, fontsize=8.5, va="top")
    fig.tight_layout()
    fig.savefig(FIGURAS / "contrafactual_distribucion.png", dpi=160, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    figura_distribucion()
    figura_caso()
