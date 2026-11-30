"""Pruebas del comprobador con una situación escrita a mano."""
import pytest

from sondeos.tracking.comprobador import (CONTRADICE, NO_COMPROBABLE, RESPALDADA, aceptada,
                                          comprobar, comprobar_estructurada, comprobar_libre,
                                          partir_frases)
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


# -- Huecos del tanteo adversario: nombres comunes atados a su papel y causas -----------

SIETE_HUECOS = [
    ("Con el poseedor 2 m hacia su portería, el espacio baja de 23,5 % a 17,6 %.", CONTRADICE),
    ("Mover al poseedor 2 m hacia su portería reduce el espacio en 5,9 puntos.", CONTRADICE),
    ("El defensor tiene el balón a 36,9 m de la portería.", CONTRADICE),
    ("El defensor está a 36,9 m de la portería.", CONTRADICE),
    ("Con B. Dos 2 m hacia su portería, el espacio del defensor baja de 23,5 % a 17,6 %.", CONTRADICE),
    ("El poseedor baja el espacio del defensor de 23,5 % a 17,6 %.", CONTRADICE),
    ("El defensor se aleja del poseedor y por eso el espacio baja de 23,5 % a 17,6 %.", NO_COMPROBABLE),
]


@pytest.mark.parametrize("frase,esperado", SIETE_HUECOS)
def test_los_siete_huecos_conocidos_ya_no_pasan(frase, esperado):
    assert v(frase) == [esperado]


def test_los_nombres_comunes_valen_igual_que_los_propios_en_su_papel():
    assert v("El poseedor tiene el balón a 36,9 m de la portería.") == [RESPALDADA]
    assert v("Con el defensor 2 m hacia su portería, el espacio del poseedor baja de 23,5 % a 17,6 %.") == [RESPALDADA]
    assert v("Mover al defensor 2 m hacia su portería reduce el espacio del poseedor en 5,9 puntos.") == [RESPALDADA]
    assert v("El defensor se aleja del poseedor hasta 5,5 m.") == [RESPALDADA]
    assert v("El defensor más cercano a A. Uno es B. Dos, a 4,3 m.") == [RESPALDADA]


@pytest.mark.parametrize("falsa", [
    "El poseedor se aleja del defensor.",                 # quién se mueve
    "A. Uno se aleja de B. Dos hasta 5,5 m.",
    "Si el poseedor estuviera 2 m hacia su portería, el espacio bajaría de 23,5 % a 17,6 %.",
    "B. Dos lleva el balón.",                              # quién tiene el balón
    "El espacio para el defensor es 23,5 %.",              # de quién es el espacio
    "El espacio de Mar United es 23,5 %.",
    "El defensor queda a 36,9 m de la portería.",          # de quién es la distancia
    "A. Uno es el defensor más cercano.",                  # identidades
    "B. Dos es el poseedor.",
    "El defensor más cercano a B. Dos es A. Uno.",
    "El poseedor (Mar United) tiene el balón.",            # equipo de un nombre común
    "El defensor, dorsal 8 de Mar United, está a 4,3 m.",
])
def test_un_papel_cambiado_contradice(falsa):
    assert v(falsa) == [CONTRADICE]


@pytest.mark.parametrize("suelta", [
    "El poseedor baja el espacio de 23,5 % a 17,6 %.",     # mención fuera de toda casilla
    "El defensor está en la portería.",
    "Otro defensor se mueve 2 m hacia su portería.",
    "Tiene el balón a 36,9 m de la portería.",             # distancia sin dueño
    "A. Uno tiene el balón a 36,9 m de su portería.",
    "A. Uno tiene el balón a 4,3 m de B. Dos.",
    "El espacio del poseedor baja de 23,5 % a 17,6 % con el defensor a 4,3 m.",
    "El espacio del poseedor baja de 23,5 % a 17,6 % con el defensor a 4,3 m del poseedor.",
    "Con el defensor 2 m hacia su portería, el espacio es 23,5 %.",   # antes o después
    "A. Uno tiene el balón y el portero está a 4,3 m.",
])
def test_una_mencion_o_una_distancia_sin_dueno_no_se_acepta(suelta):
    assert v(suelta) == [NO_COMPROBABLE]


