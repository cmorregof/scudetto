"""El estimador recupera R en datos simulados, y da cerca de 0 bajo solo ruido."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modelo import bootstrap, estimar  # noqa: E402


def simular(s2_eta, s2_h=0.5, n=4000, k=20, semilla=1):
    rng = np.random.default_rng(semilla)
    x0 = rng.normal(size=(n, k))
    x1 = x0 + 0.3 + rng.normal(scale=np.sqrt(s2_eta), size=(n, k))
    r = lambda: rng.normal(scale=np.sqrt(s2_h), size=(n, k))
    return x0 + r(), x0 + r(), x1 + r(), x1 + r()


def test_solo_ruido_da_cero():
    assert estimar(*simular(0.0))["R"] == pytest.approx(0.0, abs=0.08)


def test_recupera_la_razon():
    e = estimar(*simular(0.5))          # sigma2_e = 0.25 por rasgo -> R = 2
    assert e["R"] == pytest.approx(2.0, rel=0.05)
    assert e["fraccion_real"] == pytest.approx(0.5, rel=0.05)


def test_bootstrap_cubre_el_cero_bajo_solo_ruido():
    cubre = 0
    for semilla in range(30):
        m = simular(0.0, n=120, semilla=semilla)
        b = bootstrap(*m, jugadores=np.arange(120) // 3, n=200)
        cubre += b["R_ic95"][0] < 0 < b["R_ic95"][1]
    assert cubre >= 25
