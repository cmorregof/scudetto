"""Sondeo 3, ciego B: muestra nueva de 30 situaciones.

Muestreo aleatorio simple, sin reemplazo, sobre las situaciones analizables,
excluyendo los `id` de `excluir_ids.txt`. Semilla fija 20261201.

Uso (desde la raíz del repo):
    python -m sondeos.tracking.ciego_b.muestra
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from sondeos.tracking.contrafactual import analizables
from sondeos.tracking.esquema import situacion_json
from tracking.datos import leer_metadatos

AQUI = Path(__file__).resolve().parent
SITUACIONES = AQUI / "situaciones"
SEMILLA = 20261201
N = 30


def main() -> None:
    excluir = {l.strip() for l in (AQUI / "excluir_ids.txt").read_text().splitlines() if l.strip()}
    df = analizables()
    ids = df["match_id"].astype(int).astype(str) + ":" + df["event_id"].astype(str)
    candidatas = np.flatnonzero(~ids.isin(excluir).to_numpy())
    rng = np.random.default_rng(SEMILLA)
    elegidas = rng.choice(candidatas, size=N, replace=False)
    SITUACIONES.mkdir(parents=True, exist_ok=True)
    metas: dict[int, dict] = {}
    for k, i in enumerate(elegidas):
        fila = df.iloc[int(i)]
        mid = int(fila.match_id)
        if mid not in metas:
            metas[mid] = leer_metadatos(mid)
        s = situacion_json(fila, metas[mid])
        assert s["id"] not in excluir
        (SITUACIONES / f"{k + 1:02d}.json").write_text(
            json.dumps(s, ensure_ascii=False, indent=1) + "\n")
        print(k + 1, s["id"])
    print(f"{len(df)} analizables, {len(candidatas)} candidatas, {N} elegidas")


if __name__ == "__main__":
    main()
