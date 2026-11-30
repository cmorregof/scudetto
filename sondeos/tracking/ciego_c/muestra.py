"""Muestra aleatoria simple de 30 situaciones analizables, sin las de excluir_ids.txt.

Uso (desde la raíz del repo):
    python -m sondeos.tracking.ciego_c.muestra
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from sondeos.tracking.contrafactual import analizables
from sondeos.tracking.esquema import situacion_json
from tracking.datos import leer_metadatos

AQUI = Path(__file__).resolve().parent
SEMILLA = 20261202
N = 30


def main() -> None:
    excluir = {l.strip() for l in (AQUI / "excluir_ids.txt").read_text().splitlines() if l.strip()}
    df = analizables()
    ids = df["match_id"].astype(int).astype(str) + ":" + df["event_id"].astype(str)
    candidatas = df[~ids.isin(excluir)].reset_index(drop=True)
    rng = np.random.default_rng(SEMILLA)
    elegidas = rng.choice(len(candidatas), size=N, replace=False)
    salida = AQUI / "situaciones"
    salida.mkdir(exist_ok=True)
    for k, i in enumerate(elegidas):
        fila = candidatas.iloc[int(i)]
        s = situacion_json(fila, leer_metadatos(int(fila.match_id)))
        (salida / f"{k + 1:02d}.json").write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(candidatas)} candidatas; {N} escritas en {salida}")


if __name__ == "__main__":
    main()
