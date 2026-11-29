"""Pruebas de las velocidades con trayectorias sintéticas. No necesitan datos."""
import numpy as np
import pandas as pd
import pytest

from tracking.datos import Partido
from tracking.velocidades import (VMAX, rapidez, resumen_partido, tramos, velocidad_cruda,
                                  velocidad_suavizada)


def _partido(xy, detectado=None, periodo=None, n_jugadores=None):
    n, j, _ = xy.shape
    periodo = np.ones(n, np.int8) if periodo is None else np.asarray(periodo, np.int8)
    if n_jugadores is None:
        n_jugadores = (~np.isnan(xy[..., 0])).sum(1) * 0 + 22
    cuadros = pd.DataFrame({"frame": np.arange(n), "periodo": periodo,
                            "n_jugadores": np.asarray(n_jugadores, np.int16),
                            "balon_x": 0.0, "balon_y": 0.0, "balon_z": 0.0,
                            "balon_detectado": pd.array([True] * n, dtype="boolean")})
    jug = pd.DataFrame({"player_id": np.arange(j), "equipo": "local", "es_portero": False,
                        "grupo_posicion": "Midfield"})
    det = np.ones((n, j), bool) if detectado is None else detectado
    return Partido(1, {}, jug, cuadros, xy.astype(np.float32), det)


def test_tramos():
    assert tramos(np.array([1, 1, 0, 1, 0, 0, 1, 1, 1], bool)) == [(0, 2), (3, 4), (6, 9)]
    assert tramos(np.zeros(3, bool)) == []


def test_velocidad_constante_exacta():
    t = np.arange(30) / 10
    xy = np.stack([3 * t, -2 * t], axis=1)[:, None, :]
    v = velocidad_suavizada(_partido(xy))
    np.testing.assert_allclose(v[:, 0], np.tile([3.0, -2.0], (30, 1)), atol=1e-4)
    vc = velocidad_cruda(_partido(xy))
    assert np.isnan(vc[0, 0]).all()
    np.testing.assert_allclose(vc[1:, 0], np.tile([3.0, -2.0], (29, 1)), atol=1e-4)


def test_tramo_corto_sin_velocidad_y_corte_de_transmision():
    t = np.arange(20) / 10
    xy = np.stack([t, t], axis=1)[:, None, :].copy()
    n_jug = np.full(20, 22)
    n_jug[5] = 0          # cuadro sin jugadores: corte de la transmisión
    xy[5] = np.nan
    v = velocidad_suavizada(_partido(xy, n_jugadores=n_jug))
    assert np.isnan(v[:5]).all()           # tramo de 5 cuadros, menor que la ventana
    assert np.isfinite(v[6:]).all()


def test_corte_de_periodo_parte_el_tramo():
    t = np.arange(20) / 10
    xy = np.stack([t, t], axis=1)[:, None, :]
    per = np.array([1] * 10 + [2] * 10)
    vc = velocidad_cruda(_partido(xy, periodo=per))
    assert np.isnan(vc[10]).all() and np.isfinite(vc[11]).all()


def test_salto_imposible_se_marca():
    xy = np.zeros((30, 1, 2))
    xy[15:, 0, 0] = 6.0   # salto de 6 m en un cuadro: 60 m/s
    p = _partido(xy)
    assert rapidez(velocidad_cruda(p))[15, 0] == pytest.approx(60.0, rel=1e-5)
    sin_filtro = rapidez(velocidad_suavizada(p, vmax=None))
    assert np.nanmax(sin_filtro) > VMAX
    con_filtro = rapidez(velocidad_suavizada(p))
    assert np.isnan(con_filtro[15, 0]) and np.nanmax(con_filtro) <= VMAX
    r, _ = resumen_partido(p)
    assert r["n_cruda_imposible"] == 1
    assert r["n_suavizada_imposible"] == int((sin_filtro > VMAX).sum())
