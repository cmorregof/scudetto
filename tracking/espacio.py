"""Pregunta B: el espacio que le quitan al poseedor.

La medida es el control del campo del equipo con el balón en la zona de avance del
poseedor: el semicírculo de 20 m delante de él, hacia donde ataca su equipo (ver
`confiabilidad.zona_de_avance`). La pregunta A mostró que esa medida descansa poco en
posiciones extrapoladas en la mayoría de las acciones, y que la altura de la línea y
la compacidad no se pueden medir con estos datos.

La pasada sobre los cuadros calcula dos cosas por partido.

1. Por cada posesión individual de SkillCorner (`player_possession`), el control en su
   primer cuadro, y si la posesión tuvo alguna acción defensiva sobre el poseedor
   (`on_ball_engagement`) asociada.
2. Por cada acción defensiva, el control en dos cuadros. El de inicio es el primero en
   que la acción y la posesión coinciden: max(frame_start de la acción, frame_start de
   la posesión). El de fin es el último en que coinciden: min(frame_end de la acción,
   frame_end de la posesión). En los dos se guarda la fracción del control que aportan
   jugadores extrapolados y si todos los jugadores con más de 5 % del control de la
   zona están detectados.

El análisis (`analizar`) no lee los cuadros: usa la tabla de la pasada y los eventos.

Las marcas de resultado son de SkillCorner y se leyeron en su especificación «Dynamic
Events CSV Specifications», del 16 de febrero de 2025, enlazada desde el README de
https://github.com/SkillCorner/opendata (lectura del 29-nov-2026):

- `end_type` de la acción: valores direct_regain, indirect_regain, direct_disruption,
  indirect_disruption, foul_committed o vacío. La especificación lista los valores sin
  definir la diferencia entre directo e indirecto, que queda por confirmar. Aquí
  «recuperación» es direct_regain o indirect_regain.
- `force_backward`: verdadero si el poseedor tuvo que jugar hacia atrás por la acción.
  El modelo de progresión de SkillCorner debe subir al menos 30 puntos porcentuales la
  probabilidad de un pase regresivo cerca del fin de la posesión, y el defensor debe
  estar muy cerca o del lado de su arco.
- `lead_to_shot`: verdadero si hay un remate en los 10 s siguientes al fin del evento.

Uso:
    python -m tracking.espacio medir [ID ...]   # con el candado, por tandas
    python -m tracking.espacio analizar          # bootstrap sobre partidos
    python -m tracking.espacio complementos      # solo las cifras auxiliares, sin bootstrap
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from tracking.confiabilidad import _verdadero, control_zona, zona_de_avance
from tracking.datos import Partido, cargar_partido, en_juego, ids_partidos
from tracking.velocidades import velocidad_suavizada

SALIDA = Path(__file__).resolve().parent.parent / "resultados" / "tracking"
ACCIONES = SALIDA / "espacio_acciones.csv"
POSESIONES = SALIDA / "espacio_posesiones.csv"
SEMILLA = 20261129
N_BOOTSTRAP = 1000
RESULTADOS = {"recuperacion": "el equipo que defiende recupera el balón",
              "hacia_atras": "el poseedor juega hacia atrás (force_backward)",
              "remate_10s": "remate en los 10 s siguientes (lead_to_shot)"}


# --- Pasada por los cuadros ---------------------------------------------------------

def _control_en(p: Partido, vel, det, juego, sentido, f: int, jp: int) -> dict:
    """Control en la zona de avance del poseedor jp en el cuadro f, o {} si no se puede medir."""
    if not (0 <= f < len(juego)) or not juego[f] or np.isnan(p.xy[f, jp, 0]):
        return {}
    xy = p.xy[f].astype(float)
    eq = p.jugadores["equipo"].to_numpy()
    atacante = eq == eq[jp]
    zona = zona_de_avance(xy[jp], int(sentido[f, jp]), p.largo, p.ancho)
    if not len(zona):
        return {}
    bal = p.cuadros[["balon_x", "balon_y"]].to_numpy()[f]
    r = control_zona(xy, vel[f], det[f] & p.presente[f], atacante,
                     p.jugadores["es_portero"].to_numpy(bool), zona, bal, rng=None)
    return {"control": r["control_att"], "frac_ext": r["frac_control_extrapolado"],
            "relevantes5_det": r["relevantes5_detectados"],
            "poseedor_det": bool(det[f, jp])}


def medir_partido(p: Partido) -> tuple[pd.DataFrame, pd.DataFrame]:
    juego = en_juego(p)
    vel = velocidad_suavizada(p).astype(float)
    det = p.detectado
    sentido = p.sentido_ataque()
    ev = p.eventos
    obe = ev[ev["event_type"] == "on_ball_engagement"]
    con_obe = set(obe["associated_player_possession_event_id"].dropna())

    filas_p = []
    for r in ev[ev["event_type"] == "player_possession"].itertuples(index=False):
        jp = p._indices.get(int(r.player_id), -1)
        fila = {"match_id": p.match_id, "event_id": r.event_id, "team_id": int(r.team_id),
                "con_accion": r.event_id in con_obe, "frame": int(r.frame_start),
                "third": r.third_start, "channel": r.channel_start,
                "fase_sin_balon": r.team_out_of_possession_phase_type,
                "estado_atacante": r.game_state}
        if jp >= 0:
            fila.update(_control_en(p, vel, det, juego, sentido, int(r.frame_start), jp))
        filas_p.append(fila)

    filas_a = []
    for r in obe.itertuples(index=False):
        jp = p._indices.get(int(r.player_in_possession_id), -1) \
            if pd.notna(r.player_in_possession_id) else -1
        f_ini = int(max(r.frame_start, r.associated_player_possession_frame_start))
        f_fin = int(min(r.frame_end, r.associated_player_possession_frame_end))
        end = r.end_type if isinstance(r.end_type, str) else "ninguno"
        fila = {"match_id": p.match_id, "event_id": r.event_id, "team_id": int(r.team_id),
                "subtipo": r.event_subtype, "frame_ini": f_ini, "frame_fin": f_fin,
                "third": r.third_start, "channel": r.channel_start,
                "fase_sin_balon": r.team_out_of_possession_phase_type,
                "estado_defensor": r.game_state, "end_type": end,
                "recuperacion": end in ("direct_regain", "indirect_regain"),
                "hacia_atras": _verdadero(r.force_backward),
                "remate_10s": _verdadero(r.lead_to_shot),
                "reduce_peligro": _verdadero(r.reduce_possession_danger),
                "detiene_peligro": _verdadero(r.stop_possession_danger),
                "cadena_presion": _verdadero(r.pressing_chain)}
        if jp >= 0:
            for sufijo, f in (("ini", f_ini), ("fin", f_fin)):
                for k, v in _control_en(p, vel, det, juego, sentido, f, jp).items():
                    fila[f"{k}_{sufijo}"] = v
        filas_a.append(fila)
    return pd.DataFrame(filas_a), pd.DataFrame(filas_p)


def _reemplazar(ruta: Path, nuevo: pd.DataFrame, ids: list[int]) -> None:
    if ruta.exists():
        viejo = pd.read_csv(ruta, low_memory=False)
        nuevo = pd.concat([viejo[~viejo["match_id"].isin(ids)], nuevo], ignore_index=True)
    nuevo.to_csv(ruta, index=False, float_format="%.4g")


def medir(ids: list[int]) -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    acc, pos = [], []
    for mid in ids:
        a, b = medir_partido(cargar_partido(mid))
        acc.append(a)
        pos.append(b)
        print(f"{mid}: {len(a)} acciones, {len(b)} posesiones", flush=True)
    _reemplazar(ACCIONES, pd.concat(acc, ignore_index=True), ids)
    _reemplazar(POSESIONES, pd.concat(pos, ignore_index=True), ids)


# --- Modelos -----------------------------------------------------------------------

def logistica(X: np.ndarray, y: np.ndarray, iter_max: int = 50, ridge: float = 1e-6) -> np.ndarray:
    """Regresión logística por mínimos cuadrados reponderados (IRLS).

    Un término de cresta muy pequeño evita que una categoría sin casos haga diverger el
    ajuste en una muestra bootstrap. Devuelve los coeficientes.
    """
    b = np.zeros(X.shape[1])
    for _ in range(iter_max):
        eta = np.clip(X @ b, -30, 30)
        mu = 1 / (1 + np.exp(-eta))
        w = np.maximum(mu * (1 - mu), 1e-10)
        H = X.T @ (X * w[:, None]) + ridge * np.eye(X.shape[1])
        paso = np.linalg.solve(H, X.T @ (y - mu) - ridge * b)
        b = b + paso
        if np.max(np.abs(paso)) < 1e-8:
            break
    return b


def minimos_cuadrados(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.linalg.lstsq(X, y, rcond=None)[0]


def disenio(df: pd.DataFrame, numericas: list[str], categoricas: list[str],
            niveles: dict[str, list] | None = None):
    """Matriz con intercepto, columnas numéricas y variables indicadoras.

    La primera categoría de cada variable es la referencia. `niveles` fija las
    categorías, para que las muestras bootstrap tengan las mismas columnas.
    """
    niveles = niveles or {c: sorted(df[c].astype(str).unique()) for c in categoricas}
    cols = [np.ones(len(df))] + [df[c].to_numpy(float) for c in numericas]
    nombres = ["intercepto"] + numericas
    for c in categoricas:
        v = df[c].astype(str).to_numpy()
        for nivel in niveles[c][1:]:
            cols.append((v == nivel).astype(float))
            nombres.append(f"{c}={nivel}")
    return np.column_stack(cols), nombres, niveles


def efecto_logistico(df: pd.DataFrame, resultado: str, expo: str, controles: list[str],
                     a: float, b: float, niveles=None) -> float:
    """Diferencia media de probabilidad predicha entre expo = b y expo = a.

    Se ajusta la logística con la exposición y los controles, y se promedia sobre las
    acciones observadas la probabilidad con la exposición fija en b menos la
    probabilidad con la exposición fija en a.
    """
    X, nombres, niveles = disenio(df, [expo], controles, niveles)
    coef = logistica(X, df[resultado].to_numpy(float))
    j = nombres.index(expo)
    Xa, Xb = X.copy(), X.copy()
    Xa[:, j], Xb[:, j] = a, b
    pa = 1 / (1 + np.exp(-np.clip(Xa @ coef, -30, 30)))
    pb = 1 / (1 + np.exp(-np.clip(Xb @ coef, -30, 30)))
    return float(np.mean(pb - pa))


def efecto_lineal(df: pd.DataFrame, resultado: str, grupo: str, controles: list[str],
                  niveles=None) -> float:
    """Coeficiente de una variable 0/1 en mínimos cuadrados con controles."""
    X, nombres, _ = disenio(df, [grupo], controles, niveles)
    return float(minimos_cuadrados(X, df[resultado].to_numpy(float))[nombres.index(grupo)])


def bootstrap_partidos(df: pd.DataFrame, estadistico, n: int = N_BOOTSTRAP,
                       semilla: int = SEMILLA) -> tuple[float, float, float]:
    """Estimación y percentiles 2,5 y 97,5 remuestreando partidos con reemplazo.

    Las acciones de un mismo partido no son independientes; por eso la unidad del
    remuestreo es el partido.
    """
    rng = np.random.default_rng(semilla)
    df = df.reset_index(drop=True)
    ids = df["match_id"].unique()
    filas = {m: np.flatnonzero(df["match_id"].to_numpy() == m) for m in ids}
    est = estadistico(df)
    vals = []
    for _ in range(n):
        idx = np.concatenate([filas[m] for m in rng.choice(ids, len(ids), replace=True)])
        vals.append(estadistico(df.iloc[idx]))
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return float(est), float(lo), float(hi)


# --- Análisis ---------------------------------------------------------------------

def _preparar_acciones() -> pd.DataFrame:
    a = pd.read_csv(ACCIONES, low_memory=False)
    for c in ("recuperacion", "hacia_atras", "remate_10s", "reduce_peligro", "detiene_peligro",
              "relevantes5_det_ini", "relevantes5_det_fin", "poseedor_det_ini"):
        a[c] = a[c].astype(str).str.lower() == "true"
    a = a[a["control_ini"].notna()].copy()
    a["zona"] = a["third"].astype(str)
    a["carril"] = a["channel"].astype(str)
    # Fases poco frecuentes de SkillCorner se agrupan para que el modelo sea estable.
    comunes = {"low_block", "medium_block", "high_block", "chaotic"}
    a["fase"] = np.where(a["fase_sin_balon"].isin(comunes), a["fase_sin_balon"], "otras")
    a["marcador"] = a["estado_defensor"].astype(str)
    return a


def _preparar_posesiones() -> pd.DataFrame:
    p = pd.read_csv(POSESIONES, low_memory=False)
    p = p[p["control"].notna()].copy()
    p["con_accion"] = (p["con_accion"].astype(str).str.lower() == "true").astype(float)
    p["relevantes5_det"] = p["relevantes5_det"].astype(str).str.lower() == "true"
    p["zona"] = p["third"].astype(str)
    p["carril"] = p["channel"].astype(str)
    comunes = {"low_block", "medium_block", "high_block", "chaotic"}
    p["fase"] = np.where(p["fase_sin_balon"].isin(comunes), p["fase_sin_balon"], "otras")
    p["marcador"] = p["estado_atacante"].astype(str)
    return p


def _r(x: float, d: int = 4) -> float:
    return round(float(x), d)


def _ic(t) -> dict:
    return {"estimacion": _r(t[0]), "ic95": [_r(t[1]), _r(t[2])]}


def analizar(n_boot: int = N_BOOTSTRAP) -> dict:
    out: dict = {"n_bootstrap": n_boot, "semilla": SEMILLA,
                 "unidad_del_bootstrap": "partido (20 partidos, con reemplazo)"}
    controles = ["zona", "carril", "fase", "marcador"]

    # B1. Posesiones con y sin acción defensiva: control al empezar la posesión.
    pos = _preparar_posesiones()
    niv_p = {c: sorted(pos[c].unique()) for c in controles}
    for nombre, sub in (("todas", pos), ("relevantes_detectados", pos[pos["relevantes5_det"]])):
        r = {"n": int(len(sub)), "fraccion_con_accion": _r(sub["con_accion"].mean()),
             "frac_control_extrapolado_media": _r(sub["frac_ext"].mean())}
        r["control_medio_con_accion"] = _ic(bootstrap_partidos(
            sub, lambda d: d.loc[d["con_accion"] == 1, "control"].mean(), n_boot))
        r["control_medio_sin_accion"] = _ic(bootstrap_partidos(
            sub, lambda d: d.loc[d["con_accion"] == 0, "control"].mean(), n_boot))
        r["diferencia_ajustada"] = _ic(bootstrap_partidos(
            sub, lambda d: efecto_lineal(d, "control", "con_accion", controles, niv_p), n_boot))
        out[f"b1_posesiones_{nombre}"] = r

    # B2. Cuánto control pierde el poseedor durante la acción (descriptivo).
    acc = _preparar_acciones()
    ambos = acc[acc["control_fin"].notna()].copy()
    ambos["delta"] = ambos["control_fin"] - ambos["control_ini"]
    b2 = {"n": int(len(ambos)),
          "control_ini_medio": _ic(bootstrap_partidos(ambos, lambda d: d["control_ini"].mean(), n_boot)),
          "control_fin_medio": _ic(bootstrap_partidos(ambos, lambda d: d["control_fin"].mean(), n_boot)),
          "delta_medio": _ic(bootstrap_partidos(ambos, lambda d: d["delta"].mean(), n_boot)),
          "frac_control_extrapolado_media_ini": _r(ambos["frac_ext_ini"].mean()),
          "frac_control_extrapolado_media_fin": _r(ambos["frac_ext_fin"].mean())}
    det = ambos[ambos["relevantes5_det_ini"] & ambos["relevantes5_det_fin"]]
    b2["relevantes_detectados"] = {
        "n": int(len(det)),
        "delta_medio": _ic(bootstrap_partidos(det, lambda d: d["delta"].mean(), n_boot)),
        "frac_control_extrapolado_media_ini": _r(det["frac_ext_ini"].mean())}
    por_sub = {}
    for s, g in ambos.groupby("subtipo"):
        por_sub[s] = {"n": int(len(g)), "control_ini": _r(g["control_ini"].mean()),
                      "delta": _ic(bootstrap_partidos(g, lambda d: d["delta"].mean(), n_boot))}
    b2["por_subtipo"] = por_sub
    out["b2_durante_la_accion"] = b2

    # B3. Asociación del control al inicio con lo que le pasa a la posesión.
    q25, q75 = (float(v) for v in acc["control_ini"].quantile([0.25, 0.75]))
    out["b3_cuartiles_control_ini"] = [_r(q25), _r(q75)]
    ctrl_b3 = controles + ["subtipo"]
    niv_a = {c: sorted(acc[c].astype(str).unique()) for c in ctrl_b3}
    filas = []
    for muestra, sub in (("todas", acc), ("relevantes_detectados", acc[acc["relevantes5_det_ini"]])):
        out[f"b3_muestra_{muestra}"] = {
            "n": int(len(sub)), "frac_control_extrapolado_media": _r(sub["frac_ext_ini"].mean()),
            "frac_control_extrapolado_mediana": _r(sub["frac_ext_ini"].median())}
        for res in RESULTADOS:
            base = _ic(bootstrap_partidos(sub, lambda d, res=res: d[res].mean(), n_boot))
            ef = bootstrap_partidos(
                sub, lambda d, res=res: efecto_logistico(d, res, "control_ini", ctrl_b3, q25, q75, niv_a),
                n_boot)
            filas.append({"muestra": muestra, "resultado": res, "n": len(sub),
                          "tasa": base["estimacion"], "tasa_ic_bajo": base["ic95"][0],
                          "tasa_ic_alto": base["ic95"][1], "efecto_q25_a_q75": _r(ef[0]),
                          "efecto_ic_bajo": _r(ef[1]), "efecto_ic_alto": _r(ef[2])})
    efectos = pd.DataFrame(filas)
    efectos.to_csv(SALIDA / "espacio_efectos.csv", index=False)
    out["b3_efectos"] = efectos.to_dict(orient="records")

    # Tasas por quinto de control al inicio, para la figura.
    acc["quinto"] = pd.qcut(acc["control_ini"], 5, labels=False)
    filas_q = []
    for res in RESULTADOS:
        for q, g in acc.groupby("quinto"):
            t = bootstrap_partidos(g, lambda d, res=res: d[res].mean(), n_boot)
            filas_q.append({"resultado": res, "quinto": int(q) + 1, "n": len(g),
                            "control_medio": _r(g["control_ini"].mean()), "tasa": _r(t[0]),
                            "ic_bajo": _r(t[1]), "ic_alto": _r(t[2])})
    pd.DataFrame(filas_q).to_csv(SALIDA / "espacio_tasas_por_quinto.csv", index=False)

    out.update(complementos(acc))
    with open(SALIDA / "espacio_resumen.json", "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    return out


def complementos(acc: pd.DataFrame | None = None, raiz: Path | None = None) -> dict:
    """Cifras auxiliares sin bootstrap: cuándo empieza la acción y el remate según los controles.

    Lee solo los eventos de SkillCorner, no los cuadros.
    """
    from tracking.datos import RAIZ_DATOS, leer_eventos
    acc = _preparar_acciones() if acc is None else acc
    raiz = raiz or RAIZ_DATOS
    r = {}
    obe = pd.concat([leer_eventos(m, raiz) for m in ids_partidos(raiz)])
    obe = obe[obe["event_type"] == "on_ball_engagement"]
    r["fraccion_acciones_que_empiezan_en_la_recepcion_o_antes"] = _r(
        (obe["frame_start"] <= obe["associated_player_possession_frame_start"]).mean())
    q25, q75 = (float(v) for v in acc["control_ini"].quantile([0.25, 0.75]))
    for nombre, ctrl in (("sin_controles", []), ("solo_zona_y_carril", ["zona", "carril"]),
                         ("todos_los_controles", ["zona", "carril", "fase", "marcador", "subtipo"])):
        r[f"remate_10s_efecto_{nombre}"] = _r(efecto_logistico(acc, "remate_10s", "control_ini",
                                                               ctrl, q25, q75))
    r["control_ini_medio_por_zona"] = {k: _r(v) for k, v in acc.groupby("zona")["control_ini"].mean().items()}
    r["remate_10s_tasa_por_zona"] = {k: _r(v) for k, v in acc.groupby("zona")["remate_10s"].mean().items()}
    return r


def main(argv):
    if argv[1] == "medir":
        medir([int(a) for a in argv[2:]] or ids_partidos())
    elif argv[1] == "complementos":
        ruta = SALIDA / "espacio_resumen.json"
        out = json.loads(ruta.read_text())
        out.update(complementos())
        ruta.write_text(json.dumps(out, indent=2, ensure_ascii=False))
        print(json.dumps(complementos(), indent=2, ensure_ascii=False))
    elif argv[1] == "analizar":
        n = int(argv[2]) if len(argv) > 2 else N_BOOTSTRAP
        print(json.dumps(analizar(n), indent=2, ensure_ascii=False))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
