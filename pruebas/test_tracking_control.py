"""Pruebas del control del campo con casos de respuesta conocida. No necesitan datos."""
import numpy as np
import pytest

from tracking.control import (POR_OMISION, Parametros, control_del_campo, control_en_punto,
                              rejilla, tiempo_de_llegada)

CERO = np.zeros((1, 2))


def _dos(pos_a, pos_d, vel_a=(0, 0), vel_d=(0, 0), **kw):
    return dict(pos_att=np.array([pos_a], float), vel_att=np.array([vel_a], float),
                pos_def=np.array([pos_d], float), vel_def=np.array([vel_d], float), **kw)


def test_tiempo_de_llegada_quieto_y_corriendo():
    tau = tiempo_de_llegada(np.array([[0.0, 0.0]]), CERO, np.array([[10.0, 0.0]]))
    assert tau[0, 0] == pytest.approx(0.7 + 10 / 5)
    # Corriendo a 5 m/s hacia el punto, durante la reacción avanza 3,5 m.
    tau = tiempo_de_llegada(np.array([[0.0, 0.0]]), np.array([[5.0, 0.0]]), np.array([[10.0, 0.0]]))
    assert tau[0, 0] == pytest.approx(0.7 + 6.5 / 5)


def test_dos_quietos_simetricos_reparten_mitad_y_mitad():
    # Atacante y defensor a 10 m del eje y; en todo el eje y el reparto es 50 y 50.
    puntos = np.array([[0.0, y] for y in (-20, -5, 0, 5, 20)])
    a, d = control_del_campo(puntos, np.array([0.0, 0.0]), **_dos((-10, 0), (10, 0)))
    np.testing.assert_allclose(a, d, atol=1e-12)
    # La integración para cuando falta menos de tol por repartir: cada uno queda en
    # [0,5 - tol/2, 0,5].
    tol = POR_OMISION.model_converge_tol
    assert ((a >= 0.5 - tol / 2 - 1e-12) & (a <= 0.5 + 1e-12)).all()


def test_simetria_espejo():
    # Cambiar de lado a los dos jugadores intercambia el control en cada punto reflejado.
    puntos, _ = rejilla(n_x=20)
    balon = np.array([0.0, 3.0])
    a1, d1 = control_del_campo(puntos, balon, **_dos((-8, 2), (8, 2)))
    espejo = puntos * np.array([-1, 1])
    a2, d2 = control_del_campo(espejo, balon, **_dos((8, 2), (-8, 2)))
    np.testing.assert_allclose(a1, a2, atol=1e-12)
    np.testing.assert_allclose(d1, d2, atol=1e-12)
    # Cerca del atacante controla el atacante, cerca del defensor el defensor.
    cerca_a = np.argmin(np.linalg.norm(puntos - [-8, 2], axis=1))
    cerca_d = np.argmin(np.linalg.norm(puntos - [8, 2], axis=1))
    assert a1[cerca_a] > 0.9 and d1[cerca_d] > 0.9


def test_jugador_mas_rapido_gana_el_punto_medio():
    punto = np.array([[0.0, 0.0]])
    a, d = control_del_campo(punto, None, **_dos((-10, 0), (10, 0)),
                             vmax_att=np.array([6.0]), vmax_def=np.array([5.0]))
    assert a[0] > 0.5 > d[0]
    # Y gana más cuanto más rápido es.
    a2, _ = control_del_campo(punto, None, **_dos((-10, 0), (10, 0)),
                              vmax_att=np.array([7.0]), vmax_def=np.array([5.0]))
    assert a2[0] > a[0]


def test_jugador_que_ya_corre_hacia_el_punto():
    punto = np.array([[0.0, 0.0]])
    hacia, _ = control_del_campo(punto, None, **_dos((-10, 0), (10, 0), vel_a=(4, 0)))
    quieto, _ = control_del_campo(punto, None, **_dos((-10, 0), (10, 0)))
    lejos, _ = control_del_campo(punto, None, **_dos((-10, 0), (10, 0), vel_a=(-4, 0)))
    assert hacia[0] > quieto[0] > lejos[0]
    assert hacia[0] > 0.5 > lejos[0]


def test_ventaja_amplia_da_control_total():
    # El atacante está en el punto y el defensor a 40 m: atajo del modelo, 1 y 0.
    a, d = control_del_campo(np.array([[0.0, 0.0]]), np.array([0.0, 0.0]),
                             **_dos((0, 0), (40, 0)))
    assert (a[0], d[0]) == (1.0, 0.0)


def test_portero_controla_mas_rapido():
    punto = np.array([[0.0, 0.0]])
    a, d = control_del_campo(punto, None, **_dos((-10, 0), (10, 0)), portero_def=np.array([True]))
    assert d[0] > 0.5 > a[0]


def test_velocidad_faltante_es_quieto():
    punto = np.array([[3.0, 1.0]])
    a1, _ = control_del_campo(punto, None, **_dos((-10, 0), (10, 0), vel_a=(np.nan, np.nan)))
    a2, _ = control_del_campo(punto, None, **_dos((-10, 0), (10, 0)))
    assert a1[0] == a2[0]


def test_vectorizado_igual_al_bucle_por_punto():
    # Configuraciones al azar de 11 contra 11, con semilla fija.
    rng = np.random.default_rng(20261129)
    prm = Parametros()
    for _ in range(3):
        pa = rng.uniform([-50, -32], [50, 32], (11, 2))
        pd_ = rng.uniform([-50, -32], [50, 32], (11, 2))
        va = rng.normal(0, 3, (11, 2))
        vd = rng.normal(0, 3, (11, 2))
        gk = np.zeros(11, bool)
        gk[0] = True
        balon = rng.uniform([-40, -25], [40, 25])
        puntos = rng.uniform([-52, -34], [52, 34], (40, 2))
        a, d = control_del_campo(puntos, balon, pa, va, pd_, vd, prm, portero_def=gk)
        for k in range(len(puntos)):
            ea, ed = control_en_punto(puntos[k], balon, pa, va, pd_, vd, prm, portero_def=gk)
            assert a[k] == pytest.approx(ea, abs=1e-9)
            assert d[k] == pytest.approx(ed, abs=1e-9)
        assert ((a + d) > 1 - 2 * prm.model_converge_tol).all()


def test_rejilla():
    puntos, forma = rejilla(105, 68, 50)
    assert forma == (32, 50) and puntos.shape == (1600, 2)
    assert puntos[:, 0].min() > -52.5 and puntos[:, 0].max() < 52.5


def test_control_por_jugador_suma_el_del_equipo():
    rng = np.random.default_rng(7)
    pa, pd_ = rng.uniform(-30, 30, (4, 2)), rng.uniform(-30, 30, (4, 2))
    puntos, _ = rejilla(n_x=15)
    a, d, ja, jd = control_del_campo(puntos, np.zeros(2), pa, np.zeros((4, 2)), pd_,
                                     np.zeros((4, 2)), por_jugador=True)
    np.testing.assert_allclose(ja.sum(1), a, atol=1e-12)
    np.testing.assert_allclose(jd.sum(1), d, atol=1e-12)
    a2, d2 = control_del_campo(puntos, np.zeros(2), pa, np.zeros((4, 2)), pd_, np.zeros((4, 2)))
    np.testing.assert_array_equal(a, a2)
