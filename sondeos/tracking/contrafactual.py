"""Sondeo 3, parte A: contrafactual de un paso sobre el control del campo.

Qué es. Una optimización de un paso sobre un modelo de control del campo (Spearman,
`tracking/control.py`). Se mueve un solo jugador, el defensor de campo detectado más
cercano al poseedor, 2 m en ocho direcciones. Todo lo demás queda igual, incluida su
velocidad. Los demás jugadores no responden. No es aprendizaje por refuerzo. No dice
que el defensor «debió» moverse: dice qué mide el modelo si hubiera estado ahí.

Reglas fijadas antes de correr (29-nov-2026).

- Situaciones: las acciones defensivas sobre el poseedor (`on_ball_engagement`) de la
  pregunta B, en su cuadro de inicio, con el filtro de esa pregunta: todos los
  jugadores con más de 5 % del control de la zona están detectados
  (`relevantes5_det_ini` de `resultados/tracking/espacio_acciones.csv`). Además el
  poseedor debe estar detectado y debe haber al menos un jugador de campo del equipo
  que defiende detectado.
- Defensor: el jugador de campo (no portero) del equipo sin balón, detectado, a menor
  distancia del poseedor en ese cuadro.
- Espacio del poseedor: control medio de su equipo en la zona de avance, el
  semicírculo de 20 m delante de él (`tracking.confiabilidad.zona_de_avance`).
- Direcciones: ocho, cada 45 grados, en el marco de la cancha. Se nombran con palabras
  fijas desde el equipo que defiende (ver DIRECCIONES). «Su portería» es la del equipo
  que defiende. Izquierda y derecha son las del equipo que defiende cuando mira hacia
  la portería rival. Una dirección que saca al defensor de la cancha no se evalúa.
- Dirección óptima: la que deja el menor espacio. En empate gana la primera de la lista.
- Reducción: espacio original menos espacio mínimo. Puede ser negativa si las ocho
  direcciones dan más espacio al poseedor.
- Muestra de 30 para la parte B: las situaciones analizables se ordenan por
  (match_id, cuadro, event_id) y se toman las de índice floor((k + 0,5) N / 30), con
  k de 0 a 29. Las de k par son de desarrollo del comprobador. Las de k impar quedan
  en reserva para medir falsos positivos una sola vez.

Uso:
    python -m sondeos.tracking.contrafactual medir [ID ...]
    python -m sondeos.tracking.contrafactual resumir
"""
from __future__ import annotations

import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

from tracking.confiabilidad import zona_de_avance
from tracking.control import control_del_campo
from tracking.datos import Partido, cargar_partido, en_juego, ids_partidos
from tracking.velocidades import velocidad_suavizada

RAIZ = Path(__file__).resolve().parent.parent.parent
SALIDA = Path(__file__).resolve().parent / "resultados"
SITUACIONES = SALIDA / "contrafactual_situaciones.csv"
RESUMEN = SALIDA / "contrafactual_resumen.json"
ACCIONES_B = RAIZ / "resultados" / "tracking" / "espacio_acciones.csv"
PASO = 2.0            # m
N_MUESTRA = 30

# (hacia su portería, hacia su izquierda) en unidades; el nombre es fijo.
_R = np.sqrt(0.5)
DIRECCIONES = [
    ("hacia su portería", (1.0, 0.0)),
    ("en diagonal hacia su portería y la banda izquierda", (_R, _R)),
    ("hacia la banda izquierda", (0.0, 1.0)),
    ("en diagonal hacia la portería rival y la banda izquierda", (-_R, _R)),
    ("hacia la portería rival", (-1.0, 0.0)),
    ("en diagonal hacia la portería rival y la banda derecha", (-_R, -_R)),
    ("hacia la banda derecha", (0.0, -1.0)),
    ("en diagonal hacia su portería y la banda derecha", (_R, -_R)),
]
NOMBRES = [n for n, _ in DIRECCIONES]


