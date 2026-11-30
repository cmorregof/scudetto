"""Sondeo 3: medición ciega del comprobador, corrida una sola vez.

El comprobador quedó fijo en el commit 3eb3273. Las explicaciones y las frases
falsas las escribió otro modelo (Claude Opus 5.5) sin ver el comprobador, en la
rama `sondeo-3-ciego` (commit 5885217). Este guion las lee y cuenta, por las dos
vías, cuántas frases correctas se aceptan y cuántas falsas se dejan pasar.

Una frase se acepta solo si todos sus veredictos son «respaldada».

Uso:
    python -m sondeos.tracking.medicion_ciega RUTA_A_LA_CARPETA_ciego
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from sondeos.tracking.comprobador import comprobar_estructurada, comprobar_libre

SALIDA = Path(__file__).parent / "resultados" / "comprobador_medicion_ciega.json"
DETALLE = Path(__file__).parent / "resultados" / "comprobador_medicion_ciega.jsonl"
COMPROBADOR, CIEGO = "3eb3273", "5885217"


def _juzgar(s: dict, o: dict) -> dict:
    libre = comprobar_libre(s, o["frase"])
    estr = comprobar_estructurada(s, [{"frase": o["frase"], "campos": o["campos"]}])
    return {
        "libre": [r["veredicto"] for r in libre],
        "estructurada": [r["veredicto"] for r in estr],
        "acepta_libre": bool(libre) and all(r["veredicto"] == "respaldada" for r in libre),
        "acepta_estructurada": bool(estr) and all(r["veredicto"] == "respaldada" for r in estr),
        "motivos_libre": [m for r in libre for m in r.get("motivos", [])],
        "motivos_estructurada": [m for r in estr for m in r.get("motivos", [])],
    }


def main(ciego: Path) -> None:
    if SALIDA.exists():
        sys.exit("La medición ciega ya existe. No se repite.")
    filas = []
    for f in sorted((ciego / "situaciones").glob("*.json")):
        s = json.loads(f.read_text())
        for clase, carpeta in (("correcta", "explicaciones"), ("falsa", "falsas")):
            for o in json.loads((ciego / carpeta / f.name).read_text()):
                filas.append({"situacion": f.stem, "clase": clase, "frase": o["frase"],
                              "campos": o["campos"], "tipo": o.get("tipo"), **_juzgar(s, o)})
    res = {"commit_comprobador": COMPROBADOR, "commit_conjunto_ciego": CIEGO,
           "redactor": "Claude Opus 5.5, sin acceso al comprobador"}
    for via in ("libre", "estructurada"):
        cor = [x for x in filas if x["clase"] == "correcta"]
        fal = [x for x in filas if x["clase"] == "falsa"]
        ac = sum(x[f"acepta_{via}"] for x in cor)
        pasan = sum(x[f"acepta_{via}"] for x in fal)
        por_tipo = defaultdict(lambda: [0, 0])
        for x in fal:
            por_tipo[x["tipo"]][0] += 1
            por_tipo[x["tipo"]][1] += int(x[f"acepta_{via}"])
        res[via] = {
            "correctas": len(cor), "correctas_aceptadas": ac, "cobertura": ac / len(cor),
            "veredictos_correctas": dict(Counter(v for x in cor for v in x[via])),
            "falsas": len(fal), "falsas_aceptadas_por_error": pasan,
            "tasa_falsas_no_detectadas": pasan / len(fal),
            "veredictos_falsas": dict(Counter(v for x in fal for v in x[via])),
            "falsas_por_tipo": {t: {"n": n, "pasan": p} for t, (n, p) in sorted(por_tipo.items())},
        }
    SALIDA.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    DETALLE.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in filas) + "\n")
    print(json.dumps({k: {a: b for a, b in v.items() if a != "falsas_por_tipo"}
                      for k, v in res.items() if isinstance(v, dict)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
