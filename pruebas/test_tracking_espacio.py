"""Pruebas de los modelos de la pregunta B con datos simulados. No necesitan datos."""
import numpy as np
import pandas as pd
import pytest

from tracking.espacio import (bootstrap_partidos, disenio, efecto_lineal, efecto_logistico,
                              logistica)


def test_logistica_recupera_coeficientes():
    rng = np.random.default_rng(1)
    n = 20000
    x = rng.normal(size=n)
    X = np.column_stack([np.ones(n), x])
    p = 1 / (1 + np.exp(-(-1.0 + 0.8 * x)))
    y = (rng.random(n) < p).astype(float)
    b = logistica(X, y)
    assert b[0] == pytest.approx(-1.0, abs=0.06) and b[1] == pytest.approx(0.8, abs=0.06)


def test_logistica_con_categoria_vacia_no_diverge():
    X = np.column_stack([np.ones(100), np.zeros(100)])
    y = (np.arange(100) % 2).astype(float)
    b = logistica(X, y)
    assert np.all(np.isfinite(b)) and abs(b[1]) < 1e-3


def test_disenio_niveles_fijos():
    df = pd.DataFrame({"x": [1.0, 2.0, 3.0], "c": ["a", "b", "a"]})
    X, nombres, niveles = disenio(df, ["x"], ["c"])
    assert nombres == ["intercepto", "x", "c=b"] and X[:, 2].tolist() == [0, 1, 0]
    X2, nombres2, _ = disenio(df[df["c"] == "a"], ["x"], ["c"], niveles)
    assert nombres2 == nombres and X2.shape == (2, 3)


def _simulado(efecto, n=6000, semilla=2):
    rng = np.random.default_rng(semilla)
    zona = rng.choice(["a", "b"], n)
    ctrl = rng.uniform(0, 1, n) + 0.2 * (zona == "b")
    logit = -1 + efecto * ctrl + 0.5 * (zona == "b")
    y = rng.random(n) < 1 / (1 + np.exp(-logit))
    return pd.DataFrame({"match_id": rng.integers(0, 20, n), "zona": zona, "control": ctrl,
                         "y": y.astype(float)})


def test_efecto_logistico_signo_y_cero():
    d = _simulado(-2.0)
    assert efecto_logistico(d, "y", "control", ["zona"], 0.25, 0.75) < -0.1
    d0 = _simulado(0.0)
    assert abs(efecto_logistico(d0, "y", "control", ["zona"], 0.25, 0.75)) < 0.04


def test_efecto_lineal_recupera_diferencia():
    rng = np.random.default_rng(3)
    n = 5000
    g = rng.integers(0, 2, n).astype(float)
    z = rng.choice(["a", "b"], n)
    y = 0.3 - 0.1 * g + 0.2 * (z == "b") + rng.normal(0, 0.05, n)
    d = pd.DataFrame({"g": g, "z": z, "y": y})
    assert efecto_lineal(d, "y", "g", ["z"]) == pytest.approx(-0.1, abs=0.01)


def test_bootstrap_por_partidos_cubre_la_media():
    rng = np.random.default_rng(4)
    # Efecto de partido fuerte: el intervalo debe ser más ancho que el de acciones sueltas.
    m = np.repeat(np.arange(20), 200)
    v = rng.normal(0, 1, 20)[m] + rng.normal(0, 0.1, len(m))
    d = pd.DataFrame({"match_id": m, "v": v})
    est, lo, hi = bootstrap_partidos(d, lambda x: x["v"].mean(), n=300)
    assert lo < est < hi
    ingenuo = 1.96 * d["v"].std() / np.sqrt(len(d))
    assert (hi - lo) / 2 > 3 * ingenuo
    # Misma semilla, mismo intervalo.
    assert bootstrap_partidos(d, lambda x: x["v"].mean(), n=300) == (est, lo, hi)
