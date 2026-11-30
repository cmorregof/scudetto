"""Sondeo 3, parte B: comprobador determinista de explicaciones contra su JSON.

Comprueba que un texto sea consistente con el JSON de una situación (`esquema.py`).
No comprueba que el cálculo ni el modelo de control del campo sean correctos.

Hay dos vías, una función por vía. Las dos reciben primero el JSON de la situación
y devuelven una lista con un resultado por frase.

    comprobar_libre(situacion: dict, texto: str) -> list[dict]
        Vía libre. `texto` es la explicación completa, en una cadena. El comprobador
        la parte en frases y decide por patrones a qué campo se ata cada cosa.

    comprobar_estructurada(situacion: dict, frases: list[dict]) -> list[dict]
        Vía estructurada. `frases` es una lista de objetos con exactamente dos claves:

            {"frase": "Con F. De Vries 2 m hacia su portería, el espacio del poseedor
                       baja de 23,5 % a 17,6 %.",
             "campos": ["defensor.nombre", "paso_m", "direccion_optima",
                        "espacio_original", "espacio_contrafactual"]}

        `frase` es una cadena con una frase (si trae varias se juzgan juntas, como
        una unidad). `campos` es una lista de rutas del JSON de la situación,
        escritas con puntos: "minuto", "poseedor.nombre", "defensor.equipo",
        "partido.equipo_local", "espacio_original", "direccion_optima". Una ruta
        de objeto ("poseedor") vale por cualquiera de sus campos.

Cada resultado es un diccionario:
    frase            la frase juzgada
    veredicto        "respaldada", "contradice" o "no comprobable"
    motivos          lista de cadenas: las contradicciones y lo no comprobable
    contradicciones, no_comprobable     las dos partes de `motivos`, por separado
    verificado       afirmaciones que sí coinciden con el JSON
    campos_usados    rutas del JSON contra las que se comprobó algo
    campos_declarados   solo en la vía estructurada

Veredictos:
    "respaldada"       todo lo que la frase afirma se encontró en el JSON
    "contradice"       al menos una afirmación reconocida no coincide con el JSON
    "no comprobable"   la frase tiene algo que el comprobador no sabe atar a un campo
Una frase solo se acepta si queda «respaldada».

Reglas de la vía libre (la estructurada las aplica todas y añade las suyas):

1. Lenguaje controlado. Una lista ordenada de patrones, cada uno atado a campos del
   JSON. Cada patrón que coincide se comprueba y se consume. Al final no puede sobrar
   ningún número, ninguna mención de jugador o equipo, ni ninguna palabra fuera del
   vocabulario libre. El vocabulario libre son palabras de función y de marco
   (`VOCABULARIO`). Las palabras de contenido (balón, portería, defensor, poseedor,
   jugadores, minuto...) solo valen dentro de un patrón.
2. Papeles. «El poseedor» y «el defensor» se tratan igual que los nombres propios:
   se convierten en la misma marca y toda mención debe caer en una casilla de papel.
   Tener el balón, ser dueño del espacio, ser el punto del que se mide la distancia
   al defensor y estar a cierta distancia de la portería son casillas del poseedor.
   Moverse, estar o quedar a cierta distancia del poseedor y acercarse o alejarse son
   casillas del defensor. Una mención en la casilla del otro papel «contradice». Una
   mención fuera de toda casilla es «no comprobable». El espacio de un equipo solo
   se acepta si es el equipo del poseedor.
3. Cada distancia tiene dueño. «A N m de la portería» solo se acepta atada a quien
   tiene el balón. La distancia entre los dos jugadores solo se acepta en las
   construcciones que dicen de quién es. Si la frase habla del contrafactual y no se
   sabe si la distancia es de antes o de después de mover, queda «no comprobable».
   Lo mismo vale para «el espacio es N %» en una frase que nombra un movimiento.
4. Causa y consecuencia. El JSON no afirma causas. Una frase con un conector causal
   o de consecuencia (`CAUSALES`: «por eso», «porque», «así que», «por lo tanto»,
   «gracias a», «debido a», «ya que», «por lo que», «entonces», «hace que»...) queda
   «no comprobable» entera, aunque sus números coincidan. Excepción escrita: «con lo
   que» y «con la que» detrás de un movimiento, porque introducen el resultado medido
   de ese mismo movimiento (la distancia o el espacio contrafactual), que sí es campo.
5. Una frase sin ninguna afirmación anclada a un campo queda «no comprobable».
6. Tolerancia. Un número escrito con d decimales respalda un valor v si
   |v - n| <= 0,5 * 10^-d + 1e-6. Conteos, minuto y dorsal son enteros exactos. El
   espacio va en porcentaje de la zona (espacio * 100), la reducción en puntos
   (|reduccion| * 100) y las distancias en metros.

Reglas añadidas por la vía estructurada:

a. Cada ruta declarada debe existir en el JSON. Si no, «no comprobable».
b. Cada mención explícita de la frase (número, nombre de jugador, nombre de equipo,
   dirección, periodo, acercarse o alejarse) se comprueba contra su campo y ese campo
   debe estar declarado. Si no lo está, «no comprobable».
c. Cada campo declarado debe usarse en la frase. Si sobra, «no comprobable».
d. Un valor que no coincide con el JSON sigue siendo «contradice».

Qué campo pide cada mención:
    nombre propio del poseedor o del defensor   poseedor.nombre, defensor.nombre
    nombre de un equipo            cualquier ruta de equipo cuyo valor sea ese nombre
                                   (poseedor.equipo, defensor.equipo, partido.equipo_*)
    dorsal                         poseedor.dorsal, defensor.dorsal
    minuto, primer o segundo tiempo             minuto, periodo
    N m de la portería             distancia_poseedor_porteria_m
    distancia entre los dos        distancia_poseedor_defensor_m (antes de mover),
                                   distancia_contrafactual_m (después)
    «2 m» del paso, la dirección   paso_m, direccion_optima
    porcentajes de espacio         espacio_original, espacio_contrafactual
    N puntos                       reduccion
    conteos                        direcciones_evaluadas, direcciones_que_reducen,
                                   jugadores_detectados, jugadores_extrapolados
    se acerca, se aleja            cambio_distancia o cualquiera de las dos distancias
Las palabras de comparación (baja, sube, reduce, menos...) se comprueban siempre
contra el signo de `reduccion`. No obligan a declarar nada, y permiten declarar
reduccion, espacio_original, espacio_contrafactual o direcciones_que_reducen. Los
nombres comunes «el poseedor» y «el defensor» no obligan a declarar nada.

La vía estructurada nunca acepta una frase que la vía libre rechaza: solo añade
motivos de rechazo.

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
J = r"(<(?:pos|def)\+?>)"       # mención de jugador, con o sin papel ya comprobado
T = r"(<loc>|<vis>)"
PALABRAS_NUMERO = {"dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
                   "ocho": 8, "nueve": 9, "diez": 10}
BAJA = {"baja", "bajaría", "bajan", "reduce", "reducen", "reduciría", "reducción",
        "menor", "disminuye", "pierde", "quita"}
SUBE = {"sube", "subiría", "aumenta", "aumentan", "aumentaría", "aumento", "mayor",
        "gana", "crece"}
# Vocabulario libre: palabras de función y de marco. Ninguna nombra un jugador, un
# objeto del juego ni una relación de causa.
VOCABULARIO = set("""
a con de el en es la las lo los le para que se si su un una y o e
ese esa este esta él según
está estuviera estaría moviera mover moverlo movimiento paso pasa pasaría queda
quedaría modelo mide da cambio dirección mejor m
lugar vez sale deja incluso decir sería
""".split()) | BAJA | SUBE
# Conectores de causa o de consecuencia. Cualquiera deja la frase «no comprobable».
CAUSALES = [
    r"por es[oae]s?", r"por est[oae]s?", r"por ell[oa]s?", r"por lo que", r"por lo tanto",
    r"por tanto", r"por consiguiente", r"por ende", r"por culpa de", r"por causa de",
    r"porque", r"pues", r"puesto que", r"ya que", r"dado que", r"debido a", r"gracias a",
    r"a causa de", r"a raíz de", r"así que", r"así", r"de modo que", r"de manera que",
    r"de forma que", r"de ahí", r"en consecuencia", r"como consecuencia", r"como resultado",
    r"entonces", r"luego", r"para que", r"(?<!con )lo que", r"lo cual", r"hace que", r"hacen que",
    r"hizo que", r"haría que", r"provoca\w*", r"caus[ao]\w*", r"oblig[aó]\w*", r"permit[eií]\w*",
    r"logr[aó]\w*", r"consigu\w+", r"explica\w*", r"se debe a", r"resulta\w*", r"implica\w*",
    r"conlleva\w*", r"lleva a", r"genera\w*", r"produc[ei]\w*", r"motiv[aoó]\w*",
    r"al no", r"como (?!consecuencia|resultado)",
]
_RE_CAUSAL = re.compile(r"(?<![\wáéíóúñü])(?:" + "|".join(CAUSALES) + r")(?![\wáéíóúñü])")
_RE_CON_LO_QUE = re.compile(r"\bcon l[oa] que\b")

C_RED = ("reduccion", "espacio_original", "espacio_contrafactual", "direcciones_que_reducen")
C_CAMBIO = ("cambio_distancia", "distancia_poseedor_defensor_m", "distancia_contrafactual_m")
D0, D1 = "distancia_poseedor_defensor_m", "distancia_contrafactual_m"
RUTAS_EQUIPO = ("partido.equipo_local", "partido.equipo_visitante", "poseedor.equipo",
                "defensor.equipo")


def _num(txt: str) -> tuple[float, int]:
    return float(txt.replace(",", ".")), (len(txt.split(",")[1]) if "," in txt else 0)


def _cerca(txt: str, valor: float) -> bool:
    n, d = _num(txt)
    return abs(valor - n) <= 0.5 * 10 ** -d + 1e-6


def _entero(txt: str, valor: int) -> bool:
    return "," not in txt and int(txt) == int(valor)


def _valor(s: dict, ruta: str):
    v = s
    for parte in ruta.split("."):
        v = v[parte]
    return v


def _existe(s: dict, ruta: str) -> bool:
    try:
        _valor(s, ruta)
    except (KeyError, TypeError):
        return False
    return True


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


def _base(marca: str) -> str:
    return marca.replace("+", "")


class _Frase:
    """Estado de una frase mientras se consumen sus afirmaciones."""

    def __init__(self, frase: str, s: dict):
        self.s = s
        self.fallos: list[str] = []      # contradicciones
        self.fuera: list[str] = []       # no comprobable
        self.hechos: list[str] = []      # afirmaciones verificadas
        # (rutas admisibles, obligatorio, descripción): qué campos usa la frase.
        self.usos: list[tuple[tuple[str, ...], bool, str]] = []
        self.anclas = 0                  # afirmaciones atadas a un valor del JSON
        nombres = [n for n, _ in _entidades(s)]
        if len(set(nombres)) < 4 or s["poseedor"]["nombre"] == s["defensor"]["nombre"]:
            self.fuera.append("dos entidades del dato comparten nombre")
        t = frase
        campo_nombre = {"<pos>": "poseedor.nombre", "<def>": "defensor.nombre"}
        for nombre, marca in _entidades(s):
            if nombre in t and marca in campo_nombre:
                self.usos.append(((campo_nombre[marca],), True, f"nombre «{nombre}»"))
            t = t.replace(nombre, f" {marca} ")
        # Un nombre propio que no está en el JSON: mayúscula que no abre la frase.
        cuerpo = re.sub(r"^\W*\w+", "", t)
        raros = re.findall(r"\b[A-ZÁÉÍÓÚÑ][\wáéíóúñ'-]*", cuerpo)
        if raros:
            self.fuera.append("nombre que no está en el dato: " + " ".join(raros))
        t = t.lower()
        for m in _RE_CAUSAL.finditer(t):
            self.fuera.append(f"conector de causa o consecuencia: «{m.group()}»")
        for k in sorted(range(8), key=lambda k: -len(NOMBRES[k])):
            t = t.replace(NOMBRES[k], f" <dir{k}> ")
        # «con lo que» solo vale detrás de un movimiento ya nombrado.
        for m in _RE_CON_LO_QUE.finditer(t):
            if not re.search(r"<dir\d>", t[:m.start()]):
                self.fuera.append(f"conector de causa o consecuencia: «{m.group()}»")
        t = re.sub(r"\bdel\b", "de el", t)
        t = re.sub(r"\bal\b", "a el", t)
        t = re.sub(r"(\d)\s*%", r"\1 %", t)
        t = re.sub(r"\b(" + "|".join(PALABRAS_NUMERO) + r")\b",
                   lambda m: str(PALABRAS_NUMERO[m.group(1)]), t)
        self.t = re.sub(r"\s+", " ", t).strip()
        # ¿La frase habla del contrafactual? Decide si una distancia suelta es ambigua.
        self.contrafactual = bool(re.search(r"<dir\d>|%|puntos", self.t))

    # -- utilidades -----------------------------------------------------------------
    def ok(self, cond: bool, texto: str, campos: tuple[str, ...] = (), obligatorio: bool = True,
           ancla: bool = True) -> None:
        (self.hechos if cond else self.fallos).append(texto)
        self.anclas += ancla
        if campos:
            self.usos.append((tuple(campos), obligatorio, texto))

    def rol(self, marca: str, esperado: str, por: str) -> str:
        """Comprueba el papel de una mención y la devuelve marcada como comprobada."""
        b = _base(marca)
        papel = "poseedor" if esperado == "<pos>" else "defensor"
        self.ok(b == esperado, f"{por}: es el {papel}",
                (("poseedor" if b == "<pos>" else "defensor") + ".player_id",),
                obligatorio=False, ancla=False)
        return b[:-1] + "+>"

    def rutas_equipo(self, eq: str) -> tuple[str, ...]:
        nombre = self.s["partido"]["equipo_local" if eq == "<loc>" else "equipo_visitante"]
        return tuple(r for r in RUTAS_EQUIPO if _valor(self.s, r) == nombre)

    def equipo(self, jugador: str, eq: str) -> None:
        nombre = self.s["partido"]["equipo_local" if eq == "<loc>" else "equipo_visitante"]
        quien = self.s["poseedor" if _base(jugador) == "<pos>" else "defensor"]
        propia = ("poseedor" if _base(jugador) == "<pos>" else "defensor") + ".equipo"
        rutas = sorted(self.rutas_equipo(eq), key=lambda r: r != propia)
        self.ok(quien["equipo"] == nombre, f"equipo de {quien['nombre']}", tuple(rutas) or (propia,))

    def consumir(self, patron: str, accion, deja: str = " ") -> None:
        """Aplica `accion(match)` a cada coincidencia y la reemplaza por `deja`.

        Si la acción devuelve una cadena, esa cadena reemplaza la coincidencia. Si
        devuelve False, la coincidencia se deja como estaba.
        """
        def r(m):
            sale = accion(m)
            if sale is False:
                return m.group()
            return f" {sale if isinstance(sale, str) else deja} "
        self.t = re.sub(r"\s+", " ", re.sub(patron, r, self.t)).strip()


def _analizar(frase: str, s: dict) -> _Frase:
    f = _Frase(frase, s)
    red = s["reduccion"]
    k_opt = NOMBRES.index(s["direccion_optima"])
    acerca = s["cambio_distancia"] == ACERCA
    d0, d1 = s[D0], s[D1]
    e0, e1 = 100 * s["espacio_original"], 100 * s["espacio_contrafactual"]
    quien = lambda j: "poseedor" if _base(j) == "<pos>" else "defensor"   # noqa: E731

    # 1. Aposiciones de equipo y dorsal. Dejan la mención del jugador.
    def aposiciones():
        def apo_dorsal(m):
            q = quien(m[1])
            f.ok(_entero(m[2], s[q]["dorsal"]), f"dorsal de {s[q]['nombre']}", (q + ".dorsal",))
            f.equipo(m[1], m[3])
            return m[1]
        f.consumir(J + r" ?, dorsal " + N + " de " + T, apo_dorsal)
        f.consumir(J + r" ?\( ?" + T + r" ?\)", lambda m: (f.equipo(m[1], m[2]), m[1])[1])
        f.consumir(J + r" ?, de " + T, lambda m: (f.equipo(m[1], m[2]), m[1])[1])
    aposiciones()

    # 2. Identidades: quién es el defensor y quién el poseedor. Después los nombres
    #    comunes pasan a ser la misma marca que los nombres propios.
    DEF = r"el defensor( detectado)?(?: más cercano)?"

    def detectado(texto):
        if texto:
            f.ok(s["defensor"]["detectado"] is True, "el defensor está detectado",
                 ("defensor.detectado",), obligatorio=False, ancla=False)

    def identidad(m, j_pos, j_def, det, dist=None):
        detectado(det)
        if j_pos:
            f.rol(j_pos, "<pos>", "más cercano a")
        marca = f.rol(j_def, "<def>", "defensor más cercano")
        if dist:
            f.ok(_cerca(dist, d0), "distancia original", (D0,))
        return marca
    f.consumir(r"el defensor( detectado)? más cercano a " + J + r" ?,? es " + J + r"(?: ?, a " + N + " m)?",
               lambda m: identidad(m, m[2], m[3], m[1], m[4]))
    f.consumir(r"el defensor( detectado)? más cercano ?,? es " + J + r"(?: ?, a " + N + " m)?",
               lambda m: identidad(m, None, m[2], m[1], m[3]))
    f.consumir(DEF + " ?, " + J + r"(?= ?,)", lambda m: identidad(m, None, m[2], m[1]))
    f.consumir(J + r" ?,? es " + DEF, lambda m: identidad(m, None, m[1], m[2]))

    def predicado(m):
        previas = re.findall(J, f.t[:m.start()])
        if not previas:
            return False
        detectado(m[1])
        f.rol(previas[-1], "<def>", "es el defensor")
    f.consumir(r"(?:y )?es " + DEF, predicado)
    f.consumir(r"el poseedor ?,? " + J, lambda m: f.rol(m[1], "<pos>", "poseedor"))
    f.consumir(J + r" ?,? es el poseedor", lambda m: f.rol(m[1], "<pos>", "es el poseedor"))
    f.consumir(DEF, lambda m: (detectado(m[1]), "<def>")[1])
    f.consumir(r"el poseedor", lambda m: "<pos>")
    aposiciones()

    # 3. El espacio y de quién es.
    def espacio(m):
        if m[1] and m[1].startswith("<"):
            if m[1] in ("<loc>", "<vis>"):
                nombre = s["partido"]["equipo_local" if m[1] == "<loc>" else "equipo_visitante"]
                f.ok(s["poseedor"]["equipo"] == nombre, "el espacio es del equipo del poseedor",
                     f.rutas_equipo(m[1]))
            else:
                f.rol(m[1], "<pos>", "dueño del espacio")
        return "<esp>"
    f.consumir(r"(?:(?:el|su|ese|un) )?espacio(?: (?:de|para) (<\w+\+?>))?", espacio)

    # 4. Partido, minuto y periodo.
    def partido(m):
        f.ok(m[1] == "<loc>", "local contra visitante", ("partido.equipo_local",))
        f.ok(m[2] == "<vis>", "local contra visitante", ("partido.equipo_visitante",))
    f.consumir(T + " contra " + T, partido)
    f.consumir(r"(?:en el )?minuto " + N, lambda m: f.ok(_entero(m[1], s["minuto"]), "minuto", ("minuto",)))
    f.consumir(r"(?:en el )?(primer|segundo) tiempo",
               lambda m: f.ok((m[1] == "primer") == (s["periodo"] == 1), "periodo", ("periodo",)))

    # 5. Conteos.
    def cuenta_dir(reducen, evaluadas):
        f.ok(int(evaluadas) == s["direcciones_evaluadas"], "direcciones evaluadas", ("direcciones_evaluadas",))
        f.ok(int(reducen) == s["direcciones_que_reducen"], "direcciones que reducen", ("direcciones_que_reducen",))
    f.consumir(r"ninguna de las (\d+) direcciones (?:lo )?reduce(?![a-záéíóúñ])", lambda m: cuenta_dir(0, m[1]))
    f.consumir(r"(?:solo )?(\d+) de las (\d+) direcciones (?:lo )?reducen", lambda m: cuenta_dir(m[1], m[2]))
    f.consumir(r"de las (\d+) direcciones ?, (?:solo )?(\d+) (?:lo )?reducen", lambda m: cuenta_dir(m[2], m[1]))
    f.consumir(r"(?:en (?:el|ese) cuadro )?(?:hay )?(\d+) jugadores detectados",
               lambda m: f.ok(int(m[1]) == s["jugadores_detectados"], "jugadores detectados", ("jugadores_detectados",)))
    f.consumir(r"(\d+) extrapolados?",
               lambda m: f.ok(int(m[1]) == s["jugadores_extrapolados"], "jugadores extrapolados", ("jugadores_extrapolados",)))

    # 6. Quién tiene el balón y a qué distancia de la portería.
    def balon(m):
        f.rol(m[1], "<pos>", "tiene el balón")
        if m[2]:
            f.equipo("<pos>", m[2])
        return "<tb>"
    f.consumir(J + r" ?,? (?:tiene|lleva) el balón(?: para " + T + ")?", balon)
    PORT = N + r" m de la portería(?: que ataca)?"
    f.consumir(r"<tb> ?,? a " + PORT,
               lambda m: (f.ok(_cerca(m[1], s["distancia_poseedor_porteria_m"]), "distancia a la portería",
                               ("distancia_poseedor_porteria_m",)), "<tb>")[1])

    def porteria(m):
        f.rol(m[1], "<pos>", "distancia a la portería")
        f.ok(_cerca(m[2], s["distancia_poseedor_porteria_m"]), "distancia a la portería",
             ("distancia_poseedor_porteria_m",))
    f.consumir(J + r" ?,? (?:que )?(?:está|queda|quedaría) a " + PORT, porteria)

    # 7. Movimiento: paso y dirección.
    for k in range(8):
        def paso(m, k=k):
            f.ok(_cerca(m[1], s["paso_m"]), "paso", ("paso_m",))
            f.ok(k == k_opt, "dirección óptima", ("direccion_optima",))
            return "<mov>"
        f.consumir(N + rf" m <dir{k}>", paso)
        f.consumir(rf"<dir{k}>", lambda m, k=k: (f.ok(k == k_opt, "dirección óptima", ("direccion_optima",)), "<mov>")[1])

    # 8. Papeles en el movimiento y en la distancia entre los dos jugadores.
    def con_a(m):
        f.rol(m[1], "<def>", "está a una distancia del poseedor")
        f.ok(_cerca(m[2], d0), "distancia original", (D0,))
        return "<tb>"
    f.consumir(r"<tb> ?,? (?:y )?con " + J + r" a " + N + r" m(?: de él)?(?! de)", con_a)

    def esta_a(m):
        if "<mov>" in f.t[:m.start()]:
            return False        # tras un movimiento no se sabe si es antes o después
        f.rol(m[1], "<def>", "está a una distancia del poseedor")
        if m[3]:
            f.rol(m[3], "<pos>", "distancia medida al poseedor")
        f.ok(_cerca(m[2], d0), "distancia original", (D0,))
        return _base(m[1])[:-1] + "+>"
    f.consumir(J + r" ?,? (?:que )?está a " + N + r" m(?: de él| de " + J + r")?(?! de)", esta_a)
    f.consumir(r"(?:mover a|si|con|la de) " + J,
               lambda m: m[0].replace(m[1], f.rol(m[1], "<def>", "se mueve")))
    f.consumir(J + r"(?= ?,? (?:se moviera|estuviera|estaría|(?:se|lo) (?:aleja|acerca)|queda a|quedaría a))",
               lambda m: f.rol(m[1], "<def>", "sujeto del movimiento"))

    def cambio(m):
        f.rol(m[2], "<pos>", "se acerca o se aleja de")
        f.ok(m[1].startswith("acerca") == acerca, "el defensor se acerca o se aleja", C_CAMBIO)
    f.consumir(r"(?:se|lo) (aleja|alejaría|acerca|acercaría) (?:de|a) " + J, cambio)

    def cambio_def(m):
        f.rol(m[2], "<def>", "a quien se acerca o se aleja")
        f.ok((m[1] == "acerca") == acerca, "el defensor se acerca o se aleja", C_CAMBIO)
    f.consumir(r"(aleja|acerca) a " + J, cambio_def)
    f.consumir(J + r"(?= ?,? hasta)", lambda m: f.rol(m[1], "<def>", "sujeto del movimiento"))
    f.consumir(r"de " + N + " m a " + N + r" m(?! de)",
               lambda m: (f.ok(_cerca(m[1], d0), "distancia original", (D0,)),
                          f.ok(_cerca(m[2], d1), "distancia contrafactual", (D1,))))

    def hasta(m):
        if m[2]:
            f.rol(m[2], "<pos>", "distancia medida al poseedor")
        f.ok(_cerca(m[1], d1), "distancia contrafactual", (D1,))
    f.consumir(r"(?:hasta|queda a|quedaría a) " + N + r" m(?: de " + J + r")?(?! de)", hasta)

    def a_del_poseedor(m):
        if _base(m[2]) != "<pos>":
            return False
        if "<mov>" in f.t[:m.start()]:
            f.ok(_cerca(m[1], d1), "distancia contrafactual", (D1,))
        elif not f.contrafactual:
            f.ok(_cerca(m[1], d0), "distancia original", (D0,))
        else:
            return False        # no se sabe si es antes o después de mover
        f.rol(m[2], "<pos>", "distancia medida al poseedor")
    f.consumir(r"a " + N + r" m de " + J, a_del_poseedor)
    f.consumir(r"(?:^|(?<=y )|(?<=, ))está a " + N + r" m(?: de él)?(?! de)",
               lambda m: False if "<mov>" in f.t[:m.start()]
               else f.ok(_cerca(m[1], d0), "distancia original", (D0,)))

    # 9. Espacio en porcentaje y reducción en puntos.
    E0, E1 = ("espacio_original",), ("espacio_contrafactual",)
    f.consumir(r"de " + N + " % a " + N + " %",
               lambda m: (f.ok(_cerca(m[1], e0), "espacio original", E0),
                          f.ok(_cerca(m[2], e1), "espacio contrafactual", E1)))
    f.consumir(N + r" %(?: de <esp>)? (?:en lugar de|en vez de|frente a) " + N + " %",
               lambda m: (f.ok(_cerca(m[1], e1), "espacio contrafactual", E1),
                          f.ok(_cerca(m[2], e0), "espacio original", E0)))
    f.consumir(r"(baja a|deja en) " + N + " %",
               lambda m: (f.ok(_cerca(m[2], e1), "espacio contrafactual", E1), m[1].split()[0])[1])
    # El espacio «es N %» solo es el original si la frase no nombra un movimiento.
    f.consumir(r"(?:<esp> de|es) " + N + " %",
               lambda m: False if "<mov>" in f.t else f.ok(_cerca(m[1], e0), "espacio original", E0))
    f.consumir(N + r" puntos", lambda m: f.ok(_cerca(m[1], abs(100 * red)), "reducción en puntos", ("reduccion",)),
               deja="<pts>")

    # 10. Palabras de comparación contra el signo del dato. No cuentan como ancla,
    #     salvo «la que menos lo aumenta», que afirma el signo del cambio.
    def signo(cond, texto):
        f.ok(cond, texto, C_RED + ("direccion_optima",), obligatorio=False, ancla=False)
    f.consumir(r"la que menos lo aumenta",
               lambda m: f.ok(red < 0, "el espacio aumenta", C_RED, obligatorio=False))
    f.consumir(r"la que deja (más|menos) <esp>",
               lambda m: signo(m[1] == "menos", "la óptima es la que deja menos espacio"))
    f.consumir(r"(?:la )?que (más|menos) (?=lo reduce|reduce)",
               lambda m: signo(m[1] == "más", "la óptima es la que más reduce"))
    f.consumir(r"(mayor|menor) (?=reducción)",
               lambda m: signo(m[1] == "mayor", "la óptima es la mayor reducción"))
    f.consumir(r"<pts> (más|menos)", lambda m: signo((m[1] == "menos") == (red > 0), "signo de los puntos"))
    f.consumir(r"(más|menos) (?:de )?<esp>", lambda m: signo((m[1] == "menos") == (red > 0), "signo del espacio"))
    resto = re.findall(r"[a-záéíóúñü]+|<[a-z0-9+]+>|\d+(?:,\d+)?|%", f.t)
    for w in resto:
        if w in BAJA:
            signo(red > 0, f"«{w}»: el espacio baja")
        elif w in SUBE:
            signo(red < 0, f"«{w}»: el espacio sube")

    # 11. Lo que sobra.
    for w in resto:
        if re.fullmatch(r"\d+(?:,\d+)?|%", w):
            f.fuera.append(f"número sin ancla: {w}")
        elif w in ("<pos>", "<def>", "<loc>", "<vis>"):
            f.fuera.append(f"mención sin papel comprobable: {w}")
        elif re.fullmatch(r"<dir\d>", w):
            f.fuera.append("dirección sin comprobar")
        elif w.startswith("<"):
            continue
        elif w not in VOCABULARIO:
            f.fuera.append(f"palabra fuera del vocabulario: {w}")
    if f.anclas == 0 and not f.fuera:
        f.fuera.append("sin afirmación anclada al dato")
    return f


def _resultado(frase: str, f: _Frase, extra_fuera: list[str] | None = None) -> dict:
    fuera = f.fuera + (extra_fuera or [])
    veredicto = CONTRADICE if f.fallos else NO_COMPROBABLE if fuera else RESPALDADA
    usados = sorted({c[0] for c, obligatorio, _ in f.usos if obligatorio})
    return {"frase": frase, "veredicto": veredicto, "motivos": f.fallos + fuera,
            "contradicciones": f.fallos, "no_comprobable": fuera, "verificado": f.hechos,
            "campos_usados": usados}


def comprobar_libre(situacion: dict, texto: str) -> list[dict]:
    """Vía libre: un veredicto por frase de `texto` contra `situacion`.

    Entrada: `situacion` es el diccionario de `esquema.py`; `texto` es una cadena con
    la explicación completa. Salida: una lista con un diccionario por frase, con las
    claves descritas en el docstring del módulo (`veredicto`, `motivos`...).
    """
    return [_resultado(fr, _analizar(fr, situacion)) for fr in partir_frases(texto.strip())]


def _cubre(declarada: str, ruta: str) -> bool:
    return ruta == declarada or ruta.startswith(declarada + ".")


def comprobar_estructurada(situacion: dict, frases: list[dict]) -> list[dict]:
    """Vía estructurada: un veredicto por objeto de `frases` contra `situacion`.

    Entrada: `frases` es una lista de objetos `{"frase": str, "campos": [str, ...]}`.
    `campos` son rutas con puntos del JSON de la situación ("espacio_original",
    "poseedor.nombre", "partido.equipo_local"). Una ruta de objeto ("defensor") vale
    por cualquiera de sus campos. Un objeto mal formado queda «no comprobable».

    Aplica todas las reglas de la vía libre y además: cada mención explícita debe
    tener su campo declarado, y cada campo declarado debe usarse en la frase. Salida:
    una lista con un diccionario por objeto, con las claves de la vía libre más
    `campos_declarados`.
    """
    salida = []
    for obj in frases:
        ok_forma = (isinstance(obj, dict) and set(obj) == {"frase", "campos"}
                    and isinstance(obj["frase"], str) and isinstance(obj["campos"], list)
                    and all(isinstance(c, str) for c in obj["campos"]))
        if not ok_forma or not obj["frase"].strip():
            salida.append({"frase": obj.get("frase", "") if isinstance(obj, dict) else "",
                           "veredicto": NO_COMPROBABLE,
                           "motivos": ["entrada mal formada: se espera {\"frase\": str, \"campos\": [str]}"],
                           "contradicciones": [],
                           "no_comprobable": ["entrada mal formada: se espera {\"frase\": str, \"campos\": [str]}"],
                           "verificado": [], "campos_usados": [], "campos_declarados": []})
            continue
        declarados = [c.strip() for c in obj["campos"]]
        partes = [_analizar(fr, situacion) for fr in partir_frases(obj["frase"].strip())]
        f = partes[0]
        for otra in partes[1:]:
            f.fallos += otra.fallos
            f.fuera += otra.fuera
            f.hechos += otra.hechos
            f.usos += otra.usos
        extra = []
        for c in declarados:
            if not _existe(situacion, c):
                extra.append(f"campo declarado que no existe en el dato: {c}")
            elif not any(_cubre(c, r) for rutas, _, _ in f.usos for r in rutas):
                extra.append(f"campo declarado que la frase no usa: {c}")
        if len(set(declarados)) < len(declarados):
            extra.append("campo declarado dos veces")
        for rutas, obligatorio, texto in f.usos:
            if obligatorio and not any(_cubre(c, r) for c in declarados for r in rutas):
                extra.append(f"la frase menciona algo sin campo declarado: {texto} ({' o '.join(rutas)})")
        r = _resultado(obj["frase"], f, list(dict.fromkeys(extra)))
        r["campos_declarados"] = declarados
        salida.append(r)
    return salida


def comprobar(texto: str, s: dict) -> list[dict]:
    """Nombre anterior de la vía libre, con los argumentos en el orden antiguo."""
    return comprobar_libre(s, texto)


def aceptada(resultado: list[dict]) -> bool:
    return all(r["veredicto"] == RESPALDADA for r in resultado)


def main(argv):
    base = Path(argv[1])
    s = json.loads(base.with_suffix(".json").read_text())
    for r in comprobar_libre(s, base.with_suffix(".txt").read_text()):
        print(json.dumps(r, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv)