@pytest.mark.parametrize("conector", [
    "y por eso", "porque", ", así que", "y por lo tanto", "gracias a que", "debido a que",
    ", ya que", ", por lo que", "y entonces", ", lo que hace que", "y en consecuencia", ", pues"])
def test_un_conector_causal_deja_la_frase_no_comprobable(conector):
    base = "El defensor se aleja del poseedor {} el espacio baja de 23,5 % a 17,6 %."
    assert v(base.format("y")) == [RESPALDADA]
    res = comprobar(base.format(conector), S)
    assert [r["veredicto"] for r in res] == [NO_COMPROBABLE]
    assert any("causa" in m for m in res[0]["motivos"])


def test_con_lo_que_solo_vale_detras_de_un_movimiento():
    assert v("Si se moviera 2 m hacia su portería, con lo que se aleja del poseedor hasta 5,5 m, "
             "el espacio bajaría de 23,5 % a 17,6 %.") == [RESPALDADA]
    assert v("El defensor se aleja del poseedor, con lo que el espacio baja de 23,5 % a 17,6 %.") == [NO_COMPROBABLE]


# -- Vía estructurada ------------------------------------------------------------------

E_BUENA = [
    {"frase": "En el minuto 63, A. Uno (Río FC) tiene el balón a 36,9 m de la portería.",
     "campos": ["minuto", "poseedor.nombre", "poseedor.equipo", "distancia_poseedor_porteria_m"]},
    {"frase": "Con B. Dos 2 m hacia su portería, el espacio del poseedor baja de 23,5 % a 17,6 %, "
              "una reducción de 5,9 puntos.",
     "campos": ["defensor.nombre", "paso_m", "direccion_optima", "espacio_original",
                "espacio_contrafactual", "reduccion"]},
    {"frase": "El defensor se aleja del poseedor: pasa de 4,3 m a 5,5 m.",
     "campos": ["cambio_distancia", "distancia_poseedor_defensor_m", "distancia_contrafactual_m"]},
]


def ve(frase, campos, s=S):
    return comprobar_estructurada(s, [{"frase": frase, "campos": campos}])[0]


def test_estructurada_acepta_la_explicacion_correcta():
    res = comprobar_estructurada(S, E_BUENA)
    assert [r["veredicto"] for r in res] == [RESPALDADA] * 3
    assert aceptada(res)
    assert res[0]["campos_declarados"] == E_BUENA[0]["campos"]
    assert all(r["motivos"] == [] for r in res)


def test_estructurada_admite_rutas_equivalentes_y_campos_de_signo():
    fr = E_BUENA[0]["frase"]
    assert ve(fr, ["minuto", "poseedor.nombre", "partido.equipo_local",
                   "distancia_poseedor_porteria_m"])["veredicto"] == RESPALDADA
    assert ve(fr, ["minuto", "poseedor", "distancia_poseedor_porteria_m"])["veredicto"] == RESPALDADA
    # «baja» permite declarar reduccion, y «se aleja» se cubre con las dos distancias.
    assert ve("El espacio del poseedor baja de 23,5 % a 17,6 %.",
              ["espacio_original", "espacio_contrafactual", "reduccion"])["veredicto"] == RESPALDADA
    assert ve(E_BUENA[2]["frase"], ["distancia_poseedor_defensor_m",
                                    "distancia_contrafactual_m"])["veredicto"] == RESPALDADA


@pytest.mark.parametrize("quitar", range(4))
def test_estructurada_rechaza_una_mencion_sin_campo_declarado(quitar):
    campos = [c for i, c in enumerate(E_BUENA[0]["campos"]) if i != quitar]
    r = ve(E_BUENA[0]["frase"], campos)
    assert r["veredicto"] == NO_COMPROBABLE
    assert any("sin campo declarado" in m for m in r["motivos"])


@pytest.mark.parametrize("sobra", ["defensor.nombre", "espacio_original", "periodo", "defensor.equipo",
                                   "direccion_optima", "poseedor.dorsal", "radio_zona_m"])
def test_estructurada_rechaza_un_campo_declarado_que_la_frase_no_usa(sobra):
    r = ve(E_BUENA[0]["frase"], E_BUENA[0]["campos"] + [sobra])
    assert r["veredicto"] == NO_COMPROBABLE
    assert any("no usa" in m for m in r["motivos"])


