"""Sondeo 3, segundo diseño: medición de prueba del sello, corrida una sola vez.

El sello quedó fijo en el commit 36dac7c. Los conjuntos de prueba los escribieron
dos redactores que no lo vieron: Claude Opus 5.5 (rama sondeo-3-ciego-b, 55a818f)
y Claude Sonnet 5.5 (rama sondeo-3-ciego-c, a77f824). Criterio en PREREGISTRO_B2.md:
se descarta si la cobertura total es menor que 0,70 o la fuga total mayor que 0,10.

Uso:
    python -m sondeos.tracking.medicion_sello opus=RUTA_ciego_b sonnet=RUTA_ciego_c
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

from sondeos.tracking.sello import comprobar_sello

RES = Path(__file__).parent / "resultados"
SALIDA, DETALLE = RES / "sello_medicion.json", RES / "sello_medicion.jsonl"
ATOMO = {"numero_alterado", "nombre_o_equipo_cambiado", "direccion_cambiada", "unidad_cambiada"}


def _resumen(filas: list[dict]) -> dict:
    cor = [x for x in filas if x["clase"] == "correcta"]
    fal = [x for x in filas if x["clase"] == "falsa"]
    tipo = defaultdict(lambda: [0, 0])
    for x in fal:
        tipo[x["tipo"]][0] += 1
        tipo[x["tipo"]][1] += int(x["sellada"])
    at = [x for x in fal if x["tipo"] in ATOMO]
    re = [x for x in fal if x["tipo"] not in ATOMO]
    return {
        "correctas": len(cor), "correctas_selladas": sum(x["sellada"] for x in cor),
        "cobertura": sum(x["sellada"] for x in cor) / len(cor),
        "falsas": len(fal), "falsas_selladas": sum(x["sellada"] for x in fal),
        "fuga": sum(x["sellada"] for x in fal) / len(fal),
        "fuga_atomo_falso": {"n": len(at), "pasan": sum(x["sellada"] for x in at)},
        "fuga_relacional_o_inventado": {"n": len(re), "pasan": sum(x["sellada"] for x in re)},
        "fuga_por_tipo": {t: {"n": n, "pasan": p} for t, (n, p) in sorted(tipo.items())},
    }


def main(args: list[str]) -> None:
    if SALIDA.exists():
        sys.exit("La medición del sello ya existe. No se repite.")
    filas = []
    for a in args:
        nombre, ruta = a.split("=", 1)
        ruta = Path(ruta)
        for f in sorted((ruta / "situaciones").glob("*.json")):
            s = json.loads(f.read_text())
            for clase, carpeta in (("correcta", "explicaciones"), ("falsa", "falsas")):
                objs = json.loads((ruta / carpeta / f.name).read_text())
                entrada = [{"frase": o["frase"], "campos": o["campos"]} for o in objs]
                for o, r in zip(objs, comprobar_sello(s, entrada), strict=True):
                    filas.append({"redactor": nombre, "situacion": f.stem, "clase": clase,
                                  "tipo": o.get("tipo"), "frase": o["frase"], "campos": o["campos"],
                                  "sellada": r["veredicto"] == "sellada", "motivos": r["motivos"]})
    res = {"commit_sello": "36dac7c", "conjuntos": {"opus": "55a818f", "sonnet": "a77f824"},
           "total": _resumen(filas)}
    for n in sorted({x["redactor"] for x in filas}):
        res[n] = _resumen([x for x in filas if x["redactor"] == n])
    t = res["total"]
    res["veredicto"] = {"umbral_cobertura": 0.70, "umbral_fuga": 0.10,
                        "descartado": t["cobertura"] < 0.70 or t["fuga"] > 0.10}
    SALIDA.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    DETALLE.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in filas) + "\n")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
