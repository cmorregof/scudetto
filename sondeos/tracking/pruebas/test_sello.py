"""Pruebas pequeñas de cada regla del sello (`sello.py`). Situación inventada."""
import pytest

from sondeos.tracking.sello import (RECHAZADA, SELLADA, coincide, comprobar_sello,
                                    variantes_equipo, variantes_nombre)

S = {
    "id": "1:1", "partido": {"match_id": 1, "equipo_local": "Sydney FC", "equipo_visitante": "Adelaide United"},
    "periodo": 2, "minuto": 79,
    "poseedor": {"player_id": 1, "nombre": "A. Cáceres", "dorsal": 17, "equipo": "Sydney FC", "detectado": True},
    "defensor": {"player_id": 2, "nombre": "J. Yull", "dorsal": 12, "equipo": "Adelaide United", "detectado": True},
    "jugadores_detectados": 19, "jugadores_extrapolados": 3,
    "distancia_poseedor_defensor_m": 3.47, "distancia_contrafactual_m": 5.17,
    "distancia_poseedor_porteria_m": 56.98, "paso_m": 2.0, "radio_zona_m": 20.0,
    "direcciones_evaluadas": 8, "direcciones_que_reducen": 3,
    "espacio_original": 0.7031, "espacio_contrafactual": 0.6441, "reduccion": 0.059,
    "direccion_optima": "en diagonal hacia su portería y la banda izquierda",
    "cambio_distancia": "se aleja del poseedor",
}
# La misma situación con reducción negativa y el defensor que se acerca.
N = {**S, "espacio_original": 0.4396, "espacio_contrafactual": 0.4406, "reduccion": -0.0011,
     "direcciones_que_reducen": 0, "distancia_contrafactual_m": 2.1,
     "cambio_distancia": "se acerca al poseedor", "direccion_optima": "hacia la portería rival"}


def v(frase, campos, s=S):
    return comprobar_sello(s, [{"frase": frase, "campos": campos, "tipo": "x"}])[0]


def sella(frase, campos, s=S):
    r = v(frase, campos, s)
    assert r["veredicto"] == SELLADA, r["motivos"]
    return r


def rechaza(frase, campos, s=S, motivo=""):
    r = v(frase, campos, s)
    assert r["veredicto"] == RECHAZADA
    assert any(motivo in m for m in r["motivos"]), r["motivos"]
    assert r["hechos"] == []
    return r


# -- forma de la salida ------------------------------------------------------------
def test_salida_y_hechos():
    r = sella("En el minuto 79, Cáceres tiene el balón.", ["minuto", "poseedor.nombre"])
    assert set(r) == {"frase", "veredicto", "motivos", "hechos"}
    assert r["hechos"] == [{"campo": "minuto", "valor": 79}, {"campo": "poseedor.nombre", "valor": "A. Cáceres"}]
    assert comprobar_sello(S, []) == []


def test_ignora_otras_claves():
    a = comprobar_sello(S, [{"frase": "Minuto 79.", "campos": ["minuto"], "tipo": "numero_alterado",
                             "por_que_es_falsa": "x"}])[0]
    assert a["veredicto"] == SELLADA


# -- rutas ---------------------------------------------------------------------------
def test_ruta_inexistente_rechaza():
    rechaza("Minuto 79.", ["minuto", "poseedor.altura"], motivo="ruta que no existe")


def test_ruta_sin_regla_rechaza():
    rechaza("Minuto 79.", ["minuto", "poseedor.player_id"], motivo="sin regla")


def test_sin_campos_rechaza():
    rechaza("El defensor se mueve.", [], motivo="no declara")


# -- tolerancia ----------------------------------------------------------------------
@pytest.mark.parametrize("v_, n, d, mod, ok", [
    (70.31, 70.3, 1, "", True), (70.31, 70, 0, "", True), (70.31, 70.4, 1, "", False),
    (70.31, 71, 0, "", False), (62.55, 62.6, 1, "", True),
    (38.76, 38, 0, "aprox", True), (38.76, 37, 0, "aprox", False),
    (4.86, 5, 0, "casi", True), (0.19, 2, 0, "casi", False), (5.0, 5, 0, "casi", False),
    (40.05, 40, 0, "poco_mas", True), (41.5, 40, 0, "poco_mas", False),
    (7.84, 8, 0, "mas", False), (8.2, 8, 0, "mas", True),
    (27.72, 25, 0, "menos", False), (0.0, 1, 0, "ge", False), (49.37, 50, 0, "exacto", False),
])
def test_coincide(v_, n, d, mod, ok):
    assert coincide(v_, n, d, mod) is ok