def vectores(sentido_att: int) -> np.ndarray:
    """(8, 2): las ocho direcciones en coordenadas de la cancha.

    El equipo que defiende tiene su portería en x = sentido_att * largo / 2 y mira hacia
    -sentido_att. Su izquierda es entonces y = -sentido_att.
    """
    s = float(sentido_att)
    return np.array([[a * s, -b * s] for _, (a, b) in DIRECCIONES])


def espacio(xy, vel, atacante, portero, zona, balon) -> float:
    """Control medio del equipo atacante en la zona, con todos los jugadores presentes."""
    pres = ~np.isnan(xy[:, 0])
    ia = np.flatnonzero(atacante & pres)
    idf = np.flatnonzero(~atacante & pres)
    bal = balon if balon is not None and np.all(np.isfinite(balon)) else None
    a, _ = control_del_campo(zona, bal, xy[ia], vel[ia], xy[idf], vel[idf],
                             portero_def=portero[idf])
    return float(a.mean())


def defensor_mas_cercano(xy, det, atacante, portero, jp: int) -> int:
    """Índice del jugador de campo detectado del equipo que defiende más cercano a jp, o -1."""
    cand = np.flatnonzero(~atacante & ~portero & det & ~np.isnan(xy[:, 0]))
    if not len(cand):
        return -1
    d = np.linalg.norm(xy[cand] - xy[jp], axis=1)
    return int(cand[d.argmin()])


def contrafactual(xy, vel, det, atacante, portero, jp: int, sentido_att: int,
                  largo: float, ancho: float, balon, paso: float = PASO) -> dict:
    """Mueve al defensor más cercano `paso` m en ocho direcciones y recalcula el espacio.

    xy y vel (N, 2); det, atacante y portero (N,) bool; jp es el índice del poseedor.
    Devuelve {} si no hay defensor de campo detectado o no hay zona.
    """
    xy = np.asarray(xy, float)
    vel = np.asarray(vel, float)
    zona = zona_de_avance(xy[jp], int(sentido_att), largo, ancho)
    jd = defensor_mas_cercano(xy, det, atacante, portero, jp)
    if jd < 0 or not len(zona):
        return {}
    original = espacio(xy, vel, atacante, portero, zona, balon)
    vs = vectores(sentido_att)
    esp = np.full(8, np.nan)
    for k in range(8):
        nuevo = xy[jd] + paso * vs[k]
        if abs(nuevo[0]) > largo / 2 or abs(nuevo[1]) > ancho / 2:
            continue
        pos = xy.copy()
        pos[jd] = nuevo
        esp[k] = espacio(pos, vel, atacante, portero, zona, balon)
    if np.all(np.isnan(esp)):
        return {}
    k_opt = int(np.nanargmin(esp))
    porteria = np.array([sentido_att * largo / 2, 0.0])
    eje = porteria - xy[jp]
    d = vs[k_opt]
    ang_eje = np.degrees(np.arctan2(abs(eje[0] * d[1] - eje[1] * d[0]), eje @ d))
    dist = float(np.linalg.norm(xy[jd] - xy[jp]))
    dist_cf = float(np.linalg.norm(xy[jd] + paso * d - xy[jp]))
    r = {"jd": jd, "espacio_original": original, "espacio_minimo": float(esp[k_opt]),
         "reduccion": original - float(esp[k_opt]), "dir_optima": k_opt,
         "direccion_optima": NOMBRES[k_opt],
         "n_direcciones": int(np.isfinite(esp).sum()),
         "n_direcciones_reducen": int((esp < original - 1e-12).sum()),
         "reduccion_media_direcciones": float(original - np.nanmean(esp)),
         "angulo_eje_porteria": float(ang_eje),
         "dist_poseedor_defensor": dist, "dist_contrafactual": dist_cf,
         "dist_poseedor_porteria": float(np.linalg.norm(eje))}
    r.update({f"esp_{k}": float(esp[k]) for k in range(8)})
    return r


