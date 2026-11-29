"""Pruebas del comprobador con una situación escrita a mano."""
import pytest

from sondeos.tracking.comprobador import (CONTRADICE, NO_COMPROBABLE, RESPALDADA, aceptada,
                                          comprobar, partir_frases)
from sondeos.tracking.inyectar import TIPOS, _direccion, _intercambio, _numero, _signo, generar

S = {"partido": {"match_id": 1, "equipo_local": "Río FC", "equipo_visitante": "Mar United"},
     "periodo": 2, "minuto": 63,
     "poseedor": {"player_id": 1, "nombre": "A. Uno", "dorsal": 8, "equipo": "Río FC", "detectado": True},
     "defensor": {"player_id": 2, "nombre": "B. Dos", "dorsal": 4, "equipo": "Mar United", "detectado": True},
     "jugadores_detectados": 15, "jugadores_extrapolados": 7,
     "distancia_poseedor_defensor_m": 4.26, "distancia_contrafactual_m": 5.46,
     "distancia_poseedor_porteria_m": 36.89, "paso_m": 2.0, "radio_zona_m": 20.0,
     "direcciones_evaluadas": 8, "direcciones_que_reducen": 3,
     "espacio_original": 0.235, "espacio_contrafactual": 0.1758, "reduccion": 0.0592,
     "direccion_optima": "hacia su portería", "cambio_distancia": "se aleja del poseedor"}
BUENA = ("En el minuto 63, A. Uno (Río FC) tiene el balón a 36,9 m de la portería. "
         "Con B. Dos 2 m hacia su portería, el espacio del poseedor baja de 23,5 % a 17,6 %, "
         "una reducción de 5,9 puntos. El defensor se aleja del poseedor: pasa de 4,3 m a 5,5 m.")


def v(texto):
    return [r["veredicto"] for r in comprobar(texto, S)]


def test_parte_frases_sin_cortar_en_las_iniciales():
    assert len(partir_frases(BUENA)) == 3
    assert partir_frases("Tiene el balón A. Uno. Está B. Dos a 4,3 m.") == \
        ["Tiene el balón A. Uno.", "Está B. Dos a 4,3 m."]


def test_la_explicacion_correcta_queda_respaldada():
    res = comprobar(BUENA, S)
    assert [r["veredicto"] for r in res] == [RESPALDADA] * 3
    assert aceptada(res)


@pytest.mark.parametrize("falsa", [
    BUENA.replace("36,9 m", "38,9 m"),                # número
    BUENA.replace("23,5 %", "23,8 %"),                # número, cambio pequeño
    BUENA.replace("minuto 63", "minuto 64"),
    BUENA.replace("A. Uno (Río FC)", "B. Dos (Río FC)"),      # jugador
    BUENA.replace("A. Uno (Río FC)", "A. Uno (Mar United)"),  # equipo
    BUENA.replace("Con B. Dos", "Con A. Uno"),
    BUENA.replace("hacia su portería", "hacia la portería rival"),   # dirección
    BUENA.replace("baja de", "sube de"),              # signo
    BUENA.replace("se aleja", "se acerca"),
    BUENA.replace("de 23,5 % a 17,6 %", "de 17,6 % a 23,5 %"),   # intercambio
    BUENA.replace("de 4,3 m a 5,5 m", "de 5,5 m a 4,3 m"),
])
def test_cada_error_inyectado_se_marca_como_contradiccion(falsa):
    assert falsa != BUENA
    assert CONTRADICE in v(falsa)


@pytest.mark.parametrize("extra", [
    "El equipo recuperó el balón.", "C. Tres tiene el balón.", "El espacio del poseedor es menor.",
    "Fue una jugada interesante.", "El espacio es 99 de algo."])
def test_lo_que_no_esta_en_el_dato_no_se_acepta(extra):
    res = comprobar(BUENA + " " + extra, S)
    assert res[-1]["veredicto"] == NO_COMPROBABLE
    assert not aceptada(res)


def test_tolerancia_de_redondeo():
    assert v("El espacio del poseedor es 23,5 %.") == [RESPALDADA]
    assert v("El espacio del poseedor es 23,50 %.") == [RESPALDADA]
    assert v("El espacio del poseedor es 24 %.") == [RESPALDADA]      # 23,5 redondea a 24
    assert v("El espacio del poseedor es 23,6 %.") == [CONTRADICE]
    assert v("El espacio del poseedor es 25 %.") == [CONTRADICE]


def test_conteos_y_negacion():
    assert v("Solo tres de las ocho direcciones reducen el espacio del poseedor.") == [RESPALDADA]
    assert v("Cuatro de las ocho direcciones reducen el espacio del poseedor.") == [CONTRADICE]
    assert v("Ninguna de las ocho direcciones reduce el espacio del poseedor.") == [CONTRADICE]
    assert v("En el cuadro hay 15 jugadores detectados y 7 extrapolados.") == [RESPALDADA]
    assert v("En el cuadro hay 15 jugadores detectados y 6 extrapolados.") == [CONTRADICE]


def test_si_el_espacio_aumenta_las_palabras_se_invierten():
    s = dict(S, reduccion=-0.01, espacio_contrafactual=0.245, direcciones_que_reducen=0)
    def w(t):
        return [r["veredicto"] for r in comprobar(t, s)]
    assert w("Ninguna de las ocho direcciones reduce el espacio del poseedor.") == [RESPALDADA]
    assert w("El espacio del poseedor sube de 23,5 % a 24,5 %.") == [RESPALDADA]
    assert w("El espacio del poseedor baja de 23,5 % a 24,5 %.") == [CONTRADICE]


def test_el_generador_cambia_la_frase_y_es_determinista():
    import random
    rng = random.Random(1)
    fr = "El espacio baja de 23,5 % a 17,6 % con 2 m hacia su portería."
    assert all(x != fr for x in _numero(fr, rng)) and len(_numero(fr, rng)) == 3
    assert _direccion(fr, rng)[0].endswith("hacia la portería rival.")
    assert _signo(fr) == [fr.replace("baja", "sube")]
    assert _intercambio(fr) == [fr.replace("23,5 % a 17,6 %", "17,6 % a 23,5 %")]
    a, b = generar(), generar()
    assert a == b
    assert all(x["falsa"] != x["original"] for x in a)
    cuenta = {t: sum(x["tipo"] == t for x in a) for t in TIPOS}
    assert all(cuenta[t] >= 20 for t in TIPOS), cuenta
