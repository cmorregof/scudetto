"""Pregunta A: qué tan confiable es el tracking de TV para analizar la defensa.

Este módulo hace la pasada sobre los cuadros que la pregunta A necesita, además de los
conteos de detección de `tracking.deteccion`. Mide cuatro cosas por partido.

1. Rachas extrapoladas. Para cada posición extrapolada, cuántos segundos lleva el
   jugador sin ser visto. Una posición extrapolada medio segundo después de la última
   detección no vale lo mismo que una extrapolada medio minuto después.
2. Saltos al reaparecer. Cuando un jugador vuelve a ser detectado, la distancia entre
   su última posición extrapolada y la primera detectada. Es una cota inferior del
   error de la extrapolación, porque el proveedor puede suavizar la transición.
3. Medidas defensivas habituales con todas las posiciones y solo con las detectadas:
   distancia del defensor más cercano al poseedor, altura de la última línea y
   compacidad (área de la envolvente convexa, largo y ancho del bloque). Se miden en
   el cuadro de inicio de cada acción defensiva sobre el poseedor y en una muestra de
   un cuadro cada dos segundos.
4. Control del campo en la zona de avance del poseedor, en el cuadro de inicio de cada
   acción defensiva: qué fracción de ese control aportan jugadores extrapolados, y
   cuánto cambia si las posiciones extrapoladas se mueven con un error al azar.
5. Opciones de pase (para la pregunta C): cuántas tienen al receptor detectado.

Uso (con el candado del carril, por tandas de partidos):
    python -m tracking.confiabilidad medir [ID ...]
    python -m tracking.confiabilidad resumir
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import ConvexHull, QhullError

from tracking.control import control_del_campo
from tracking.datos import FPS, LOCAL, Partido, cargar_partido, en_juego, ids_partidos
from tracking.velocidades import tramos, velocidad_suavizada

SALIDA = Path(__file__).resolve().parent.parent / "resultados" / "tracking"
SEMILLA = 20261129
SIGMAS_RUIDO = (2.0, 5.0)      # m, error al azar que se suma a las posiciones extrapoladas
SORTEOS_RUIDO = 4
RADIO_ZONA, PASO_ZONA = 20.0, 2.0
CADA_MUESTRA = 20               # cuadros: un cuadro cada 2 s

BORDES_DESDE = [0, 0.5, 1, 2, 5, 10, 20, 60, np.inf]           # s desde la última detección
BORDES_SALTO = np.round(np.arange(0, 20.01, 0.25), 2)           # m
BORDES_DIST_RACHA = [0, 15, 30, np.inf]                         # m al balón


def _etiquetas(bordes) -> list[str]:
    return [f"{a:g}+" if np.isinf(b) else f"{a:g}-{b:g}" for a, b in zip(bordes[:-1], bordes[1:])]


def _bin(v, bordes) -> np.ndarray:
    e = np.array(_etiquetas(bordes), dtype=object)
    i = np.clip(np.searchsorted(bordes, v, side="right") - 1, 0, len(e) - 1)
    return np.where(np.isfinite(v), e[i], None)


def _verdadero(v) -> bool:
    """Las columnas lógicas de los eventos llegan como bool, np.bool_, texto o NaN."""
    return str(v).strip().lower() == "true"


# --- 1 y 2. Rachas extrapoladas y saltos al reaparecer -------------------------------

def rachas(det: np.ndarray, valido: np.ndarray, xy: np.ndarray):
    """Para un jugador: segundos desde la última detección y saltos al reaparecer.

    det, valido (cuadros,) bool; xy (cuadros, 2). Devuelve:
      desde (cuadros,): segundos desde la última detección dentro del mismo tramo, en
        los cuadros extrapolados válidos. NaN si el tramo empezó extrapolado y todavía
        no hubo detección, o si la posición está detectada o no es válida.
      saltos: lista de (duración de la racha extrapolada en s, salto en m).
    """
    n = len(det)
    desde = np.full(n, np.nan)
    saltos = []
    idx = np.arange(n)
    for a, b in tramos(valido):
        d = det[a:b]
        ultimo = np.maximum.accumulate(np.where(d, idx[a:b], -1))
        ext = ~d & (ultimo >= 0)
        desde[a:b][ext] = (idx[a:b][ext] - ultimo[ext]) / FPS
        # Reapariciones: detectado en t, extrapolado en t-1, dentro del tramo.
        for t in np.flatnonzero(d[1:] & ~d[:-1]) + 1:
            if ultimo[t - 1] < 0:
                continue  # la racha empezó con el tramo: no se sabe cuánto duró
            dur = (a + t - ultimo[t - 1] - 1) / FPS  # `ultimo` guarda índices absolutos
            saltos.append((dur, float(np.hypot(*(xy[a + t] - xy[a + t - 1])))))
    return desde, saltos


# --- 3. Medidas defensivas -------------------------------------------------------------

def _area(pts: np.ndarray) -> float:
    if len(pts) < 3:
        return np.nan
    try:
        return float(ConvexHull(pts).volume)
    except QhullError:
        return 0.0


def medidas_defensivas(xy: np.ndarray, det: np.ndarray, defensor: np.ndarray,
                       portero: np.ndarray, sentido_def: int, largo: float,
                       poseedor: int | None, balon=None) -> dict:
    """Medidas de la defensa en un cuadro, con todas las posiciones y solo con las detectadas.

    xy (N, 2), det (N,), defensor y portero (N,) bool; sentido_def es hacia dónde ataca
    el equipo que defiende (+1 o -1); poseedor es la columna del poseedor o None.
    La altura de la última línea es la distancia del defensor de campo más retrasado a
    su propia línea de fondo.
    """
    pres = ~np.isnan(xy[:, 0])
    campo = defensor & ~portero & pres
    r = {}
    for sufijo, usar in (("todas", campo), ("det", campo & det)):
        p = xy[usar]
        xn = p[:, 0] * sentido_def + largo / 2 if len(p) else np.array([])
        r[f"linea_{sufijo}"] = float(xn.min()) if len(p) else np.nan
        r[f"area_{sufijo}"] = _area(p)
        r[f"largo_{sufijo}"] = float(np.ptp(xn)) if len(p) >= 2 else np.nan
        r[f"ancho_{sufijo}"] = float(np.ptp(p[:, 1])) if len(p) >= 2 else np.nan
    r["n_def_campo"] = int(campo.sum())
    r["n_def_campo_det"] = int((campo & det).sum())
    if campo.any():
        xn = xy[:, 0] * sentido_def
        j = np.flatnonzero(campo)[np.argmin(xn[campo])]
        r["ultimo_defensor_det"] = bool(det[j])
    else:
        r["ultimo_defensor_det"] = False

    ref = None
    if poseedor is not None and pres[poseedor]:
        ref = xy[poseedor]
        r["poseedor_det"] = bool(det[poseedor])
    elif balon is not None and np.all(np.isfinite(balon)):
        ref = np.asarray(balon, float)
    defs = defensor & pres
    for sufijo, usar in (("todas", defs), ("det", defs & det)):
        if ref is None or not usar.any():
            r[f"dist_poseedor_{sufijo}"] = np.nan
            continue
        d = np.linalg.norm(xy[usar] - ref, axis=1)
        r[f"dist_poseedor_{sufijo}"] = float(d.min())
        if sufijo == "todas":
            r["defensor_cercano_det"] = bool(det[np.flatnonzero(usar)[np.argmin(d)]])
    return r


# --- 4. Control del campo en la zona de avance ------------------------------------------

def zona_de_avance(pos: np.ndarray, sentido_att: int, largo: float, ancho: float,
                   radio: float = RADIO_ZONA, paso: float = PASO_ZONA) -> np.ndarray:
    """Puntos de una rejilla a menos de `radio` m del poseedor, hacia donde ataca, dentro de la cancha."""
    g = np.arange(-radio, radio + 1e-9, paso)
    X, Y = np.meshgrid(g, g)
    d = np.column_stack([X.ravel(), Y.ravel()])
    d = d[(np.hypot(d[:, 0], d[:, 1]) <= radio) & (d[:, 0] * sentido_att >= 0)]
    p = pos[None, :] + d
    dentro = (np.abs(p[:, 0]) <= largo / 2) & (np.abs(p[:, 1]) <= ancho / 2)
    return p[dentro]


def control_zona(xy, vel, det, atacante, portero, puntos, balon, rng=None):
    """Control del atacante en la zona y cuánto depende de posiciones extrapoladas.

    Devuelve un dict con el control medio del atacante, la fracción del control total de
    la zona que aportan jugadores extrapolados (de los dos equipos), la del defensor que
    aportan defensores extrapolados, si todos los jugadores con aporte relevante (más de
    1 % del control de la zona) están detectados, y el cambio medio del control del
    atacante al sumar ruido a las posiciones extrapoladas.
    """
    pres = ~np.isnan(xy[:, 0])
    ia = np.flatnonzero(atacante & pres)
    idf = np.flatnonzero(~atacante & pres)
    bal = balon if balon is not None and np.all(np.isfinite(balon)) else None

    def calc(pos):
        return control_del_campo(puntos, bal, pos[ia], vel[ia], pos[idf], vel[idf],
                                 portero_def=portero[idf], por_jugador=True)

    a, d, ja, jd = calc(xy)
    aporte = np.zeros(len(xy))
    aporte[ia] = ja.sum(0)
    aporte[idf] = jd.sum(0)
    total = aporte.sum()
    r = {"n_puntos_zona": len(puntos), "control_att": float(a.mean()),
         "frac_control_extrapolado": float(aporte[~det].sum() / total) if total > 0 else np.nan,
         "frac_control_def_extrapolado": float(aporte[idf][~det[idf]].sum() / aporte[idf].sum())
         if aporte[idf].sum() > 0 else np.nan}
    relevante = aporte > 0.01 * len(puntos)
    r["relevantes_detectados"] = bool(det[relevante].all())
    r["n_relevantes"] = int(relevante.sum())
    r["n_relevantes_extrapolados"] = int((relevante & ~det).sum())
    # Umbral más laxo: jugadores con más de 5 % del control de la zona.
    r["relevantes5_detectados"] = bool(det[aporte > 0.05 * len(puntos)].all())
    ext = pres & ~det
    for s in SIGMAS_RUIDO:
        if not ext.any() or rng is None:
            r[f"cambio_ruido_{s:g}m"] = 0.0
            continue
        cambios = []
        for _ in range(SORTEOS_RUIDO):
            pos = xy.copy()
            pos[ext] += rng.normal(0, s, (ext.sum(), 2))
            cambios.append(abs(calc(pos)[0].mean() - r["control_att"]))
        r[f"cambio_ruido_{s:g}m"] = float(np.mean(cambios))
    return r


# --- Pasada por partido -----------------------------------------------------------------

def _poseedor_por_cuadro(p: Partido) -> np.ndarray:
    """Columna del poseedor en cada cuadro según las posesiones individuales, o -1."""
    pos = np.full(len(p.cuadros), -1)
    ev = p.eventos[p.eventos["event_type"] == "player_possession"]
    for r in ev.itertuples(index=False):
        j = p._indices.get(int(r.player_id), -1)
        pos[int(r.frame_start):int(r.frame_end) + 1] = j
    return pos


def medir_partido(p: Partido):
    juego = en_juego(p)
    valido = p.presente & juego[:, None]
    det = p.detectado
    xy = p.xy.astype(float)
    bx = p.cuadros[["balon_x", "balon_y"]].to_numpy()
    dist_balon = np.hypot(xy[..., 0] - bx[:, :1], xy[..., 1] - bx[:, 1:])

    # 1 y 2.
    filas_r, saltos = [], []
    for j in range(xy.shape[1]):
        desde, s = rachas(det[:, j], valido[:, j], xy[:, j])
        ext = valido[:, j] & ~det[:, j]
        cat = _bin(desde[ext], BORDES_DESDE)
        cat = np.where(pd.isna(cat), "sin_deteccion_previa_en_el_tramo", cat)
        dcat = _bin(dist_balon[ext, j], BORDES_DIST_RACHA)
        dcat = np.where(pd.isna(dcat), "sin_balon", dcat)
        filas_r.append(pd.DataFrame({"desde": cat, "dist": dcat}))
        saltos.extend(s)
    rr = pd.concat(filas_r).value_counts().rename("n_posiciones").reset_index()
    rr.insert(0, "match_id", p.match_id)
    s = np.array(saltos).reshape(-1, 2)
    sal = pd.DataFrame({"duracion": _bin(s[:, 0] + 1e-9, BORDES_DESDE),
                        "salto": np.minimum(s[:, 1], BORDES_SALTO[-1] - 1e-6)})
    sal["desde_m"] = BORDES_SALTO[np.searchsorted(BORDES_SALTO, sal["salto"], side="right") - 1]
    hs = sal.groupby(["duracion", "desde_m"]).size().rename("n").reset_index()
    hs.insert(0, "match_id", p.match_id)
    # Saltos entre cuadros detectados seguidos, como referencia del movimiento normal.
    seguidos = valido[1:] & valido[:-1] & det[1:] & det[:-1]
    paso = np.hypot(*(xy[1:] - xy[:-1]).transpose(2, 0, 1))[seguidos]
    ref = np.histogram(np.minimum(paso, BORDES_SALTO[-1] - 1e-6), BORDES_SALTO)[0]
    hs = pd.concat([hs, pd.DataFrame({"match_id": p.match_id, "duracion": "detectado_a_detectado",
                                      "desde_m": BORDES_SALTO[:-1], "n": ref})])

    # 3 y 4.
    vel = velocidad_suavizada(p).astype(float)
    sentido = p.sentido_ataque()
    es_local = (p.jugadores["equipo"] == LOCAL).to_numpy()
    portero = p.jugadores["es_portero"].to_numpy(dtype=bool)
    poseedor = _poseedor_por_cuadro(p)
    largo, ancho = p.largo, p.ancho
    rng = np.random.default_rng([SEMILLA, p.match_id])
    bal_det = p.cuadros["balon_detectado"].to_numpy(dtype=bool, na_value=False)

    filas_ev = []
    ev = p.eventos[p.eventos["event_type"] == "on_ball_engagement"]
    for r in ev.itertuples(index=False):
        f = int(r.frame_start)
        jd = p._indices.get(int(r.player_id), -1)
        jp = p._indices.get(int(r.player_in_possession_id), -1) \
            if pd.notna(r.player_in_possession_id) else -1
        fila = {"match_id": p.match_id, "event_id": r.event_id, "subtipo": r.event_subtype,
                "frame": f, "en_juego": bool(juego[f]) if 0 <= f < len(juego) else False}
        if not fila["en_juego"] or jd < 0 or jp < 0 or np.isnan(xy[f, jp, 0]):
            filas_ev.append(fila)
            continue
        defensor = es_local != es_local[jp]
        fila["defensor_evento_det"] = bool(det[f, jd])
        fila["n_detectados"] = int((det[f] & p.presente[f]).sum())
        fila["balon_det"] = bool(bal_det[f])
        fila.update(medidas_defensivas(xy[f], det[f], defensor, portero,
                                       int(sentido[f, np.flatnonzero(defensor)[0]]), largo, jp))
        zona = zona_de_avance(xy[f, jp], int(sentido[f, jp]), largo, ancho)
        if len(zona):
            fila.update(control_zona(xy[f], vel[f], det[f] & p.presente[f], ~defensor,
                                     portero, zona, bx[f], rng))
        filas_ev.append(fila)
    eventos = pd.DataFrame(filas_ev)

    filas_m = []
    pos_eq = p.cuadros["posesion_equipo"].to_numpy(dtype=object, na_value=None)
    for f in np.flatnonzero(juego)[::CADA_MUESTRA]:
        if pos_eq[f] not in (LOCAL, "visitante"):
            continue
        defensor = es_local != (pos_eq[f] == LOCAL)
        jp = int(poseedor[f]) if poseedor[f] >= 0 else None
        fila = {"match_id": p.match_id, "frame": int(f), "n_detectados": int(det[f].sum()),
                "balon_det": bool(bal_det[f])}
        fila.update(medidas_defensivas(xy[f], det[f], defensor, portero,
                                       int(sentido[f, np.flatnonzero(defensor)[0]]), largo,
                                       jp, bx[f]))
        filas_m.append(fila)
    muestra = pd.DataFrame(filas_m)

    # 5. Opciones de pase.
    po = p.eventos[p.eventos["event_type"] == "passing_option"]
    filas_o = []
    for r in po.itertuples(index=False):
        f = int(r.frame_start)
        j = p._indices.get(int(r.player_id), -1)
        jp = p._indices.get(int(r.player_in_possession_id), -1) \
            if pd.notna(r.player_in_possession_id) else -1
        if j < 0 or not (0 <= f < len(juego)) or np.isnan(xy[f, j, 0]):
            continue
        dist = float(np.hypot(*(xy[f, j] - xy[f, jp]))) if jp >= 0 else np.nan
        filas_o.append({"det": bool(det[f, j]),
                        "fully_extrapolated": _verdadero(r.fully_extrapolated),
                        "targeted": _verdadero(r.targeted),
                        "dist": dist, "posesion": r.associated_player_possession_event_id})
    o = pd.DataFrame(filas_o)
    if len(o):
        o["dist_cat"] = _bin(o["dist"].to_numpy(), [0, 10, 20, 30, 40, np.inf])
        o["dist_cat"] = o["dist_cat"].fillna("sin_poseedor")
        op = o.groupby(["dist_cat", "targeted"]).agg(
            n=("det", "size"), n_det=("det", "sum"),
            n_fully_extrapolated=("fully_extrapolated", "sum")).reset_index()
        porpos = o.groupby("posesion")["det"].all()
        op = pd.concat([op, pd.DataFrame([{"dist_cat": "posesiones_con_todas_detectadas",
                                           "targeted": None, "n": len(porpos),
                                           "n_det": int(porpos.sum()), "n_fully_extrapolated": 0}])])
        op.insert(0, "match_id", p.match_id)
    else:
        op = pd.DataFrame()
    return rr, hs, eventos, muestra, op


ARCHIVOS = {"rachas": "confiabilidad_rachas.csv", "saltos": "confiabilidad_saltos.csv",
            "eventos": "confiabilidad_acciones_defensivas.csv",
            "muestra": "confiabilidad_muestra_cuadros.csv",
            "opciones": "confiabilidad_opciones_pase.csv"}


def _reemplazar(ruta: Path, nuevo: pd.DataFrame, ids: list[int]) -> None:
    if ruta.exists():
        viejo = pd.read_csv(ruta, low_memory=False)
        nuevo = pd.concat([viejo[~viejo["match_id"].isin(ids)], nuevo], ignore_index=True)
    nuevo.to_csv(ruta, index=False, float_format="%.4g")


def medir(ids: list[int]) -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    partes = {k: [] for k in ARCHIVOS}
    for mid in ids:
        p = cargar_partido(mid)
        for k, t in zip(ARCHIVOS, medir_partido(p)):
            partes[k].append(t)
        print(f"{mid}: listo", flush=True)
    for k, nombre in ARCHIVOS.items():
        _reemplazar(SALIDA / nombre, pd.concat(partes[k], ignore_index=True), ids)


def _cuantil_hist(desde: np.ndarray, n: np.ndarray, q: float) -> float:
    """Cuantil aproximado de un histograma: borde inferior del intervalo que lo contiene."""
    c = np.cumsum(n)
    if c[-1] == 0:
        return np.nan
    return float(desde[np.searchsorted(c, q * c[-1])])


def _rango_partidos(df: pd.DataFrame, col: str) -> list[float]:
    m = df.groupby("match_id")[col].mean()
    return [round(float(m.min()), 4), round(float(m.max()), 4)]


def resumir() -> dict:
    """Cifras de la pregunta A, en resultados/tracking/confiabilidad_resumen.json."""
    out: dict = {}
    part = pd.read_csv(SALIDA / "deteccion_partidos.csv")
    n_pos = int(part["n_posiciones"].sum())

    # 1. Rachas.
    rr = pd.read_csv(SALIDA / ARCHIVOS["rachas"])
    n_ext = int(rr["n_posiciones"].sum())
    por_desde = rr.groupby("desde")["n_posiciones"].sum()
    out["posiciones"] = n_pos
    out["posiciones_extrapoladas"] = n_ext
    out["extrapoladas_por_segundos_desde_deteccion"] = {
        k: round(float(v / n_ext), 4) for k, v in por_desde.items()}
    cortas = por_desde.reindex(["0-0.5", "0.5-1"]).fillna(0).sum()
    out["fraccion_de_todas_las_posiciones_extrapoladas_hace_menos_de_1s"] = round(float(cortas / n_pos), 4)
    out["fraccion_de_todas_las_posiciones_extrapoladas_hace_10s_o_mas_o_sin_deteccion_previa"] = round(
        float(por_desde.reindex(["10-20", "20-60", "60+", "sin_deteccion_previa_en_el_tramo"])
              .fillna(0).sum() / n_pos), 4)
    grupos = {"menos_de_1s": ["0-0.5", "0.5-1"], "de_1_a_5s": ["1-2", "2-5"],
              "de_5_a_20s": ["5-10", "10-20"], "20s_o_mas": ["20-60", "60+"],
              "sin_deteccion_previa": ["sin_deteccion_previa_en_el_tramo"]}
    for nombre, filtro in (("", rr), ("_a_menos_de_15m", rr[rr["dist"] == "0-15"])):
        pd_ = filtro.groupby("desde")["n_posiciones"].sum()
        out[f"extrapoladas{nombre}_agrupadas"] = {
            g: round(float(pd_.reindex(b).fillna(0).sum() / pd_.sum()), 4) for g, b in grupos.items()}
    cerca = rr[rr["dist"] == "0-15"].groupby("desde")["n_posiciones"].sum()
    out["extrapoladas_a_menos_de_15m_por_segundos_desde_deteccion"] = {
        k: round(float(v / cerca.sum()), 4) for k, v in cerca.items()}

    # 2. Saltos al reaparecer.
    hs = pd.read_csv(SALIDA / ARCHIVOS["saltos"])
    sal = {}
    for dur, g in hs.groupby("duracion"):
        g = g.groupby("desde_m")["n"].sum().sort_index()
        sal[dur] = {"n": int(g.sum()),
                    "mediana_m": _cuantil_hist(g.index.to_numpy(), g.to_numpy(), 0.5),
                    "p90_m": _cuantil_hist(g.index.to_numpy(), g.to_numpy(), 0.9)}
    out["saltos_al_reaparecer_por_duracion_de_la_racha_s"] = sal

    # 3 y 4. Acciones defensivas sobre el poseedor.
    ev = pd.read_csv(SALIDA / ARCHIVOS["eventos"], low_memory=False)
    out["acciones_defensivas"] = int(len(ev))
    ok = ev[ev["control_att"].notna()].copy()
    out["acciones_defensivas_medibles"] = int(len(ok))
    for col in ("poseedor_det", "defensor_evento_det", "defensor_cercano_det",
                "ultimo_defensor_det", "relevantes_detectados", "relevantes5_detectados",
                "balon_det"):
        ok[col] = ok[col].astype(str).str.lower() == "true"
        out[f"acciones_fraccion_{col}"] = round(float(ok[col].mean()), 4)
        out[f"acciones_fraccion_{col}_rango_partidos"] = _rango_partidos(ok, col)
    ok["poseedor_y_defensor_det"] = ok["poseedor_det"] & ok["defensor_evento_det"]
    out["acciones_fraccion_poseedor_y_defensor_det"] = round(float(ok["poseedor_y_defensor_det"].mean()), 4)
    out["acciones_frac_control_extrapolado"] = {
        "media": round(float(ok["frac_control_extrapolado"].mean()), 4),
        "mediana": round(float(ok["frac_control_extrapolado"].median()), 4),
        "p90": round(float(ok["frac_control_extrapolado"].quantile(0.9)), 4)}
    for umbral in (0.05, 0.10, 0.25):
        out[f"acciones_fraccion_control_extrapolado_menor_{umbral:g}"] = round(
            float((ok["frac_control_extrapolado"] < umbral).mean()), 4)
    for s in SIGMAS_RUIDO:
        c = ok[f"cambio_ruido_{s:g}m"]
        out[f"acciones_cambio_control_ruido_{s:g}m"] = {
            "mediana": round(float(c.median()), 4), "p90": round(float(c.quantile(0.9)), 4),
            "p90_con_relevantes_detectados": round(float(
                c[ok["relevantes_detectados"]].quantile(0.9)), 4)}
    out["acciones_control_att_desviacion_estandar"] = round(float(ok["control_att"].std()), 4)
    sub = ok.groupby("subtipo").agg(n=("event_id", "size"),
                                    relevantes_detectados=("relevantes_detectados", "mean"),
                                    poseedor_y_defensor_det=("poseedor_y_defensor_det", "mean"),
                                    frac_control_extrapolado=("frac_control_extrapolado", "mean"))
    out["acciones_por_subtipo"] = {k: {c: round(float(v), 4) for c, v in r.items()}
                                   for k, r in sub.iterrows()}
    out["medidas_en_acciones"] = _comparar_medidas(ok)

    # Medidas en la muestra de cuadros.
    mu = pd.read_csv(SALIDA / ARCHIVOS["muestra"], low_memory=False)
    for col in ("ultimo_defensor_det", "defensor_cercano_det"):
        mu[col] = mu[col].astype(str).str.lower() == "true"
    out["muestra_cuadros"] = int(len(mu))
    out["muestra_fraccion_ultimo_defensor_det"] = round(float(mu["ultimo_defensor_det"].mean()), 4)
    out["muestra_fraccion_defensor_cercano_det"] = round(float(mu["defensor_cercano_det"].mean()), 4)
    out["muestra_fraccion_10_defensores_de_campo_det"] = round(float((mu["n_def_campo_det"] == 10).mean()), 4)
    out["muestra_media_defensores_de_campo_det"] = round(float(mu["n_def_campo_det"].mean()), 3)
    out["medidas_en_muestra"] = _comparar_medidas(mu)

    # 5. Opciones de pase.
    op = pd.read_csv(SALIDA / ARCHIVOS["opciones"])
    pos = op[op["dist_cat"] == "posesiones_con_todas_detectadas"]
    o = op[op["dist_cat"] != "posesiones_con_todas_detectadas"]
    out["opciones_de_pase"] = int(o["n"].sum())
    out["opciones_fraccion_receptor_detectado"] = round(float(o["n_det"].sum() / o["n"].sum()), 4)
    out["opciones_fraccion_fully_extrapolated"] = round(float(o["n_fully_extrapolated"].sum() / o["n"].sum()), 4)
    g = o.groupby("dist_cat")[["n", "n_det"]].sum()
    out["opciones_fraccion_detectada_por_distancia_al_poseedor"] = {
        k: {"n": int(r.n), "fraccion": round(float(r.n_det / r.n), 4)} for k, r in g.iterrows()}
    cerca = o[o["dist_cat"].isin(["0-10", "10-20"])]
    out["opciones_fraccion_a_menos_de_20m_del_poseedor"] = round(float(cerca["n"].sum() / o["n"].sum()), 4)
    out["opciones_a_menos_de_20m_fraccion_detectada"] = round(
        float(cerca["n_det"].sum() / cerca["n"].sum()), 4)
    t = o[o["targeted"].astype(str).str.lower() == "true"]
    out["opciones_elegidas_fraccion_detectada"] = round(float(t["n_det"].sum() / t["n"].sum()), 4)
    out["posesiones_con_opciones"] = int(pos["n"].sum())
    out["posesiones_con_todas_las_opciones_detectadas"] = round(float(pos["n_det"].sum() / pos["n"].sum()), 4)

    with open(SALIDA / "confiabilidad_resumen.json", "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    return out


def _comparar_medidas(df: pd.DataFrame) -> dict:
    """Para cada medida: diferencia entre calcularla con todas las posiciones y solo con las detectadas."""
    r = {}
    for m in ("dist_poseedor", "linea", "area", "largo", "ancho"):
        a, b = df[f"{m}_todas"], df[f"{m}_det"]
        ok = a.notna() & b.notna()
        d = (b - a)[ok]
        r[m] = {"n": int(ok.sum()), "fraccion_calculable_solo_detectadas": round(float(b.notna().mean()), 4),
                "fraccion_igual": round(float((d.abs() < 1e-6).mean()), 4),
                "mediana_todas": round(float(a[ok].median()), 3),
                "mediana_det": round(float(b[ok].median()), 3),
                "mediana_diferencia": round(float(d.median()), 3),
                "mediana_diferencia_absoluta": round(float(d.abs().median()), 3),
                "p90_diferencia_absoluta": round(float(d.abs().quantile(0.9)), 3)}
    return r


def main(argv):
    if argv[1] == "medir":
        medir([int(a) for a in argv[2:]] or ids_partidos())
    elif argv[1] == "resumir":
        print(json.dumps(resumir(), indent=2, ensure_ascii=False))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
