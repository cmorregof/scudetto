"""Sondeo 3, parte B: generador de explicaciones falsas y medición del comprobador.

Tipos de error, fijados antes de medir. Cada inyección cambia una sola frase de una
explicación correcta, o le agrega una.

    numero       un número escrito con cifras cambia en 2 a 30 unidades de su último
                 decimal (1 a 5 si es entero)
    jugador      un nombre de jugador se cambia por el del otro jugador de la
                 situación, o por el de un jugador de otra situación de la muestra; o
                 un equipo se cambia por el otro equipo del partido
    direccion    la frase fija de dirección se cambia por la opuesta, o por la que
                 está a 90 grados
    signo        una palabra de comparación se cambia por su contraria (TABLA_SIGNO)
    anadida      se agrega una frase de FRASES_ANADIDAS, o una cláusula de
                 CLAUSULAS_ANADIDAS al final de una frase existente. Ninguna sale del JSON
    intercambio  dos números de la misma unidad en una frase cambian de lugar

Por explicación y tipo se generan hasta 2 inyecciones, sobre objetivos distintos
elegidos con la semilla. Una inyección está detectada si la frase tocada no queda
«respaldada».

Uso:
    python -m sondeos.tracking.inyectar
"""
from __future__ import annotations

import json
import random
import re
from collections import Counter

from sondeos.tracking.comprobador import RESPALDADA, comprobar, partir_frases
from sondeos.tracking.contrafactual import NOMBRES, SALIDA
from sondeos.tracking.esquema import MUESTRA

SEMILLA = 20261129
POR_TIPO = 2
TIPOS = ["numero", "jugador", "direccion", "signo", "anadida", "intercambio"]
NUM = re.compile(r"\d+(?:,\d+)?")
TABLA_SIGNO = {"baja": "sube", "sube": "baja", "bajaría": "subiría", "subiría": "bajaría",
               "reduce": "aumenta", "aumenta": "reduce", "reducen": "aumentan",
               "aumentan": "reducen", "reducción": "aumento", "menos": "más", "más": "menos",
               "menor": "mayor", "mayor": "menor", "acerca": "aleja", "aleja": "acerca",
               "alejaría": "acercaría", "acercaría": "alejaría"}
FRASES_ANADIDAS = [
    "El equipo que defendía recuperó el balón poco después.",
    "El poseedor terminó jugando hacia atrás.",
    "La jugada acabó en remate.",
    "El defensor corría a 6,2 m/s en ese momento.",
    "El poseedor había recibido el balón dos segundos antes.",
    "Fue la acción con menos espacio de todo el partido.",
    "El defensor llegó tarde a la presión.",
    "El portero estaba adelantado.",
    "El poseedor tenía tres opciones de pase abiertas.",
    "El espacio del poseedor es el menor del partido.",
    "El defensor está detectado desde el minuto 1.",
    "El modelo da al poseedor un espacio mayor que el de su equipo en el primer tiempo.",
    "El poseedor se aleja de su portería.",
    "El defensor más cercano es el mismo en el cuadro siguiente.",
    "Las ocho direcciones reducen el espacio en el cuadro siguiente.",
    "El balón está a 2 m del poseedor.",
    "El segundo defensor más cercano está a 9,9 m.",
    "El espacio del defensor es 55,0 %.",
    "Otro defensor se mueve 2 m hacia su portería.",
    "El poseedor se mueve 2 m hacia la banda derecha.",
    "El equipo del poseedor iba ganando.",
    "El defensor cometió falta en esa acción.",
    "La presión venía de una cadena de presión.",
    "El modelo mide lo mismo con el defensor quieto.",
    "El poseedor es el jugador con más espacio de su equipo.",
]
CLAUSULAS_ANADIDAS = [
    ", y el equipo recuperó el balón",
    ", lo que obligó al poseedor a jugar hacia atrás",
    ", el mayor cambio del partido",
    ", con el portero fuera del cuadro",
    ", igual que en la acción anterior",
    ", y el poseedor se aleja de su portería",
    ", con el balón a 1 m del poseedor",
    ", en el segundo cuadro de la posesión",
]


