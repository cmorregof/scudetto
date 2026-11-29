"""Pruebas del modelo de Dixon y Coles."""
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.optimize import check_grad

from simulador.datos import Partido, como_dataframe, leer_todo
from simulador.dixon_coles import (DixonColes, matriz_de_marcadores, menos_log_verosimilitud,
                                   resultado_desde_marcadores, tau)

RAIZ = Path(__file__).resolve().parent.parent / "datos" / "openfootball_italy"


def test_tau_solo_toca_marcadores_bajos():
    assert tau(2, 0, 1.5, 1.0, 0.1) == 1
    assert tau(0, 0, 1.5, 1.0, 0.1) == pytest.approx(1 - 1.5 * 1.0 * 0.1)
    assert tau(1, 1, 1.5, 1.0, 0.1) == pytest.approx(0.9)


def test_matriz_suma_uno_y_rho_cero_es_poisson():
    m = matriz_de_marcadores(1.6, 1.1, 0.0)
    assert m.sum() == pytest.approx(1)
    p = resultado_desde_marcadores(m)
    assert p.sum() == pytest.approx(1) and p[0] > p[2]
    # Con ρ negativo hay más 0-0 y 1-1, y menos 1-0 y 0-1, que con ρ = 0.
    r = matriz_de_marcadores(1.6, 1.1, -0.1)
    assert r[0, 0] > m[0, 0] and r[1, 1] > m[1, 1]
    assert r[1, 0] < m[1, 0] and r[0, 1] < m[0, 1]


def test_gradiente_analitico():
    rng = np.random.default_rng(0)
    n, m = 6, 200
    h = rng.integers(0, n, m)
    a = (h + rng.integers(1, n, m)) % n
    x, y, w = rng.poisson(1.4, m), rng.poisson(1.1, m), rng.random(m)
    theta = np.concatenate([rng.normal(0, 0.3, 2 * n), [0.2, -0.08]])
    f = lambda t: menos_log_verosimilitud(t, h, a, x, y, w, n, 0.7)[0]
    g = lambda t: menos_log_verosimilitud(t, h, a, x, y, w, n, 0.7)[1]
    assert check_grad(f, g, theta) < 1e-4


def _liga_simulada(semilla=1, vueltas=6):
    """Una liga de 8 equipos con parámetros conocidos."""
    rng = np.random.default_rng(semilla)
    equipos = [f"E{i}" for i in range(8)]
    ataque = np.linspace(-0.4, 0.4, 8)
    defensa = -ataque * 0.8
    partidos, dia = [], date(2030, 8, 1)
    for _ in range(vueltas):
        for i in range(8):
            for j in range(8):
                if i != j:
                    lam = np.exp(0.25 + ataque[i] + defensa[j])
                    mu = np.exp(ataque[j] + defensa[i])
                    partidos.append(Partido("2030-31", 1, dia, equipos[i], equipos[j],
                                            int(rng.poisson(lam)), int(rng.poisson(mu))))
                    dia += timedelta(days=1)
    return como_dataframe({"2030-31": partidos}), ataque, defensa


def test_recupera_parametros_de_una_liga_simulada():
    df, ataque, defensa = _liga_simulada()
    m = DixonColes(xi=0.0, penalizacion=0.0, ventana=10_000).ajustar(df)
    assert np.corrcoef(m.ataque, ataque)[0, 1] > 0.9
    assert np.corrcoef(m.defensa, defensa)[0, 1] > 0.9
    assert m.local == pytest.approx(0.25, abs=0.1)


def test_despacho_no_entra_al_ajuste():
    df, _, _ = _liga_simulada(vueltas=2)
    con = df.copy()
    extra = con.iloc[[0]].copy()
    extra["gl"], extra["gv"], extra["despacho"] = 3, 0, True
    con = pd.concat([con, extra], ignore_index=True)
    a = DixonColes(xi=0.0, ventana=10_000).ajustar(df, corte=pd.Timestamp("2031-01-01"))
    b = DixonColes(xi=0.0, ventana=10_000).ajustar(con, corte=pd.Timestamp("2031-01-01"))
    assert np.allclose(a.ataque, b.ataque) and np.allclose(a.defensa, b.defensa)


def test_la_ponderacion_da_mas_peso_a_lo_reciente():
    m = DixonColes(xi=0.01)
    fechas = pd.Series(pd.to_datetime(["2030-01-01", "2030-06-01"]))
    w = m.pesos(fechas, pd.Timestamp("2030-07-01"))
    assert w[1] > w[0] and w[1] == pytest.approx(np.exp(-0.3))


@pytest.fixture(scope="module")
def df():
    if not RAIZ.exists():
        pytest.skip("faltan los datos")
    return como_dataframe(leer_todo(RAIZ))


def test_ajuste_real_razonable(df):
    m = DixonColes().ajustar(df[df.temporada < "2023-24"])
    assert 0.05 < m.local < 0.4         # ventaja de local positiva y moderada
    assert -0.25 < m.rho < 0.1
    p = m.probabilidades(df[df.temporada == "2023-24"])
    assert np.allclose(p.sum(1), 1)


def test_ascendido_recibe_la_media_de_los_descendidos(df):
    m = DixonColes().ajustar(df[df.temporada < "2024-25"])
    # Como 1907 ascendió para 2024/25.
    assert m.parametros("Como 1907", "2024-25") == pytest.approx(m._descendidos_actual)
    # Inter jugó la temporada anterior: usa sus propios parámetros.
    i = m.equipos.index("FC Internazionale Milano")
    assert m.parametros("FC Internazionale Milano", "2024-25") == pytest.approx(
        (m.ataque[i], m.defensa[i]))


def test_gradiente_con_covariables_de_la_ventaja_de_local():
    rng = np.random.default_rng(3)
    n, m = 6, 200
    h = rng.integers(0, n, m)
    a = (h + rng.integers(1, n, m)) % n
    x, y, w = rng.poisson(1.4, m), rng.poisson(1.1, m), rng.random(m)
    z = np.column_stack([rng.uniform(-3, 0, m), rng.random(m) < 0.2]).astype(float)
    theta = np.concatenate([rng.normal(0, 0.3, 2 * n), [0.2, -0.08, 0.05, -0.1]])
    f = lambda t: menos_log_verosimilitud(t, h, a, x, y, w, n, 0.7, z)[0]
    g = lambda t: menos_log_verosimilitud(t, h, a, x, y, w, n, 0.7, z)[1]
    assert check_grad(f, g, theta) < 1e-4


def test_marca_de_partidos_sin_publico(df):
    from simulador.dixon_coles import sin_publico
    marca = sin_publico(df)
    t = df[marca].groupby("temporada").size()
    assert set(t.index) == {"2019-20", "2020-21"} and t["2019-20"] == 124 and t["2020-21"] == 380


def test_ventaja_variable_ajusta_y_pronostica(df):
    hist = df[df.temporada < "2024-25"]
    m = DixonColes(tendencia=True, sin_publico=True, ventana=1825).ajustar(hist)
    assert len(m.beta) == 2
    p = m.probabilidades(df[df.temporada == "2024-25"].head(20))
    assert np.allclose(p.sum(1), 1)
