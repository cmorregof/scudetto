"""Caminata aleatoria con deriva y ruido de observación, estimada por momentos.

Por rasgo k:  y = x + e,  x(t+1) = x(t) + delta_k + eta.
Con mitades h de cada temporada (ruido sigma2_h por mitad):
  E[(h_A - h_B)^2]              = 2 sigma2_h
  E[(h(t+1) - h(t) - delta)^2]  = sigma2_eta + 2 sigma2_h
El ruido de una temporada completa es sigma2_e = sigma2_h / 2.
Todo se suma sobre rasgos. R = sigma2_eta / sigma2_e. Solo ruido: R = 0.
"""
from __future__ import annotations

import numpy as np


def estimar(a0, b0, a1, b1) -> dict:
    """a0, b0: mitades de la temporada t; a1, b1: mitades de t+1. Matrices pares x rasgos."""
    a0, b0, a1, b1 = (np.asarray(m, float) for m in (a0, b0, a1, b1))
    delta = ((a1 + b1) / 2 - (a0 + b0) / 2).mean(axis=0)
    cruces = [((u - v - delta) ** 2).sum(axis=1) for u in (a1, b1) for v in (a0, b0)]
    entre = np.mean(cruces, axis=0)                      # por par
    dentro = (((a0 - b0) ** 2).sum(axis=1) + ((a1 - b1) ** 2).sum(axis=1)) / 2
    # delta se estima con los mismos n pares. Eso resta Var(diferencia de temporada
    # completa)/n a la media de `entre`. Se devuelve aquí.
    n = len(entre)
    m_entre = (entre.mean() - dentro.mean() / (2 * n)) / (1 - 1 / n)
    s2_eta = float(m_entre - dentro.mean())
    s2_e = float(dentro.mean() / 4)
    return {
        "sigma2_eta": s2_eta,
        "sigma2_e": s2_e,
        "R": s2_eta / s2_e,
        "fraccion_real": s2_eta / (s2_eta + 2 * s2_e),
        "n_pares": int(len(entre)),
    }


def bootstrap(a0, b0, a1, b1, jugadores, n=2000, semilla=20261129) -> dict:
    """Intervalo percentil del 95 % remuestreando jugadores con sus pares."""
    jugadores = np.asarray(jugadores)
    a0, b0, a1, b1 = (np.asarray(m, float) for m in (a0, b0, a1, b1))
    unicos = np.unique(jugadores)
    filas = {j: np.flatnonzero(jugadores == j) for j in unicos}
    rng = np.random.default_rng(semilla)
    out = {"R": [], "fraccion_real": [], "sigma2_eta": []}
    for _ in range(n):
        idx = np.concatenate([filas[j] for j in rng.choice(unicos, len(unicos))])
        e = estimar(a0[idx], b0[idx], a1[idx], b1[idx])
        for k in out:
            out[k].append(e[k])
    res = estimar(a0, b0, a1, b1)
    res["n_jugadores"] = int(len(unicos))
    for k, v in out.items():
        lo, hi = np.percentile(v, [2.5, 97.5])
        res[f"{k}_ic95"] = [float(lo), float(hi)]
    res["prop_remuestreos_R_no_positiva"] = float(np.mean(np.array(out["R"]) <= 0))
    return res
