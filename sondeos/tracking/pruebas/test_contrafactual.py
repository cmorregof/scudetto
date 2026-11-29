"""Pruebas del contrafactual de un paso, con casos construidos a mano."""
import numpy as np
import pytest

from sondeos.tracking.contrafactual import (NOMBRES, contrafactual, espacio, indices_muestra,
                                            minuto_de_reloj, vectores)
from tracking.confiabilidad import control_zona, zona_de_avance

LARGO, ANCHO = 105.0, 68.0


def _caso(sentido=1, xd=-10.0, yd=0.0):
    """Poseedor en el centro, quieto. Un defensor quieto detrás de él, sobre el eje.

    Hay un portero rival lejos y un defensor extrapolado más cerca que no debe elegirse.
    """
    s = sentido
    xy = np.array([[0.0, 0.0], [s * xd, yd], [s * 50.0, 0.0], [s * -3.0, 0.0]])
    vel = np.zeros_like(xy)
    det = np.array([True, True, True, False])
    atacante = np.array([True, False, False, False])
    portero = np.array([False, False, True, False])
    return xy, vel, det, atacante, portero


def test_las_direcciones_son_unitarias_y_se_reflejan_con_el_sentido():
    v = vectores(1)
    assert np.allclose(np.linalg.norm(v, axis=1), 1)
    assert np.allclose(vectores(-1), -v)
    assert np.allclose(v[0], [1, 0])        # su portería está donde ataca el poseedor
    assert np.allclose(v[2], [0, -1])       # mira hacia -x: su izquierda es -y
    assert len(set(NOMBRES)) == 8


@pytest.mark.parametrize("sentido", [1, -1])
def test_defensor_detras_sobre_el_eje(sentido):
    """El defensor está detrás del poseedor, sobre el eje. La zona queda delante.

    Por simetría, izquierda y derecha deben dar lo mismo. Acercarlo a la zona (hacia su
    portería) debe quitar espacio, y alejarlo (hacia la portería rival) debe darlo. La
    dirección óptima conocida es «hacia su portería».
    """
    xy, vel, det, atacante, portero = _caso(sentido)
    # sin el defensor extrapolado, para que el caso sea simétrico y de un solo defensor
    xy, vel, det, atacante, portero = (a[:3] for a in (xy, vel, det, atacante, portero))
    r = contrafactual(xy, vel, det, atacante, portero, 0, sentido, LARGO, ANCHO, xy[0])
    assert r["jd"] == 1
    assert r["direccion_optima"] == "hacia su portería"
    assert r["reduccion"] > 0
    assert r["esp_4"] > r["espacio_original"] > r["esp_0"]
    assert r["esp_2"] == pytest.approx(r["esp_6"], abs=1e-9)
    assert r["esp_1"] == pytest.approx(r["esp_7"], abs=1e-9)
    assert r["esp_3"] == pytest.approx(r["esp_5"], abs=1e-9)
    assert r["dist_poseedor_defensor"] == pytest.approx(10)
    assert r["dist_contrafactual"] == pytest.approx(8)
    assert r["angulo_eje_porteria"] == pytest.approx(0, abs=1e-6)
    assert r["n_direcciones"] == 8


def test_elige_al_defensor_de_campo_detectado_y_no_al_extrapolado_ni_al_portero():
    xy, vel, det, atacante, portero = _caso()
    r = contrafactual(xy, vel, det, atacante, portero, 0, 1, LARGO, ANCHO, xy[0])
    assert r["jd"] == 1
    sin_campo = det.copy()
    sin_campo[1] = False
    assert contrafactual(xy, vel, sin_campo, atacante, portero, 0, 1, LARGO, ANCHO, xy[0]) == {}


def test_el_espacio_original_es_el_de_la_pregunta_b():
    xy, vel, det, atacante, portero = _caso(yd=4.0)
    zona = zona_de_avance(xy[0], 1, LARGO, ANCHO)
    b = control_zona(xy, vel, det, atacante, portero, zona, xy[0])["control_att"]
    assert espacio(xy, vel, atacante, portero, zona, xy[0]) == pytest.approx(b, abs=1e-12)
    r = contrafactual(xy, vel, det, atacante, portero, 0, 1, LARGO, ANCHO, xy[0])
    assert r["espacio_original"] == pytest.approx(b, abs=1e-12)
    assert r["espacio_minimo"] == pytest.approx(min(r[f"esp_{k}"] for k in range(8)))


def test_no_se_evalua_una_direccion_que_saca_al_defensor_de_la_cancha():
    xy, vel, det, atacante, portero = _caso()
    xy[1] = [-10.0, ANCHO / 2 - 1.0]     # a 1 m de la banda de y positivo
    r = contrafactual(xy, vel, det, atacante, portero, 0, 1, LARGO, ANCHO, xy[0])
    assert r["n_direcciones"] == 5       # las tres con componente hacia +y quedan fuera
    assert all(np.isnan(r[f"esp_{k}"]) for k in (5, 6, 7))


def test_minuto_y_muestra():
    assert minuto_de_reloj(1, 0.0) == 1 and minuto_de_reloj(1, 60.0) == 2
    assert minuto_de_reloj(2, 0.0) == 46
    idx = indices_muestra(9000)
    assert len(idx) == 30 and idx[0] == 150 and idx[-1] == 8850 and len(set(idx)) == 30