def test_porcentaje_frente_a_fraccion():
    sella("Sydney FC controla el 70,3 % de la zona.", ["poseedor.equipo", "espacio_original"])
    sella("Sydney FC controla el 70 % de la zona.", ["poseedor.equipo", "espacio_original"])
    rechaza("Sydney FC controla el 73,0 % de la zona.", ["poseedor.equipo", "espacio_original"],
            motivo="número que no coincide")
    sella("El espacio original es 0,7031.", ["espacio_original"])


def test_reduccion_en_puntos_y_no_en_porcentaje():
    sella("Es una reducción de 5,9 puntos.", ["reduccion"])
    sella("Son casi 6 puntos porcentuales menos.", ["reduccion"])
    sella("El control cae unos 6 puntos (5,90).", ["reduccion"])
    rechaza("Es una reducción de 59 puntos.", ["reduccion"], motivo="número que no coincide")
    rechaza("El espacio cae un 5,9 % respecto al inicial.", ["reduccion"], motivo="número que no coincide")


def test_decimas_de_punto():
    s = {**S, "espacio_contrafactual": 0.7012, "reduccion": 0.0019}
    sella("Son unas dos décimas de punto menos.", ["reduccion"], s)
    rechaza("Le quita casi dos puntos de control.", ["reduccion"], s)


def test_comparadores():
    sella("La reducción supera los 5 puntos.", ["reduccion"])
    rechaza("La reducción supera los 6 puntos.", ["reduccion"])
    rechaza("El control baja más de 6 puntos.", ["reduccion"])
    sella("Tras el paso el control cae por debajo del 65 %.", ["espacio_contrafactual"])
    rechaza("Tras el paso el control cae por debajo del 64 %.", ["espacio_contrafactual"])
    sella("Sydney FC controla algo más del 70 % de la zona.", ["poseedor.equipo", "espacio_original"])
    sella("Sydney FC controla más de dos tercios de la zona.", ["poseedor.equipo", "espacio_original"])
    rechaza("Sydney FC controla menos de la mitad de la zona.", ["poseedor.equipo", "espacio_original"])


def test_diferencia_no_es_comparador():
    sella("El control quedaría en el 64,4 %, unos 6 puntos por debajo del 70,3 % inicial.",
          ["espacio_contrafactual", "reduccion", "espacio_original"])


def test_derivados_no_admitidos():
    rechaza("Yull gana 1,7 m de distancia.", ["distancia_poseedor_defensor_m", "distancia_contrafactual_m"])
    rechaza("El espacio cae un 8,4 % de su valor.", ["espacio_original", "espacio_contrafactual"])


# -- nombres -------------------------------------------------------------------------
def test_variantes():
    assert variantes_nombre("L. Thomas") == ["L. Thomas", "Thomas"]
    assert variantes_nombre("F. De Vries") == ["F. De Vries", "De Vries", "Vries"]
    assert variantes_nombre("Roderick Miranda") == ["Roderick Miranda", "Miranda"]
    assert variantes_equipo("Sydney FC") == ["Sydney FC", "Sydney"]


def test_apellido_sin_inicial():
    sella("Yull es el defensor.", ["defensor.nombre"])
    rechaza("Yull es el defensor.", [], motivo="no declara")
    rechaza("Yull es el defensor.", ["poseedor.nombre"], motivo="sin campo declarado")


def test_nombre_ajeno_rechaza():
    rechaza("En el minuto 79 aparece Messi.", ["minuto"], motivo="nombre que no está")


def test_nombre_solo_no_es_hecho():
    rechaza("La jugada de Cáceres terminó en un remate a puerta.", ["poseedor.nombre"], motivo="un nombre solo")


