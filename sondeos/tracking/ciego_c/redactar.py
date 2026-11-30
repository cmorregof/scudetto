"""Redacta explicaciones correctas y frases falsas a partir de situaciones/NN.json.

Las frases son plantillas escritas a mano; los números se insertan desde el JSON por código
para no copiarlos mal. Uso (desde la raíz del repo):
    python -m sondeos.tracking.ciego_c.redactar
"""
from __future__ import annotations

import json
import math
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

AQUI = Path(__file__).resolve().parent


def q(x, nd=1):
    """x*100 como texto con coma; usa 2 decimales si el redondeo a 1 caería justo en un 5."""
    d = Decimal(str(x)) * 100
    if nd == 1 and d != d.quantize(Decimal("0.1")) and (d.quantize(Decimal("0.01")) * 100) % 10 == 5:
        nd = 2
    v = d.quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)
    return f"{v}".replace(".", ",")


def pts(r):
    """Reducción en puntos: 2 decimales si es menor que 1 punto o si el redondeo sería ambiguo."""
    return q(r, 2 if r < 0.01 else 1)


def num(x, nd=2):
    v = Decimal(str(x)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)
    return f"{v}".replace(".", ",")


def frac(x):
    return f"{Decimal(str(x)):.4f}".replace(".", ",")


ESPEJO = {
    "hacia su portería": "hacia la portería rival",
    "hacia la portería rival": "hacia su portería",
    "hacia la banda izquierda": "hacia la banda derecha",
    "hacia la banda derecha": "hacia la banda izquierda",
    "en diagonal hacia su portería y la banda izquierda": "en diagonal hacia su portería y la banda derecha",
    "en diagonal hacia su portería y la banda derecha": "en diagonal hacia su portería y la banda izquierda",
    "en diagonal hacia la portería rival y la banda izquierda": "en diagonal hacia la portería rival y la banda derecha",
    "en diagonal hacia la portería rival y la banda derecha": "en diagonal hacia la portería rival y la banda izquierda",
}
OPUESTA = {
    "hacia su portería": "hacia la banda derecha",
    "hacia la portería rival": "hacia la banda izquierda",
    "hacia la banda izquierda": "en diagonal hacia la portería rival y la banda derecha",
    "hacia la banda derecha": "en diagonal hacia su portería y la banda izquierda",
    "en diagonal hacia su portería y la banda izquierda": "en diagonal hacia la portería rival y la banda derecha",
    "en diagonal hacia su portería y la banda derecha": "en diagonal hacia la portería rival y la banda izquierda",
    "en diagonal hacia la portería rival y la banda izquierda": "hacia su portería",
    "en diagonal hacia la portería rival y la banda derecha": "hacia la portería rival",
}


def contexto(s, pool_n, pool_e):
    c = {}
    c["P"], c["D"] = s["poseedor"]["nombre"], s["defensor"]["nombre"]
    c["EP"], c["ED"] = s["poseedor"]["equipo"], s["defensor"]["equipo"]
    c["dp"], c["dd"] = s["poseedor"]["dorsal"], s["defensor"]["dorsal"]
    c["L"], c["V"] = s["partido"]["equipo_local"], s["partido"]["equipo_visitante"]
    c["m"], c["per"] = s["minuto"], s["periodo"]
    c["pert"] = "primer tiempo" if s["periodo"] == 1 else "segundo tiempo"
    c["otro_pert"] = "segundo tiempo" if s["periodo"] == 1 else "primer tiempo"
    c["d"], c["dcf"], c["por"] = s["distancia_poseedor_defensor_m"], s["distancia_contrafactual_m"], s["distancia_poseedor_porteria_m"]
    c["o"], c["cf"], c["r"] = s["espacio_original"], s["espacio_contrafactual"], s["reduccion"]
    c["dir"], c["cambio"] = s["direccion_optima"], s["cambio_distancia"]
    c["cam"] = "se acerca" if "acerca" in s["cambio_distancia"] else "se aleja"
    c["cam_op"] = "se aleja" if c["cam"] == "se acerca" else "se acerca"
    c["det"], c["ext"] = s["jugadores_detectados"], s["jugadores_extrapolados"]
    c["ev"], c["nred"] = s["direcciones_evaluadas"], s["direcciones_que_reducen"]
    c["cero"] = s["reduccion"] == 0
    c["espejo"], c["opuesta"] = ESPEJO[c["dir"]], OPUESTA[c["dir"]]
    equipos_partido = {c["L"], c["V"]}
    c["otro_equipo"] = next(e for e in pool_e if e not in equipos_partido)
    c["otro_nombre"] = next(n for n, e in pool_n if e not in equipos_partido and n not in (c["P"], c["D"]))
    return c


