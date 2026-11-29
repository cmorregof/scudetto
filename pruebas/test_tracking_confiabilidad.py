"""Pruebas de las medidas de la pregunta A con casos sintéticos. No necesitan datos."""
import numpy as np
import pytest

from tracking.confiabilidad import (_bin, control_zona, medidas_defensivas, rachas,
                                    zona_de_avance)


def test_rachas_desde_y_saltos():
    # Tramo de 0 a 9: D D . . . D . . D D  (D = detectado). Cuadro 10 inválido.
    det = np.array([1, 1, 0, 0, 0, 1, 0, 0, 1, 1, 0], bool)
    valido = np.ones(11, bool)
    valido[10] = False
    xy = np.zeros((11, 2))
    xy[5] = [3.0, 4.0]          # salto de 5 m al reaparecer en el cuadro 5
    desde, saltos = rachas(det, valido, xy)
    np.testing.assert_allclose(desde[[2, 3, 4, 6, 7]], [0.1, 0.2, 0.3, 0.1, 0.2])
    assert np.isnan(desde[[0, 1, 5, 8, 9, 10]]).all()
    assert saltos == [(pytest.approx(0.3), pytest.approx(5.0)), (pytest.approx(0.2), pytest.approx(0.0))]


def test_rachas_en_tramo_que_no_empieza_en_cero():
    # El tramo empieza en 3; los índices de la duración deben ser relativos al tramo.
    det = np.array([0, 0, 0, 1, 0, 0, 0, 0, 1], bool)
    valido = np.array([0, 0, 0, 1, 1, 1, 1, 1, 1], bool)
    desde, saltos = rachas(det, valido, np.zeros((9, 2)))
    assert [d for d, _ in saltos] == [pytest.approx(0.4)]
    np.testing.assert_allclose(desde[4:8], [0.1, 0.2, 0.3, 0.4])


def test_rachas_que_empiezan_extrapoladas_no_cuentan_salto():
    det = np.array([0, 0, 1, 1], bool)
    desde, saltos = rachas(det, np.ones(4, bool), np.zeros((4, 2)))
    assert saltos == [] and np.isnan(desde).all()


def test_bin():
    assert list(_bin(np.array([0.0, 0.7, 100.0, np.nan]), [0, 0.5, 1, np.inf])) == \
        ["0-0.5", "0.5-1", "1+", None]


def _escena():
    # Defensores (columnas 0 a 3; la 0 es el portero) atacan hacia +x y defienden x = -52,5.
    xy = np.array([[-50, 0], [-30, -10], [-20, 10], [-25, 5],   # defensa
                   [-10, 0], [0, 5]], float)                      # ataque; poseedor = 4
    det = np.array([1, 1, 0, 1, 1, 1], bool)
    defensor = np.array([1, 1, 1, 1, 0, 0], bool)
    portero = np.array([1, 0, 0, 0, 0, 0], bool)
    return xy, det, defensor, portero


def test_medidas_defensivas():
    xy, det, defensor, portero = _escena()
    r = medidas_defensivas(xy, det, defensor, portero, +1, 105.0, poseedor=4)
    assert r["linea_todas"] == pytest.approx(22.5)        # -30 + 52,5
    assert r["linea_det"] == pytest.approx(22.5)
    assert r["largo_todas"] == pytest.approx(10.0)        # de -30 a -20
    assert r["largo_det"] == pytest.approx(5.0)           # sin el de -20 (extrapolado)
    assert r["ancho_todas"] == pytest.approx(20.0) and r["ancho_det"] == pytest.approx(15.0)
    assert r["area_todas"] == pytest.approx(25.0)           # triángulo
    assert np.isnan(r["area_det"])                          # dos puntos no hacen área
    assert r["dist_poseedor_todas"] == pytest.approx(np.hypot(10, 10))  # el de (-20, 10)
    assert r["dist_poseedor_det"] == pytest.approx(np.hypot(15, 5))    # el de (-25, 5)
    assert r["defensor_cercano_det"] is False and r["poseedor_det"] is True
    assert r["ultimo_defensor_det"] is True and r["n_def_campo_det"] == 2


def test_medidas_defensivas_sentido_contrario():
    xy, det, defensor, portero = _escena()
    xy = xy * np.array([-1, 1])
    r = medidas_defensivas(xy, det, defensor, portero, -1, 105.0, poseedor=4)
    assert r["linea_todas"] == pytest.approx(22.5)


def test_zona_de_avance_solo_hacia_adelante_y_dentro():
    z = zona_de_avance(np.array([0.0, 0.0]), +1, 105, 68)
    assert (z[:, 0] >= 0).all() and (np.hypot(z[:, 0], z[:, 1]) <= 20 + 1e-9).all()
    z2 = zona_de_avance(np.array([50.0, 30.0]), +1, 105, 68)
    assert (z2[:, 0] <= 52.5).all() and (z2[:, 1] <= 34).all() and len(z2) < len(z)
    z3 = zona_de_avance(np.array([0.0, 0.0]), -1, 105, 68)
    assert (z3[:, 0] <= 0).all()


def test_control_zona_fracciones():
    xy, det, defensor, portero = _escena()
    vel = np.zeros_like(xy)
    zona = zona_de_avance(xy[4], +1, 105, 68)
    todo_det = np.ones(6, bool)
    r = control_zona(xy, vel, todo_det, ~defensor, portero, zona, xy[4], np.random.default_rng(0))
    assert r["frac_control_extrapolado"] == 0 and r["relevantes_detectados"]
    assert r["cambio_ruido_2m"] == 0.0
    r2 = control_zona(xy, vel, det, ~defensor, portero, zona, xy[4], np.random.default_rng(0))
    assert r2["control_att"] == pytest.approx(r["control_att"])
    assert 0 < r2["frac_control_extrapolado"] < 1
    assert r2["cambio_ruido_2m"] > 0