# -- papeles -------------------------------------------------------------------------
def test_quien_tiene_el_balon():
    sella("Cáceres tiene el balón.", ["poseedor.nombre"])
    sella("El balón lo tiene Cáceres.", ["poseedor.nombre"])
    rechaza("Yull tiene el balón.", ["defensor.nombre"], motivo="papel")
    rechaza("Yull tiene el balón y Cáceres es el defensor.", ["defensor.nombre", "poseedor.nombre"], motivo="papel")
    sella("El paso aleja a Yull del balón.", ["defensor.nombre", "cambio_distancia"])


def test_identidad_de_papel():
    sella("El defensor es J. Yull, dorsal 12 de Adelaide United.",
          ["defensor.nombre", "defensor.dorsal", "defensor.equipo"])
    sella("J. Yull, el 12 de Adelaide United, es el defensor.",
          ["defensor.nombre", "defensor.dorsal", "defensor.equipo"])
    rechaza("Cáceres es el defensor de Adelaide United.", ["poseedor.nombre", "defensor.equipo"], motivo="papel")
    rechaza("El poseedor es Yull.", ["defensor.nombre"], motivo="papel")


def test_espacio_y_movimiento_tienen_dueño():
    rechaza("El espacio de Yull es del 70,3 %.", ["defensor.nombre", "espacio_original"], motivo="papel")
    rechaza("Yull dispone del 70,3 % de la zona.", ["defensor.nombre", "espacio_original"], motivo="papel")
    rechaza("Cáceres da un paso de 2 m hacia atrás.", ["poseedor.nombre", "paso_m"], motivo="papel")


# -- equipos -------------------------------------------------------------------------
def test_equipo_por_aposicion():
    sella("J. Yull (Adelaide United, 12) está a 3,47 m.",
          ["defensor.nombre", "defensor.equipo", "defensor.dorsal", "distancia_poseedor_defensor_m"])
    rechaza("Yull juega para Sydney FC.", ["defensor.nombre", "poseedor.equipo"], motivo="equipo")
    rechaza("Cáceres tiene el balón para Adelaide United.", ["poseedor.nombre", "defensor.equipo"], motivo="equipo")


def test_espacio_es_del_equipo_del_poseedor():
    rechaza("Adelaide United controla el 70,3 % de la zona.", ["defensor.equipo", "espacio_original"], motivo="equipo")
    rechaza("Tras el paso de Yull, Adelaide United pasa a controlar el 64,4 %.",
            ["defensor.nombre", "defensor.equipo", "espacio_contrafactual"], motivo="equipo")
    sella("Yull, el 12 de Adelaide United, reduce el espacio de Cáceres.",
          ["defensor.nombre", "defensor.dorsal", "defensor.equipo", "poseedor.nombre"])


def test_local_y_visitante():
    sella("Sydney FC juega de local.", ["poseedor.equipo", "partido.equipo_local"])
    rechaza("Adelaide United era el equipo local.", ["defensor.equipo", "partido.equipo_local"])
    rechaza("Sydney FC tiene el balón.", ["partido.equipo_local"], motivo="no usa")
    sella("Sydney FC contra Adelaide United, minuto 79.",
          ["partido.equipo_local", "partido.equipo_visitante", "minuto"])
    rechaza("Adelaide United contra Sydney FC.", ["partido.equipo_local", "partido.equipo_visitante"])


def test_equipo_sin_declarar():
    rechaza("Sydney FC controla el 70,3 % de la zona.", ["espacio_original"], motivo="equipo sin campo")


# -- dorsal, minuto, periodo ---------------------------------------------------------
def test_dorsal_atado_al_jugador():
    sella("A. Cáceres (17) tiene el balón.", ["poseedor.nombre", "poseedor.dorsal"])
    sella("El 17 de Sydney FC tiene el balón.", ["poseedor.dorsal", "poseedor.equipo"])
    rechaza("Yull lleva el dorsal 17.", ["defensor.nombre", "poseedor.dorsal"])
    rechaza("Cáceres lleva el dorsal 12.", ["poseedor.nombre", "poseedor.dorsal"])


