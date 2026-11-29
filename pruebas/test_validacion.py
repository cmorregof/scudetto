"""Pruebas de la validación hacia adelante."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from simulador import validacion as v

RAIZ = Path(__file__).resolve().parent.parent / "datos" / "openfootball_italy"


def test_rps_valores_conocidos():
    y = np.array([0, 1, 2])
    perfecto = np.eye(3)[y]
    assert np.allclose(v.rps(perfecto, y), 0)
    uniforme = np.full((3, 3), 1 / 3)
    # Gana el local con (1/3, 1/3, 1/3): ((1/3 - 1)^2 + (2/3 - 1)^2) / 2 = 5/18.
    assert v.rps(uniforme, y)[0] == pytest.approx(5 / 18)
    # El RPS castiga más fallar por dos categorías que por una.
    assert v.rps(np.array([[0, 0, 1.0]]), np.array([0]))[0] > v.rps(np.array([[0, 1.0, 0]]), np.array([0]))[0]


def test_log_verosimilitud():
    p = np.array([[0.5, 0.3, 0.2]])
    assert v.log_verosimilitud(p, np.array([1]))[0] == pytest.approx(np.log(0.3))


def test_calibracion_cuenta_todos_los_pronosticos():
    rng = np.random.default_rng(0)
    p = rng.dirichlet([2, 2, 2], size=500)
    y = np.array([rng.choice(3, p=fila) for fila in p])
    cal = v.calibracion(p, y)
    assert cal.n.sum() == 1500
    # Con resultados sacados de las mismas probabilidades, la curva sigue la diagonal.
    grandes = cal[cal.n > 100]
    assert np.allclose(grandes.probabilidad_pronosticada, grandes.frecuencia_observada, atol=0.08)


def test_bootstrap_reproducible_y_contiene_la_media():
    rng = np.random.default_rng(1)
    d, j = rng.normal(0.01, 0.05, 380), np.repeat(np.arange(38), 10)
    a, b = v.bootstrap_por_jornada(d, j), v.bootstrap_por_jornada(d, j)
    assert a == b and a[1] < a[0] < a[2]


class _Espia:
    """Modelo que registra qué historia vio y pronostica uniforme."""
    vistos: list = []

    def ajustar(self, historia, corte=None):
        _Espia.vistos.append((historia.fecha.max(), corte))
        return self

    def probabilidades(self, partidos):
        return np.full((len(partidos), 3), 1 / 3)


@pytest.fixture(scope="module")
def df():
    if not RAIZ.exists():
        pytest.skip("faltan los datos")
    return v.cargar()


def test_cada_jornada_ve_solo_el_pasado(df):
    _Espia.vistos = []
    pron = v.pronosticos_hacia_adelante(df, "2022-23", _Espia)
    assert len(pron) == 380 and len(_Espia.vistos) == 38
    assert all(ultimo < corte for ultimo, corte in _Espia.vistos)
    for (j, grupo) in pron.groupby("jornada"):
        corte = _Espia.vistos[j - 1][1]
        assert (grupo.fecha >= corte).all()


def test_comparar_da_cero_contra_si_mismo(df):
    pron = v.pronosticos_hacia_adelante(df, "2022-23", v.CONSTRUCTORES["frecuencias"],
                                         jornadas=[1, 2, 3])
    tabla = v.comparar({"frecuencias": pron, "copia": pron.copy()}, referencias=["frecuencias"])
    fila = tabla.iloc[0]
    assert fila.dif_rps == 0 and fila.dif_rps_inf == 0 and fila.dif_rps_sup == 0


def test_promedio_es_la_media_de_las_probabilidades():
    idx = pd.Index([3, 7])
    base = pd.DataFrame({"jornada": [1, 1], "resultado": [0, 2]}, index=idx)
    a = base.assign(p_local=[0.5, 0.2], p_empate=[0.3, 0.3], p_visitante=[0.2, 0.5])
    b = base.assign(p_local=[0.7, 0.4], p_empate=[0.2, 0.3], p_visitante=[0.1, 0.3])
    p = v.promedio({"x": a, "y": b.iloc[::-1]}, modelos=["x", "y"])
    assert np.allclose(p.p_local, [0.6, 0.3]) and np.allclose(p[["p_local", "p_empate", "p_visitante"]].sum(1), 1)
