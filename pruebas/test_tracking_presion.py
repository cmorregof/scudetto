"""Pruebas de la pregunta C con casos de respuesta conocida. No necesitan datos."""
import numpy as np
import pandas as pd
import pytest

from tracking.presion import (contar_activas, efecto_distancia, opciones_en_cuadro,
                              opciones_skillcorner)


def _cuadro(atacantes, defensores, detectado=None):
    """Arma un cuadro con el poseedor en la columna 0. Nadie se mueve y no hay porteros."""
    xy = np.array(atacantes + defensores, float)
    n = len(xy)
    atacante = np.array([True] * len(atacantes) + [False] * len(defensores))
    det = np.ones(n, bool) if detectado is None else np.array(detectado, bool)
    return xy, np.zeros((n, 2)), det, atacante, np.zeros(n, bool)


def test_companero_libre_es_opcion_abierta():
    xy, vel, det, att, por = _cuadro([(0, 0), (10, 0)], [(-30, 20)])
    r = opciones_en_cuadro(xy, vel, det, att, por, 0, xy[0])
    assert r["n_comp_det"] == 1 and r["n_abiertas_det"] == 1
    assert r["control_medio_det"] > 0.9 and r["relevantes_det"]


def test_defensor_pegado_cierra_la_opcion_con_el_umbral_principal():
    """Quietos los dos, con el defensor a 1 m el control es 0,59: cerrada con 0,7, abierta con 0,5."""
    xy, vel, det, att, por = _cuadro([(0, 0), (10, 0)], [(11, 0)])
    r = opciones_en_cuadro(xy, vel, det, att, por, 0, xy[0])
    assert r["n_comp_det"] == 1 and r["n_abiertas_det"] == 0
    assert r["n_abiertas_det_50"] == 1 and r["n_abiertas_det_90"] == 0
    assert r["control_medio_det"] == pytest.approx(0.586, abs=0.005)
    assert r["dist_def"] == pytest.approx(11.0)


@pytest.mark.parametrize("dx, esperado", [(0.0, 0.495), (1.0, 0.586), (2.0, 0.69), (5.0, 0.92)])
def test_control_del_companero_segun_la_distancia_del_defensor(dx, esperado):
    """Los valores que justifican el umbral de 0,7 en tracking/presion.py."""
    xy, vel, det, att, por = _cuadro([(0, 0), (10, 0)], [(10 + dx, 0)])
    r = opciones_en_cuadro(xy, vel, det, att, por, 0, xy[0])
    assert r["control_medio_det"] == pytest.approx(esperado, abs=0.005)


def test_companero_lejano_no_cuenta():
    xy, vel, det, att, por = _cuadro([(0, 0), (25, 0)], [(-30, 20)])
    r = opciones_en_cuadro(xy, vel, det, att, por, 0, xy[0])
    assert r["n_comp_todos"] == 0 and r["n_abiertas_todas"] == 0 and np.isnan(r["frac_ext"])


def test_companero_extrapolado_no_cuenta_en_detectadas_y_saca_de_relevantes():
    xy, vel, det, att, por = _cuadro([(0, 0), (10, 0), (0, 10)], [(-30, 20)],
                                     detectado=[True, True, False, True])
    r = opciones_en_cuadro(xy, vel, det, att, por, 0, xy[0])
    assert r["n_comp_todos"] == 2 and r["n_comp_det"] == 1
    assert r["n_abiertas_todas"] == 2 and r["n_abiertas_det"] == 1
    assert not r["relevantes_det"]
    assert r["frac_ext"] > 0.3  # el extrapolado controla su propio punto


def test_portero_propio_no_es_opcion():
    xy, vel, det, att, por = _cuadro([(0, 0), (10, 0)], [(-30, 20)])
    por[1] = True
    r = opciones_en_cuadro(xy, vel, det, att, por, 0, xy[0])
    assert r["n_comp_todos"] == 0


def test_opciones_de_skillcorner_activas_en_un_cuadro():
    ev = pd.DataFrame({
        "event_type": ["passing_option"] * 3 + ["player_possession"],
        "distance_to_player_in_possession_start": [5.0, 30.0, 12.0, np.nan],
        "associated_player_possession_event_id": ["p1", "p1", "p1", np.nan],
        "frame_start": [10, 10, 20, 10], "frame_end": [15, 15, 30, 40],
        "passing_option_at_player_possession_start": [True, True, False, np.nan]})
    sc = opciones_skillcorner(ev)
    assert len(sc) == 2  # la de 30 m queda fuera
    assert contar_activas(sc, "p1", 12) == 1 and contar_activas(sc, "p1", 25) == 1
    assert contar_activas(sc, "p1", 50) == 0 and sc["al_inicio"].tolist() == [True, False]


def test_efecto_distancia_recupera_la_pendiente():
    rng = np.random.default_rng(3)
    n = 4000
    d = rng.uniform(1, 10, n)
    zona = rng.choice(["a", "b"], n)
    y = 1.0 + 0.2 * d + 0.5 * (zona == "b") + rng.normal(0, 0.1, n)
    df = pd.DataFrame({"dist_def_ini": d, "zona": zona, "y": y})
    ef = efecto_distancia(df, "y", ["zona"], 2.0, 6.0, {"zona": ["a", "b"]})
    assert ef == pytest.approx(0.8, abs=0.02)


def test_el_poseedor_no_ayuda_a_controlar_el_punto_del_companero():
    """Con el defensor encima del compañero, el poseedor a 2 m no cambia el control."""
    lejos = _cuadro([(0, 0), (12, 0)], [(12, 0)])
    cerca = _cuadro([(10, 0), (12, 0)], [(12, 0)])
    a = opciones_en_cuadro(*lejos, 0, lejos[0][0])
    b = opciones_en_cuadro(*cerca, 0, cerca[0][0])
    # El vuelo del balón cambia, así que solo se pide que el poseedor no se lleve el punto.
    assert b["control_medio_det"] < 0.6 and a["control_medio_det"] < 0.6


def test_remuestreo_igual_al_de_la_pregunta_b():
    """El bootstrap rápido de la C sortea los mismos partidos que el de la B."""
    from tracking.espacio import bootstrap_partidos
    from tracking.presion import Remuestreo, media
    rng = np.random.default_rng(5)
    df = pd.DataFrame({"match_id": np.repeat([10, 11, 12, 13, 14], 40), "y": rng.normal(size=200)})
    viejo = bootstrap_partidos(df, lambda d: d["y"].mean(), n=200, semilla=7)
    nuevo = Remuestreo(df["match_id"].to_numpy(), n=200, semilla=7).ic(media(df["y"].to_numpy()))
    assert nuevo["estimacion"] == pytest.approx(viejo[0], abs=1e-4)
    assert nuevo["ic95"] == pytest.approx([viejo[1], viejo[2]], abs=1e-4)