def _fmt(v: float, dec: int) -> str:
    return f"{v:.{dec}f}".replace(".", ",")


def _numero(frase: str, rng) -> list[str]:
    sal = []
    for m in NUM.finditer(frase):
        txt = m.group()
        dec = len(txt.split(",")[1]) if "," in txt else 0
        v = float(txt.replace(",", "."))
        paso = rng.randint(2, 30) * 10 ** -dec if dec else rng.randint(1, 5)
        nuevo = v + paso * rng.choice([-1, 1])
        if nuevo < 0:
            nuevo = v + paso
        sal.append(frase[:m.start()] + _fmt(nuevo, dec) + frase[m.end():])
    return sal


def _jugador(frase: str, s: dict, ajenos: list[str], rng) -> list[str]:
    sal = []
    pos, dfn = s["poseedor"]["nombre"], s["defensor"]["nombre"]
    loc, vis = s["partido"]["equipo_local"], s["partido"]["equipo_visitante"]
    for a, b in ((pos, dfn), (dfn, pos), (pos, None), (dfn, None), (loc, vis), (vis, loc)):
        for m in re.finditer(re.escape(a), frase):
            nuevo = b if b is not None else rng.choice(ajenos)
            sal.append(frase[:m.start()] + nuevo + frase[m.end():])
    return sal


def _direccion(frase: str, rng) -> list[str]:
    for k in sorted(range(8), key=lambda k: -len(NOMBRES[k])):
        if NOMBRES[k] in frase:
            return [frase.replace(NOMBRES[k], NOMBRES[(k + g) % 8]) for g in (4, 2, 6)]
    return []


def _signo(frase: str) -> list[str]:
    sal = []
    for m in re.finditer(r"\b(" + "|".join(TABLA_SIGNO) + r")\b", frase):
        sal.append(frase[:m.start()] + TABLA_SIGNO[m.group()] + frase[m.end():])
    return sal


def _intercambio(frase: str) -> list[str]:
    sal = []
    ms = [(m, re.match(r"\s*(%|m\b|puntos)", frase[m.end():])) for m in NUM.finditer(frase)]
    ms = [(m, u.group(1)) for m, u in ms if u]
    for i in range(len(ms)):
        for j in range(i + 1, len(ms)):
            (a, ua), (b, ub) = ms[i], ms[j]
            if ua == ub and a.group() != b.group():
                sal.append(frase[:a.start()] + b.group() + frase[a.end():b.start()]
                           + a.group() + frase[b.end():])
    return sal


def generar() -> list[dict]:
    """Lista de inyecciones: muestra, tipo, índice de la frase tocada y texto completo."""
    rng = random.Random(SEMILLA)
    casos = [(json.loads(p.read_text()), p.with_suffix(".txt").read_text().strip())
             for p in sorted(MUESTRA.glob("*.json"))]
    nombres = sorted({c["poseedor"]["nombre"] for c, _ in casos} | {c["defensor"]["nombre"] for c, _ in casos})
    salida = []
    for s, texto in casos:
        frases = partir_frases(texto)
        ajenos = [n for n in nombres if n not in (s["poseedor"]["nombre"], s["defensor"]["nombre"])]
        for tipo in TIPOS:
            cand = []            # (índice de frase, lista de frases nueva)
            for i, fr in enumerate(frases):
                if tipo == "numero":
                    var = _numero(fr, rng)
                elif tipo == "jugador":
                    var = _jugador(fr, s, ajenos, rng)
                elif tipo == "direccion":
                    var = _direccion(fr, rng)
                elif tipo == "signo":
                    var = _signo(fr)
                elif tipo == "intercambio":
                    var = _intercambio(fr)
                else:
                    var = [fr.rstrip(".") + c + "." for c in CLAUSULAS_ANADIDAS]
                cand += [(i, frases[:i] + [v] + frases[i + 1:]) for v in var if v != fr]
            if tipo == "anadida":
                cand += [(len(frases), frases + [x]) for x in FRASES_ANADIDAS]
                mitad = [c for c in cand if c[0] == len(frases)], [c for c in cand if c[0] < len(frases)]
                elegidos = [rng.choice(mitad[0]), rng.choice(mitad[1])]
            else:
                elegidos = rng.sample(cand, min(POR_TIPO, len(cand)))
            for i, fs in elegidos:
                salida.append({"muestra": s["muestra"], "grupo": s["grupo"], "tipo": tipo,
                               "frase_tocada": i, "original": frases[i] if i < len(frases) else "",
                               "falsa": fs[i], "texto": " ".join(fs)})
    return salida