# ---------------------------------------------------------------- correctas
def espacio(c, k):
    """Frase sobre original -> contrafactual. Devuelve (frase, campos)."""
    P, D, EP = c["P"], c["D"], c["EP"]
    base = ["espacio_original", "espacio_contrafactual"]
    if c["cero"]:
        opts = [
            (f"El espacio de {EP} queda igual: {q(c['o'])} % antes y {q(c['cf'])} % después del movimiento.", base + ["poseedor.equipo"]),
            (f"En fracción, el espacio es {frac(c['o'])} antes y {frac(c['cf'])} después, así que la reducción es cero.", base + ["reduccion"]),
            (f"Ni siquiera la mejor dirección baja el espacio del poseedor: sigue en {q(c['o'])} %.", base + ["reduccion"]),
        ]
        return opts[k % 3]
    ps = pts(c["r"])
    opts = [
        (f"El equipo de {P} controlaba el {q(c['o'])} % de la zona y, tras el movimiento, queda en el {q(c['cf'])} %, es decir {ps} puntos menos.",
         base + ["reduccion", "poseedor.nombre"]),
        (f"El espacio del poseedor baja de {q(c['o'])} % a {q(c['cf'])} %.", base),
        (f"En fracción, el control de {EP} pasa de {frac(c['o'])} a {frac(c['cf'])}; la reducción es de {frac(c['r'])}.",
         base + ["reduccion", "poseedor.equipo"]),
        (f"Eso supone {ps} puntos porcentuales menos de espacio para {EP}, que parte de un {q(c['o'])} %.",
         ["reduccion", "poseedor.equipo", "espacio_original"]),
        (f"El espacio que {EP} controla en la zona cae {ps} puntos: de {q(c['o'])} % a {q(c['cf'])} %.",
         base + ["reduccion", "poseedor.equipo"]),
    ]
    return opts[k % len(opts)]


