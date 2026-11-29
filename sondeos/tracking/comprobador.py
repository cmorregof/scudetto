"""Sondeo 3, parte B: comprobador determinista de explicaciones contra su JSON.

Recibe el texto de una explicación y el JSON de la situación (`esquema.py`). Devuelve
un veredicto por frase. Comprueba que el texto sea consistente con el cálculo. No
comprueba que el cálculo ni el modelo de control del campo sean correctos.

Veredictos por frase:
    "respaldada"       todo lo que la frase afirma se encontró en el JSON
    "contradice"       al menos una afirmación reconocida no coincide con el JSON
    "no comprobable"   la frase tiene algo que el comprobador no sabe atar a un campo:
                       una palabra fuera del vocabulario cerrado, un nombre que no
                       está en el JSON, un número o un jugador sin ancla, o ninguna
                       afirmación anclada

Una frase solo se acepta si queda «respaldada». Una frase sin contenido verificable
(«Fue una jugada interesante.») queda «no comprobable» y no se acepta. Es la decisión
conservadora: el comprobador prefiere rechazar una frase cierta a dejar pasar una que
no puede atar al dato. El costo se mide como cobertura.

Cómo funciona. Es un lenguaje controlado: una lista ordenada de patrones, cada uno
atado a campos del JSON. Cada patrón que coincide se comprueba y se consume. Al final
no puede sobrar ningún número, ningún jugador, ninguna palabra de comparación sin
revisar ni ninguna palabra fuera del vocabulario.

Tolerancia de los números. Un número escrito con d decimales respalda un valor v si
|v - n| <= 0,5 * 10^-d + 1e-6. Los enteros de conteo, minuto y dorsal deben ser
exactos. El espacio se escribe en porcentaje de la zona (espacio * 100) y la reducción
en puntos (|reduccion| * 100). Las distancias van en metros.

Uso:
    python -m sondeos.tracking.comprobador sondeos/tracking/resultados/muestra/01
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from sondeos.tracking.contrafactual import NOMBRES
from sondeos.tracking.esquema import ACERCA

RESPALDADA, CONTRADICE, NO_COMPROBABLE = "respaldada", "contradice", "no comprobable"

N = r"(\d+(?:,\d+)?)"
J = r"(<pos>|<def>)"
T = r"(<loc>|<vis>)"
PALABRAS_NUMERO = {"dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
                   "ocho": 8, "nueve": 9, "diez": 10}
BAJA = {"baja", "bajaría", "bajan", "reduce", "reducen", "reduciría", "reducción",
        "menor", "disminuye", "pierde", "quita"}
SUBE = {"sube", "subiría", "aumenta", "aumentan", "aumentaría", "aumento", "mayor",
        "gana", "crece"}
VOCABULARIO = set("""
a al con contra de del el en es la las lo los le para por que se si su un una y o e
ese esa este esta eso con hay él solo según como cuando donde también ya
minuto balón tiene lleva defensor poseedor detectado detectados extrapolado extrapolados
cercano está estuviera estaría moviera mover moverlo movimiento paso pasa pasaría queda
quedaría espacio modelo mide da cambio dirección direcciones mejor cuadro jugadores m
puntos lugar vez frente hasta sale deja incluso decir portería ataca
sería ninguna tiempo zona control
""".split()) | BAJA | SUBE


def _num(txt: str) -> tuple[float, int]:
    return float(txt.replace(",", ".")), (len(txt.split(",")[1]) if "," in txt else 0)


def _cerca(txt: str, valor: float) -> bool:
    n, d = _num(txt)
    return abs(valor - n) <= 0.5 * 10 ** -d + 1e-6


def _entidades(s: dict) -> list[tuple[str, str]]:
    e = [(s["poseedor"]["nombre"], "<pos>"), (s["defensor"]["nombre"], "<def>"),
         (s["partido"]["equipo_local"], "<loc>"), (s["partido"]["equipo_visitante"], "<vis>")]
    return sorted(e, key=lambda x: -len(x[0]))


def partir_frases(texto: str) -> list[str]:
    """Parte en frases. Un punto tras una inicial suelta («J. Risdon») no corta."""
    partes, ini = [], 0
    for m in re.finditer(r"[.!?]+\s+", texto):
        previo = texto[ini:m.start()]
        if texto[m.start()] == "." and re.search(r"(^|[\s(])[A-ZÁÉÍÓÚÑ]$", previo):
            continue
        partes.append(texto[ini:m.end()].strip())
        ini = m.end()
    if texto[ini:].strip():
        partes.append(texto[ini:].strip())
    return partes


class _Frase:
    """Estado de una frase mientras se consumen sus afirmaciones."""

    def __init__(self, frase: str, s: dict):
        self.s = s
        self.fallos: list[str] = []      # contradicciones
        self.fuera: list[str] = []       # no comprobable
        self.hechos: list[str] = []      # afirmaciones verificadas
        t = frase
        for nombre, marca in _entidades(s):
            t = t.replace(nombre, f" {marca} ")
        # Un nombre propio que no está en el JSON: mayúscula que no abre la frase.
        cuerpo = re.sub(r"^\W*\w+", "", t)
        raros = re.findall(r"\b[A-ZÁÉÍÓÚÑ][\wáéíóúñ'-]*", cuerpo)
        if raros:
            self.fuera.append("nombre que no está en el dato: " + " ".join(raros))
        t = t.lower()
        for k in sorted(range(8), key=lambda k: -len(NOMBRES[k])):
            t = t.replace(NOMBRES[k], f" <dir{k}> ")
        t = re.sub(r"(\d)\s*%", r"\1 %", t)
        t = re.sub(r"\b(" + "|".join(PALABRAS_NUMERO) + r")\b",
                   lambda m: str(PALABRAS_NUMERO[m.group(1)]), t)
        self.t = re.sub(r"\s+", " ", t).strip()
        self.roles = {"<pos>": set(), "<def>": set()}

    # -- utilidades -----------------------------------------------------------------
    def ok(self, cond: bool, texto: str) -> None:
        (self.hechos if cond else self.fallos).append(texto)

    def rol(self, marca: str, esperado: str, por: str) -> None:
        self.ok(marca == esperado, f"{por}: {'poseedor' if esperado == '<pos>' else 'defensor'}")

    def equipo(self, jugador: str, eq: str) -> None:
        nombre = self.s["partido"]["equipo_local" if eq == "<loc>" else "equipo_visitante"]
        quien = self.s["poseedor" if jugador == "<pos>" else "defensor"]
        self.ok(quien["equipo"] == nombre, f"equipo de {quien['nombre']}")

    def consumir(self, patron: str, accion, deja: str = " ") -> None:
        """Aplica `accion(match)` a cada coincidencia y la reemplaza por `deja`."""
        def r(m):
            sale = accion(m)
            return f" {sale if isinstance(sale, str) else deja} "
        self.t = re.sub(r"\s+", " ", re.sub(patron, r, self.t)).strip()


def _comprobar_frase(frase: str, s: dict) -> dict:
    f = _Frase(frase, s)
    red = s["reduccion"]
    k_opt = NOMBRES.index(s["direccion_optima"])
    acerca = s["cambio_distancia"] == ACERCA
    d0, d1 = s["distancia_poseedor_defensor_m"], s["distancia_contrafactual_m"]
    e0, e1 = 100 * s["espacio_original"], 100 * s["espacio_contrafactual"]

    # 1. Aposiciones de equipo y dorsal. Dejan la marca del jugador.
    def apo_dorsal(m):
        quien = s["poseedor" if m[1] == "<pos>" else "defensor"]
        f.ok(int(_num(m[2])[0]) == quien["dorsal"] and "," not in m[2], f"dorsal de {quien['nombre']}")
        f.equipo(m[1], m[3])
        return m[1]
    f.consumir(J + r" ?, dorsal " + N + " de " + T + r"(?: ?,)?", apo_dorsal)
    f.consumir(J + r" ?\( ?" + T + r" ?\)", lambda m: (f.equipo(m[1], m[2]), m[1])[1])
    f.consumir(J + r" ?, de " + T + r"(?: ?,)?", lambda m: (f.equipo(m[1], m[2]), m[1])[1])

    # 2. Partido, minuto y periodo.
    def partido(m):
        f.ok(m[1] == "<loc>" and m[2] == "<vis>", "local contra visitante")
    f.consumir(T + " contra " + T, partido)
    f.consumir(r"minuto " + N, lambda m: f.ok("," not in m[1] and int(m[1]) == s["minuto"], "minuto"))
    f.consumir(r"(primer|segundo) tiempo",
               lambda m: f.ok((m[1] == "primer") == (s["periodo"] == 1), "periodo"))
    f.consumir(r"(?:tiene|lleva) el balón para " + T,
               lambda m: (f.equipo("<pos>", m[1]), "tiene el balón")[1])

    # 3. Conteos.
    def cuenta_dir(reducen, evaluadas):
        f.ok(int(evaluadas) == s["direcciones_evaluadas"], "direcciones evaluadas")
        f.ok(int(reducen) == s["direcciones_que_reducen"], "direcciones que reducen")
    f.consumir(r"ninguna de las (\d+) direcciones (?:lo )?reduce", lambda m: cuenta_dir(0, m[1]))
    f.consumir(r"(?:solo )?(\d+) de las (\d+) direcciones (?:lo )?reducen", lambda m: cuenta_dir(m[1], m[2]))
    f.consumir(r"de las (\d+) direcciones ?, (?:solo )?(\d+) (?:lo )?reducen", lambda m: cuenta_dir(m[2], m[1]))
    f.consumir(r"(\d+) jugadores detectados",
               lambda m: f.ok(int(m[1]) == s["jugadores_detectados"], "jugadores detectados"))
    f.consumir(r"(\d+) extrapolados?",
               lambda m: f.ok(int(m[1]) == s["jugadores_extrapolados"], "jugadores extrapolados"))

    # 4. Roles de los jugadores.
    f.consumir(J + r" (?:tiene|lleva) el balón", lambda m: f.rol(m[1], "<pos>", "tiene el balón"))
    f.consumir(r"más cercano a " + J, lambda m: (f.rol(m[1], "<pos>", "más cercano a"), "más cercano")[1])
    f.consumir(r"defensor (?:detectado )?más cercano ?,? (?:es )?" + J,
               lambda m: (f.rol(m[1], "<def>", "defensor más cercano"), "<def!>")[1])
    f.consumir(J + r" ?,? es el defensor", lambda m: (f.rol(m[1], "<def>", "es el defensor"), "<def!> es el defensor")[1])
    f.consumir(r"poseedor " + J, lambda m: (f.rol(m[1], "<pos>", "poseedor"), "poseedor")[1])
    f.consumir(r"(?:mover a|moverlo a|si|con|la de) " + J,
               lambda m: (f.rol(m[2 - 1], "<def>", "se mueve"), "con <def!>")[1])
    f.consumir(J + r"(?= (?:se moviera|estuviera|se aleja|se acerca|se alejaría|se acercaría|está a|, que está a))",
               lambda m: (f.rol(m[1], "<def>", "sujeto del movimiento o la distancia"), "<def!>")[1])
    f.t = f.t.replace("<def!>", "")
    f.consumir(r"defensor (?:detectado )?más cercano", lambda m: None)

    # 5. Distancias en metros.
    for k in range(8):
        def paso(m, k=k):
            f.ok(_cerca(m[1], s["paso_m"]), "paso")
            f.ok(k == k_opt, "dirección óptima")
            return "<mov>"
        f.consumir(N + rf" m <dir{k}>", paso)
        f.consumir(rf"<dir{k}>", lambda m, k=k: (f.ok(k == k_opt, "dirección óptima"), "<mov>")[1])
    f.consumir(r"a " + N + r" m de la portería(?: que ataca)?",
               lambda m: f.ok(_cerca(m[1], s["distancia_poseedor_porteria_m"]), "distancia a la portería"))
    f.consumir(r"de " + N + " m a " + N + " m",
               lambda m: (f.ok(_cerca(m[1], d0), "distancia original"), f.ok(_cerca(m[2], d1), "distancia contrafactual")))
    f.consumir(r"(?:hasta|queda a|quedaría a) " + N + r" m(?: del poseedor)?",
               lambda m: f.ok(_cerca(m[1], d1), "distancia contrafactual"))

    def a_del_poseedor(m):
        antes = f.t[:m.start()]
        f.ok(_cerca(m[1], d1 if "<mov>" in antes else d0), "distancia al poseedor")
    f.consumir(r"a " + N + r" m del poseedor", a_del_poseedor)
    f.consumir(r"(?:está a|, a|con a|^a) " + N + r" m(?: de él)?",
               lambda m: f.ok(_cerca(m[1], d0), "distancia original"))

    # 6. Espacio en porcentaje y reducción en puntos.
    f.consumir(r"de " + N + " % a " + N + " %",
               lambda m: (f.ok(_cerca(m[1], e0), "espacio original"), f.ok(_cerca(m[2], e1), "espacio contrafactual")))
    f.consumir(N + r" %(?: de espacio para el poseedor)? (?:en lugar de|en vez de|frente a) " + N + " %",
               lambda m: (f.ok(_cerca(m[1], e1), "espacio contrafactual"), f.ok(_cerca(m[2], e0), "espacio original")))
    f.consumir(r"(baja a|deja en) " + N + " %",
               lambda m: (f.ok(_cerca(m[2], e1), "espacio contrafactual"), m[1].split()[0])[1])
    f.consumir(r"(?:espacio de|es) " + N + " %", lambda m: f.ok(_cerca(m[1], e0), "espacio original"))
    f.consumir(N + r" puntos", lambda m: f.ok(_cerca(m[1], abs(100 * red)), "reducción en puntos"), deja="<pts>")

    # 7. Palabras de comparación contra el signo del dato.
    f.consumir(r"la que menos lo aumenta", lambda m: f.ok(red < 0, "el espacio aumenta"))  # ancla
    n_anclas = len(f.hechos) + len(f.fallos)
    f.consumir(r"la que deja (más|menos) espacio",
               lambda m: f.ok(m[1] == "menos", "la óptima es la que deja menos espacio"))
    f.consumir(r"(?:la )?que (más|menos) (?=lo reduce|reduce)",
               lambda m: f.ok(m[1] == "más", "la óptima es la que más reduce"))
    f.consumir(r"(mayor|menor) (?=reducción)",
               lambda m: f.ok(m[1] == "mayor", "la óptima es la mayor reducción"))
    f.consumir(r"<pts> (más|menos)", lambda m: f.ok((m[1] == "menos") == (red > 0), "signo de los puntos"))
    f.consumir(r"(más|menos) (?:de )?espacio", lambda m: f.ok((m[1] == "menos") == (red > 0), "signo del espacio"))
    f.consumir(r"(?:se|lo) (aleja|alejaría|acerca|acercaría) (?:del|al) poseedor",
               lambda m: f.ok(m[1].startswith("acerca") == acerca, "el defensor se acerca o se aleja"))
    f.consumir(r"(aleja|acerca) al defensor",
               lambda m: f.ok((m[1] == "acerca") == acerca, "el defensor se acerca o se aleja"))
    resto = re.findall(r"[a-záéíóúñü]+|<[a-z0-9!]+>|\d+(?:,\d+)?|%", f.t)
    for w in resto:
        if w in BAJA:
            f.ok(red > 0, f"«{w}»: el espacio baja")
        elif w in SUBE:
            f.ok(red < 0, f"«{w}»: el espacio sube")

    # 8. Lo que sobra.
    for w in resto:
        if re.fullmatch(r"\d+(?:,\d+)?|%", w):
            f.fuera.append(f"número sin ancla: {w}")
        elif w in ("<pos>", "<def>", "<loc>", "<vis>"):
            f.fuera.append(f"mención sin papel comprobable: {w}")
        elif w.startswith("<"):
            continue
        elif w not in VOCABULARIO:
            f.fuera.append(f"palabra fuera del vocabulario: {w}")
    if n_anclas == 0 and not f.fuera:
        f.fuera.append("sin afirmación anclada al dato")

    veredicto = CONTRADICE if f.fallos else NO_COMPROBABLE if f.fuera else RESPALDADA
    return {"frase": frase, "veredicto": veredicto, "contradicciones": f.fallos,
            "no_comprobable": f.fuera, "verificado": f.hechos}


def comprobar(texto: str, s: dict) -> list[dict]:
    """Un veredicto por frase de `texto` contra la situación `s`."""
    # Las marcas de entidad protegen las iniciales al partir.
    return [_comprobar_frase(fr, s) for fr in partir_frases(texto.strip())]


def aceptada(resultado: list[dict]) -> bool:
    return all(r["veredicto"] == RESPALDADA for r in resultado)


def main(argv):
    base = Path(argv[1])
    s = json.loads(base.with_suffix(".json").read_text())
    for r in comprobar(base.with_suffix(".txt").read_text(), s):
        print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv)
