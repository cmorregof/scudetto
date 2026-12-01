"""Construye la tabla jugador-partido: minutos por grupo de posición y conteos.

Uso: python sondeos/estilo/construir.py [ruta_statsbomb] [salida_csv]
La salida va a datos/ (git la ignora): es dato derivado de StatsBomb.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from minutos import fin_de_periodos, minutos_jugador  # noqa: E402
from rasgos import CONTEOS, contar_evento, conteos_vacios  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
COMPETICION = 11
EQUIPO = "Barcelona"


def partidos_barcelona(sb: Path) -> list:
    comps = json.loads((sb / "data/competitions.json").read_text())
    out = []
    for c in comps:
        if c["competition_id"] != COMPETICION or not ("2004/2005" <= c["season_name"] <= "2020/2021"):
            continue
        for m in json.loads((sb / f"data/matches/{COMPETICION}/{c['season_id']}.json").read_text()):
            if EQUIPO in (m["home_team"]["home_team_name"], m["away_team"]["away_team_name"]):
                out.append({"match_id": m["match_id"], "temporada": c["season_name"], "fecha": m["match_date"]})
    return out


def filas_partido(sb: Path, p: dict) -> list:
    eventos = json.loads((sb / f"data/events/{p['match_id']}.json").read_text())
    alineaciones = json.loads((sb / f"data/lineups/{p['match_id']}.json").read_text())
    fin = fin_de_periodos(eventos)
    equipo = next(t for t in alineaciones if t["team_name"] == EQUIPO)
    filas = {}
    for j in equipo["lineup"]:
        mins = minutos_jugador(j["positions"], fin)
        if sum(mins.values()) <= 0:
            continue
        filas[j["player_id"]] = {
            **p, "player_id": j["player_id"], "jugador": j["player_name"],
            "minutos": sum(mins.values()), "minutos_por_grupo": json.dumps(mins),
            **conteos_vacios(),
        }
    for e in eventos:
        if e["team"]["name"] != EQUIPO or "player" not in e or e["period"] > 4:
            continue
        f = filas.get(e["player"]["id"])
        if f is not None:
            contar_evento(f, e)
    return list(filas.values())


def main() -> None:
    sb = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "datos/statsbomb"
    salida = Path(sys.argv[2]) if len(sys.argv) > 2 else RAIZ / "datos/sondeo_estilo/jugador_partido.csv"
    filas = []
    for p in partidos_barcelona(sb):
        filas.extend(filas_partido(sb, p))
    df = pd.DataFrame(filas).sort_values(["temporada", "fecha", "match_id", "player_id"])
    salida.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(salida, index=False)
    print(f"{df.match_id.nunique()} partidos, {len(df)} filas jugador-partido -> {salida}")
    print(df.groupby("temporada").agg(partidos=("match_id", "nunique"), minutos=("minutos", "sum")).assign(
        min_por_partido=lambda d: d.minutos / d.partidos).round(1).to_string())
    print(df[CONTEOS].sum().to_string())


if __name__ == "__main__":
    main()
