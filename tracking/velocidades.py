"""Velocidades de los jugadores a partir de las posiciones, con suavizado.

El tracking trae solo posiciones, a 10 cuadros por segundo. La velocidad se deriva con
un filtro de Savitzky y Golay: ajusta un polinomio de grado 2 a una ventana de 7
cuadros (0,7 s) alrededor de cada cuadro y toma la derivada del polinomio. La ventana
y el grado son los que usa LaurieOnTracking (ventana 7, grado 1); para la primera
derivada con ventana simétrica los grados 1 y 2 dan los mismos coeficientes.

El filtro se aplica por tramos. Un tramo es una racha de cuadros seguidos del mismo
periodo en que el jugador tiene posición. Los cortes de la transmisión (cuadros sin
jugadores) parten los tramos, porque la posición antes y después del corte no es una
trayectoria continua. Los tramos de menos de 7 cuadros quedan sin velocidad.

Una velocidad es físicamente imposible si pasa de 12 m/s, unos 43 km/h. Es el umbral
de LaurieOnTracking. Queda por encima de las velocidades punta que se suelen reportar
para futbolistas, aunque esa comparación está por confirmar con una fuente, porque en
este trabajo no se consultó ninguna fuera de los datos. El resumen guarda además el
percentil 99,9 de la rapidez entre cuadros detectados, que es la referencia que sale
del propio dato. Las velocidades por encima del umbral se marcan como faltantes (NaN),
igual que hace LaurieOnTracking, y el control del campo trata a ese jugador como
quieto en ese cuadro.

Uso (pasada sobre varios partidos, con el candado del carril):
    python -m tracking.velocidades contar [ID ...]
    python -m tracking.velocidades resumir
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import savgol_filter

from tracking.datos import FPS, Partido, cargar_partido, en_juego, ids_partidos

VENTANA = 7       # cuadros
GRADO = 2
VMAX = 12.0       # m/s, por encima es físicamente imposible
SALIDA = Path(__file__).resolve().parent.parent / "resultados" / "tracking"
RESUMEN = SALIDA / "velocidades_partidos.csv"
HISTOGRAMA = SALIDA / "velocidades_histograma.csv"
BORDES_HIST = np.arange(0, 30.01, 0.5)


def tramos(valido: np.ndarray) -> list[tuple[int, int]]:
    """Rachas [a, b) de valores verdaderos seguidos."""
    v = np.concatenate([[False], valido, [False]]).astype(np.int8)
    d = np.diff(v)
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


def _validos(p: Partido) -> np.ndarray:
    """(cuadros, jugadores): posición presente en un cuadro en juego.

    Las rachas también se cortan en el cambio de periodo.
    """
    return p.presente & en_juego(p)[:, None]


def _cortes_periodo(p: Partido) -> np.ndarray:
    per = p.cuadros["periodo"].to_numpy()
    return np.concatenate([[False], per[1:] != per[:-1]])


def velocidad_cruda(p: Partido) -> np.ndarray:
    """(cuadros, jugadores, 2): diferencia hacia atrás entre cuadros seguidos, en m/s.

    Vale NaN en el primer cuadro de cada tramo.
    """
    val = _validos(p)
    corte = _cortes_periodo(p)
    v = np.full(p.xy.shape, np.nan, dtype=np.float32)
    seguido = val[1:] & val[:-1] & ~corte[1:, None]
    d = (p.xy[1:] - p.xy[:-1]) * FPS
    v[1:][seguido] = d[seguido]
    return v


def velocidad_suavizada(p: Partido, ventana: int = VENTANA, grado: int = GRADO,
                        vmax: float | None = VMAX) -> np.ndarray:
    """(cuadros, jugadores, 2) en m/s, derivada de Savitzky y Golay por tramos.

    Con `vmax`, las velocidades de módulo mayor quedan en NaN.
    """
    val = _validos(p)
    corte = _cortes_periodo(p)
    v = np.full(p.xy.shape, np.nan, dtype=np.float32)
    for j in range(p.xy.shape[1]):
        ok = val[:, j].copy()
        for a, b in tramos(ok):
            # Partir también en los cambios de periodo dentro de la racha.
            bordes = [a] + [int(k) for k in np.flatnonzero(corte[a + 1:b]) + a + 1] + [b]
            for a2, b2 in zip(bordes[:-1], bordes[1:]):
                if b2 - a2 >= ventana:
                    v[a2:b2, j] = savgol_filter(p.xy[a2:b2, j].astype(np.float64), ventana,
                                                grado, deriv=1, delta=1 / FPS, axis=0)
    if vmax is not None:
        rapido = np.hypot(v[..., 0], v[..., 1]) > vmax
        v[rapido] = np.nan
    return v


def rapidez(v: np.ndarray) -> np.ndarray:
    return np.hypot(v[..., 0], v[..., 1])


def resumen_partido(p: Partido) -> tuple[dict, pd.DataFrame]:
    """Cuántas velocidades salen imposibles, crudas y suavizadas, según la detección."""
    det = p.detectado
    s_cruda = rapidez(velocidad_cruda(p))
    s_suave = rapidez(velocidad_suavizada(p, vmax=None))
    # Una velocidad cruda une dos cuadros. Se clasifica por la detección de ambos.
    det_ant = np.zeros_like(det)
    det_ant[1:] = det[:-1]
    estado = np.where(det & det_ant, "ambos_detectados",
                      np.where(~det & ~det_ant, "ambos_extrapolados", "cambia_estado"))
    r = {"match_id": p.match_id}
    for nombre, s in (("cruda", s_cruda), ("suavizada", s_suave)):
        ok = np.isfinite(s)
        r[f"n_{nombre}"] = int(ok.sum())
        r[f"n_{nombre}_imposible"] = int((s[ok] > VMAX).sum())
        r[f"max_{nombre}"] = float(np.nanmax(s))
        r[f"p999_{nombre}"] = float(np.nanpercentile(s, 99.9))
        for e in ("ambos_detectados", "ambos_extrapolados", "cambia_estado"):
            m = ok & (estado == e)
            r[f"n_{nombre}_{e}"] = int(m.sum())
            r[f"n_{nombre}_{e}_imposible"] = int((s[m] > VMAX).sum())
    # Velocidad suavizada en posiciones detectadas y extrapoladas.
    for nombre, m in (("detectada", det), ("extrapolada", ~det)):
        ok = np.isfinite(s_suave) & m
        r[f"n_suavizada_pos_{nombre}"] = int(ok.sum())
        r[f"n_suavizada_pos_{nombre}_imposible"] = int((s_suave[ok] > VMAX).sum())
        r[f"mediana_suavizada_pos_{nombre}"] = float(np.median(s_suave[ok])) if ok.any() else np.nan
    r["n_posiciones_validas"] = int(_validos(p).sum())
    filas = []
    for nombre, s in (("cruda", s_cruda), ("suavizada", s_suave)):
        for e, m in (("detectada", det), ("extrapolada", ~det)):
            x = s[np.isfinite(s) & m]
            h = np.histogram(np.minimum(x, BORDES_HIST[-1] - 1e-6), BORDES_HIST)[0]
            filas.append(pd.DataFrame({"match_id": p.match_id, "tipo": nombre, "posicion": e,
                                       "desde": BORDES_HIST[:-1], "n": h}))
    return r, pd.concat(filas)


def _reemplazar(ruta: Path, nuevo: pd.DataFrame, ids: list[int]) -> None:
    if ruta.exists():
        viejo = pd.read_csv(ruta)
        nuevo = pd.concat([viejo[~viejo["match_id"].isin(ids)], nuevo], ignore_index=True)
    nuevo.to_csv(ruta, index=False)


def contar(ids: list[int]) -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    res, hist = [], []
    for mid in ids:
        p = cargar_partido(mid, eventos=False)
        r, h = resumen_partido(p)
        res.append(r)
        hist.append(h)
        print(f"{mid}: {r['n_cruda_imposible']} crudas y {r['n_suavizada_imposible']} "
              f"suavizadas por encima de {VMAX} m/s", flush=True)
    _reemplazar(RESUMEN, pd.DataFrame(res), ids)
    _reemplazar(HISTOGRAMA, pd.concat(hist), ids)


def resumir() -> dict:
    t = pd.read_csv(RESUMEN)
    s = t.drop(columns="match_id").sum()
    out = {"partidos": int(len(t)), "umbral_m_s": VMAX, "ventana_cuadros": VENTANA,
           "grado": GRADO}
    for nombre in ("cruda", "suavizada"):
        out[f"{nombre}_n"] = int(s[f"n_{nombre}"])
        out[f"{nombre}_imposibles"] = int(s[f"n_{nombre}_imposible"])
        out[f"{nombre}_fraccion_imposible"] = float(s[f"n_{nombre}_imposible"] / s[f"n_{nombre}"])
        out[f"{nombre}_max_m_s"] = float(t[f"max_{nombre}"].max())
        for e in ("ambos_detectados", "ambos_extrapolados", "cambia_estado"):
            n, k = s[f"n_{nombre}_{e}"], s[f"n_{nombre}_{e}_imposible"]
            out[f"{nombre}_{e}_n"] = int(n)
            out[f"{nombre}_{e}_imposibles"] = int(k)
            out[f"{nombre}_{e}_fraccion_imposible"] = float(k / n) if n else None
    for e in ("detectada", "extrapolada"):
        n, k = s[f"n_suavizada_pos_{e}"], s[f"n_suavizada_pos_{e}_imposible"]
        out[f"suavizada_pos_{e}_n"] = int(n)
        out[f"suavizada_pos_{e}_imposibles"] = int(k)
        out[f"suavizada_pos_{e}_fraccion_imposible"] = float(k / n)
    out["posiciones_validas"] = int(s["n_posiciones_validas"])
    out["fraccion_posiciones_sin_velocidad_tras_filtro"] = float(
        1 - (s["n_suavizada"] - s["n_suavizada_imposible"]) / s["n_posiciones_validas"])
    with open(SALIDA / "velocidades_resumen.json", "w") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    return out


def main(argv: list[str]) -> None:
    if argv[1] == "contar":
        contar([int(a) for a in argv[2:]] or ids_partidos())
    elif argv[1] == "resumir":
        print(json.dumps(resumir(), indent=2, ensure_ascii=False))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
