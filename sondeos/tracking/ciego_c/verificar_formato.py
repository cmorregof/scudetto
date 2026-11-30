"""Comprueba solo el formato de ciego_c (no el contenido).

Uso (desde la raíz del repo):
    python -m sondeos.tracking.ciego_c.verificar_formato
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TIPOS = {"numero_alterado", "nombre_o_equipo_cambiado", "direccion_cambiada", "unidad_cambiada", "redondeo_umbral",
         "magnitud_cruzada", "papel_cambiado", "antes_despues", "signo_comparacion", "cuantificador",
         "causa_o_intencion_inventada", "hecho_ausente", "compuesta_mitad_falsa", "otra"}


def existe(s: dict, ruta: str) -> bool:
    x = s
    for k in ruta.split("."):
        if not isinstance(x, dict) or k not in x:
            return False
        x = x[k]
    return True


def main() -> int:
    errores = []
    excluir = {l.strip() for l in (AQUI / "excluir_ids.txt").read_text().splitlines() if l.strip()}
    ids = []
    for n in range(1, 31):
        nn = f"{n:02d}"
        try:
            s = json.loads((AQUI / "situaciones" / f"{nn}.json").read_text())
            ex = json.loads((AQUI / "explicaciones" / f"{nn}.json").read_text())
            fa = json.loads((AQUI / "falsas" / f"{nn}.json").read_text())
        except Exception as e:  # noqa: BLE001
            errores.append(f"{nn}: no se pudo leer ({e})")
            continue
        ids.append(s.get("id"))
        if s.get("id") in excluir:
            errores.append(f"{nn}: id excluido")
        if not isinstance(ex, list) or not 3 <= len(ex) <= 5:
            errores.append(f"{nn}: explicación debe tener 3 a 5 frases")
        if not isinstance(fa, list) or len(fa) != 6:
            errores.append(f"{nn}: debe haber 6 falsas")
        for tipo_lista, lista in (("explicaciones", ex), ("falsas", fa)):
            for k, o in enumerate(lista if isinstance(lista, list) else []):
                if not isinstance(o, dict) or not isinstance(o.get("frase"), str) or not o["frase"].strip():
                    errores.append(f"{nn} {tipo_lista}[{k}]: frase inválida")
                    continue
                if not isinstance(o.get("campos"), list) or not o["campos"]:
                    errores.append(f"{nn} {tipo_lista}[{k}]: campos inválidos")
                    continue
                for r in o["campos"]:
                    if not isinstance(r, str) or not existe(s, r):
                        errores.append(f"{nn} {tipo_lista}[{k}]: ruta inexistente {r!r}")
                if tipo_lista == "falsas":
                    if o.get("tipo") not in TIPOS:
                        errores.append(f"{nn} falsas[{k}]: tipo inválido {o.get('tipo')!r}")
                    if not isinstance(o.get("por_que_es_falsa"), str) or not o["por_que_es_falsa"].strip():
                        errores.append(f"{nn} falsas[{k}]: falta por_que_es_falsa")
    if len(set(ids)) != 30:
        errores.append("no hay 30 ids distintos")
    for e in errores:
        print("ERROR", e)
    print("formato correcto" if not errores else f"{len(errores)} errores")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