def test_minuto():
    sella("Con 79 minutos jugados, Cáceres tiene el balón.", ["minuto", "poseedor.nombre"])
    sella("En el 79, el poseedor es Cáceres.", ["minuto", "poseedor.nombre"])
    rechaza("Con el reloj en el minuto 56, Cáceres tiene el balón.", ["minuto", "poseedor.nombre"])


def test_periodo():
    sella("Minuto 79 del segundo tiempo.", ["minuto", "periodo"])
    sella("Minuto 79, ya en la segunda parte.", ["minuto", "periodo"])
    rechaza("Minuto 79 de la primera mitad.", ["minuto", "periodo"], motivo="periodo")
    rechaza("Minuto 79 del segundo tiempo.", ["minuto"], motivo="periodo sin campo")
    rechaza("Minuto 79.", ["minuto", "periodo"], motivo="no usa")


# -- distancias y antes o después ----------------------------------------------------
def test_distancia_a_porteria():
    sella("Cáceres está a 56,98 m de la portería que ataca.", ["poseedor.nombre", "distancia_poseedor_porteria_m"])
    sella("Cáceres está a unos 57 metros del arco rival.", ["poseedor.nombre", "distancia_poseedor_porteria_m"])
    rechaza("Cáceres está a 56,98 m de su propia portería.", ["poseedor.nombre", "distancia_poseedor_porteria_m"])
    rechaza("Cáceres está a 56,98 m del defensor.", ["poseedor.nombre", "distancia_poseedor_porteria_m"])
    rechaza("Yull está a 56,98 m de la portería.", ["defensor.nombre", "distancia_poseedor_porteria_m"])


def test_magnitud_cruzada():
    rechaza("Cáceres está a 3,47 m de la portería rival.", ["poseedor.nombre", "distancia_poseedor_defensor_m"])
    rechaza("Cáceres está a 3,47 m de la línea de fondo.", ["poseedor.nombre", "distancia_poseedor_defensor_m"])
    rechaza("Cáceres está a 20 m de la portería rival.", ["poseedor.nombre", "radio_zona_m"])
    rechaza("Yull se aleja 2 m del poseedor.", ["defensor.nombre", "paso_m", "cambio_distancia"])
    rechaza("El paso lo deja a menos de 2 m de Cáceres.", ["paso_m", "poseedor.nombre"])


def test_antes_y_despues_en_distancias():
    sella("El defensor está a 3,47 m; con 2 m hacia atrás y la banda izquierda queda a 5,17 m.",
          ["distancia_poseedor_defensor_m", "paso_m", "direccion_optima", "distancia_contrafactual_m"])
    rechaza("Después del movimiento, Yull queda a 3,47 m del poseedor.",
            ["defensor.nombre", "distancia_poseedor_defensor_m"])
    rechaza("Yull está a 5,17 m de Cáceres antes del movimiento.",
            ["defensor.nombre", "poseedor.nombre", "distancia_contrafactual_m"])
    rechaza("Yull está a 5,17 m de Cáceres.", ["defensor.nombre", "poseedor.nombre", "distancia_contrafactual_m"])
    sella("La distancia pasa de 3,47 a 5,17 m.", ["distancia_poseedor_defensor_m", "distancia_contrafactual_m"])
    rechaza("La distancia pasa de 5,17 a 3,47 m.", ["distancia_poseedor_defensor_m", "distancia_contrafactual_m"])
    sella("Yull queda a 5,17 m en lugar de 3,47 m.",
          ["defensor.nombre", "distancia_contrafactual_m", "distancia_poseedor_defensor_m"])


def test_antes_y_despues_en_espacio():
    sella("El control baja del 70,3 % al 64,4 %.", ["espacio_original", "espacio_contrafactual"])
    rechaza("Antes del movimiento, Sydney FC controla el 64,4 %.", ["poseedor.equipo", "espacio_contrafactual"])
    rechaza("El espacio original es 64,4 %.", ["espacio_contrafactual"])
    rechaza("Tras el paso, el control queda en 70,3 %.", ["espacio_original"])
    sella("Antes del movimiento, Sydney FC controla el 70,3 %.", ["poseedor.equipo", "espacio_original"])


