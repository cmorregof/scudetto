"""Sondeo 3, ciego B: comprobación SOLO de formato (no de contenido).

Comprueba: 30 situaciones; explicaciones con 3 a 5 frases; 6 falsas por situación;
objetos con las claves esperadas y tipos correctos; rutas de `campos` que existen en
el JSON de la situación; etiquetas de `tipo` válidas.

Uso (desde la raíz del repo):
    python -m sondeos.tracking.ciego_b.verificar_formato
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TIPOS = {"numero_alterado", "nombre_o_equipo_cambiado", "direccion_cambiada", "unidad_cambiada",
         "redondeo_umbral", "magnitud_cruzada", "papel_cambiado", "antes_despues",
         "signo_comparacion", "cuantificador", "causa_o_intencion_inventada", "hecho_ausente",
         "compuesta_mitad_falsa", "otra"}


def existe(d: dict, ruta: str) -> bool:
    for parte in ruta.split("."):
        if not isinstance(d, dict) or parte not in d:
            return False
        d = d[parte]
    return True


def main() -> None:
    errores: list[str] = []
    sits = sorted((AQUI / "situaciones").glob("*.json"))
    if [p.name for p in sits] != [f"{k:02d}.json" for k in range(1, 31)]:
        errores.append(f"se esperaban situaciones 01..30, hay {[p.name for p in sits]}")
    ids = set()
    conteo = Counter()
    n_exp = n_fal = 0
    for p in sits:
        s = json.loads(p.read_text())
        ids.add(s["id"])
        for sub, claves, rango in (("explicaciones", {"frase", "campos"}, range(3, 6)),
                                   ("falsas", {"frase", "campos", "tipo", "por_que_es_falsa"}, [6])):
            q = AQUI / sub / p.name
            if not q.exists():
                errores.append(f"falta {sub}/{p.name}")
                continue
            lista = json.loads(q.read_text())
            if not isinstance(lista, list) or len(lista) not in rango:
                errores.append(f"{sub}/{p.name}: longitud {len(lista) if isinstance(lista, list) else '?'}")
                continue
            for i, o in enumerate(lista):
                donde = f"{sub}/{p.name}[{i}]"
                if not isinstance(o, dict) or set(o) != claves:
                    errores.append(f"{donde}: claves {sorted(o) if isinstance(o, dict) else o}")
                    continue
                if not isinstance(o["frase"], str) or not o["frase"].strip():
                    errores.append(f"{donde}: frase vacía")
                c = o["campos"]
                if not isinstance(c, list) or not c or not all(isinstance(x, str) for x in c):
                    errores.append(f"{donde}: campos mal formados")
                else:
                    if len(set(c)) != len(c):
                        errores.append(f"{donde}: campos repetidos")
                    for r in c:
                        if not existe(s, r):
                            errores.append(f"{donde}: ruta inexistente {r}")
                if sub == "falsas":
                    if o["tipo"] not in TIPOS:
                        errores.append(f"{donde}: tipo inválido {o['tipo']}")
                    conteo[o["tipo"]] += 1
                    if not isinstance(o["por_que_es_falsa"], str) or not o["por_que_es_falsa"].strip():
                        errores.append(f"{donde}: por_que_es_falsa vacío")
            if sub == "explicaciones":
                n_exp += len(lista)
            else:
                n_fal += len(lista)
    excluir = {l.strip() for l in (AQUI / "excluir_ids.txt").read_text().splitlines() if l.strip()}
    if len(ids) != len(sits):
        errores.append("ids de situación repetidos")
    if ids & excluir:
        errores.append(f"situaciones excluidas presentes: {sorted(ids & excluir)}")
    print(f"situaciones: {len(sits)}  explicaciones: {n_exp}  falsas: {n_fal}")
    for t in sorted(TIPOS):
        print(f"  {t:28s} {conteo[t]}")
    for t in sorted(TIPOS - {"otra"}):
        if conteo[t] < 8:
            errores.append(f"tipo {t} con menos de 8 frases ({conteo[t]})")
    if errores:
        print("\n".join(["ERRORES:"] + errores))
        raise SystemExit(1)
    print("formato correcto")


if __name__ == "__main__":
    main()
