"""Compara las titularidades de 2015/16 leídas de Wikipedia con las alineaciones de StatsBomb.

StatsBomb Open Data trae las alineaciones de los 380 partidos de la Serie A 2015/16. Es una
fuente independiente de la tabla de Wikipedia y permite medir su error en una temporada.
Los datos de StatsBomb se bajan a datos/statsbomb_seriea_1516/ y no se suben.
"""
from __future__ import annotations

import collections
import csv
import json
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import construir as C  # noqa: E402
import parsear  # noqa: E402

DATOS = C.wiki.RAIZ / "datos" / "statsbomb_seriea_1516"
CRUDO = "https://raw.githubusercontent.com/statsbomb/open-data/master/data/"
NOMBRES = {"Chievo": "AC ChievoVerona"}


def bajar() -> None:
    (DATOS / "lineups").mkdir(parents=True, exist_ok=True)
    if not (DATOS / "matches.json").exists():
        urllib.request.urlretrieve(CRUDO + "matches/12/27.json", DATOS / "matches.json")
    for m in json.loads((DATOS / "matches.json").read_text()):
        f = DATOS / "lineups" / f"{m['match_id']}.json"
        if not f.exists():
            urllib.request.urlretrieve(CRUDO + f"lineups/{m['match_id']}.json", f)
            time.sleep(0.15)


def titularidades_statsbomb() -> dict[str, dict[str, int]]:
    cuenta: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    alias: dict[str, dict[str, str]] = collections.defaultdict(dict)
    for f in sorted((DATOS / "lineups").glob("*.json")):
        for equipo in json.loads(f.read_text()):
            for p in equipo["lineup"]:
                k = parsear.clave(p["player_name"])
                if p.get("player_nickname"):
                    alias[equipo["team_name"]][parsear.clave(p["player_nickname"])] = k
                if any(x.get("start_reason") == "Starting XI" for x in p.get("positions", [])):
                    cuenta[equipo["team_name"]][k] += 1
                else:
                    cuenta[equipo["team_name"]][k] += 0
    return {e: {"cuenta": dict(c), "alias": alias[e]} for e, c in cuenta.items()}


def _casar(k: str, sb: dict) -> str | None:
    if k in sb["cuenta"]:
        return k
    if k in sb["alias"]:
        return sb["alias"][k]
    partes = set(k.split())
    candidatos = [s for s in sb["cuenta"] if partes <= set(s.split())]
    return candidatos[0] if len(candidatos) == 1 else None


def comparar() -> list[dict]:
    paginas = C.paginas_de_clubes()
    sb = titularidades_statsbomb()
    filas = []
    for equipo, datos in sorted(sb.items()):
        b = C.base_club(NOMBRES.get(equipo, equipo))
        pag = paginas.get((2015, b))
        if not pag or not pag["tiene_tabla"]:
            filas.append({"club": equipo, "jugador": "", "wikipedia": "", "statsbomb": "", "nota": "sin tabla en Wikipedia"})
            continue
        usados = set()
        for k, j in pag["jugadores"].items():
            s = _casar(k, datos)
            if s is None:
                nota = "sin pareja en StatsBomb" if j["titular"] else "sin pareja y sin titularidades"
                filas.append({"club": pag["club"], "jugador": j["nombre"], "wikipedia": j["titular"],
                              "statsbomb": "", "nota": nota})
                continue
            usados.add(s)
            filas.append({"club": pag["club"], "jugador": j["nombre"], "wikipedia": j["titular"],
                          "statsbomb": datos["cuenta"][s], "nota": ""})
        for s, n in datos["cuenta"].items():
            if s not in usados and n > 0:
                filas.append({"club": pag["club"], "jugador": s, "wikipedia": "", "statsbomb": n,
                              "nota": "titular en StatsBomb y sin pareja en Wikipedia"})
    return filas


if __name__ == "__main__":
    bajar()
    filas = comparar()
    with open(C.RES / "validacion_statsbomb_2015-16.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    pares = [x for x in filas if x["wikipedia"] != "" and x["statsbomb"] != ""]
    iguales = sum(x["wikipedia"] == x["statsbomb"] for x in pares)
    cerca = sum(abs(x["wikipedia"] - x["statsbomb"]) <= 1 for x in pares)
    resumen = {
        "temporada": "2015-16", "jugadores_comparados": len(pares), "titularidades_iguales": iguales,
        "diferencia_de_una_o_menos": cerca,
        "diferencia_maxima": max(abs(x["wikipedia"] - x["statsbomb"]) for x in pares),
        "sin_pareja_con_titularidades": sum(x["nota"] in ("sin pareja en StatsBomb", "titular en StatsBomb y sin pareja en Wikipedia") for x in filas),
        "clubes_sin_tabla": sorted({x["club"] for x in filas if x["nota"] == "sin tabla en Wikipedia"}),
    }
    (C.RES / "validacion_statsbomb_2015-16.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1))
    print(resumen)