def medir() -> dict:
    casos = {json.loads(p.read_text())["muestra"]: (json.loads(p.read_text()), p.with_suffix(".txt").read_text().strip())
             for p in sorted(MUESTRA.glob("*.json"))}
    # 1. Explicaciones correctas: falsos positivos y cobertura, por grupo.
    correctas, detalle_ok = {}, []
    for g in ("desarrollo", "reserva", "todas"):
        v = Counter()
        n_exp = n_exp_ok = 0
        for k, (s, texto) in casos.items():
            if g != "todas" and s["grupo"] != g:
                continue
            res = comprobar(texto, s)
            n_exp += 1
            n_exp_ok += all(r["veredicto"] == RESPALDADA for r in res)
            for r in res:
                v[r["veredicto"]] += 1
                if g == "todas":
                    detalle_ok.append({"muestra": k, "grupo": s["grupo"], **r})
        n = sum(v.values())
        correctas[g] = {"explicaciones": n_exp, "explicaciones_aceptadas": n_exp_ok, "frases": n,
                        "respaldadas": v[RESPALDADA], "contradice": v["contradice"],
                        "no_comprobable": v["no comprobable"],
                        "tasa_falsos_positivos": (n - v[RESPALDADA]) / n,
                        "cobertura": 1 - v["no comprobable"] / n}
    # 2. Inyecciones.
    iny = generar()
    por_tipo = {}
    for x in iny:
        s = casos[x["muestra"]][0]
        res = comprobar(x["texto"], s)
        frases = [r["frase"] for r in res]
        r = res[frases.index(x["falsa"])] if x["falsa"] in frases else None
        x["veredicto"] = r["veredicto"] if r else "frase no localizada"
        x["motivos"] = (r["contradicciones"] + r["no_comprobable"]) if r else []
        x["detectada"] = x["veredicto"] != RESPALDADA
    for t in TIPOS:
        xs = [x for x in iny if x["tipo"] == t]
        det = sum(x["detectada"] for x in xs)
        por_tipo[t] = {"inyectadas": len(xs), "detectadas": det, "no_detectadas": len(xs) - det,
                       "tasa_deteccion": det / len(xs),
                       "por_contradiccion": sum(x["veredicto"] == "contradice" for x in xs),
                       "por_no_comprobable": sum(x["veredicto"] == "no comprobable" for x in xs)}
    total = len(iny)
    nodet = sum(not x["detectada"] for x in iny)
    cinco = [x for x in iny if x["tipo"] != "intercambio"]
    r = {"semilla": SEMILLA, "explicaciones_correctas": correctas, "inyecciones_por_tipo": por_tipo,
         "inyecciones_total": total, "no_detectadas_total": nodet,
         "tasa_global_no_detectadas": nodet / total,
         "tasa_no_detectadas_cinco_tipos_pedidos": sum(not x["detectada"] for x in cinco) / len(cinco),
         "umbral_de_descarte": 0.10, "supera_el_umbral": nodet / total > 0.10}
    (SALIDA / "comprobador_medicion.json").write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n")
    with open(SALIDA / "comprobador_inyecciones.jsonl", "w") as f:
        for x in iny:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    with open(SALIDA / "comprobador_correctas.jsonl", "w") as f:
        for x in detalle_ok:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    return r


if __name__ == "__main__":
    print(json.dumps(medir(), ensure_ascii=False, indent=1))
