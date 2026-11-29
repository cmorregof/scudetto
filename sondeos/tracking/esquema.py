"""Sondeo 3, parte B: el esquema JSON de una situación, con solo hechos calculados.

Cada campo sale de `contrafactual_situaciones.csv` o de `match.json`. Los nombres de
jugadores y equipos son los `short_name` de SkillCorner, tal como vienen. No hay
ningún campo de valoración.

Campos:
    id                              "{match_id}:{event_id}"
    partido.match_id, .equipo_local, .equipo_visitante
    periodo                         1 o 2
    minuto                          minuto en curso (1 a 45+, 46 a 90+)
    poseedor, defensor              player_id, nombre, dorsal, equipo, detectado
    jugadores_detectados, jugadores_extrapolados    conteo en el cuadro, de los 22
    distancia_poseedor_defensor_m   antes de mover
    distancia_contrafactual_m       después de mover en la dirección óptima
    distancia_poseedor_porteria_m   al centro de la portería que ataca el poseedor
    paso_m, radio_zona_m            2 y 20
    direcciones_evaluadas           8, o menos junto a una banda
    direcciones_que_reducen         cuántas dejan menos espacio que el original
    espacio_original                control medio del equipo del poseedor en la zona, 0 a 1
    espacio_contrafactual           el mínimo de las direcciones evaluadas
    reduccion                       original menos contrafactual; negativa si aumenta
    direccion_optima                una de las ocho frases fijas de DIRECCIONES
    cambio_distancia                "se acerca al poseedor" o "se aleja del poseedor"

Uso:
    python -m sondeos.tracking.esquema       # escribe la muestra fija de 30
"""
from __future__ import annotations

import json
from pathlib import Path

from sondeos.tracking.contrafactual import PASO, SALIDA, analizables, indices_muestra
from tracking.confiabilidad import RADIO_ZONA
from tracking.datos import leer_metadatos

MUESTRA = SALIDA / "muestra"
ACERCA, ALEJA = "se acerca al poseedor", "se aleja del poseedor"


def _jugador(meta: dict, player_id: int) -> dict:
    j = next(p for p in meta["players"] if int(p["id"]) == int(player_id))
    eq = meta["home_team"] if j["team_id"] == meta["home_team"]["id"] else meta["away_team"]
    return {"player_id": int(player_id), "nombre": j["short_name"], "dorsal": int(j["number"]),
            "equipo": eq["short_name"], "detectado": True}


def situacion_json(fila, meta: dict) -> dict:
    return {
        "id": f"{int(fila.match_id)}:{fila.event_id}",
        "partido": {"match_id": int(fila.match_id),
                    "equipo_local": meta["home_team"]["short_name"],
                    "equipo_visitante": meta["away_team"]["short_name"]},
        "periodo": int(fila.periodo), "minuto": int(fila.minuto),
        "poseedor": _jugador(meta, fila.poseedor_id),
        "defensor": _jugador(meta, fila.defensor_id),
        "jugadores_detectados": int(fila.n_detectados),
        "jugadores_extrapolados": int(fila.n_extrapolados),
        "distancia_poseedor_defensor_m": round(float(fila.dist_poseedor_defensor), 2),
        "distancia_contrafactual_m": round(float(fila.dist_contrafactual), 2),
        "distancia_poseedor_porteria_m": round(float(fila.dist_poseedor_porteria), 2),
        "paso_m": PASO, "radio_zona_m": RADIO_ZONA,
        "direcciones_evaluadas": int(fila.n_direcciones),
        "direcciones_que_reducen": int(fila.n_direcciones_reducen),
        "espacio_original": round(float(fila.espacio_original), 4),
        "espacio_contrafactual": round(float(fila.espacio_minimo), 4),
        "reduccion": round(float(fila.espacio_original) - float(fila.espacio_minimo), 4),
        "direccion_optima": fila.direccion_optima,
        "cambio_distancia": ACERCA if fila.dist_contrafactual < fila.dist_poseedor_defensor else ALEJA,
    }


def escribir_muestra() -> list[dict]:
    df = analizables()
    MUESTRA.mkdir(parents=True, exist_ok=True)
    salida = []
    for k, i in enumerate(indices_muestra(len(df))):
        fila = df.iloc[i]
        s = situacion_json(fila, leer_metadatos(int(fila.match_id)))
        s = {"muestra": k + 1, "grupo": "desarrollo" if k % 2 == 0 else "reserva", **s}
        (MUESTRA / f"{k + 1:02d}.json").write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n")
        salida.append(s)
    return salida


if __name__ == "__main__":
    for s in escribir_muestra():
        print(json.dumps(s, ensure_ascii=False))
