"""Rasgos de estilo del sondeo 1. La lista está fijada en RASGOS.md.

Todo cuenta intentos o posiciones. Nada mide acierto ni resultado.
"""
from __future__ import annotations

import math

FRECUENCIAS = [
    "pases_cortos", "pases_medios", "pases_largos", "centros", "regates",
    "remates", "conducciones", "presiones", "intercepciones", "despejes",
    "duelos_aereos", "entradas", "recuperaciones",
]
PROPORCIONES = [
    "prop_pases_adelante", "prop_pases_atras", "prop_pases_altos",
    "prop_tercio_defensivo", "prop_tercio_final",
    "prop_banda_izquierda", "prop_carril_central",
]
RASGOS = FRECUENCIAS + PROPORCIONES

# Conteos crudos que se guardan por jugador y partido.
CONTEOS = FRECUENCIAS + [
    "pases_juego", "pases_adelante", "pases_atras", "pases_altos",
    "toques", "toques_tercio_defensivo", "toques_tercio_final",
    "toques_banda_izquierda", "toques_carril_central",
]

BALON_PARADO = {"Corner", "Free Kick", "Throw-in", "Kick Off", "Goal Kick"}


def conteos_vacios() -> dict:
    return {c: 0 for c in CONTEOS}


def _toque(c: dict, loc) -> None:
    if not loc:
        return
    x, y = loc[0], loc[1]
    c["toques"] += 1
    if x < 40:
        c["toques_tercio_defensivo"] += 1
    elif x >= 80:
        c["toques_tercio_final"] += 1
    if y < 80 / 3:
        c["toques_banda_izquierda"] += 1
    elif y < 160 / 3:
        c["toques_carril_central"] += 1


def contar_evento(c: dict, e: dict) -> None:
    """Suma un evento de StatsBomb a los conteos `c` de su jugador."""
    tipo = e["type"]["name"]
    if tipo == "Pass":
        p = e.get("pass", {})
        if p.get("aerial_won"):
            c["duelos_aereos"] += 1
        if p.get("type", {}).get("name") in BALON_PARADO:
            return
        c["pases_juego"] += 1
        largo = p.get("length", 0.0)
        if largo < 15:
            c["pases_cortos"] += 1
        elif largo <= 30:
            c["pases_medios"] += 1
        else:
            c["pases_largos"] += 1
        if p.get("cross"):
            c["centros"] += 1
        ang = abs(p.get("angle", 0.0))
        if ang < math.pi / 4:
            c["pases_adelante"] += 1
        elif ang > 3 * math.pi / 4:
            c["pases_atras"] += 1
        if p.get("height", {}).get("name") == "High Pass":
            c["pases_altos"] += 1
        _toque(c, e.get("location"))
    elif tipo == "Dribble":
        c["regates"] += 1
        _toque(c, e.get("location"))
    elif tipo == "Shot":
        s = e.get("shot", {})
        if s.get("aerial_won"):
            c["duelos_aereos"] += 1
        if s.get("type", {}).get("name") != "Penalty":
            c["remates"] += 1
            _toque(c, e.get("location"))
    elif tipo == "Ball Receipt*":
        _toque(c, e.get("location"))
    elif tipo == "Carry":
        a, b = e.get("location"), e.get("carry", {}).get("end_location")
        if a and b and math.hypot(b[0] - a[0], b[1] - a[1]) >= 5:
            c["conducciones"] += 1
    elif tipo == "Pressure":
        c["presiones"] += 1
    elif tipo == "Interception":
        c["intercepciones"] += 1
    elif tipo == "Clearance":
        c["despejes"] += 1
        if e.get("clearance", {}).get("aerial_won"):
            c["duelos_aereos"] += 1
    elif tipo == "Miscontrol":
        if e.get("miscontrol", {}).get("aerial_won"):
            c["duelos_aereos"] += 1
    elif tipo == "Duel":
        d = e.get("duel", {}).get("type", {}).get("name")
        if d == "Aerial Lost":
            c["duelos_aereos"] += 1
        elif d == "Tackle":
            c["entradas"] += 1
    elif tipo == "Ball Recovery":
        c["recuperaciones"] += 1


def vector_estilo(c: dict, minutos: float) -> dict:
    """Vector de 20 rasgos a partir de conteos sumados y minutos.

    Frecuencias: raíz cuadrada de la cuenta por 90 minutos.
    Proporciones: sobre pases en juego o sobre toques. Sin denominador, NaN.
    """
    if minutos <= 0:
        raise ValueError("minutos debe ser positivo")
    v = {f: math.sqrt(90.0 * c[f] / minutos) for f in FRECUENCIAS}
    pj, tq = c["pases_juego"], c["toques"]
    nan = float("nan")
    v["prop_pases_adelante"] = c["pases_adelante"] / pj if pj else nan
    v["prop_pases_atras"] = c["pases_atras"] / pj if pj else nan
    v["prop_pases_altos"] = c["pases_altos"] / pj if pj else nan
    v["prop_tercio_defensivo"] = c["toques_tercio_defensivo"] / tq if tq else nan
    v["prop_tercio_final"] = c["toques_tercio_final"] / tq if tq else nan
    v["prop_banda_izquierda"] = c["toques_banda_izquierda"] / tq if tq else nan
    v["prop_carril_central"] = c["toques_carril_central"] / tq if tq else nan
    return v