def minuto_de_reloj(periodo: int, t: float) -> int:
    """Minuto en curso: 1 en el primer minuto del partido, 46 en el primero del segundo tiempo."""
    return int(t // 60) + 1 + 45 * (int(periodo) - 1)


def medir_partido(match_id: int) -> pd.DataFrame:
    p: Partido = cargar_partido(match_id)
    b = pd.read_csv(ACCIONES_B, low_memory=False)
    b = b[(b["match_id"] == match_id) & (b["relevantes5_det_ini"] == True)]  # noqa: E712
    ref = dict(zip(b["event_id"], b["control_ini"]))
    juego = en_juego(p)
    vel = velocidad_suavizada(p).astype(float)
    det = p.detectado & p.presente
    sentido = p.sentido_ataque()
    eq = p.jugadores["equipo"].to_numpy()
    portero = p.jugadores["es_portero"].to_numpy(bool)
    bal = p.cuadros[["balon_x", "balon_y"]].to_numpy()
    per = p.cuadros["periodo"].to_numpy()
    t = p.cuadros["t"].to_numpy()
    ev = p.eventos
    filas = []
    for r in ev[ev["event_type"] == "on_ball_engagement"].itertuples(index=False):
        if r.event_id not in ref or pd.isna(r.player_in_possession_id):
            continue
        jp = p._indices.get(int(r.player_in_possession_id), -1)
        f = int(max(r.frame_start, r.associated_player_possession_frame_start))
        fila = {"match_id": match_id, "event_id": r.event_id, "frame": f,
                "motivo": "", "control_b": ref[r.event_id]}
        if jp < 0 or not juego[f] or np.isnan(p.xy[f, jp, 0]):
            fila["motivo"] = "sin posición del poseedor"
        elif not det[f, jp]:
            fila["motivo"] = "poseedor extrapolado"
        else:
            xy = p.xy[f].astype(float)
            atacante = eq == eq[jp]
            c = contrafactual(xy, vel[f], det[f], atacante, portero, jp,
                              int(sentido[f, jp]), p.largo, p.ancho, bal[f])
            if not c:
                fila["motivo"] = "sin defensor de campo detectado"
            else:
                jd = c.pop("jd")
                pres = p.presente[f]
                fila.update(c)
                fila.update({
                    "periodo": int(per[f]), "minuto": minuto_de_reloj(per[f], t[f]),
                    "sentido_att": int(sentido[f, jp]),
                    "poseedor_id": int(p.jugadores["player_id"].iloc[jp]),
                    "defensor_id": int(p.jugadores["player_id"].iloc[jd]),
                    "xp": xy[jp, 0], "yp": xy[jp, 1], "xd": xy[jd, 0], "yd": xy[jd, 1],
                    "n_detectados": int((det[f] & pres).sum()),
                    "n_extrapolados": int((pres & ~det[f]).sum())})
        filas.append(fila)
    return pd.DataFrame(filas)


def medir(ids: list[int], procesos: int = 2) -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    with Pool(procesos) as pool:
        partes = []
        for df in pool.imap(medir_partido, ids):
            partes.append(df)
            print(f"{df['match_id'].iloc[0]}: {len(df)} acciones, "
                  f"{int((df['motivo'] == '').sum())} analizables", flush=True)
    nuevo = pd.concat(partes, ignore_index=True)
    if SITUACIONES.exists():
        viejo = pd.read_csv(SITUACIONES, low_memory=False)
        nuevo = pd.concat([viejo[~viejo["match_id"].isin(ids)], nuevo], ignore_index=True)
    nuevo = nuevo.sort_values(["match_id", "frame", "event_id"])
    nuevo.to_csv(SITUACIONES, index=False, float_format="%.6g")


def analizables() -> pd.DataFrame:
    """Las situaciones analizables, en el orden fijo de la regla de muestreo."""
    df = pd.read_csv(SITUACIONES, low_memory=False, keep_default_na=False,
                     na_values={c: [""] for c in ("control_b",)})
    df = df[df["motivo"] == ""].copy()
    num = [c for c in df.columns if c not in ("event_id", "motivo", "direccion_optima")]
    df[num] = df[num].apply(pd.to_numeric)
    return df.sort_values(["match_id", "frame", "event_id"]).reset_index(drop=True)


def indices_muestra(n: int, k: int = N_MUESTRA) -> list[int]:
    return [int((i + 0.5) * n // k) for i in range(k)]


def _cuantiles(v: pd.Series) -> dict:
    q = v.quantile([0.05, 0.25, 0.5, 0.75, 0.95])
    return {"media": float(v.mean()), "p05": float(q[0.05]), "p25": float(q[0.25]),
            "mediana": float(q[0.5]), "p75": float(q[0.75]), "p95": float(q[0.95]),
            "min": float(v.min()), "max": float(v.max())}


def resumir() -> dict:
    todo = pd.read_csv(SITUACIONES, low_memory=False, keep_default_na=False)
    df = analizables()
    b = pd.read_csv(ACCIONES_B, low_memory=False)
    bordes = [0, 22.5, 67.5, 112.5, 157.5, 180.0001]
    etiquetas = ["hacia la portería, sobre el eje (0 a 22,5°)", "oblicua hacia la portería (22,5 a 67,5°)",
                 "perpendicular al eje (67,5 a 112,5°)", "oblicua hacia el poseedor (112,5 a 157,5°)",
                 "hacia el poseedor, sobre el eje (157,5 a 180°)"]
    sector = pd.cut(df["angulo_eje_porteria"], bordes, labels=etiquetas, right=False)
    acerca = df["dist_contrafactual"] < df["dist_poseedor_defensor"]
    cerca = df["dist_poseedor_defensor"] <= 5
    r = {
        "partidos": int(df["match_id"].nunique()),
        "acciones_pregunta_b": int(len(b)),
        "acciones_con_filtro_b": int((b["relevantes5_det_ini"] == True).sum()),  # noqa: E712
        "acciones_leidas": int(len(todo)),
        "descartadas_por_motivo": todo.loc[todo["motivo"] != "", "motivo"].value_counts().to_dict(),
        "situaciones_analizables": int(len(df)),
        "max_diferencia_con_control_b": float((df["espacio_original"] - df["control_b"]).abs().max()),
        "espacio_original": _cuantiles(df["espacio_original"]),
        "espacio_minimo": _cuantiles(df["espacio_minimo"]),
        "reduccion": _cuantiles(df["reduccion"]),
        "reduccion_relativa": _cuantiles(df["reduccion"] / df["espacio_original"].where(df["espacio_original"] > 0)),
        "reduccion_media_de_las_ocho_direcciones": _cuantiles(df["reduccion_media_direcciones"]),
        "fraccion_con_reduccion_positiva": float((df["reduccion"] > 0).mean()),
        "fraccion_con_reduccion_mayor_0_01": float((df["reduccion"] > 0.01).mean()),
        "fraccion_con_reduccion_mayor_0_05": float((df["reduccion"] > 0.05).mean()),
        "situaciones_con_menos_de_ocho_direcciones": int((df["n_direcciones"] < 8).sum()),
        "direccion_optima": {n: float((df["direccion_optima"] == n).mean()) for n in NOMBRES},
        "direccion_optima_respecto_al_eje_poseedor_porteria": {
            e: float((sector == e).mean()) for e in etiquetas},
        "fraccion_en_que_la_optima_acerca_al_poseedor": float(acerca.mean()),
        "dist_poseedor_defensor": _cuantiles(df["dist_poseedor_defensor"]),
        "defensor_a_5_m_o_menos": {
            "n": int(cerca.sum()), "reduccion": _cuantiles(df.loc[cerca, "reduccion"]),
            "fraccion_acerca": float(acerca[cerca].mean())},
        "defensor_a_mas_de_5_m": {
            "n": int((~cerca).sum()), "reduccion": _cuantiles(df.loc[~cerca, "reduccion"]),
            "fraccion_acerca": float(acerca[~cerca].mean())},
        "reduccion_mediana_por_partido": {
            str(k): float(v) for k, v in df.groupby("match_id")["reduccion"].median().items()},
    }
    RESUMEN.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n")
    return r


def main(argv):
    if argv[1] == "medir":
        medir([int(a) for a in argv[2:]] or ids_partidos())
    elif argv[1] == "resumir":
        print(json.dumps(resumir(), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv)