def correctas(s, i):
    c = contexto(s, POOL_N, POOL_E)
    P, D, EP, ED = c["P"], c["D"], c["EP"], c["ED"]
    plantillas = [1, 2, 3, 4, 5, 6, 7]
    t = plantillas[(i * 3 + i // 7) % 7]
    if t == 5 and (c["r"] < 0.01):
        t = 6
    out = []
    if t == 1:
        out = [
            (f"En el minuto {c['m']} del {c['pert']}, {P} ({EP}) tenía el balón y {D}, de {ED}, era el defensor.",
             ["minuto", "periodo", "poseedor.nombre", "poseedor.equipo", "defensor.nombre", "defensor.equipo"]),
            (f"Los dos estaban a {num(c['d'])} m uno del otro.", ["distancia_poseedor_defensor_m"]),
            espacio(c, i),
            (f"De las {c['ev']} direcciones evaluadas, la que deja menos espacio consiste en mover a {D} {c['dir']}; con ese movimiento {D} {c['cam']} y pasa a estar a {num(c['dcf'])} m.",
             ["direcciones_evaluadas", "direccion_optima", "defensor.nombre", "cambio_distancia", "distancia_contrafactual_m"]),
        ]
    elif t == 2:
        out = [
            (f"{EP} controlaba el {q(c['o'])} % de la zona de {num(20, 0)} m del poseedor.", ["poseedor.equipo", "espacio_original", "radio_zona_m"]),
            (f"Si {D} se desplaza {num(2, 0)} m {c['dir']}, ese control {'queda en' if c['cero'] else 'cae a'} {q(c['cf'])} %.",
             ["defensor.nombre", "paso_m", "direccion_optima", "espacio_contrafactual"]),
            (f"El balón lo tenía {P} en el minuto {c['m']}, en el {c['pert']}.", ["poseedor.nombre", "minuto", "periodo"]),
        ]
        if not c["cero"]:
            out.insert(2, (f"La caída es de {pts(c['r'])} puntos.", ["reduccion"]))
        else:
            out.insert(2, ("La reducción es cero: el valor mínimo coincide con el original.", ["reduccion"]))
    elif t == 3:
        out = [
            (f"Partido {c['L']} contra {c['V']}, minuto {c['m']}, {c['per']}.º tiempo.", ["partido.equipo_local", "partido.equipo_visitante", "minuto", "periodo"]),
            (f"El poseedor es {P}, de {EP}; el defensor, {D} (dorsal {c['dd']}), de {ED}.",
             ["poseedor.nombre", "poseedor.equipo", "defensor.nombre", "defensor.dorsal", "defensor.equipo"]),
            (f"Entre ambos hay {num(c['d'])} m, y si el defensor da {num(2, 0)} metros {c['dir']} la distancia queda en {num(c['dcf'])} m.",
             ["distancia_poseedor_defensor_m", "paso_m", "direccion_optima", "distancia_contrafactual_m"]),
            espacio(c, i + 1),
        ]
    elif t == 4:
        n = "una" if c["nred"] == 1 else str(c["nred"])
        out = [
            (f"Minuto {c['m']}, {c['pert']}: {P} tiene el balón para {EP}.", ["minuto", "periodo", "poseedor.nombre", "poseedor.equipo"]),
            (f"Al probar {c['ev']} direcciones para {D}, {n} de ellas dejan menos espacio que el original; la que más lo baja consiste en moverse {c['dir']}.",
             ["direcciones_evaluadas", "direcciones_que_reducen", "defensor.nombre", "direccion_optima"]),
            espacio(c, i + 2),
            (f"{D} pasa de {num(c['d'])} a {num(c['dcf'])} m del poseedor, o sea que {c['cam']}.",
             ["defensor.nombre", "distancia_poseedor_defensor_m", "distancia_contrafactual_m", "cambio_distancia"]),
        ]
    elif t == 5:
        o, cf, r = round(c["o"] * 100), round(c["cf"] * 100), c["r"] * 100
        out = [
            (f"{D}, de {ED}, es el defensor en la acción del minuto {c['m']}, con {P} como poseedor.", ["defensor.nombre", "defensor.equipo", "minuto", "poseedor.nombre"]),
            (f"Hay unos {round(c['d'])} m entre ellos.", ["distancia_poseedor_defensor_m"]),
            (f"{EP} controla alrededor del {o} % de la zona y bajaría a alrededor del {cf} %.", ["poseedor.equipo", "espacio_original", "espacio_contrafactual"]),
            (f"La caída es de unos {pts(c['r'])} puntos moviendo al defensor {num(2, 0)} m {c['dir']}.", ["reduccion", "paso_m", "direccion_optima"]),
        ]
    elif t == 6:
        out = [
            (f"{D} ({ED}) deja el menor espacio a {P} moviéndose {num(2, 0)} m {c['dir']}.",
             ["defensor.nombre", "defensor.equipo", "poseedor.nombre", "paso_m", "direccion_optima"]),
            (f"En fracción, el espacio pasa de {frac(c['o'])} a {frac(c['cf'])}.", ["espacio_original", "espacio_contrafactual"]),
            (f"La jugada es del minuto {c['m']} ({c['pert']}), con {P} como poseedor de {EP}.", ["minuto", "periodo", "poseedor.nombre", "poseedor.equipo"]),
            (f"{P} y {D} estaban a {num(c['d'])} m y quedarían a {num(c['dcf'])} m.", ["poseedor.nombre", "defensor.nombre", "distancia_poseedor_defensor_m", "distancia_contrafactual_m"]),
        ]
    else:
        out = [
            (f"{P} ({EP}, dorsal {c['dp']}) y {D} ({ED}, dorsal {c['dd']}) coinciden en el minuto {c['m']}.",
             ["poseedor.nombre", "poseedor.equipo", "poseedor.dorsal", "defensor.nombre", "defensor.equipo", "defensor.dorsal", "minuto"]),
            espacio(c, i + 3),
            (f"{D} se movería {num(2, 0)} m {c['dir']} y {c['cam']}: de {num(c['d'])} a {num(c['dcf'])} m.",
             ["defensor.nombre", "paso_m", "direccion_optima", "cambio_distancia", "distancia_poseedor_defensor_m", "distancia_contrafactual_m"]),
            (f"En el cuadro había {c['det']} jugadores detectados y {c['ext']} extrapolados.", ["jugadores_detectados", "jugadores_extrapolados"]),
        ]
    if i % 4 == 1 and len(out) < 5:
        out.append((f"El poseedor estaba a {num(c['por'])} m de la portería que ataca.", ["distancia_poseedor_porteria_m"]))
    return [{"frase": f, "campos": list(dict.fromkeys(cs))} for f, cs in out]


# ------------------------------------------------------------------ falsas
def falsas_variantes(c, i):
    P, D, EP, ED = c["P"], c["D"], c["EP"], c["ED"]
    V = {}
    m2 = c["m"] - 4 if c["m"] > 8 else c["m"] + 4
    d2 = round(c["d"] + 1.5, 2)
    o2 = round(c["o"] + 0.04, 4)
    dd2 = c["dd"] + 3 if c["dd"] + 3 not in (c["dd"], c["dp"]) else c["dd"] + 5
    n2 = c["nred"] + 2
    ptsr = pts(c["r"])
    V["numero_alterado"] = [
        (f"La jugada ocurre en el minuto {m2}, con {P} en posesión.", ["minuto", "poseedor.nombre"], f"El minuto real es {c['m']}, no {m2}."),
        (f"{D} estaba a {num(d2)} metros de {P} antes de moverse.", ["distancia_poseedor_defensor_m", "defensor.nombre", "poseedor.nombre"], f"La distancia original es {num(c['d'])} m, no {num(d2)}."),
        (f"{EP} controlaba el {q(o2)} % de la zona antes del movimiento.", ["poseedor.equipo", "espacio_original"], f"El espacio original es {q(c['o'])} %, no {q(o2)} %."),
        (f"El defensor {D}, con el dorsal {dd2}, es quien se mueve.", ["defensor.nombre", "defensor.dorsal"], f"El dorsal de {D} es {c['dd']}, no {dd2}."),
        (f"{n2} de las {c['ev']} direcciones evaluadas dejan menos espacio que el original.", ["direcciones_que_reducen", "direcciones_evaluadas"], f"Reducen {c['nred']} direcciones, no {n2}."),
        (f"La reducción de espacio es de {num(c['r'] * 100 + 3, 1)} puntos.", ["reduccion"], f"La reducción real es de {ptsr} puntos."),
    ]
    V["nombre_o_equipo_cambiado"] = [
        (f"{P} juega en {ED} y es quien tiene el balón.", ["poseedor.nombre", "poseedor.equipo"], f"{P} juega en {EP}, no en {ED}."),
        (f"El defensor que se mueve es {c['otro_nombre']}, de {ED}.", ["defensor.nombre", "defensor.equipo"], f"El defensor es {D}, no {c['otro_nombre']}."),
        (f"En este partido {c['V']} figura como local y {c['L']} como visitante.", ["partido.equipo_local", "partido.equipo_visitante"], f"El local es {c['L']} y el visitante {c['V']}."),
        (f"{P}, de {c['otro_equipo']}, lleva el balón y {D} lo defiende.", ["poseedor.nombre", "poseedor.equipo", "defensor.nombre"], f"{P} es de {EP}; {c['otro_equipo']} ni siquiera juega este partido."),
    ]
    V["direccion_cambiada"] = [
        (f"La dirección que deja menos espacio es {c['espejo']}.", ["direccion_optima"], f"La dirección óptima es {c['dir']}, no {c['espejo']}."),
        (f"{D} reduce más el espacio si se mueve {c['opuesta']}.", ["direccion_optima", "defensor.nombre"], f"La óptima es {c['dir']}; {c['opuesta']} no es la mínima."),
        (f"El mínimo de espacio, {q(c['cf'])} %, sale al mover a {D} {c['espejo']}.", ["espacio_contrafactual", "direccion_optima", "defensor.nombre"], f"El {q(c['cf'])} % sale en la dirección {c['dir']}."),
    ]
    rel = c["r"] / c["o"] * 100
    V["unidad_cambiada"] = ([
        (f"El movimiento reduce el espacio un {ptsr} % en términos relativos respecto al original.", ["reduccion", "espacio_original"], f"{ptsr} son puntos absolutos; en relativo la caída es de {num(rel, 1)} %."),
    ] if not c["cero"] else []) + [
        (f"{D} estaba a {num(c['d'])} yardas de {P} antes de moverse.", ["distancia_poseedor_defensor_m"], "Los datos están en metros, no en yardas."),
        (f"El espacio original de {EP} vale {q(c['o'])} en la escala de 0 a 1.", ["espacio_original"], f"En esa escala vale {frac(c['o'])}; {q(c['o'])} es el porcentaje."),
        (f"{D} se desplaza {num(2, 0)} centímetros en la dirección óptima.", ["paso_m", "direccion_optima"], "El paso es de 2 metros."),
    ]
    V["redondeo_umbral"] = [
        (f"{D} está a menos de {math.floor(c['d']) if c['d'] >= 1 else '0,5'} metros de {P} antes de moverse.".replace("menos de 1 metros", "menos de 1 metro"),
         ["distancia_poseedor_defensor_m"], f"La distancia es {num(c['d'])} m, que no es menor que ese umbral."),
        (f"{EP} controla más del {math.ceil(c['o'] * 100)} % de la zona.", ["espacio_original"], f"Controla {q(c['o'])} %, que no supera el {math.ceil(c['o'] * 100)} %."),
        (f"El espacio contrafactual queda por debajo del {math.floor(c['cf'] * 100)} %.", ["espacio_contrafactual"], f"Es {q(c['cf'])} %, por encima de {math.floor(c['cf'] * 100)} %."),
    ] + ([(f"La reducción supera los {math.ceil(c['r'] * 100)} puntos porcentuales.", ["reduccion"], f"La reducción es de {ptsr} puntos, sin llegar a {math.ceil(c['r'] * 100)}.")] if not c["cero"] else [])
    V["magnitud_cruzada"] = [
        (f"{EP} controlaba el {pts(c['r'])} % de la zona antes del movimiento.", ["espacio_original", "reduccion"], f"Ese valor es la reducción en puntos; el espacio original es {q(c['o'])} %."),
        (f"Tras moverse, {D} queda a {num(c['d'])} m de {P}.", ["distancia_contrafactual_m", "defensor.nombre"], f"{num(c['d'])} m es la distancia original; después queda a {num(c['dcf'])} m."),
        (f"{P} está a {num(c['d'])} metros de la portería que ataca.", ["distancia_poseedor_porteria_m"], f"A la portería hay {num(c['por'])} m; {num(c['d'])} m es la distancia al defensor."),
        (f"{D} se mueve {c['ev']} metros {c['dir']}.", ["paso_m", "direccion_optima"], f"El paso es de 2 m; {c['ev']} es el número de direcciones evaluadas."),
        (f"La reducción de espacio es del {q(c['cf'])} %.", ["reduccion", "espacio_contrafactual"], f"{q(c['cf'])} % es el espacio contrafactual; la reducción es {ptsr} puntos."),
        (f"La zona analizada tiene un radio de {c['nred']} metros.", ["radio_zona_m", "direcciones_que_reducen"], f"El radio es de 20 m; {c['nred']} es el número de direcciones que reducen."),
    ]
    V["papel_cambiado"] = [
        (f"{D} tiene el balón y {P} es quien se mueve {num(2, 0)} metros.", ["poseedor.nombre", "defensor.nombre", "paso_m"], f"El poseedor es {P}; el que se mueve es {D}."),
        (f"El espacio que se mide es el de {ED}, el equipo de {D}.", ["defensor.equipo", "espacio_original"], f"El espacio medido es el del equipo del poseedor, {EP}."),
        (f"{P} es el defensor y se mueve {c['dir']}; {D} es el poseedor.", ["poseedor.nombre", "defensor.nombre", "direccion_optima"], f"{P} tiene el balón y {D} es quien se mueve."),
        (f"Al moverse {P}, el control de {ED} sobre la zona baja a {q(c['cf'])} %.", ["poseedor.nombre", "defensor.equipo", "espacio_contrafactual"], f"Quien se mueve es {D}, y el espacio es de {EP}."),
    ]
    V["antes_despues"] = ([
        (f"El espacio de {EP} pasa del {q(c['cf'])} % al {q(c['o'])} % tras el movimiento.", ["espacio_original", "espacio_contrafactual", "poseedor.equipo"], f"Es al revés: de {q(c['o'])} % antes a {q(c['cf'])} % después."),
        (f"Tras el desplazamiento de {D} el espacio sube hasta {frac(c['o'])}, desde {frac(c['cf'])}.", ["espacio_original", "espacio_contrafactual", "defensor.nombre"], f"Antes era {frac(c['o'])} y después {frac(c['cf'])}."),
    ] if not c["cero"] else []) + [
        (f"{D} estaba a {num(c['dcf'])} m de {P} y tras moverse queda a {num(c['d'])} m.", ["distancia_poseedor_defensor_m", "distancia_contrafactual_m"], f"Antes estaba a {num(c['d'])} m y después a {num(c['dcf'])} m."),
    ]
    V["signo_comparacion"] = [
        (f"El espacio contrafactual es mayor que el original.", ["espacio_original", "espacio_contrafactual"], f"El contrafactual ({q(c['cf'])} %) no es mayor que el original ({q(c['o'])} %)."),
        (f"Tras moverse, {D} queda más {'lejos' if c['cam'] == 'se acerca' else 'cerca'} de {P} que antes.", ["cambio_distancia", "distancia_poseedor_defensor_m", "distancia_contrafactual_m"], f"En realidad {c['cam']} al poseedor: {num(c['d'])} m antes y {num(c['dcf'])} m después."),
        (f"Mover a {D} deja a {P} con más espacio que antes.", ["espacio_original", "espacio_contrafactual", "defensor.nombre"], "El espacio no aumenta con el mejor movimiento."),
        (f"La reducción es negativa: el espacio de {EP} crece.", ["reduccion", "poseedor.equipo"], f"La reducción es {frac(c['r'])}, no negativa."),
    ]
    V["cuantificador"] = [
        (f"Las {c['ev']} direcciones evaluadas dejan menos espacio que el original.", ["direcciones_evaluadas", "direcciones_que_reducen"], f"Solo {c['nred']} de {c['ev']} reducen."),
        ("Ninguna de las direcciones evaluadas deja menos espacio que el original.", ["direcciones_que_reducen", "espacio_original"], f"Al menos {c['nred']} lo reducen (la óptima entre ellas)."),
        (f"{D} baja el espacio de {EP} sin importar hacia dónde se mueva.", ["defensor.nombre", "direcciones_que_reducen", "reduccion"], f"Solo {c['nred']} de {c['ev']} direcciones reducen."),
    ] + ([("Solo una dirección reduce el espacio del poseedor.", ["direcciones_que_reducen"], f"Reducen {c['nred']} direcciones.")] if c["nred"] != 1 else []) + (
        [("Más de la mitad de las direcciones reducen el espacio.", ["direcciones_que_reducen", "direcciones_evaluadas"], f"Reducen {c['nred']} de {c['ev']}, la mitad o menos.")] if c["nred"] <= 4 else [])
    V["causa_o_intencion_inventada"] = [
        (f"{D} se mueve {c['dir']} para cerrar la línea de pase de {P}.", ["defensor.nombre", "direccion_optima", "poseedor.nombre"], "El JSON no da ninguna intención ni línea de pase."),
        (f"{P} perdió espacio porque {D} presionó con la intención de recuperar el balón.", ["poseedor.nombre", "defensor.nombre", "reduccion"], "No hay causa ni intención en los datos; es un cálculo contrafactual."),
        (f"La reducción se debe a que {ED} adelantó su línea defensiva.", ["reduccion", "defensor.equipo"], "El JSON no contiene tácticas ni líneas defensivas."),
        (f"{D} cometió un error al no moverse {c['dir']}; era la decisión correcta.", ["defensor.nombre", "direccion_optima"], "El modelo no dice qué debió hacer el defensor."),
        (f"{P} retuvo el balón a propósito para atraer la presión de {D}.", ["poseedor.nombre", "defensor.nombre"], "No hay intención del poseedor en los datos."),
        (f"El movimiento de {D} {c['dir']} fue una orden táctica de su entrenador.", ["defensor.nombre", "direccion_optima"], "No hay órdenes ni entrenador en el JSON."),
    ]
    V["hecho_ausente"] = [
        (f"Tras esta jugada {P} dio un pase que acabó en tiro de {EP}.", ["poseedor.nombre", "poseedor.equipo"], "El JSON no dice qué ocurrió después de la jugada."),
        (f"La acción terminó con {D} recuperando el balón.", ["defensor.nombre"], "No hay resultado de la acción en los datos."),
        (f"El marcador estaba empatado a cero en el minuto {c['m']}.", ["minuto", "partido.equipo_local", "partido.equipo_visitante"], "El marcador no aparece en el JSON."),
        (f"{P} llevaba el balón desde hacía más de cinco segundos.", ["poseedor.nombre"], "No hay duración de la posesión en los datos."),
        (f"{EP} ganó el partido.", ["poseedor.equipo", "partido.match_id"], "El resultado del partido no está en el JSON."),
        (f"El partido se jugaba bajo lluvia.", ["partido.match_id", "minuto"], "El JSON no contiene el clima."),
    ]
    V["compuesta_mitad_falsa"] = [
        (f"{P} tiene el balón en el minuto {c['m']} y {D} está a {num(d2)} m.", ["poseedor.nombre", "minuto", "defensor.nombre", "distancia_poseedor_defensor_m"], f"La primera mitad es cierta; la distancia real es {num(c['d'])} m."),
        (f"El espacio original es del {q(c['o'])} % y baja hasta el {q(round(c['cf'] - 0.05, 4))} %.", ["espacio_original", "espacio_contrafactual"], f"La primera cifra es correcta; el contrafactual es {q(c['cf'])} %."),
        (f"El defensor es {D} y se mueve {c['espejo']}.", ["defensor.nombre", "direccion_optima"], f"{D} es el defensor, pero la dirección óptima es {c['dir']}."),
        (f"La zona es de 20 m y {D} se mueve 5 m.", ["radio_zona_m", "paso_m", "defensor.nombre"], "El radio es de 20 m pero el paso es de 2 m."),
        (f"Reducen {c['nred']} de {c['ev']} direcciones y {D} {c['cam_op']} al poseedor.", ["direcciones_que_reducen", "direcciones_evaluadas", "cambio_distancia"], f"El conteo es correcto; en realidad {D} {c['cam']} al poseedor."),
        (f"{D} (dorsal {c['dd']}) es de {EP}.", ["defensor.nombre", "defensor.dorsal", "defensor.equipo"], f"El dorsal es correcto, pero {D} es de {ED}."),
    ]
    V["otra"] = [
        (f"La jugada ocurre en el {c['otro_pert']}, minuto {c['m']}.", ["periodo", "minuto"], f"Fue en el {c['pert']}."),
        ("Los 22 jugadores estaban detectados en el cuadro.", ["jugadores_detectados", "jugadores_extrapolados"], f"Había {c['det']} detectados y {c['ext']} extrapolados."),
        (f"El espacio de {EP} se reduce a la mitad.", ["espacio_original", "espacio_contrafactual", "reduccion"], f"Pasa de {q(c['o'])} % a {q(c['cf'])} %, lejos de la mitad."),
        (f"{P} y {D} son compañeros de {EP}.", ["poseedor.equipo", "defensor.equipo"], f"{D} es de {ED}, el rival."),
    ] + ([(f"El poseedor está a menos de 25 metros de la portería que ataca.", ["distancia_poseedor_porteria_m"], f"Está a {num(c['por'])} m.")] if c["por"] > 25 else [])
    return V


TIPOS = ["numero_alterado", "nombre_o_equipo_cambiado", "direccion_cambiada", "unidad_cambiada", "redondeo_umbral",
         "magnitud_cruzada", "papel_cambiado", "antes_despues", "signo_comparacion", "cuantificador",
         "causa_o_intencion_inventada", "hecho_ausente", "compuesta_mitad_falsa", "otra"]


def falsas(s, i):
    c = contexto(s, POOL_N, POOL_E)
    V = falsas_variantes(c, i)
    out = []
    for j in range(6):
        tipo = TIPOS[(6 * i + j) % len(TIPOS)]
        lista = V[tipo]
        f, campos, porque = lista[(i * 5 + j * 2 + i // 3) % len(lista)]
        out.append({"frase": f, "campos": list(dict.fromkeys(campos)), "tipo": tipo, "por_que_es_falsa": porque})
    return out


def main():
    global POOL_N, POOL_E
    ss = [json.loads(p.read_text()) for p in sorted((AQUI / "situaciones").glob("*.json"))]
    POOL_N, POOL_E = [], []
    for s in ss:
        for k in ("poseedor", "defensor"):
            t = (s[k]["nombre"], s[k]["equipo"])
            if t not in POOL_N:
                POOL_N.append(t)
            if t[1] not in POOL_E:
                POOL_E.append(t[1])
    (AQUI / "explicaciones").mkdir(exist_ok=True)
    (AQUI / "falsas").mkdir(exist_ok=True)
    for i, s in enumerate(ss):
        (AQUI / "explicaciones" / f"{i + 1:02d}.json").write_text(json.dumps(correctas(s, i), ensure_ascii=False, indent=1) + "\n")
        (AQUI / "falsas" / f"{i + 1:02d}.json").write_text(json.dumps(falsas(s, i), ensure_ascii=False, indent=1) + "\n")


POOL_N, POOL_E = [], []
if __name__ == "__main__":
    main()