def test_estructurada_rechaza_rutas_que_no_existen_y_entradas_mal_formadas():
    assert ve("En el minuto 63.", ["minutos"])["veredicto"] == NO_COMPROBABLE
    assert ve("En el minuto 63.", ["poseedor.minuto"])["veredicto"] == NO_COMPROBABLE
    for mala in ({"frase": "Minuto 63."}, {"frase": "Minuto 63.", "campos": "minuto"},
                 {"frase": "Minuto 63.", "campos": ["minuto"], "extra": 1}, "Minuto 63.",
                 {"frase": "", "campos": []}, {"frase": "Minuto 63.", "campos": [1]}):
        assert comprobar_estructurada(S, [mala])[0]["veredicto"] == NO_COMPROBABLE
    assert ve("Minuto 63.", ["minuto"])["veredicto"] == RESPALDADA
    assert ve("Minuto 63.", ["minuto", "minuto"])["veredicto"] == NO_COMPROBABLE


@pytest.mark.parametrize("frase,campos", [
    (E_BUENA[0]["frase"].replace("63", "64"), E_BUENA[0]["campos"]),            # número
    (E_BUENA[0]["frase"].replace("Río FC", "Mar United"), E_BUENA[0]["campos"]),  # equipo
    (E_BUENA[0]["frase"].replace("A. Uno", "B. Dos"),                             # jugador
     ["minuto", "defensor.nombre", "poseedor.equipo", "distancia_poseedor_porteria_m"]),
    (E_BUENA[1]["frase"].replace("hacia su portería", "hacia la banda derecha"), E_BUENA[1]["campos"]),
    (E_BUENA[1]["frase"].replace("baja", "sube"), E_BUENA[1]["campos"]),          # signo
    (E_BUENA[1]["frase"].replace("Con B. Dos", "Con el poseedor"),                # papel
     E_BUENA[1]["campos"][1:]),
    (E_BUENA[2]["frase"].replace("se aleja", "se acerca"), E_BUENA[2]["campos"]),
    ("El defensor queda a 4,3 m del poseedor.", ["distancia_contrafactual_m"]),   # campo equivocado
])
def test_estructurada_un_valor_o_un_papel_falso_contradice(frase, campos):
    assert ve(frase, campos)["veredicto"] == CONTRADICE


def test_estructurada_sigue_aplicando_el_vocabulario_cerrado_y_las_causas():
    c = E_BUENA[1]["campos"]
    assert ve(E_BUENA[1]["frase"].replace("baja", "siempre baja"), c)["veredicto"] == NO_COMPROBABLE
    assert ve(E_BUENA[1]["frase"].rstrip(".") + " y el equipo recuperó el balón.", c)["veredicto"] == NO_COMPROBABLE
    assert ve("El defensor se aleja del poseedor y por eso el espacio baja de 23,5 % a 17,6 %.",
              ["cambio_distancia", "espacio_original", "espacio_contrafactual"])["veredicto"] == NO_COMPROBABLE
    assert ve("Fue una jugada interesante.", [])["veredicto"] == NO_COMPROBABLE
    # Un número que coincide con un campo declarado no basta si la frase no lo ata.
    assert ve("El espacio del poseedor ronda 23,5 %.", ["espacio_original"])["veredicto"] == NO_COMPROBABLE


def test_estructurada_nunca_acepta_lo_que_la_via_libre_rechaza():
    frases = [f for f, _ in SIETE_HUECOS] + [BUENA.replace("36,9 m", "38,9 m"), "C. Tres tiene el balón."]
    for fr in frases:
        assert not aceptada(comprobar_libre(S, fr))
        usados = sorted({c for r in comprobar_libre(S, fr) for c in r["campos_usados"]})
        assert ve(fr, usados)["veredicto"] != RESPALDADA


def test_estructurada_con_los_campos_que_usa_la_via_libre_coincide_con_ella():
    for fr in partir_frases(BUENA):
        libre = comprobar_libre(S, fr)[0]
        assert ve(fr, libre["campos_usados"])["veredicto"] == libre["veredicto"] == RESPALDADA


def test_la_firma_antigua_sigue_valiendo():
    assert comprobar(BUENA, S) == comprobar_libre(S, BUENA)
