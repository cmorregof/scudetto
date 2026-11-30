"""Sondeo 3: conteo de desarrollo del comprobador, antes de la medición ciega.

No es una medición. Son las frases que el comprobador ya conoce: las 91 frases
correctas de `comprobador_correctas.jsonl` y las 24 frases falsas de `adversarias.py`.
Sirve para saber que los cambios no rompieron lo que ya funcionaba. No vuelve a correr
`inyectar.py` y no toca `comprobador_medicion.json` ni `comprobador_adversarias.json`.

La vía estructurada no tiene aquí declaraciones independientes: se le pasan los campos
que la propia vía libre dice usar. Esa cifra solo comprueba que las dos vías son
coherentes entre sí. No dice nada de un redactor real.

Uso:
    python -m sondeos.tracking.desarrollo
"""
import json

from sondeos.tracking.adversarias import FRASES
from sondeos.tracking.comprobador import RESPALDADA, comprobar_estructurada, comprobar_libre
from sondeos.tracking.contrafactual import SALIDA
from sondeos.tracking.esquema import MUESTRA


def contar() -> dict:
    sit = {}
    for p in sorted(MUESTRA.glob("*.json")):
        s = json.loads(p.read_text())
        sit[s["muestra"]] = s
    filas = [json.loads(x) for x in (SALIDA / "comprobador_correctas.jsonl").read_text().splitlines()]
    libre = estructurada = 0
    rechazadas = []
    for x in filas:
        s = sit[x["muestra"]]
        res = comprobar_libre(s, x["frase"])
        bien = all(r["veredicto"] == RESPALDADA for r in res)
        libre += bien
        if not bien:
            rechazadas.append({"muestra": x["muestra"], "frase": x["frase"],
                               "motivos": [m for r in res for m in r["motivos"]]})
        campos = sorted({c for r in res for c in r["campos_usados"]})
        e = comprobar_estructurada(s, [{"frase": x["frase"], "campos": campos}])[0]
        estructurada += e["veredicto"] == RESPALDADA
    adversarias = []
    for frase, motivo in FRASES:
        r = comprobar_libre(sit[3], frase)[0]
        adversarias.append({"frase": frase, "por_que_es_falsa": motivo, "veredicto": r["veredicto"],
                            "aceptada_por_error": r["veredicto"] == RESPALDADA, "motivos": r["motivos"]})
    r = {"nota": "conteo de desarrollo, no es medición; el comprobador conoce estas frases",
         "correctas": {"frases": len(filas), "aceptadas_via_libre": libre,
                       "aceptadas_via_estructurada_con_campos_de_la_via_libre": estructurada,
                       "rechazadas_via_libre": rechazadas},
         "adversarias_conocidas": {"frases": len(adversarias),
                                   "aceptadas_por_error": sum(a["aceptada_por_error"] for a in adversarias),
                                   "detalle": adversarias}}
    (SALIDA / "comprobador_desarrollo.json").write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n")
    return r


if __name__ == "__main__":
    r = contar()
    print(json.dumps({"correctas": {k: v for k, v in r["correctas"].items() if k != "rechazadas_via_libre"},
                      "adversarias_aceptadas_por_error": r["adversarias_conocidas"]["aceptadas_por_error"],
                      "adversarias": r["adversarias_conocidas"]["frases"]}, ensure_ascii=False, indent=1))
