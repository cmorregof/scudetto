"""Fracción de posiciones detectadas, por zona de la cancha, cercanía al balón y más.

Una posición es la de un jugador en un cuadro. Está detectada si SkillCorner vio al
jugador en la imagen (`is_detected`) y extrapolada si no. Solo cuentan los cuadros en
juego: con periodo y con posiciones de jugadores (ver `datos.en_juego`).

La zona de la cancha se mide en coordenadas absolutas, sin girar la cancha según el
sentido de ataque, porque la cámara de la transmisión está fija en el estadio y la
detección depende de dónde apunta.

Uso (cada pasada sobre varios partidos va con el candado del carril):
    python -m tracking.deteccion contar [ID ...]     # sin ids, los 20 partidos
    python -m tracking.deteccion resumir
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from tracking.datos import (LOCAL, RAIZ_DATOS, Partido, cargar_partido, en_juego,
                            fase_por_cuadro, ids_partidos)

SALIDA = Path(__file__).resolve().parent.parent / "resultados" / "tracking"
CONTEOS = SALIDA / "deteccion_conteos.csv"
POR_CUADRO = SALIDA / "deteccion_cuadros_por_n_detectados.csv"
PARTIDOS = SALIDA / "deteccion_partidos.csv"

# Rejilla absoluta de unos 5 m por lado: 21 franjas a lo largo y 13 a lo ancho.
BORDES_X = np.linspace(-52.5, 52.5, 22)
BORDES_Y = np.linspace(-34.0, 34.0, 14)
# Distancia al balón, en metros.
BORDES_DIST = np.array([0, 3, 6, 10, 15, 20, 25, 30, 40, 50, np.inf])


def _etiquetas_dist() -> list[str]:
    e = []
    for a, b in zip(BORDES_DIST[:-1], BORDES_DIST[1:]):
        e.append(f"{int(a)}+" if np.isinf(b) else f"{int(a)}-{int(b)}")
    return e


ETIQUETAS_DIST = _etiquetas_dist()


def _celda(v: np.ndarray, bordes: np.ndarray) -> np.ndarray:
    """Índice de franja; lo que cae fuera de la rejilla va a la franja del borde."""
    return np.clip(np.searchsorted(bordes, v, side="right") - 1, 0, len(bordes) - 2)


def categorias(p: Partido) -> dict[str, np.ndarray]:
    """Para cada dimensión, un arreglo (cuadros, jugadores) de etiquetas, o None si no aplica."""
    n_c, n_j = p.detectado.shape
    x, y = p.xy[..., 0], p.xy[..., 1]
    bx = p.cuadros["balon_x"].to_numpy()[:, None]
    by = p.cuadros["balon_y"].to_numpy()[:, None]
    dist = np.hypot(x - bx, y - by)

    cx = _celda(np.nan_to_num(x), BORDES_X)
    cy = _celda(np.nan_to_num(y), BORDES_Y)
    zona = np.char.add(np.char.add(cx.astype(str), "_"), cy.astype(str))

    dist_cat = np.where(np.isnan(dist), "sin_balon",
                        np.array(ETIQUETAS_DIST, dtype=object)[
                            _celda(np.nan_to_num(dist), BORDES_DIST)])
    bal_det = p.cuadros["balon_detectado"].to_numpy(dtype=bool, na_value=False)[:, None]
    dist_bal = np.char.add(dist_cat.astype(str),
                           np.where(bal_det, "|balon_detectado", "|balon_extrapolado"))

    # Rango de cercanía al balón: 1 es el jugador más cercano.
    d_orden = np.where(np.isnan(dist), np.inf, dist)
    rango = np.argsort(np.argsort(d_orden, axis=1), axis=1) + 1
    rango_cat = np.where(np.isnan(dist), "sin_balon", rango.astype(str))

    rol = np.where(p.jugadores["es_portero"], "Portero",
                   p.jugadores["grupo_posicion"].fillna("sin_rol")).astype(object)
    rol = np.broadcast_to(rol[None, :], (n_c, n_j))

    es_local = (p.jugadores["equipo"] == LOCAL).to_numpy()[None, :]
    pos = p.cuadros["posesion_equipo"].to_numpy(dtype=object, na_value=None)[:, None]
    con_balon = np.where(es_local, pos == LOCAL, pos == "visitante")
    posesion = np.where(pd.isna(pos), "sin_posesion",
                        np.where(con_balon, "con_balon", "sin_balon"))

    fases = fase_por_cuadro(p)
    eq = fases["equipo_con_balon"].to_numpy(dtype=object)[:, None]
    f_con = fases["fase_con_balon"].to_numpy(dtype=object)[:, None]
    f_sin = fases["fase_sin_balon"].to_numpy(dtype=object)[:, None]
    mio = np.where(es_local, eq == LOCAL, eq == "visitante")
    fase = np.where(pd.isna(eq), "sin_fase",
                    np.where(mio, np.char.add("con:", f_con.astype(str)),
                             np.char.add("sin:", f_sin.astype(str))))

    total = np.full((n_c, n_j), "todas", dtype=object)
    muestra = np.where((p.cuadros["frame"].to_numpy() % 100 == 0)[:, None],
                       "1_de_100", None)
    muestra = np.broadcast_to(muestra, (n_c, n_j))
    periodo = np.broadcast_to(p.cuadros["periodo"].to_numpy().astype(str)[:, None], (n_c, n_j))
    return {"total": total, "muestra": muestra, "zona": zona, "distancia_balon": dist_cat,
            "distancia_balon_estado": dist_bal, "rango_cercania": rango_cat, "rol": rol,
            "posesion": posesion, "fase": fase, "periodo": periodo}


def conteos(p: Partido) -> pd.DataFrame:
    """Posiciones y posiciones detectadas por dimensión y categoría, en cuadros en juego."""
    validas = p.presente & en_juego(p)[:, None]
    det = p.detectado[validas]
    filas = []
    for dim, cat in categorias(p).items():
        c = np.asarray(cat, dtype=object)[validas]
        ok = pd.notna(c)
        s = pd.DataFrame({"categoria": c[ok].astype(str), "det": det[ok]})
        g = s.groupby("categoria")["det"].agg(["size", "sum"]).reset_index()
        for r in g.itertuples(index=False):
            filas.append((p.match_id, dim, r.categoria, int(r.size), int(r.sum)))
    return pd.DataFrame(filas, columns=["match_id", "dimension", "categoria",
                                        "n_posiciones", "n_detectadas"])


def resumen_partido(p: Partido) -> dict:
    """Cuadros totales, en juego y sin jugadores, y balón detectado."""
    juego = en_juego(p)
    per = p.cuadros["periodo"].to_numpy() > 0
    bal = p.cuadros["balon_detectado"].to_numpy(dtype=bool, na_value=False)
    det = (p.detectado & p.presente)[juego]
    return {"match_id": p.match_id, "n_cuadros": len(p.cuadros), "n_cuadros_periodo": int(per.sum()),
            "n_cuadros_en_juego": int(juego.sum()),
            "n_cuadros_periodo_sin_jugadores": int((per & ~juego).sum()),
            "n_posiciones": int(p.presente[juego].sum()), "n_detectadas": int(det.sum()),
            "n_cuadros_balon_detectado": int((bal & juego).sum()),
            "n_jugadores_con_posicion": int(p.xy.shape[1])}


def cuadros_por_n_detectados(p: Partido) -> pd.DataFrame:
    juego = en_juego(p)
    n = (p.detectado & p.presente)[juego].sum(1)
    c = np.bincount(n, minlength=23)
    return pd.DataFrame({"match_id": p.match_id, "n_detectados": np.arange(len(c)), "n_cuadros": c})


def _reemplazar(ruta: Path, nuevo: pd.DataFrame, ids: list[int]) -> None:
    """Reemplaza en el CSV las filas de esos partidos, para que repetir una tanda no duplique."""
    if ruta.exists():
        viejo = pd.read_csv(ruta)
        nuevo = pd.concat([viejo[~viejo["match_id"].isin(ids)], nuevo], ignore_index=True)
    nuevo.sort_values(list(nuevo.columns[:3]), kind="stable").to_csv(ruta, index=False)


def contar(ids: list[int], raiz: Path = RAIZ_DATOS) -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    tablas, hist, part = [], [], []
    for mid in ids:
        p = cargar_partido(mid, raiz)
        tablas.append(conteos(p))
        hist.append(cuadros_por_n_detectados(p))
        part.append(resumen_partido(p))
        r = part[-1]
        print(f"{mid}: {r['n_detectadas'] / r['n_posiciones']:.4f} detectadas", flush=True)
    _reemplazar(CONTEOS, pd.concat(tablas), ids)
    _reemplazar(POR_CUADRO, pd.concat(hist), ids)
    _reemplazar(PARTIDOS, pd.DataFrame(part), ids)


def fraccion(df: pd.DataFrame, por: list[str]) -> pd.DataFrame:
    g = df.groupby(por)[["n_posiciones", "n_detectadas"]].sum().reset_index()
    g["fraccion_detectada"] = g["n_detectadas"] / g["n_posiciones"]
    return g


def resumir() -> dict:
    c = pd.read_csv(CONTEOS)
    part = pd.read_csv(PARTIDOS)
    part["fraccion_detectada"] = part["n_detectadas"] / part["n_posiciones"]
    tot = c[c["dimension"] == "total"]
    mue = c[c["dimension"] == "muestra"]
    f_mue = mue["n_detectadas"] / mue["n_posiciones"]
    res = {
        "partidos": int(part["match_id"].nunique()),
        "cuadros_en_juego": int(part["n_cuadros_en_juego"].sum()),
        "cuadros_periodo_sin_jugadores": int(part["n_cuadros_periodo_sin_jugadores"].sum()),
        "cuadros_periodo": int(part["n_cuadros_periodo"].sum()),
        "posiciones": int(tot["n_posiciones"].sum()),
        "fraccion_detectada_agregada": float(tot["n_detectadas"].sum() / tot["n_posiciones"].sum()),
        "fraccion_detectada_media_de_partidos": float(part["fraccion_detectada"].mean()),
        "fraccion_detectada_min_partido": float(part["fraccion_detectada"].min()),
        "fraccion_detectada_max_partido": float(part["fraccion_detectada"].max()),
        "muestra_1_de_100_media_de_partidos": float(f_mue.mean()),
        "muestra_1_de_100_min_partido": float(f_mue.min()),
        "muestra_1_de_100_max_partido": float(f_mue.max()),
        "fraccion_cuadros_balon_detectado": float(
            part["n_cuadros_balon_detectado"].sum() / part["n_cuadros_en_juego"].sum()),
    }
    h = pd.read_csv(POR_CUADRO).groupby("n_detectados")["n_cuadros"].sum()
    res["fraccion_cuadros_en_juego_sin_ningun_detectado"] = float(h.get(0, 0) / h.sum())
    res["fraccion_cuadros_en_juego_con_21_o_22_detectados"] = float(h[h.index >= 21].sum() / h.sum())
    res["max_detectados_en_un_cuadro"] = int(h[h > 0].index.max())
    con_alguno = h[h.index > 0]
    # En los cuadros en juego hay siempre 22 posiciones (lo comprueba pruebas/test_tracking_datos.py).
    res["fraccion_detectada_en_cuadros_con_al_menos_uno"] = float(
        (con_alguno.index * con_alguno).sum() / (22 * con_alguno.sum()))
    de = c[c["dimension"] == "distancia_balon_estado"].copy()
    res["por_distancia_balon_y_estado_del_balon"] = {
        r.categoria: round(r.fraccion_detectada, 4) for r in fraccion(de, ["categoria"]).itertuples()}
    for dim in ("rol", "posesion", "fase", "periodo"):
        res[f"por_{dim}"] = {r.categoria: round(r.fraccion_detectada, 4)
                             for r in fraccion(c[c["dimension"] == dim], ["categoria"]).itertuples()}
    dist = fraccion(c[c["dimension"] == "distancia_balon"], ["categoria"])
    res["por_distancia_balon"] = {r.categoria: round(r.fraccion_detectada, 4)
                                  for r in dist.itertuples()}
    rango = fraccion(c[c["dimension"] == "rango_cercania"], ["categoria"])
    res["por_rango_cercania"] = {r.categoria: round(r.fraccion_detectada, 4)
                                 for r in rango.itertuples()}
    with open(SALIDA / "deteccion_resumen.json", "w") as f:
        json.dump(res, f, indent=2, ensure_ascii=False)
    part.to_csv(PARTIDOS, index=False)
    return res


def main(argv: list[str]) -> None:
    if argv[1] == "contar":
        ids = [int(a) for a in argv[2:]] or ids_partidos()
        contar(ids)
    elif argv[1] == "resumir":
        print(json.dumps(resumir(), indent=2, ensure_ascii=False))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
