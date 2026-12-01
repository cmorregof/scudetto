"""Un identificador único por club, para juntar competiciones y temporadas.

openfootball escribe el mismo club de varias formas: «Milan», «AC Milan» y, en la
Champions, «AC Milan (ITA)». El identificador sale de `openfootball/clubs` (CC0 1.0),
que da un nombre canónico por club y sus alias, país por país. Tiene la forma
`país:nombre canónico`, por ejemplo `it:AC Milan`.

Lo que `clubs` no resuelve va en `simulador/reglas/clubes.csv`, escrito a mano: nombres
que `clubs` no trae, nombres que allí sirven para dos clubes y clubes que no están.

Un club que solo aparece en una copa nacional y no está en ninguna de las dos tablas
recibe un identificador hecho con su propio nombre, `país:nombre`, y queda marcado como
«sin ficha». Son clubes de categorías inferiores con uno o dos partidos. Para ellos no
hay garantía de que dos formas de escribir el nombre terminen en el mismo identificador.
En ligas y en copas europeas no se permite: un nombre sin resolver es un error.
"""
from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

POR_DEFINIR = "N.N."
RAIZ = Path(__file__).resolve().parent.parent
CLUBS = RAIZ / "datos" / "openfootball_clubs"
EXCEPCIONES = Path(__file__).resolve().parent / "reglas" / "clubes.csv"

# Código de tres letras que usa la fuente en las copas europeas -> país en `clubs`.
PAIS_UEFA = {
    "ALB": "al", "AND": "ad", "ARM": "am", "AUT": "at", "AZE": "az", "BEL": "be", "BIH": "ba",
    "BLR": "by", "BUL": "bg", "CRO": "hr", "CYP": "cy", "CZE": "cz", "DEN": "dk", "ENG": "eng",
    "ESP": "es", "EST": "ee", "FIN": "fi", "FRA": "fr", "FRO": "fo", "GEO": "ge", "GER": "de",
    "GIB": "gi", "GRE": "gr", "HUN": "hu", "IRL": "ie", "ISL": "is", "ISR": "il", "ITA": "it",
    "KAZ": "kz", "KOS": "kos", "LIE": "li", "LTU": "lt", "LUX": "lu", "LVA": "lv", "MCO": "mc",
    "MDA": "md", "MKD": "mk", "MLT": "mt", "MNE": "me", "NED": "nl", "NIR": "nir", "NOR": "no",
    "POL": "pl", "POR": "pt", "ROU": "ro", "RUS": "ru", "SCO": "sco", "SMR": "sm", "SRB": "rs",
    "SUI": "ch", "SVK": "sk", "SVN": "si", "SWE": "se", "TUR": "tr", "UKR": "ua", "WAL": "wal",
}
# Países cuyos clubes juegan en las competiciones de otro. Gales en Inglaterra, Mónaco
# en Francia, Andorra en España, San Marino en Italia y Liechtenstein en Austria.
VECINOS = {"eng": ("wal",), "fr": ("mc",), "es": ("ad",), "it": ("sm",), "at": ("li",)}
# Y al revés: en la Champions el Mónaco va con el código de Francia y el Swansea con el
# de Inglaterra o el de Gales, según la temporada.
_VECINOS_UEFA = {"fr": ("mc",), "mc": ("fr",), "eng": ("wal",), "wal": ("eng",),
                 "es": ("ad",), "ad": ("es",), "li": ("ch", "at"), "ch": ("li",)}

_SIN_MARCA = str.maketrans({"ø": "o", "ł": "l", "đ": "d", "ß": "ss", "æ": "ae", "œ": "oe",
                            "ı": "i", "ð": "d", "þ": "th", "ə": "e"})
_IDIOMA = re.compile(r"\s*\[[a-z]{2,3}\]\s*$")
_COMENTARIO = re.compile(r"\s*#.*$")
_FILIAL = re.compile(r"^[ivx\d]+\)\s+")       # «ii) SL Benfica B»
_AÑOS = re.compile(r"\s*\((?:\d{4})?-?(?:\d{4})?\)\s*$")   # «(-2023)», «(2002)», «(1911-2010)»


def normal(nombre: str) -> str:
    """Forma de comparar nombres: sin tildes, sin mayúsculas y sin puntuación."""
    s = unicodedata.normalize("NFKD", nombre.casefold().translate(_SIN_MARCA))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


