"""Sondeo 3, parte B, segundo diseño: conteo de DESARROLLO del sello.

No es una medición. El conjunto (rama `sondeo-3-ciego`, commit 5885217: 131 frases
correctas y 180 falsas de Claude Opus 5.5) ya se usó y se miró para construir
`sello.py`. Estas cifras son optimistas por construcción. La medición de prueba la
corre el orquestador una sola vez, con conjuntos que este código no ha visto.

Uso:
    python -m sondeos.tracking.desarrollo_sello RUTA_A_LA_CARPETA_ciego
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

from sondeos.tracking.sello import SELLADA, comprobar_sello

SALIDA = Path(__file__).parent / "resultados" / "sello_desarrollo.json"
# Tipos con un átomo falso (número, nombre, dirección, unidad), como pide separar el preregistro.
ATOMO = {"numero_alterado", "unidad_cambiada", "direccion_cambiada", "dorsal_cruzado",
         "equipo_cambiado", "equipo_local_cambiado", "periodo_cambiado", "minuto_cruzado",
         "cifras_intercambiadas", "magnitud_cruzada", "cambio_distancia_invertido"}


def contar(ciego: Path) -> dict:
    cor, fal = [], []
    for p in sorted((ciego / "situaciones").glob("*.json")):
        s = json.loads(p.read_text())
        for destino, carpeta in ((cor, "explicaciones"), (fal, "falsas")):
            objs = json.loads((ciego / carpeta / p.name).read_text())
            limpias = [{"frase": o["frase"], "campos": o["campos"]} for o in objs]
            for o, r in zip(objs, comprobar_sello(s, limpias)):
                destino.append({"situacion": p.stem, "tipo": o.get("tipo"), **r})
    selladas = [x for x in cor if x["veredicto"] == SELLADA]
    fugas = [x for x in fal if x["veredicto"] == SELLADA]
    por_tipo = defaultdict(lambda: {"n": 0, "pasan": 0})
    for x in fal:
        por_tipo[x["tipo"]]["n"] += 1
        por_tipo[x["tipo"]]["pasan"] += x["veredicto"] == SELLADA
    n_at = sum(v["n"] for t, v in por_tipo.items() if t in ATOMO)
    f_at = sum(v["pasan"] for t, v in por_tipo.items() if t in ATOMO)
    motivos = defaultdict(int)
    for x in cor:
        for m in x["motivos"]:
            motivos[m.split(":")[0]] += 1
    return {
        "aviso": "Cifras de DESARROLLO. El sello se construyó mirando este conjunto. No son la medición.",
        "conjunto": "sondeo-3-ciego, commit 5885217, redactor Claude Opus 5.5",
        "correctas": len(cor), "correctas_selladas": len(selladas),
        "cobertura": len(selladas) / len(cor),
        "falsas": len(fal), "falsas_selladas": len(fugas), "fuga": len(fugas) / len(fal),
        "fuga_tipos_con_atomo_falso": {"n": n_at, "pasan": f_at},
        "fuga_tipos_relacionales_o_inventados": {"n": len(fal) - n_at, "pasan": len(fugas) - f_at},
        "fuga_por_tipo": dict(sorted(por_tipo.items())),
        "falsas_que_se_cuelan": [{"situacion": x["situacion"], "tipo": x["tipo"], "frase": x["frase"]}
                                 for x in fugas],
        "motivos_de_rechazo_de_correctas": dict(sorted(motivos.items(), key=lambda kv: -kv[1])),
        "correctas_rechazadas": [{"situacion": x["situacion"], "frase": x["frase"], "motivos": x["motivos"]}
                                 for x in cor if x["veredicto"] != SELLADA],
    }


if __name__ == "__main__":
    res = contar(Path(sys.argv[1]))
    SALIDA.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps({k: v for k, v in res.items() if k not in ("correctas_rechazadas",)},
                     ensure_ascii=False, indent=1))
