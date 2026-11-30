"""Muestra nueva de 30 situaciones para el redactor ciego.

Muestreo aleatorio simple, semilla 20261130, sobre `analizables()`, excluyendo los 30
`id` ya usados en `resultados/muestra/*.json`. Escribe `ciego/situaciones/NN.json` con
el esquema de `sondeos.tracking.esquema.situacion_json`.

Uso (desde la raíz del repo):
    python -m sondeos.tracking.ciego.muestra
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from sondeos.tracking.contrafactual import SALIDA, analizables
from sondeos.tracking.esquema import situacion_json
from tracking.datos import leer_metadatos

SEMILLA = 20261130
N = 30
AQUI = Path(__file__).resolve().parent
DESTINO = AQUI / "situaciones"


def main() -> None:
    usados = {json.loads(p.read_text())["id"] for p in sorted((SALIDA / "muestra").glob("*.json"))}
    df = analizables()
    ids = df["match_id"].astype(int).astype(str) + ":" + df["event_id"].astype(str)
    df = df[~ids.isin(usados)].reset_index(drop=True)
    rng = np.random.default_rng(SEMILLA)
    elegidos = rng.choice(len(df), size=N, replace=False)
    DESTINO.mkdir(parents=True, exist_ok=True)
    for k, i in enumerate(elegidos):
        fila = df.iloc[int(i)]
        s = situacion_json(fila, leer_metadatos(int(fila.match_id)))
        s = {"muestra": k + 1, **s}
        (DESTINO / f"{k + 1:02d}.json").write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n")
        print(k + 1, s["id"])


if __name__ == "__main__":
    main()