@dataclass(frozen=True)
class Club:
    id: str              # "it:AC Milan"
    pais: str
    nombre: str          # nombre canónico de `clubs`
    alias: tuple[str, ...]


def leer_clubs(raiz: Path = CLUBS) -> dict[str, Club]:
    """{identificador: club} con todos los archivos `*.clubs.txt` de `raiz`."""
    clubes: dict[str, Club] = {}
    for archivo in sorted(raiz.rglob("*.clubs.txt")):
        pais = archivo.name.split(".")[0]
        nombre, alias = None, []

        def cerrar():
            if nombre is not None:
                clave = f"{pais}:{nombre}"
                if clave in clubes:       # el mismo club escrito dos veces en el archivo
                    alias.extend(clubes[clave].alias)
                clubes[clave] = Club(clave, pais, nombre, tuple(dict.fromkeys(alias)))

        for linea in archivo.read_text(encoding="utf-8").splitlines():
            linea = _COMENTARIO.sub("", linea).rstrip()
            if not linea.strip() or linea.lstrip().startswith("="):
                continue
            if linea.lstrip().startswith("|"):
                if nombre is not None:
                    alias += [a for a in (_IDIOMA.sub("", x).strip() for x in linea.split("|")) if a]
                continue
            cerrar()
            nombre = _FILIAL.sub("", linea.strip()).split(",")[0].strip()
            alias = []
            if not nombre:
                nombre = None
        cerrar()
    return clubes


class Clubes:
    """Resuelve el nombre de un equipo en un identificador único."""

    def __init__(self, raiz: Path = CLUBS, excepciones: Path = EXCEPCIONES):
        self.clubes = leer_clubs(raiz)
        # índice por país: forma normal -> identificadores que la usan
        self._canonico: dict[tuple[str, str], set[str]] = {}
        self._alias: dict[tuple[str, str], set[str]] = {}
        for c in self.clubes.values():
            for forma in {c.nombre, _AÑOS.sub("", c.nombre)}:
                self._canonico.setdefault((c.pais, normal(forma)), set()).add(c.id)
            for a in c.alias:
                self._alias.setdefault((c.pais, normal(a)), set()).add(c.id)
        self.manual: dict[tuple[str, str], str] = {}
        self.motivo: dict[tuple[str, str], str] = {}
        if excepciones.exists():
            with excepciones.open(encoding="utf-8", newline="") as f:
                for r in csv.DictReader(f):
                    clave = (r["pais"], normal(r["nombre"]))
                    if clave in self.manual and self.manual[clave] != r["club"]:
                        raise ValueError(f"excepción repetida con dos clubes: {r}")
                    self.manual[clave] = r["club"]
                    self.motivo[clave] = r["motivo"]

    def _en(self, pais: str, forma: str) -> set[str]:
        """Clubes de un país que responden a un nombre. El canónico gana a los alias."""
        return self._canonico.get((pais, forma)) or self._alias.get((pais, forma)) or set()

    def buscar(self, nombre: str, pais: str, vecinos: tuple[str, ...] = ()) -> tuple[str | None, str]:
        """(identificador, origen). Origen: «manual», «clubs», «ambiguo», «sin ficha»
        o «por definir», cuando la fuente todavía no dice qué equipo juega."""
        if nombre == POR_DEFINIR:
            return None, "por definir"
        forma = normal(nombre)
        for p in (pais, *vecinos):
            if (p, forma) in self.manual:
                return self.manual[(p, forma)], "manual"
        for p in (pais, *vecinos):
            candidatos = self._en(p, forma)
            if len(candidatos) == 1:
                return next(iter(candidatos)), "clubs"
            if len(candidatos) > 1:
                return None, "ambiguo"
        return None, "sin ficha"

    def de_partido(self, p) -> tuple[tuple[str | None, str], tuple[str | None, str]]:
        """Identificador y origen del local y del visitante de un `PartidoEuropa`."""
        salida = []
        for nombre, codigo in ((p.local, p.pais_local), (p.visitante, p.pais_visitante)):
            if p.pais is None:
                pais = PAIS_UEFA[codigo]
                vecinos = _VECINOS_UEFA.get(pais, ())
            else:
                pais, vecinos = p.pais, VECINOS.get(p.pais, ())
            salida.append(self.buscar(nombre, pais, vecinos))
        return salida[0], salida[1]
