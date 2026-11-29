"""Minutos jugados a partir de las alineaciones de StatsBomb.

Cada jugador trae una lista de tramos con posición, periodo y reloj de
entrada y de salida. Los tramos ya incluyen sustituciones, expulsiones y
cambios tácticos. El reloj es el del partido: el segundo tiempo empieza en 45:00.
"""
from __future__ import annotations

INICIO_PERIODO = {1: 0.0, 2: 45.0, 3: 90.0, 4: 105.0}

GRUPO_POSICION = {
    "Goalkeeper": "portero",
    "Right Center Back": "central", "Center Back": "central", "Left Center Back": "central",
    "Right Back": "lateral", "Left Back": "lateral",
    "Right Wing Back": "lateral", "Left Wing Back": "lateral",
    "Right Defensive Midfield": "mediocentro defensivo",
    "Center Defensive Midfield": "mediocentro defensivo",
    "Left Defensive Midfield": "mediocentro defensivo",
    "Right Center Midfield": "interior", "Center Midfield": "interior",
    "Left Center Midfield": "interior",
    "Right Attacking Midfield": "mediapunta", "Center Attacking Midfield": "mediapunta",
    "Left Attacking Midfield": "mediapunta",
    "Right Midfield": "extremo", "Left Midfield": "extremo",
    "Right Wing": "extremo", "Left Wing": "extremo",
    "Right Center Forward": "delantero centro", "Center Forward": "delantero centro",
    "Left Center Forward": "delantero centro", "Striker": "delantero centro",
    "Secondary Striker": "delantero centro",
}


def reloj(texto: str) -> float:
    """'71:35' -> 71.583 minutos."""
    m, s = texto.split(":")
    return int(m) + int(s) / 60.0


def fin_de_periodos(eventos: list) -> dict:
    """Reloj de fin de cada periodo, tomado de los eventos 'Half End'."""
    fin = {}
    for e in eventos:
        if e["type"]["name"] == "Half End" and e["period"] in INICIO_PERIODO:
            h, m, s = e["timestamp"].split(":")
            dur = int(h) * 60 + int(m) + float(s) / 60.0
            p = e["period"]
            fin[p] = max(fin.get(p, 0.0), INICIO_PERIODO[p] + dur)
    return fin


def minutos_tramo(tramo: dict, fin: dict) -> float:
    """Minutos de un tramo de posición, sumando periodo a periodo."""
    ultimo = max(fin)
    p0 = tramo["from_period"]
    p1 = tramo["to_period"] if tramo.get("to_period") else ultimo
    if p0 > ultimo:
        return 0.0
    total = 0.0
    for p in range(p0, min(p1, ultimo) + 1):
        a = reloj(tramo["from"]) if p == p0 else INICIO_PERIODO[p]
        if p == p1 and tramo.get("to"):
            b = reloj(tramo["to"])
        else:
            b = fin[p]
        total += max(0.0, min(b, fin[p]) - max(a, INICIO_PERIODO[p]))
    return total


def minutos_jugador(posiciones: list, fin: dict) -> dict:
    """Minutos por grupo de posición de un jugador en un partido."""
    out: dict = {}
    for t in posiciones:
        g = GRUPO_POSICION.get(t["position"], "otro")
        out[g] = out.get(g, 0.0) + minutos_tramo(t, fin)
    return out
