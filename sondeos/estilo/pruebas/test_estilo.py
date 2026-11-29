"""Pruebas mínimas de minutos y rasgos del sondeo 1. Usan datos inventados."""
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from minutos import fin_de_periodos, minutos_jugador, minutos_tramo, reloj  # noqa: E402
from rasgos import CONTEOS, RASGOS, contar_evento, conteos_vacios, vector_estilo  # noqa: E402

FIN = {1: 47.0, 2: 94.5}


def tramo(p0, desde, p1=None, hasta=None, pos="Center Forward"):
    return {"position": pos, "from_period": p0, "from": desde, "to_period": p1, "to": hasta}


def test_reloj():
    assert reloj("71:30") == pytest.approx(71.5)


def test_fin_de_periodos_lee_half_end():
    ev = [
        {"type": {"name": "Half End"}, "period": 1, "timestamp": "00:47:00.000"},
        {"type": {"name": "Half End"}, "period": 2, "timestamp": "00:49:30.000"},
        {"type": {"name": "Pass"}, "period": 2, "timestamp": "00:50:00.000"},
    ]
    assert fin_de_periodos(ev) == pytest.approx(FIN)


def test_partido_completo_cuenta_los_descuentos():
    assert minutos_tramo(tramo(1, "00:00"), FIN) == pytest.approx(47.0 + 49.5)


def test_sustituido_en_el_segundo_tiempo():
    assert minutos_tramo(tramo(1, "00:00", 2, "60:00"), FIN) == pytest.approx(47.0 + 15.0)


def test_entra_en_el_descanso_y_en_el_descuento():
    assert minutos_tramo(tramo(2, "45:00"), FIN) == pytest.approx(49.5)
    # Un cambio en el descuento del primer tiempo lleva reloj 46:00 y periodo 1.
    assert minutos_tramo(tramo(1, "46:00"), FIN) == pytest.approx(1.0 + 49.5)


def test_entrante_y_saliente_suman_el_partido():
    sale = minutos_tramo(tramo(1, "00:00", 2, "70:15"), FIN)
    entra = minutos_tramo(tramo(2, "70:15"), FIN)
    assert sale + entra == pytest.approx(96.5)


def test_minutos_por_grupo_con_cambio_tactico():
    pos = [tramo(1, "00:00", 2, "45:00", "Left Defensive Midfield"),
           tramo(2, "45:00", None, None, "Left Center Back")]
    m = minutos_jugador(pos, FIN)
    assert m == pytest.approx({"mediocentro defensivo": 47.0, "central": 49.5})


def ev(tipo, **extra):
    return {"type": {"name": tipo}, **extra}


def test_pases_por_longitud_direccion_y_balon_parado():
    c = conteos_vacios()
    contar_evento(c, ev("Pass", location=[30, 10], **{"pass": {"length": 10, "angle": 0.1}}))
    contar_evento(c, ev("Pass", location=[60, 40], **{"pass": {"length": 20, "angle": 3.0}}))
    contar_evento(c, ev("Pass", location=[90, 70], **{"pass": {
        "length": 40, "angle": 1.5, "cross": True, "height": {"name": "High Pass"}}}))
    contar_evento(c, ev("Pass", location=[120, 0], **{"pass": {"length": 35, "angle": 2.0, "type": {"name": "Corner"}}}))
    assert (c["pases_cortos"], c["pases_medios"], c["pases_largos"]) == (1, 1, 1)
    assert (c["pases_juego"], c["pases_adelante"], c["pases_atras"], c["pases_altos"], c["centros"]) == (3, 1, 1, 1, 1)
    assert (c["toques"], c["toques_tercio_defensivo"], c["toques_tercio_final"]) == (3, 1, 1)
    assert (c["toques_banda_izquierda"], c["toques_carril_central"]) == (1, 1)


def test_el_desenlace_no_cambia_el_conteo():
    a, b = conteos_vacios(), conteos_vacios()
    contar_evento(a, ev("Dribble", location=[50, 40], dribble={"outcome": {"name": "Complete"}}))
    contar_evento(b, ev("Dribble", location=[50, 40], dribble={"outcome": {"name": "Incomplete"}}))
    contar_evento(a, ev("Shot", location=[100, 40], shot={"outcome": {"name": "Goal"}, "statsbomb_xg": 0.9}))
    contar_evento(b, ev("Shot", location=[100, 40], shot={"outcome": {"name": "Off T"}, "statsbomb_xg": 0.01}))
    contar_evento(a, ev("Duel", duel={"type": {"name": "Tackle"}, "outcome": {"name": "Won"}}))
    contar_evento(b, ev("Duel", duel={"type": {"name": "Tackle"}, "outcome": {"name": "Lost Out"}}))
    assert a == b


def test_penalti_no_cuenta_y_aereos_suman_ganados_y_perdidos():
    c = conteos_vacios()
    contar_evento(c, ev("Shot", location=[108, 40], shot={"type": {"name": "Penalty"}}))
    contar_evento(c, ev("Duel", duel={"type": {"name": "Aerial Lost"}}))
    contar_evento(c, ev("Clearance", clearance={"aerial_won": True}))
    assert c["remates"] == 0 and c["duelos_aereos"] == 2 and c["despejes"] == 1


def test_conduccion_corta_no_cuenta():
    c = conteos_vacios()
    contar_evento(c, ev("Carry", location=[50, 40], carry={"end_location": [52, 40]}))
    contar_evento(c, ev("Carry", location=[50, 40], carry={"end_location": [53, 44]}))
    assert c["conducciones"] == 1


def test_vector_tiene_veinte_rasgos_y_ninguno_de_resultado():
    assert len(RASGOS) == 20
    for palabra in ("gol", "xg", "acierto", "ganad", "complet"):
        assert not any(palabra in r for r in RASGOS + CONTEOS)


def test_vector_por_90_y_proporciones():
    c = conteos_vacios()
    c.update(presiones=40, pases_juego=10, pases_adelante=4, toques=20, toques_tercio_final=5)
    v = vector_estilo(c, 900)
    assert v["presiones"] == pytest.approx(math.sqrt(4.0))
    assert v["prop_pases_adelante"] == pytest.approx(0.4)
    assert v["prop_tercio_final"] == pytest.approx(0.25)
    assert set(v) == set(RASGOS)
    with pytest.raises(ValueError):
        vector_estilo(c, 0)