def test_signo_del_cambio():
    rechaza("Tras el movimiento, el control sube al 64,4 %.", ["espacio_contrafactual"])
    rechaza("Con el paso, Sydney FC gana 5,9 puntos de control.", ["poseedor.equipo", "reduccion"])
    sella("El control sube a 44,1 %: la reducción es negativa, de una décima de punto (−0,11).",
          ["espacio_contrafactual", "reduccion"], N)
    rechaza("El paso reduce el espacio en 0,1 puntos.", ["reduccion"], N)
    sella("El control cae del 70,3 % al 64,4 % (−5,9 puntos).",
          ["espacio_original", "espacio_contrafactual", "reduccion"])


def test_radio_y_paso():
    sella("Su equipo controla el 70,3 % de la zona de 20 m por delante.", ["espacio_original", "radio_zona_m"])
    sella("Moverlo 2 m hacia atrás y la banda izquierda deja el control en 64,4 %.",
          ["paso_m", "direccion_optima", "espacio_contrafactual"])
    rechaza("La zona tiene 2 m de radio y el paso es de 20 m.", ["paso_m", "radio_zona_m"])


def test_unidad_elidida():
    sella("Yull está a 3,47 metros; tras un paso de 2 metros, a 5,17.",
          ["defensor.nombre", "distancia_poseedor_defensor_m", "paso_m", "distancia_contrafactual_m"])


# -- conteos -------------------------------------------------------------------------
def test_direcciones_con_letras_y_orden():
    sella("Tres de las ocho direcciones evaluadas reducen el espacio.",
          ["direcciones_que_reducen", "direcciones_evaluadas"])
    sella("De las 8 direcciones evaluadas, 3 le quitan espacio a Cáceres.",
          ["direcciones_evaluadas", "direcciones_que_reducen", "poseedor.nombre"])
    rechaza("Seis de las ocho direcciones reducen el espacio.", ["direcciones_que_reducen", "direcciones_evaluadas"])
    rechaza("De las 3 direcciones evaluadas, 8 reducen el espacio.",
            ["direcciones_evaluadas", "direcciones_que_reducen"])
    rechaza("Las ocho direcciones reducen el espacio.", ["direcciones_evaluadas", "direcciones_que_reducen"],
            motivo="no usa")


def test_ninguna_vale_cero_y_al_menos():
    sella("Ninguna de las ocho direcciones evaluadas reduce el espacio.",
          ["direcciones_que_reducen", "direcciones_evaluadas"], N)
    rechaza("Ninguna de las ocho direcciones reduce el espacio.",
            ["direcciones_que_reducen", "direcciones_evaluadas"])
    rechaza("Al menos una de las direcciones reduce el espacio.", ["direcciones_que_reducen"], N)
    sella("Al menos una de las direcciones reduce el espacio.", ["direcciones_que_reducen"])


def test_fraccion_de_direcciones():
    s = {**S, "direcciones_que_reducen": 4}
    sella("La mitad de las direcciones evaluadas, 4 de 8, reducen el espacio.",
          ["direcciones_que_reducen", "direcciones_evaluadas"], s)
    rechaza("La mitad de las direcciones reduce el espacio.", ["direcciones_que_reducen", "direcciones_evaluadas"])
    rechaza("Más de la mitad de las direcciones reducen el espacio.",
            ["direcciones_que_reducen", "direcciones_evaluadas"], s)


def test_jugadores_detectados_y_extrapolados():
    sella("El cuadro tiene 19 jugadores detectados y 3 extrapolados.",
          ["jugadores_detectados", "jugadores_extrapolados"])
    rechaza("El cuadro tiene 19 jugadores extrapolados y 3 detectados.",
            ["jugadores_detectados", "jugadores_extrapolados"])
    sella("De los 22 jugadores, 19 están detectados y 3 extrapolados.",
          ["jugadores_detectados", "jugadores_extrapolados"])
    rechaza("Los 22 jugadores aparecen detectados.", ["jugadores_detectados"])


