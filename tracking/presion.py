"""Pregunta C: cuánto tapa la presión las opciones de pase.

Definición de opción de pase (decisión del 29 de noviembre de 2026, en
docs/PENDIENTES.md). Una opción es un compañero de campo del poseedor, sin contar al
portero, que está a menos de 20 m de él en el cuadro. La opción está abierta si el
equipo con el balón controla el punto donde está ese compañero según nuestro modelo de
control del campo (`tracking.control`), con un control de 0,7 o más. El modelo ya
cuenta el vuelo del balón desde su posición, así que un compañero al que un defensor
llega antes que el balón queda cerrado. El poseedor no entra al cálculo del control,
porque no puede recibir su propio pase.

Por qué 0,7 y no 0,5. El compañero ya está en su punto, así que, quietos los dos, el
modelo le da 0,5 solo si un defensor está encima de él, 0,59 con el defensor a 1 m, 0,69
a 2 m y 0,92 a 5 m (`pruebas/test_tracking_presion.py`). Con 0,5 casi ninguna opción
quedaría cerrada. Con 0,7, un compañero quieto queda cerrado si tiene un defensor a unos
2 m. Los umbrales de 0,5 y 0,9 y el control medio en los puntos de los compañeros, que
no usa umbral, quedan como sensibilidad. El umbral se fijó con ese caso de respuesta
conocida, antes de mirar los datos.

La pregunta A mostró que a menos de 20 m del poseedor el receptor está detectado en el
89,2 % de los casos, y que más lejos la detección cae rápido. Por eso la medida
principal cuenta solo compañeros detectados. Las `passing_option` de SkillCorner salen
de un modelo del proveedor (`passing_option_score` mayor que 0,6), así que se usan solo
como comprobación de sensibilidad.

La pasada sobre los cuadros calcula, igual que la pregunta B (`tracking.espacio`):

1. Por cada posesión individual (`player_possession`), las opciones en su primer y en su
   último cuadro, su duración y si tuvo alguna acción defensiva sobre el poseedor
   (`on_ball_engagement`).
2. Por cada acción defensiva, las opciones en el cuadro de inicio y en el de fin. Son el
   primero y el último en que coinciden la acción y la posesión.

En cada cuadro guarda además la fracción del control en los puntos de las opciones que
aportan jugadores extrapolados, si todos los jugadores relevantes están detectados y la
distancia del defensor más cercano al poseedor.

Uso:
    python -m tracking.presion medir [ID ...]
    python -m tracking.presion analizar [N_BOOTSTRAP]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from tracking.confiabilidad import _verdadero
from tracking.control import control_del_campo
from tracking.datos import Partido, cargar_partido, en_juego, ids_partidos
from tracking.espacio import disenio, minimos_cuadrados
from tracking.velocidades import velocidad_suavizada

SALIDA = Path(__file__).resolve().parent.parent / "resultados" / "tracking"
ACCIONES = SALIDA / "presion_acciones.csv"
POSESIONES = SALIDA / "presion_posesiones.csv"
SEMILLA = 20261129
N_BOOTSTRAP = 1000
RADIO_OPCIONES = 20.0   # m alrededor del poseedor
UMBRAL_ABIERTA = 0.7    # control del equipo con el balón en el punto del compañero
UMBRALES_SENSIBILIDAD = (0.5, 0.9)
UMBRAL_RELEVANTE = 0.05  # fracción del control total en los puntos de las opciones


# --- Medida en un cuadro ----------------------------------------------------------------

def opciones_en_cuadro(xy, vel, det, atacante, portero, jp, balon,
                       radio: float = RADIO_OPCIONES, umbral: float = UMBRAL_ABIERTA) -> dict:
    """Opciones de pase del poseedor jp en un cuadro.

    xy (N, 2) con NaN si falta la posición; vel (N, 2); det, atacante y portero (N,) bool.
    Devuelve un dict con:
      n_comp_todos, n_comp_det: compañeros de campo a menos de `radio` m, todos y detectados.
      n_abiertas_todas, n_abiertas_det: los que además tienen control >= `umbral`.
      n_abiertas_det_50, n_abiertas_det_90: lo mismo con los umbrales de sensibilidad.
      control_medio_det: control medio en los puntos de los compañeros detectados.
      frac_ext: fracción del control total en esos puntos que aportan extrapolados.
      relevantes_det: todos los compañeros a menos de `radio` m están detectados, y también
        todos los jugadores con más de UMBRAL_RELEVANTE del control en esos puntos.
      dist_def: distancia del defensor de campo más cercano al poseedor, y def_det si está
        detectado.
    """
    pres = ~np.isnan(xy[:, 0])
    pos_p = xy[jp]
    dist = np.hypot(*(xy - pos_p).T)
    comp = np.flatnonzero(atacante & pres & ~portero & (np.arange(len(xy)) != jp) & (dist <= radio))
    defs = np.flatnonzero(~atacante & pres & ~portero)
    r = {"n_comp_todos": int(len(comp)), "n_comp_det": int(det[comp].sum()),
         "n_abiertas_todas": 0, "n_abiertas_det": 0, "control_medio_det": np.nan,
         **{f"n_abiertas_det_{round(100 * u)}": 0 for u in UMBRALES_SENSIBILIDAD},
         "frac_ext": np.nan, "relevantes_det": bool(det[comp].all()),
         "dist_def": float(dist[defs].min()) if len(defs) else np.nan,
         "def_det": bool(det[defs[dist[defs].argmin()]]) if len(defs) else False}
    if not len(comp):
        return r
    # El poseedor no cuenta entre los atacantes: no puede recibir su propio pase.
    ia = np.flatnonzero(atacante & pres & (np.arange(len(xy)) != jp))
    idf = np.flatnonzero(~atacante & pres)
    bal = balon if balon is not None and np.all(np.isfinite(balon)) else None
    ctrl, _, ja, jd = control_del_campo(xy[comp], bal, xy[ia], vel[ia], xy[idf], vel[idf],
                                        portero_def=portero[idf], por_jugador=True)
    abierta = ctrl >= umbral
    d = det[comp]
    r["n_abiertas_todas"] = int(abierta.sum())
    r["n_abiertas_det"] = int((abierta & d).sum())
    for u in UMBRALES_SENSIBILIDAD:
        r[f"n_abiertas_det_{round(100 * u)}"] = int(((ctrl >= u) & d).sum())
    if d.any():
        r["control_medio_det"] = float(ctrl[d].mean())
    aporte = np.zeros(len(xy))
    aporte[ia] = ja.sum(0)
    aporte[idf] = jd.sum(0)
    total = aporte.sum()
    if total > 0:
        r["frac_ext"] = float(aporte[~det].sum() / total)
    r["relevantes_det"] = r["relevantes_det"] and bool(det[aporte > UMBRAL_RELEVANTE * len(comp)].all())
    return r


def _opciones(p: Partido, vel, juego, f: int, jp: int) -> dict:
    """Opciones en el cuadro f para el poseedor jp, o {} si no se puede medir."""
    if not (0 <= f < len(juego)) or not juego[f] or np.isnan(p.xy[f, jp, 0]):
        return {}
    eq = p.jugadores["equipo"].to_numpy()
    bal = p.cuadros[["balon_x", "balon_y"]].to_numpy()[f].astype(float)
    r = opciones_en_cuadro(p.xy[f].astype(float), vel[f], p.detectado[f] & p.presente[f],
                           eq == eq[jp], p.jugadores["es_portero"].to_numpy(bool), jp, bal)
    r["poseedor_det"] = bool(p.detectado[f, jp])
    return r


# --- Opciones de SkillCorner, para la sensibilidad ----------------------------------------

def opciones_skillcorner(ev: pd.DataFrame, radio: float = RADIO_OPCIONES) -> pd.DataFrame:
    """Las passing_option de SkillCorner a menos de `radio` m del poseedor al empezar.

    Columnas: posesion, frame_start, frame_end, al_inicio (si estaba en el primer cuadro
    de la posesión, según `passing_option_at_player_possession_start`).
    """
    po = ev[ev["event_type"] == "passing_option"]
    po = po[pd.to_numeric(po["distance_to_player_in_possession_start"], errors="coerce") <= radio]
    return pd.DataFrame({"posesion": po["associated_player_possession_event_id"].to_numpy(),
                         "frame_start": po["frame_start"].to_numpy(int),
                         "frame_end": po["frame_end"].to_numpy(int),
                         "al_inicio": [_verdadero(v) for v in po["passing_option_at_player_possession_start"]]})


def contar_activas(sc: pd.DataFrame, posesion, f: int) -> int:
    """Opciones de SkillCorner de una posesión que están activas en el cuadro f."""
    s = sc[sc["posesion"] == posesion]
    return int(((s["frame_start"] <= f) & (s["frame_end"] >= f)).sum())


# --- Pasada por los cuadros -------------------------------------------------------------

def medir_partido(p: Partido) -> tuple[pd.DataFrame, pd.DataFrame]:
    juego = en_juego(p)
    vel = velocidad_suavizada(p).astype(float)
    ev = p.eventos
    obe = ev[ev["event_type"] == "on_ball_engagement"]
    con_obe = set(obe["associated_player_possession_event_id"].dropna())
    sc = opciones_skillcorner(ev)
    sc_inicio = sc[sc["al_inicio"]].groupby("posesion").size()

    filas_p = []
    for r in ev[ev["event_type"] == "player_possession"].itertuples(index=False):
        jp = p._indices.get(int(r.player_id), -1)
        fila = {"match_id": p.match_id, "event_id": r.event_id, "con_accion": r.event_id in con_obe,
                "frame": int(r.frame_start), "third": r.third_start, "channel": r.channel_start,
                "fase_sin_balon": r.team_out_of_possession_phase_type,
                "estado_atacante": r.game_state, "sc_opciones": int(sc_inicio.get(r.event_id, 0)),
                "frame_fin": int(r.frame_end), "duracion_s": (int(r.frame_end) - int(r.frame_start)) / 10,
                "sc_opciones_fin": contar_activas(sc, r.event_id, int(r.frame_end))}
        if jp >= 0:
            fila.update(_opciones(p, vel, juego, int(r.frame_start), jp))
            fila.update({f"{k}_fin": v for k, v in _opciones(p, vel, juego, int(r.frame_end), jp).items()})
        filas_p.append(fila)

    filas_a = []
    for r in obe.itertuples(index=False):
        jp = p._indices.get(int(r.player_in_possession_id), -1) \
            if pd.notna(r.player_in_possession_id) else -1
        f_ini = int(max(r.frame_start, r.associated_player_possession_frame_start))
        f_fin = int(min(r.frame_end, r.associated_player_possession_frame_end))
        pos_id = r.associated_player_possession_event_id
        fila = {"match_id": p.match_id, "event_id": r.event_id, "subtipo": r.event_subtype,
                "frame_ini": f_ini, "frame_fin": f_fin, "third": r.third_start,
                "channel": r.channel_start, "fase_sin_balon": r.team_out_of_possession_phase_type,
                "estado_defensor": r.game_state,
                "sc_opciones_ini": contar_activas(sc, pos_id, f_ini),
                "sc_opciones_fin": contar_activas(sc, pos_id, f_fin)}
        if jp >= 0:
            for sufijo, f in (("ini", f_ini), ("fin", f_fin)):
                for k, v in _opciones(p, vel, juego, f, jp).items():
                    fila[f"{k}_{sufijo}"] = v
        filas_a.append(fila)
    return pd.DataFrame(filas_a), pd.DataFrame(filas_p)


def _reemplazar(ruta: Path, nuevo: pd.DataFrame, ids: list[int]) -> None:
    if ruta.exists():
        viejo = pd.read_csv(ruta, low_memory=False)
        nuevo = pd.concat([viejo[~viejo["match_id"].isin(ids)], nuevo], ignore_index=True)
    nuevo.to_csv(ruta, index=False, float_format="%.4g")


def medir(ids: list[int]) -> None:
    """Mide partido por partido y guarda después de cada uno, para no perder lo hecho."""
    SALIDA.mkdir(parents=True, exist_ok=True)
    for mid in ids:
        a, b = medir_partido(cargar_partido(mid))
        _reemplazar(ACCIONES, a, [mid])
        _reemplazar(POSESIONES, b, [mid])
        print(f"{mid}: {len(a)} acciones, {len(b)} posesiones", flush=True)


# --- Análisis ---------------------------------------------------------------------------

FASES_COMUNES = {"low_block", "medium_block", "high_block", "chaotic"}
CONTROLES = ["zona", "carril", "fase", "marcador"]


def _lógico(s: pd.Series) -> pd.Series:
    return s.astype(str).str.lower() == "true"


def _comunes(df: pd.DataFrame, marcador: str) -> pd.DataFrame:
    df["zona"], df["carril"] = df["third"].astype(str), df["channel"].astype(str)
    df["fase"] = np.where(df["fase_sin_balon"].isin(FASES_COMUNES), df["fase_sin_balon"], "otras")
    df["marcador"] = df[marcador].astype(str)
    return df


def _preparar_posesiones() -> pd.DataFrame:
    p = pd.read_csv(POSESIONES, low_memory=False)
    p = p[p["n_comp_det"].notna()].copy()
    p["con_accion"] = _lógico(p["con_accion"]).astype(float)
    p["relevantes_det"] = _lógico(p["relevantes_det"])
    p["relevantes_det_fin"] = _lógico(p["relevantes_det_fin"])
    p["delta_abiertas"] = p["n_abiertas_det_fin"] - p["n_abiertas_det"]
    p["delta_sc"] = p["sc_opciones_fin"] - p["sc_opciones"]
    return _comunes(p, "estado_atacante")


def _preparar_acciones() -> pd.DataFrame:
    a = pd.read_csv(ACCIONES, low_memory=False)
    a = a[a["n_comp_det_ini"].notna()].copy()
    for c in ("relevantes_det_ini", "relevantes_det_fin", "def_det_ini"):
        a[c] = _lógico(a[c])
    # Fracción de compañeros detectados cercanos que están abiertos; NaN si no hay ninguno.
    a["frac_abiertas_ini"] = a["n_abiertas_det_ini"] / a["n_comp_det_ini"].where(a["n_comp_det_ini"] > 0)
    return _comunes(a, "estado_defensor")


def _r(x: float, d: int = 4) -> float:
    return round(float(x), d)


class Remuestreo:
    """Bootstrap sobre partidos con las filas ya agrupadas, para no rehacer nada en cada vuelta.

    Remuestrea los partidos con reemplazo, igual que `tracking.espacio.bootstrap_partidos`:
    las acciones de un mismo partido no son independientes. Cada estadístico recibe un
    arreglo de índices de filas.
    """

    def __init__(self, partidos: np.ndarray, n: int = N_BOOTSTRAP, semilla: int = SEMILLA):
        self.n = n
        ids = pd.unique(partidos)
        filas = {m: np.flatnonzero(partidos == m) for m in ids}
        rng = np.random.default_rng(semilla)
        self.muestras = [np.concatenate([filas[m] for m in rng.choice(ids, len(ids), replace=True)])
                         for _ in range(n)]
        self.todas = np.arange(len(partidos))

    def ic(self, estadistico) -> dict:
        est = estadistico(self.todas)
        vals = [estadistico(idx) for idx in self.muestras]
        lo, hi = np.percentile(vals, [2.5, 97.5])
        return {"estimacion": _r(est), "ic95": [_r(lo), _r(hi)]}


def media(y: np.ndarray):
    ok = ~np.isnan(y)
    return lambda idx: float(np.mean(y[idx][ok[idx]]))


def media_si(y: np.ndarray, grupo: np.ndarray):
    ok = ~np.isnan(y) & grupo
    return lambda idx: float(np.mean(y[idx][ok[idx]]))


def coeficiente(X: np.ndarray, y: np.ndarray, j: int, escala: float = 1.0):
    """Coeficiente j de mínimos cuadrados, por `escala`, en las filas sin faltantes."""
    ok = ~np.isnan(y) & np.all(np.isfinite(X), axis=1)

    def f(idx):
        idx = idx[ok[idx]]
        return float(minimos_cuadrados(X[idx], y[idx])[j] * escala)
    return f


def efecto_lineal(df, resultado, grupo, controles, niveles):
    X, nombres, _ = disenio(df, [grupo], controles, niveles)
    return float(minimos_cuadrados(X, df[resultado].to_numpy(float))[nombres.index(grupo)])


def efecto_distancia(df, resultado, controles, a, b, niveles):
    """Cambio predicho del resultado al pasar la distancia del defensor de a a b metros,
    con mínimos cuadrados y los controles."""
    X, nombres, _ = disenio(df, ["dist_def_ini"], controles, niveles)
    coef = minimos_cuadrados(X, df[resultado].to_numpy(float))
    return float(coef[nombres.index("dist_def_ini")] * (b - a))


MEDIDAS_C1 = ("n_abiertas_det", "n_abiertas_det_50", "n_abiertas_det_90", "control_medio_det",
              "n_comp_det", "sc_opciones")
MEDIDAS_C3 = ("n_abiertas_det_ini", "frac_abiertas_ini", "n_abiertas_det_50_ini", "n_abiertas_det_90_ini",
              "control_medio_det_ini", "n_comp_det_ini", "sc_opciones_ini")


def analizar(n_boot: int = N_BOOTSTRAP) -> dict:
    out: dict = {"n_bootstrap": n_boot, "semilla": SEMILLA,
                 "unidad_del_bootstrap": "partido (20 partidos, con reemplazo)",
                 "radio_opciones_m": RADIO_OPCIONES, "umbral_abierta": UMBRAL_ABIERTA,
                 "umbrales_sensibilidad": list(UMBRALES_SENSIBILIDAD),
                 "umbral_relevante": UMBRAL_RELEVANTE}

    # C1. Posesiones con y sin acción defensiva: opciones en su primer cuadro.
    pos = _preparar_posesiones()
    niv_p = {c: sorted(pos[c].unique()) for c in CONTROLES}
    for nombre, sub in (("todas", pos), ("relevantes_detectados", pos[pos["relevantes_det"]])):
        sub = sub.reset_index(drop=True)
        rs = Remuestreo(sub["match_id"].to_numpy(), n_boot)
        con = sub["con_accion"].to_numpy() == 1
        X, nombres, _ = disenio(sub, ["con_accion"], CONTROLES, niv_p)
        j = nombres.index("con_accion")
        r = {"n": int(len(sub)), "fraccion_con_accion": _r(con.mean()),
             "frac_control_extrapolado_media": _r(sub["frac_ext"].mean()),
             "frac_control_extrapolado_mediana": _r(sub["frac_ext"].median())}
        for m in MEDIDAS_C1:
            y = sub[m].to_numpy(float)
            r[f"{m}_con_accion"] = rs.ic(media_si(y, con))
            r[f"{m}_sin_accion"] = rs.ic(media_si(y, ~con))
            r[f"{m}_diferencia_ajustada"] = rs.ic(coeficiente(X, y, j))
        out[f"c1_posesiones_{nombre}"] = r

    # C2. Antes y después: opciones al inicio y al fin de la acción.
    acc = _preparar_acciones()
    ambos = acc[acc["n_comp_det_fin"].notna()].copy()
    ambos["delta_abiertas"] = ambos["n_abiertas_det_fin"] - ambos["n_abiertas_det_ini"]
    ambos["delta_comp"] = ambos["n_comp_det_fin"] - ambos["n_comp_det_ini"]
    ambos["delta_sc"] = ambos["sc_opciones_fin"] - ambos["sc_opciones_ini"]
    for u in ("50", "90"):
        ambos[f"delta_abiertas_{u}"] = ambos[f"n_abiertas_det_{u}_fin"] - ambos[f"n_abiertas_det_{u}_ini"]
    for nombre, sub in (("todas", ambos),
                        ("relevantes_detectados", ambos[ambos["relevantes_det_ini"] & ambos["relevantes_det_fin"]])):
        sub = sub.reset_index(drop=True)
        rs = Remuestreo(sub["match_id"].to_numpy(), n_boot)
        r = {"n": int(len(sub)),
             "frac_control_extrapolado_media_ini": _r(sub["frac_ext_ini"].mean()),
             "frac_control_extrapolado_media_fin": _r(sub["frac_ext_fin"].mean()),
             "abiertas_ini": rs.ic(media(sub["n_abiertas_det_ini"].to_numpy(float))),
             "abiertas_fin": rs.ic(media(sub["n_abiertas_det_fin"].to_numpy(float))),
             "dist_def_ini": rs.ic(media(sub["dist_def_ini"].to_numpy(float))),
             "dist_def_fin": rs.ic(media(sub["dist_def_fin"].to_numpy(float)))}
        for c in ("delta_abiertas", "delta_abiertas_50", "delta_abiertas_90", "delta_comp", "delta_sc"):
            r[c] = rs.ic(media(sub[c].to_numpy(float)))
        out[f"c2_durante_la_accion_{nombre}"] = r
    por_sub = {}
    for s, g in ambos.groupby("subtipo"):
        g = g.reset_index(drop=True)
        rs = Remuestreo(g["match_id"].to_numpy(), n_boot)
        por_sub[s] = {"n": int(len(g)), "abiertas_ini": _r(g["n_abiertas_det_ini"].mean()),
                      "delta_abiertas": rs.ic(media(g["delta_abiertas"].to_numpy(float)))}
    out["c2_por_subtipo"] = por_sub

    # C2b, análisis añadido. El cambio del primer al último cuadro de la posesión, con y sin
    # acción defensiva, con controles por duración, zona, carril, fase y marcador. Las
    # opciones cambian solas mientras el poseedor conduce, y esta comparación lo descuenta.
    con_fin = pos[pos["n_comp_det_fin"].notna()]
    for nombre, sub in (("todas", con_fin),
                        ("relevantes_detectados", con_fin[con_fin["relevantes_det"] & con_fin["relevantes_det_fin"]])):
        sub = sub.reset_index(drop=True)
        rs = Remuestreo(sub["match_id"].to_numpy(), n_boot)
        con = sub["con_accion"].to_numpy() == 1
        X, nombres, _ = disenio(sub, ["con_accion", "duracion_s"], CONTROLES, niv_p)
        j = nombres.index("con_accion")
        r = {"n": int(len(sub)), "duracion_media_s_con_accion": _r(sub.loc[con, "duracion_s"].mean(), 2),
             "duracion_media_s_sin_accion": _r(sub.loc[~con, "duracion_s"].mean(), 2)}
        for c in ("delta_abiertas", "delta_sc"):
            y = sub[c].to_numpy(float)
            r[f"{c}_con_accion"] = rs.ic(media_si(y, con))
            r[f"{c}_sin_accion"] = rs.ic(media_si(y, ~con))
            r[f"{c}_diferencia_ajustada"] = rs.ic(coeficiente(X, y, j))
        out[f"c2b_posesiones_{nombre}"] = r

    # C3. Dosis: distancia del defensor más cercano al inicio de la acción.
    con_def = acc[acc["dist_def_ini"].notna()].reset_index(drop=True)
    q25, q75 = (float(v) for v in con_def["dist_def_ini"].quantile([0.25, 0.75]))
    out["c3_cuartiles_distancia_m"] = [_r(q25, 2), _r(q75, 2)]
    ctrl = CONTROLES + ["subtipo"]
    niv_a = {c: sorted(con_def[c].astype(str).unique()) for c in ctrl}
    filas = []
    for nombre, sub in (("todas", con_def), ("relevantes_detectados", con_def[con_def["relevantes_det_ini"]])):
        sub = sub.reset_index(drop=True)
        rs = Remuestreo(sub["match_id"].to_numpy(), n_boot)
        X, nombres, _ = disenio(sub, ["dist_def_ini"], ctrl, niv_a)
        j = nombres.index("dist_def_ini")
        out[f"c3_muestra_{nombre}"] = {
            "n": int(len(sub)), "frac_control_extrapolado_media": _r(sub["frac_ext_ini"].mean()),
            "frac_control_extrapolado_mediana": _r(sub["frac_ext_ini"].median()),
            "fraccion_defensor_cercano_detectado": _r(sub["def_det_ini"].mean())}
        for m in MEDIDAS_C3:
            y = sub[m].to_numpy(float)
            med = rs.ic(media(y))
            ef = rs.ic(coeficiente(X, y, j, escala=q75 - q25))
            filas.append({"muestra": nombre, "medida": m, "n": int((~np.isnan(y)).sum()),
                          "media": med["estimacion"], "media_ic_bajo": med["ic95"][0],
                          "media_ic_alto": med["ic95"][1], "efecto_q25_a_q75": ef["estimacion"],
                          "efecto_ic_bajo": ef["ic95"][0], "efecto_ic_alto": ef["ic95"][1]})
    efectos = pd.DataFrame(filas)
    efectos.to_csv(SALIDA / "presion_efectos.csv", index=False)
    out["c3_efectos"] = efectos.to_dict(orient="records")

    # Medias por quinto de distancia, para la figura (sin controles).
    con_def["quinto"] = pd.qcut(con_def["dist_def_ini"], 5, labels=False)
    filas_q = []
    for q, g in con_def.groupby("quinto"):
        g = g.reset_index(drop=True)
        rs = Remuestreo(g["match_id"].to_numpy(), n_boot)
        for m in ("n_abiertas_det_ini", "frac_abiertas_ini", "n_comp_det_ini", "control_medio_det_ini"):
            t = rs.ic(media(g[m].to_numpy(float)))
            filas_q.append({"medida": m, "quinto": int(q) + 1, "n": int(g[m].notna().sum()),
                            "distancia_media_m": _r(g["dist_def_ini"].mean(), 2), "media": t["estimacion"],
                            "ic_bajo": t["ic95"][0], "ic_alto": t["ic95"][1]})
    pd.DataFrame(filas_q).to_csv(SALIDA / "presion_por_quinto.csv", index=False)

    with open(SALIDA / "presion_resumen.json", "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    return out


def main(argv):
    if len(argv) > 1 and argv[1] == "medir":
        medir([int(a) for a in argv[2:]] or ids_partidos())
    elif len(argv) > 1 and argv[1] == "analizar":
        n = int(argv[2]) if len(argv) > 2 else N_BOOTSTRAP
        print(json.dumps(analizar(n), indent=2, ensure_ascii=False))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
