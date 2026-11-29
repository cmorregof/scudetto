"""Figuras de la pieza de tracking. Leen solo los resultados agregados de resultados/tracking.

Uso:
    python -m tracking.figuras deteccion
    python -m tracking.figuras velocidades
    python -m tracking.figuras control          # lee los datos crudos de un partido
    python -m tracking.figuras confiabilidad
    python -m tracking.figuras espacio
    python -m tracking.figuras presion
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.ticker  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from tracking import deteccion  # noqa: E402

ROJO, AZUL, MORADO, GRIS, FONDO = "#D7263D", "#1D4E89", "#6C4AB6", "#9AA5B1", "#FBFAF7"
TINTA = "#22262B"
SALIDA = Path(__file__).resolve().parent.parent / "resultados" / "tracking"
FIGURAS = SALIDA / "figuras"
SECUENCIAL = LinearSegmentedColormap.from_list("fondo_azul", [FONDO, AZUL])
NOTA_DATOS = "Datos: SkillCorner Open Data, A-League 2024/25, 20 partidos."


def pct(v: float, dec: int = 1) -> str:
    """Porcentaje con coma decimal y espacio, como en el resto del proyecto: 56,6 %."""
    return f"{100 * v:.{dec}f} %".replace(".", ",")


def estilo():
    plt.rcParams.update({
        "figure.facecolor": FONDO, "axes.facecolor": FONDO, "savefig.facecolor": FONDO,
        "axes.edgecolor": GRIS, "axes.labelcolor": TINTA, "xtick.color": TINTA,
        "ytick.color": TINTA, "text.color": TINTA, "axes.spines.top": False,
        "axes.spines.right": False, "axes.grid": True, "grid.color": "#E4E1DA",
        "grid.linewidth": 0.6, "font.size": 10, "axes.titlesize": 11,
        "axes.titleweight": "bold", "legend.frameon": False, "axes.axisbelow": True,
    })


def _cancha(ax, largo=105.0, ancho=68.0):
    """Líneas de la cancha en gris, sobre coordenadas centradas."""
    kw = dict(color=GRIS, lw=0.8, zorder=3)
    L, A = largo / 2, ancho / 2
    ax.plot([-L, L, L, -L, -L], [-A, -A, A, A, -A], **kw)
    ax.plot([0, 0], [-A, A], **kw)
    t = np.linspace(0, 2 * np.pi, 100)
    ax.plot(9.15 * np.cos(t), 9.15 * np.sin(t), **kw)
    for s in (-1, 1):
        ax.plot([s * L, s * (L - 16.5), s * (L - 16.5), s * L], [-20.16, -20.16, 20.16, 20.16], **kw)
        ax.plot([s * L, s * (L - 5.5), s * (L - 5.5), s * L], [-9.16, -9.16, 9.16, 9.16], **kw)
    ax.set_xlim(-L - 1, L + 1)
    ax.set_ylim(-A - 1, A + 1)
    ax.set_aspect("equal")
    ax.grid(False)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


def _orden_dist(cats):
    num = [c for c in cats if c != "sin_balon"]
    return sorted(num, key=lambda c: float(c.split("-")[0].rstrip("+")))


def figura_deteccion() -> list[Path]:
    estilo()
    FIGURAS.mkdir(parents=True, exist_ok=True)
    c = pd.read_csv(deteccion.CONTEOS)
    rutas = []

    # 1. Mapa por zona absoluta de la cancha.
    z = deteccion.fraccion(c[c["dimension"] == "zona"], ["categoria"])
    nx, ny = len(deteccion.BORDES_X) - 1, len(deteccion.BORDES_Y) - 1
    mapa = np.full((ny, nx), np.nan)
    for r in z.itertuples():
        i, j = (int(v) for v in r.categoria.split("_"))
        mapa[j, i] = r.fraccion_detectada
    fig, ax = plt.subplots(figsize=(8.2, 5.6))
    im = ax.pcolormesh(deteccion.BORDES_X, deteccion.BORDES_Y, mapa, cmap=SECUENCIAL,
                       vmin=0, vmax=1, shading="flat", zorder=1)
    _cancha(ax)
    cb = fig.colorbar(im, ax=ax, orientation="horizontal", fraction=0.05, pad=0.04, shrink=0.6)
    cb.set_label("Fracción de posiciones detectadas")
    cb.outline.set_visible(False)
    tot = c[c["dimension"] == "total"]
    f_tot = tot["n_detectadas"].sum() / tot["n_posiciones"].sum()
    ax.set_title("Dónde ve la cámara a los jugadores", loc="left", pad=20)
    ax.text(0, 1.015, "Fracción detectada por celda de unos 5 m, en coordenadas absolutas. "
            f"Total: {pct(f_tot)}.", transform=ax.transAxes, fontsize=9, color=TINTA)
    fig.text(0.01, 0.01, NOTA_DATOS + " Cuadros en juego.", fontsize=8, color=GRIS)
    ruta = FIGURAS / "deteccion_por_zona.png"
    fig.savefig(ruta, dpi=150, bbox_inches="tight")
    plt.close(fig)
    rutas.append(ruta)

    # 2. Por distancia al balón, separando balón detectado y extrapolado, y por rango.
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)
    de = c[c["dimension"] == "distancia_balon_estado"].copy()
    de[["dist", "estado"]] = de["categoria"].str.split("|", expand=True)
    orden = _orden_dist(de["dist"].unique())
    centros = {}
    for k, a in enumerate(orden):
        lo = float(a.split("-")[0].rstrip("+"))
        hi = float(a.split("-")[1]) if "-" in a else lo + 10
        centros[a] = (lo + hi) / 2
    for estado, color, nombre in (("balon_detectado", AZUL, "balón detectado"),
                                  ("balon_extrapolado", ROJO, "balón extrapolado")):
        g = deteccion.fraccion(de[de["estado"] == estado], ["dist"]).set_index("dist").loc[orden]
        xs = [centros[a] for a in orden]
        a1.plot(xs, g["fraccion_detectada"], color=color, lw=2, marker="o", ms=5)
        a1.annotate(nombre, (xs[-1], g["fraccion_detectada"].iloc[-1]), xytext=(6, 0),
                    textcoords="offset points", color=TINTA, fontsize=9, va="center")
    todas = deteccion.fraccion(c[c["dimension"] == "distancia_balon"], ["categoria"])
    todas = todas.set_index("categoria").loc[orden]
    a1.plot([centros[a] for a in orden], todas["fraccion_detectada"], color=GRIS, lw=1.2,
            ls="--", zorder=1)
    a1.annotate("todas", (centros[orden[0]], todas["fraccion_detectada"].iloc[0]),
                xytext=(4, 8), textcoords="offset points", color=GRIS, fontsize=9)
    a1.set_xlabel("Distancia del jugador al balón (m)")
    a1.set_ylabel("Fracción de posiciones detectadas")
    a1.set_ylim(0, 1)
    a1.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: pct(v, 0)))
    a1.set_xlim(0, 64)
    a1.set_title("Según la distancia al balón", loc="left")

    rg = c[(c["dimension"] == "rango_cercania") & (c["categoria"] != "sin_balon")]
    g = deteccion.fraccion(rg, ["categoria"])
    g["k"] = g["categoria"].astype(int)
    g = g.sort_values("k")
    a2.bar(g["k"], g["fraccion_detectada"], color=AZUL, width=0.8)
    a2.set_xlabel("Jugador según su cercanía al balón (1 = el más cercano)")
    a2.set_title("Según el orden de cercanía", loc="left")
    a2.set_xticks([1, 5, 10, 15, 20, 22])
    for k in (1, 22):
        v = g.loc[g["k"] == k, "fraccion_detectada"].iloc[0]
        a2.annotate(pct(v, 0), (k, v), xytext=(0, 3), textcoords="offset points",
                    ha="center", fontsize=8, color=TINTA)
    fig.text(0.01, -0.02, NOTA_DATOS + " Cuadros en juego.", fontsize=8, color=GRIS)
    fig.tight_layout()
    ruta = FIGURAS / "deteccion_por_distancia_al_balon.png"
    fig.savefig(ruta, dpi=150, bbox_inches="tight")
    plt.close(fig)
    rutas.append(ruta)
    return rutas


def figura_velocidades() -> list[Path]:
    """Distribución de la rapidez suavizada, en posiciones detectadas y extrapoladas."""
    import json

    from tracking import velocidades
    estilo()
    FIGURAS.mkdir(parents=True, exist_ok=True)
    h = pd.read_csv(velocidades.HISTOGRAMA)
    h = h[h["tipo"] == "suavizada"].groupby(["posicion", "desde"])["n"].sum().reset_index()
    fig, ax = plt.subplots(figsize=(8, 4.2))
    for pos, color, nombre, dy in (("detectada", AZUL, "posiciones detectadas", 10),
                                   ("extrapolada", ROJO, "posiciones extrapoladas", -16)):
        g = h[h["posicion"] == pos].sort_values("desde")
        frac = g["n"] / g["n"].sum()
        x = g["desde"] + 0.25
        ax.plot(x, frac, color=color, lw=2)
        k = int(np.searchsorted(x.to_numpy(), 6.0))
        ax.annotate(nombre, (x.iloc[k], frac.iloc[k]), xytext=(6, dy), textcoords="offset points",
                    color=TINTA, fontsize=9)
    ax.axvline(velocidades.VMAX, color=GRIS, lw=1.2, ls="--")
    ax.annotate("umbral de 12 m/s", (velocidades.VMAX, 0.02), xytext=(4, 0),
                textcoords="offset points", color=GRIS, fontsize=9)
    ax.set_yscale("log")
    ax.set_xlim(0, 16)
    ax.set_xlabel("Rapidez suavizada (m/s)")
    ax.set_ylabel("Fracción de posiciones (escala log)")
    r = json.loads((SALIDA / "velocidades_resumen.json").read_text())
    ax.set_title("Rapidez de los jugadores según la detección de su posición", loc="left", pad=20)
    ax.text(0, 1.015, f"Por encima de 12 m/s quedan {r['suavizada_imposibles']} de "
            f"{r['suavizada_n']:,} velocidades suavizadas.".replace(",", "."),
            transform=ax.transAxes, fontsize=9, color=TINTA)
    fig.text(0.01, -0.02, NOTA_DATOS + " Savitzky y Golay, ventana de 0,7 s.", fontsize=8, color=GRIS)
    fig.tight_layout()
    ruta = FIGURAS / "velocidades_por_deteccion.png"
    fig.savefig(ruta, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return [ruta]


def figura_confiabilidad() -> list[Path]:
    """Qué parte de cada acción defensiva sobre el poseedor descansa en posiciones extrapoladas."""
    import json
    estilo()
    r = json.loads((SALIDA / "confiabilidad_resumen.json").read_text())
    ev = pd.read_csv(SALIDA / "confiabilidad_acciones_defensivas.csv", low_memory=False)
    ev = ev[ev["control_att"].notna()]
    filas = [
        ("Poseedor detectado", r["acciones_fraccion_poseedor_det"]),
        ("Defensor de la acción detectado", r["acciones_fraccion_defensor_evento_det"]),
        ("Defensor más cercano detectado", r["acciones_fraccion_defensor_cercano_det"]),
        ("Jugadores con más de 5 % del control\nde la zona de avance, todos detectados",
         r["acciones_fraccion_relevantes5_detectados"]),
        ("Jugadores con más de 1 % del control\nde la zona de avance, todos detectados",
         r["acciones_fraccion_relevantes_detectados"]),
        ("Último defensor de campo detectado", r["acciones_fraccion_ultimo_defensor_det"]),
    ]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.4), gridspec_kw={"width_ratios": [1.25, 1]})
    y = np.arange(len(filas))[::-1]
    v = [f for _, f in filas]
    a1.barh(y, v, color=AZUL, height=0.6)
    a1.set_yticks(y, [n for n, _ in filas], fontsize=9)
    for yi, vi in zip(y, v):
        a1.annotate(pct(vi), (vi, yi), xytext=(4, 0), textcoords="offset points", va="center",
                    fontsize=9, color=TINTA)
    a1.set_xlim(0, 1.12)
    a1.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0 %", "25 %", "50 %", "75 %", "100 %"])
    a1.grid(axis="y", visible=False)
    a1.set_title("En el cuadro de inicio de cada acción", loc="left")

    x = ev["frac_control_extrapolado"].clip(0, 1)
    a2.hist(x, bins=np.linspace(0, 1, 21), color=MORADO, edgecolor=FONDO, linewidth=1.5,
            weights=np.full(len(x), 1 / len(x)))
    a2.set_xlabel("Fracción del control de la zona de avance\nque aportan jugadores extrapolados")
    a2.set_ylabel("Fracción de acciones")
    a2.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: pct(v, 0)))
    a2.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0 %", "25 %", "50 %", "75 %", "100 %"])
    med = float(x.median())
    a2.annotate(f"mediana {pct(med)}", (med, a2.get_ylim()[1] * 0.9), xytext=(10, 0),
                textcoords="offset points", fontsize=9, color=TINTA)
    a2.set_title("Peso de lo extrapolado en el control", loc="left")
    fig.text(0.01, -0.03, NOTA_DATOS + f" {len(ev):,} acciones defensivas sobre el poseedor."
             .replace(",", "."), fontsize=8, color=GRIS)
    fig.tight_layout()
    FIGURAS.mkdir(parents=True, exist_ok=True)
    ruta = FIGURAS / "confiabilidad_acciones_defensivas.png"
    fig.savefig(ruta, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return [ruta]


def figura_control_ejemplo(match_id: int = 1886347, n_accion: int = 100) -> list[Path]:
    """Control del campo en el cuadro de inicio de una acción defensiva, para revisar el modelo a ojo.

    Es la única figura que lee los datos crudos de un partido. Los círculos llenos son
    posiciones detectadas y los vacíos, extrapoladas.
    """
    from tracking.control import control_del_campo, rejilla
    from tracking.datos import cargar_partido
    from tracking.velocidades import velocidad_suavizada
    estilo()
    p = cargar_partido(match_id)
    ev = p.eventos[p.eventos["event_type"] == "on_ball_engagement"].iloc[n_accion]
    f = int(ev["frame_start"])
    jp = p.indice(int(ev["player_in_possession_id"]))
    vel = velocidad_suavizada(p)[f].astype(float)
    xy, det = p.xy[f].astype(float), p.detectado[f]
    eq = p.jugadores["equipo"].to_numpy()
    att = (eq == eq[jp]) & ~np.isnan(xy[:, 0])
    dfn = (eq != eq[jp]) & ~np.isnan(xy[:, 0])
    gk = p.jugadores["es_portero"].to_numpy(bool)
    puntos, forma = rejilla(p.largo, p.ancho, 60)
    bal = p.cuadros[["balon_x", "balon_y"]].to_numpy()[f]
    a, _ = control_del_campo(puntos, bal, xy[att], vel[att], xy[dfn], vel[dfn], portero_def=gk[dfn])
    div = LinearSegmentedColormap.from_list("rojo_azul", [ROJO, "#F2F0EB", AZUL])
    fig, ax = plt.subplots(figsize=(8.2, 5.6))
    ext = [-p.largo / 2, p.largo / 2, -p.ancho / 2, p.ancho / 2]
    im = ax.imshow(a.reshape(forma), origin="lower", extent=ext, cmap=div, vmin=0, vmax=1,
                   alpha=0.85, zorder=1)
    _cancha(ax, p.largo, p.ancho)
    for m, color in ((att, AZUL), (dfn, ROJO)):
        for j in np.flatnonzero(m):
            ax.scatter(*xy[j], s=60, zorder=5, color=color if det[j] else FONDO,
                       edgecolor=color, linewidth=1.6)
            if np.all(np.isfinite(vel[j])):
                ax.annotate("", xy=xy[j] + vel[j], xytext=xy[j], zorder=4,
                            arrowprops=dict(arrowstyle="-|>", color=color, lw=1))
    ax.scatter(*bal, s=25, color=TINTA, zorder=6)
    cb = fig.colorbar(im, ax=ax, orientation="horizontal", fraction=0.05, pad=0.04, shrink=0.6)
    cb.set_label("Control del campo del equipo con el balón (azul)")
    cb.outline.set_visible(False)
    ax.set_title("Control del campo en el inicio de una acción defensiva", loc="left", pad=20)
    ax.text(0, 1.015, f"Partido {match_id}, cuadro {f}. Relleno: detectado. Vacío: extrapolado. "
            "Flecha: velocidad en 1 s.", transform=ax.transAxes, fontsize=9, color=TINTA)
    fig.text(0.01, 0.01, NOTA_DATOS + " Modelo de Spearman (2018).", fontsize=8, color=GRIS)
    FIGURAS.mkdir(parents=True, exist_ok=True)
    ruta = FIGURAS / "control_ejemplo.png"
    fig.savefig(ruta, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return [ruta]


NOMBRES_RESULTADO = {"recuperacion": "Recupera el equipo que defiende",
                     "hacia_atras": "El poseedor juega hacia atrás",
                     "remate_10s": "Remate en los 10 s siguientes"}


def figura_espacio() -> list[Path]:
    """Pregunta B: tasas por quinto de control al inicio y efectos con intervalos."""
    import json
    estilo()
    FIGURAS.mkdir(parents=True, exist_ok=True)
    rutas = []
    q = pd.read_csv(SALIDA / "espacio_tasas_por_quinto.csv")
    r = json.loads((SALIDA / "espacio_resumen.json").read_text())
    fig, ejes = plt.subplots(1, 3, figsize=(11.5, 3.9))
    for ax, (res, nombre) in zip(ejes, NOMBRES_RESULTADO.items()):
        g = q[q["resultado"] == res].sort_values("quinto")
        ax.errorbar(g["quinto"], g["tasa"], yerr=[g["tasa"] - g["ic_bajo"], g["ic_alto"] - g["tasa"]],
                    color=AZUL, lw=2, marker="o", ms=6, capsize=3, elinewidth=1.2)
        ax.set_title(nombre, loc="left", fontsize=10)
        ax.set_xticks([1, 2, 3, 4, 5])
        ax.set_ylim(0, max(0.05, float(g["ic_alto"].max()) * 1.15))
        ax.yaxis.set_major_locator(matplotlib.ticker.MultipleLocator(0.05 if res != "hacia_atras" else 0.02))
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: pct(v, 0)))
        ax.set_xlabel("Quinto de control del poseedor\n(1 = menos espacio)")
    ejes[0].set_ylabel("Fracción de acciones")
    fig.suptitle("Lo que pasa después de la acción defensiva, según el espacio del poseedor",
                 x=0.01, ha="left", fontweight="bold", fontsize=11)
    n = r["b3_muestra_todas"]["n"]
    n_txt = f"{n:,}".replace(",", ".")
    fig.text(0.01, -0.04, NOTA_DATOS + f" {n_txt} acciones defensivas sobre el poseedor. Intervalos "
             "del 95 % por bootstrap sobre partidos. Asociación, no efecto causal.",
             fontsize=8, color=GRIS)
    fig.tight_layout()
    ruta = FIGURAS / "espacio_tasas_por_quinto.png"
    fig.savefig(ruta, dpi=150, bbox_inches="tight")
    plt.close(fig)
    rutas.append(ruta)

    e = pd.read_csv(SALIDA / "espacio_efectos.csv")
    fig, ax = plt.subplots(figsize=(8.6, 3.8))
    ys = {res: k for k, res in enumerate(list(NOMBRES_RESULTADO)[::-1])}
    for muestra, color, dy, etiqueta in (("todas", AZUL, 0.13, "todas las acciones"),
                                         ("relevantes_detectados", ROJO, -0.13,
                                          "solo con los jugadores relevantes detectados")):
        g = e[e["muestra"] == muestra]
        for k, fila in enumerate(g.itertuples()):
            y = ys[fila.resultado] + dy
            ax.plot([fila.efecto_ic_bajo, fila.efecto_ic_alto], [y, y], color=color, lw=2)
            ax.plot(fila.efecto_q25_a_q75, y, "o", color=color, ms=7,
                    label=etiqueta if k == 0 else None)
    ax.axvline(0, color=GRIS, lw=1)
    ax.set_xlim(min(-0.04, float(e["efecto_ic_bajo"].min()) - 0.005), 0.05)
    ax.set_yticks(list(ys.values()), [NOMBRES_RESULTADO[k] for k in ys])
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
        lambda v, _: (f"{100 * v:+.0f} pp").replace("+0 pp", "0 pp")))
    ax.set_xlabel("Cambio en la probabilidad al pasar del cuartil bajo al alto de control "
                  "(puntos porcentuales)")
    ax.set_title("Qué cambia cuando el poseedor tiene más espacio", loc="left", pad=22)
    ax.text(0, 1.02, "Controles: zona, carril, fase, marcador y tipo de acción. Intervalos del 95 % "
            "por bootstrap sobre partidos.", transform=ax.transAxes, fontsize=9, color=TINTA)
    ax.legend(loc="center right", fontsize=9, frameon=True, facecolor=FONDO, edgecolor=FONDO, framealpha=1)
    fig.text(0.01, -0.03, NOTA_DATOS + " Asociación, no efecto causal.", fontsize=8, color=GRIS)
    fig.tight_layout()
    ruta = FIGURAS / "espacio_efectos.png"
    fig.savefig(ruta, dpi=150, bbox_inches="tight")
    plt.close(fig)
    rutas.append(ruta)
    return rutas


NOMBRES_PRESION = {
    "n_abiertas_det_ini": "Opciones abiertas (control ≥ 0,7)",
    "n_abiertas_det_50_ini": "Opciones abiertas (control ≥ 0,5)",
    "n_abiertas_det_90_ini": "Opciones abiertas (control ≥ 0,9)",
    "n_comp_det_ini": "Compañeros detectados a menos de 20 m",
    "sc_opciones_ini": "Opciones de SkillCorner a menos de 20 m",
    "frac_abiertas_ini": "Fracción de compañeros cercanos abiertos",
    "control_medio_det_ini": "Control medio en los compañeros cercanos",
}


def figura_presion() -> list[Path]:
    """Pregunta C: opciones abiertas por quinto de distancia del defensor y efectos con intervalos."""
    import json
    estilo()
    FIGURAS.mkdir(parents=True, exist_ok=True)
    rutas = []
    q = pd.read_csv(SALIDA / "presion_por_quinto.csv")
    r = json.loads((SALIDA / "presion_resumen.json").read_text())
    fig, ejes = plt.subplots(1, 2, figsize=(10.5, 3.9))
    for ax, medida in zip(ejes, ("n_abiertas_det_ini", "frac_abiertas_ini")):
        g = q[q["medida"] == medida].sort_values("quinto")
        ax.errorbar(g["quinto"], g["media"], yerr=[g["media"] - g["ic_bajo"], g["ic_alto"] - g["media"]],
                    color=AZUL, lw=2, marker="o", ms=6, capsize=3, elinewidth=1.2)
        ax.set_xticks(list(g["quinto"]), [f"{k}\n{d:.1f} m".replace(".", ",")
                                          for k, d in zip(g["quinto"], g["distancia_media_m"])])
        ax.set_title(NOMBRES_PRESION[medida], loc="left", fontsize=10)
        ax.set_xlabel("Quinto de distancia del defensor más cercano\n(1 = presión más cercana)")
        if medida == "frac_abiertas_ini":
            ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: pct(v, 0)))
        else:
            ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
                lambda v, _: f"{v:.1f}".replace(".", ",")))
        lo, hi = float(g["ic_bajo"].min()), float(g["ic_alto"].max())
        ax.set_ylim(lo - 0.25 * (hi - lo), hi + 0.25 * (hi - lo))
    fig.suptitle("Opciones de pase del poseedor según la cercanía del defensor, al inicio de la acción",
                 x=0.01, ha="left", fontweight="bold", fontsize=11)
    n = r["c3_muestra_todas"]["n"]
    fig.text(0.01, -0.04, NOTA_DATOS + f" {n:,} acciones defensivas sobre el poseedor. ".replace(",", ".")
             + "Sin controles. Intervalos del 95 % por bootstrap sobre partidos. Asociación, no efecto causal.",
             fontsize=8, color=GRIS)
    fig.tight_layout()
    ruta = FIGURAS / "presion_por_quinto.png"
    fig.savefig(ruta, dpi=150, bbox_inches="tight")
    plt.close(fig)
    rutas.append(ruta)

    e = pd.read_csv(SALIDA / "presion_efectos.csv")
    grupos = [["n_abiertas_det_ini", "n_abiertas_det_50_ini", "n_abiertas_det_90_ini", "n_comp_det_ini",
               "sc_opciones_ini"], ["frac_abiertas_ini", "control_medio_det_ini"]]
    fig, ejes = plt.subplots(2, 1, figsize=(9.0, 6.4), gridspec_kw={"height_ratios": [5, 2.2]})
    for ax, medidas, dec in zip(ejes, grupos, (2, 3)):
        ys = {m: k for k, m in enumerate(medidas[::-1])}
        for muestra, color, dy, etiqueta in (("todas", AZUL, 0.15, "todas las acciones"),
                                             ("relevantes_detectados", ROJO, -0.15,
                                              "solo con los jugadores relevantes detectados")):
            g = e[(e["muestra"] == muestra) & e["medida"].isin(medidas)]
            for k, fila in enumerate(g.itertuples()):
                y = ys[fila.medida] + dy
                ax.plot([fila.efecto_ic_bajo, fila.efecto_ic_alto], [y, y], color=color, lw=2)
                ax.plot(fila.efecto_q25_a_q75, y, "o", color=color, ms=7,
                        label=etiqueta if (k == 0 and ax is ejes[0]) else None)
        ax.axvline(0, color=GRIS, lw=1)
        ax.set_ylim(-0.6, len(medidas) - 0.4)
        ax.set_yticks(list(ys.values()), [NOMBRES_PRESION[m] for m in ys])
        ax.grid(axis="y", visible=False)
        bajo = min(0.0, float(e[e["medida"].isin(medidas)]["efecto_ic_bajo"].min()))
        alto = max(0.0, float(e[e["medida"].isin(medidas)]["efecto_ic_alto"].max()))
        margen = 0.08 * (alto - bajo)
        ax.set_xlim(bajo - margen, alto + margen)
        ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
            lambda v, _, dec=dec: "0" if abs(v) < 1e-9 else f"{v:+.{dec}f}".replace(".", ",").replace("-", "−")))
    ejes[0].set_xlabel("Cambio en número de jugadores")
    ejes[1].set_xlabel("Cambio en la fracción de compañeros abiertos o en el control medio")
    q25, q75 = r["c3_cuartiles_distancia_m"]
    fig.suptitle(f"Qué cambia cuando el defensor más cercano está a {q75:.1f} m en vez de a {q25:.1f} m".replace(".", ","),
                 x=0.01, ha="left", fontweight="bold", fontsize=11)
    ejes[0].legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, fontsize=9, frameon=False)
    fig.text(0.01, -0.02, NOTA_DATOS + " Controles: zona, carril, fase, marcador y tipo de acción.\nIntervalos del "
             "95 % por bootstrap sobre partidos. Asociación, no efecto causal.", fontsize=8, color=GRIS)
    fig.tight_layout()
    ruta = FIGURAS / "presion_efectos.png"
    fig.savefig(ruta, dpi=150, bbox_inches="tight")
    plt.close(fig)
    rutas.append(ruta)
    return rutas


def main(argv):
    if argv[1] == "deteccion":
        print(figura_deteccion())
    elif argv[1] == "velocidades":
        print(figura_velocidades())
    elif argv[1] == "control":
        print(figura_control_ejemplo())
    elif argv[1] == "espacio":
        print(figura_espacio())
    elif argv[1] == "confiabilidad":
        print(figura_confiabilidad())
    elif argv[1] == "presion":
        print(figura_presion())
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