# -- dirección y cambio de distancia -------------------------------------------------
def test_direccion():
    sella("La dirección óptima es en diagonal hacia su propia portería y la banda izquierda.", ["direccion_optima"])
    rechaza("La dirección óptima es hacia la banda izquierda.", ["direccion_optima"], motivo="dirección")
    rechaza("La dirección óptima es en diagonal hacia la portería rival y la banda izquierda.",
            ["direccion_optima"], motivo="dirección")
    rechaza("Yull se abre hacia la banda.", ["defensor.nombre", "direccion_optima"], motivo="dirección")
    rechaza("Yull se mueve en diagonal.", ["defensor.nombre", "direccion_optima"], motivo="vaga")
    rechaza("Yull va hacia su portería y la banda izquierda.", ["defensor.nombre"], motivo="dirección sin campo")
    s = {**S, "direccion_optima": "hacia su portería"}
    sella("Yull retrocede 2 m.", ["defensor.nombre", "direccion_optima", "paso_m"], s)
    rechaza("Yull retrocede 2 m en diagonal.", ["defensor.nombre", "direccion_optima", "paso_m"], s)


def test_porteria_de_una_distancia_no_es_direccion():
    sella("Cáceres está a 56,98 m de la portería rival.", ["poseedor.nombre", "distancia_poseedor_porteria_m"])


def test_cambio_de_distancia():
    sella("Yull se aleja de Cáceres hasta 5,17 m.",
          ["defensor.nombre", "cambio_distancia", "poseedor.nombre", "distancia_contrafactual_m"])
    rechaza("Yull se acerca al poseedor y queda a 5,17 m.",
            ["defensor.nombre", "cambio_distancia", "distancia_contrafactual_m"], motivo="cambio de distancia")
    rechaza("Yull se aleja del poseedor.", ["defensor.nombre"], motivo="cambio de distancia sin campo")
    sella("El defensor más cercano es Yull.", ["defensor.nombre"])


# -- declaración y uso ---------------------------------------------------------------
def test_campo_declarado_sin_usar_rechaza():
    rechaza("Es una reducción de 5,9 puntos.", ["reduccion", "espacio_original"], motivo="no usa: espacio_original")


def test_un_numero_no_sirve_a_dos_campos():
    s = {**S, "distancia_poseedor_defensor_m": 2.0}
    rechaza("El defensor está a 2 m.", ["distancia_poseedor_defensor_m", "paso_m"], s, motivo="no usa")


def test_atomo_sin_campo_declarado_rechaza():
    rechaza("En el minuto 79 el control es del 70,3 %.", ["minuto"], motivo="número que no coincide")


# -- marcas --------------------------------------------------------------------------
@pytest.mark.parametrize("frase, campos, clase", [
    ("Yull se aleja porque Cáceres acelera.", ["defensor.nombre", "cambio_distancia", "poseedor.nombre"], "causa"),
    ("Yull retrocede hacia su portería y la banda izquierda para proteger la espalda.",
     ["defensor.nombre", "direccion_optima"], "intención"),
    ("Yull debería alejarse del poseedor.", ["defensor.nombre", "cambio_distancia"], "intención"),
    ("Yull no se aleja del poseedor.", ["defensor.nombre", "cambio_distancia"], "negación"),
    ("Yull siempre se aleja del poseedor.", ["defensor.nombre", "cambio_distancia"], "universal"),
    ("Yull estaba demasiado lejos, a 3,47 m.", ["defensor.nombre", "distancia_poseedor_defensor_m"], "valoración"),
    ("Es una reducción de 5,9 puntos, la mayor del partido.", ["reduccion"], "universal"),
])
def test_marcas_rechazan(frase, campos, clase):
    rechaza(frase, campos, motivo="marca de " + clase)


def test_asi_que_y_hace_que_no_son_marcas():
    sella("Queda a 5,17 m, así que se aleja.", ["distancia_contrafactual_m", "cambio_distancia"])
    sella("El paso hace que Yull se aleje hasta 5,17 m.",
          ["defensor.nombre", "cambio_distancia", "distancia_contrafactual_m"])


def test_no_llega_es_comparador():
    sella("Tras el paso, el control no llega al 65 %.", ["espacio_contrafactual"])


def test_una_frase_rara_no_rompe():
    r = comprobar_sello(S, [{"frase": "", "campos": ["minuto"]}, {"frase": "((( 3,,4 %% m", "campos": None}])
    assert [x["veredicto"] for x in r] == [RECHAZADA, RECHAZADA]
