"""Comprueba solo el formato de la carpeta ciego/ (no el contenido de las frases).

- 30 situaciones en situaciones/NN.json, con su explicación y sus falsas.
- explicaciones/NN.json: lista de 3 a 5 objetos {frase, campos}.
- falsas/NN.json: lista de 6 objetos {frase, campos, tipo, por_que_es_falsa}.
- Toda ruta de `campos` existe en el JSON de la situación.

Uso (desde la raíz del repo):
    python -m sondeos.tracking.ciego.verificar_formato
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
N = 30


def existe(d: dict, ruta: str) -> bool:
    for parte in ruta.split("."):
        if not isinstance(d, dict) or parte not in d:
            return False
        d = d[parte]
    return True


def revisar_lista(lista, claves: set, s: dict, donde: str, errores: list) -> None:
    if not isinstance(lista, list):
        errores.append(f"{donde}: no es una lista")
        return
    for k, o in enumerate(lista):
        if not isinstance(o, dict) or set(o) != claves:
            errores.append(f"{donde}[{k}]: claves {sorted(o) if isinstance(o, dict) else type(o)}")
            continue
        for c in claves - {"campos"}:
            if not isinstance(o[c], str) or not o[c].strip():
                errores.append(f"{donde}[{k}].{c}: texto vacío o no es texto")
        if not isinstance(o["campos"], list) or not o["campos"]:
            errores.append(f"{donde}[{k}].campos: lista vacía o no es lista")
            continue
        if len(set(o["campos"])) != len(o["campos"]):
            errores.append(f"{donde}[{k}].campos: repetidos")
        for ruta in o["campos"]:
            if not isinstance(ruta, str) or not existe(s, ruta):
                errores.append(f"{donde}[{k}]: ruta inexistente {ruta!r}")


def main() -> int:
    errores: list[str] = []
    ids = set()
    n_c = n_f = 0
    for i in range(1, N + 1):
        nn = f"{i:02d}.json"
        try:
            s = json.loads((AQUI / "situaciones" / nn).read_text())
            exp = json.loads((AQUI / "explicaciones" / nn).read_text())
            fal = json.loads((AQUI / "falsas" / nn).read_text())
        except (OSError, json.JSONDecodeError) as e:
            errores.append(f"{nn}: {e}")
            continue
        ids.add(s.get("id"))
        revisar_lista(exp, {"frase", "campos"}, s, f"explicaciones/{nn}", errores)
        revisar_lista(fal, {"frase", "campos", "tipo", "por_que_es_falsa"}, s, f"falsas/{nn}", errores)
        if isinstance(exp, list) and not 3 <= len(exp) <= 5:
            errores.append(f"explicaciones/{nn}: {len(exp)} frases (se piden 3 a 5)")
        if isinstance(fal, list) and len(fal) != 6:
            errores.append(f"falsas/{nn}: {len(fal)} frases (se piden 6)")
        n_c += len(exp) if isinstance(exp, list) else 0
        n_f += len(fal) if isinstance(fal, list) else 0
    for carpeta in ("situaciones", "explicaciones", "falsas"):
        sobran = sorted(p.name for p in (AQUI / carpeta).glob("*.json")
                        if p.name not in {f"{i:02d}.json" for i in range(1, N + 1)})
        if sobran:
            errores.append(f"{carpeta}: archivos de más {sobran}")
    if len(ids) != N:
        errores.append(f"ids distintos: {len(ids)} (se esperan {N})")
    print(f"situaciones: {len(ids)}  correctas: {n_c}  falsas: {n_f}")
    for e in errores:
        print("ERROR", e)
    print("formato OK" if not errores else f"{len(errores)} errores")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
