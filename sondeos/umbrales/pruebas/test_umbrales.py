"""Pruebas del sondeo 4. Las que necesitan los datos se saltan si no están."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))

import bandas as B  # noqa: E402
import medir as M  # noqa: E402

con_datos = pytest.mark.skipif(not (B.DATOS / "2013-14").exists(), reason="faltan los datos")


@pytest.fixture(scope="module")
def df():
    return B.cargar()


@con_datos
def test_la_historia_no_trae_partidos_de_la_temporada(df):
    for t in ["2015-16", "2020-21", "2025-26"]:
        historia, inicio = B.historia_previa(df, t)
        assert (historia.temporada < t).all()
        assert (historia.fecha < inicio).all()
        assert historia.fecha.max() < df[df.temporada == t].fecha.min()
        assert t not in set(historia.temporada)


@con_datos
def test_la_banda_no_cambia_si_cambian_los_marcadores_de_la_temporada(df):
    """Se cambian todos los marcadores de 2017/18 y de las temporadas siguientes. Las
    simulaciones de 2017/18 deben salir idénticas."""
    t = "2017-18"
    _, a = B.simular_temporada(df, t, n_replicas=3, sims=5)
    otro = df.copy()
    rng = np.random.default_rng(0)
    cambia = (otro.temporada >= t).to_numpy()
    otro.loc[cambia, "gl"] = rng.integers(0, 6, cambia.sum())
    otro.loc[cambia, "gv"] = rng.integers(0, 6, cambia.sum())
    _, b = B.simular_temporada(otro, t, n_replicas=3, sims=5)
    assert np.array_equal(a, b)


@con_datos
def test_un_marcador_anterior_si_cambia_la_banda(df):
    """Control de la prueba anterior: la simulación sí depende de la historia."""
    t = "2017-18"
    _, a = B.simular_temporada(df, t, n_replicas=3, sims=5)
    otro = df.copy()
    antes = (otro.temporada == "2016-17").to_numpy()
    otro.loc[antes, "gl"] = 0
    otro.loc[antes, "gv"] = 3
    _, b = B.simular_temporada(otro, t, n_replicas=3, sims=5)
    assert not np.array_equal(a, b)


def _temporadas_sinteticas(n, rng, equipos=6, jornadas=38):
    """Puntos acumulados de equipos con probabilidades fijas de ganar y empatar."""
    p_gana = np.linspace(0.2, 0.6, equipos)
    u = rng.random((n, equipos, jornadas))
    puntos = np.where(u < p_gana[None, :, None], 3, np.where(u < p_gana[None, :, None] + 0.25, 1, 0))
    return np.cumsum(puntos, axis=2)


def test_la_banda_contiene_la_fraccion_nominal_en_datos_simulados():
    rng = np.random.default_rng(1)
    para_banda, nuevas = _temporadas_sinteticas(10_000, rng), _temporadas_sinteticas(10_000, rng)
    for banda in (B.BANDA_PRINCIPAL, B.BANDA_ALTERNATIVA):
        inf, sup = B.limites(para_banda, banda)
        nominal = banda[1] - banda[0]
        dentro = ((nuevas >= inf) & (nuevas <= sup)).mean(axis=0)
        esperado = ((para_banda >= inf) & (para_banda <= sup)).mean(axis=0)
        assert (esperado >= nominal).all()                # por construcción
        assert (dentro >= nominal - 0.015).all()          # en datos nuevos, salvo el azar
        assert np.abs(dentro - esperado).max() < 0.015
        assert ((nuevas < inf).mean(axis=0) <= banda[0] + 0.01).all()


def test_limites_en_un_caso_a_mano():
    acum = np.arange(100).reshape(100, 1, 1)
    inf, sup = B.limites(acum, (0.05, 0.95))
    assert inf[0, 0] == 5 and sup[0, 0] == 94   # 5 valores por debajo y 5 por encima


def test_acumular_cuenta_cada_partido_en_su_jornada():
    cal = pd.DataFrame({"jornada": [1, 2], "local": ["A", "B"], "visitante": ["B", "A"]})
    pl, pv = np.array([[3, 1]]), np.array([[0, 1]])
    acum = B.acumular(["A", "B"], cal, pl, pv)
    assert acum[0, 0, :3].tolist() == [3, 4, 4] and acum[0, 1, :3].tolist() == [0, 1, 1]


def test_primera_alarma():
    d = np.zeros(38, dtype=bool)
    assert M.primera_alarma(d) == 0
    d[[5, 6, 7]] = True                      # jornadas 6, 7 y 8
    assert M.primera_alarma(d) == 8
    d[:] = False
    d[[3, 4, 5, 6]] = True                   # jornadas 4 a 7: solo cuentan la 6 y la 7
    assert M.primera_alarma(d) == 0
    d[:] = False
    d[[9, 10, 12, 13]] = True                # nunca tres seguidas
    assert M.primera_alarma(d) == 0
    d[:] = False
    d[[28, 29, 30]] = True                   # la tercera lectura es la jornada 31
    assert M.primera_alarma(d) == 0
    d[[27]] = True                           # jornadas 28, 29 y 30
    assert M.primera_alarma(d) == 30
    lote = np.zeros((2, 38), dtype=bool)
    lote[1, 10:20] = True
    assert M.primera_alarma(lote).tolist() == [0, 13]


def test_detector():
    d = M.detector(np.array([8, 0, 12, 0]), np.array([True, True, False, False]))
    assert d["alarmas"] == 2 and d["falsas"] == 1 and d["tasa_falsas"] == 0.5
    assert d["sensibilidad"] == 0.5 and d["f1"] == 0.5


def test_umbral_ingenuo():
    u = M.umbral_ingenuo(np.array([76.0]))
    assert u[0, -1] == 70 and u[0, 18] == pytest.approx(32)
