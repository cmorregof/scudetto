"""Lector de las otras ligas y de las copas de openfootball (licencia CC0 1.0).

Uso:
    python -m simulador.europa            # escribe resultados/europa/cobertura.csv

Lee los repositorios hermanos de openfootball/italy que baja `herramientas/bajar_datos.sh`:
las cinco grandes ligas más Austria, Bélgica, Países Bajos y Portugal, con su segunda
división y su copa donde la fuente las trae, y las tres copas europeas con sus fases
previas. Sirve al modelo de fuerza entre ligas (docs/ENCARGO_FUERZA_ENTRE_LIGAS.md) y al
cálculo de puntos sobre lo esperado (docs/ENCARGO_ENTRENADOR.md).

`simulador/datos.py` sigue siendo el lector de la Serie A que usan la validación, la prueba
y el pronóstico registrado, y no cambia. Este módulo lee los mismos archivos con reglas
más estrictas: una línea que no se entiende es un error, para que ningún partido se
pierda ni se lea mal en silencio. `pruebas/test_europa.py` comprueba que los dos lectores
dan los mismos partidos de la Serie A.

El marcador de un partido es el de los noventa minutos. La prórroga y los penaltis se
guardan aparte, porque un modelo de fuerza de equipos se ajusta con el tiempo reglamentario.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from simulador.datos import _FECHA, _MESES, _fecha_sin_año

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"
PRIMERA_TEMPORADA = 2013   # openfootball/italy empieza en 2013/14
ULTIMA_TEMPORADA = 2026

NIVELES = ("primera", "segunda", "copa", "champions", "europa_league", "conference",
           "previa_champions", "previa_europa_league", "previa_conference")


@dataclass(frozen=True)
class Competicion:
    clave: str             # "it.1", "eng.copa_liga", "uefa.cl"
    nombre: str
    pais: str | None       # código del país en openfootball/clubs; vacío en las copas europeas
    nivel: str             # uno de NIVELES
    repo: str              # carpeta dentro de datos/
    rutas: tuple[str, ...]  # rutas posibles del archivo, con {t} en el lugar de la temporada


def _liga(pais, repo, primera, segunda, copa, nombres, mas_copas=()):
    c = [Competicion(f"{pais}.1", nombres[0], pais, "primera", repo, primera),
         Competicion(f"{pais}.2", nombres[1], pais, "segunda", repo, segunda),
         Competicion(f"{pais}.copa", nombres[2], pais, "copa", repo, copa)]
    return c + [Competicion(f"{pais}.{clave}", nombre, pais, "copa", repo, ruta)
                for clave, nombre, ruta in mas_copas]


CATALOGO: tuple[Competicion, ...] = tuple(
    _liga("it", "openfootball_italy", ("{t}/1-seriea.txt",), ("{t}/2-serieb.txt",),
          ("{t}/cup.txt",), ("Serie A", "Serie B", "Coppa Italia"))
    + _liga("eng", "openfootball_england", ("{t}/1-premierleague.txt",),
            ("{t}/2-championship.txt",), ("{t}/facup.txt",),
            ("Premier League", "Championship", "FA Cup"),
            [("copa_liga", "EFL Cup", ("{t}/eflcup.txt",))])
    + _liga("de", "openfootball_deutschland", ("{t}/1-bundesliga.txt",),
            ("{t}/2-bundesliga2.txt",), ("{t}/cup.txt",),
            ("Bundesliga", "2. Bundesliga", "DFB-Pokal"))
    + _liga("es", "openfootball_espana", ("{t}/1-liga.txt",), ("{t}/2-liga2.txt",),
            ("{t}/cup.txt",), ("Primera División", "Segunda División", "Copa del Rey"))
    + _liga("fr", "openfootball_europe", ("france/{t}_fr1.txt",), ("france/{t}_fr2.txt",),
            ("france/{t}_frcup.txt",), ("Ligue 1", "Ligue 2", "Coupe de France"))
    + _liga("at", "openfootball_austria", ("{t}/1-bundesliga.txt",),
            ("{t}/2-liga1.txt", "{t}/2-liga2.txt"), ("{t}/cup.txt",),
            ("Bundesliga de Austria", "2. Liga de Austria", "ÖFB-Cup"))
    + _liga("be", "openfootball_belgium", ("{t}/be1.txt",), (), ("{t}/becup.txt",),
            ("First Division A", "segunda división de Bélgica", "Copa de Bélgica"))
    + _liga("nl", "openfootball_europe", ("netherlands/{t}_nl1.txt",),
            ("netherlands/{t}_nl2.txt",), ("netherlands/{t}_nlcup.txt",),
            ("Eredivisie", "Eerste Divisie", "KNVB Beker"))
    + _liga("pt", "openfootball_europe", ("portugal/{t}_pt1.txt",),
            ("portugal/{t}_pt2.txt",), ("portugal/{t}_ptcup.txt",),
            ("Primeira Liga", "Liga Portugal 2", "Taça de Portugal"))
    + [Competicion(f"uefa.{c}", n, None, nivel, "openfootball_champions_league", (f"{{t}}/{c}.txt",))
       for c, n, nivel in (
           ("cl", "Champions League", "champions"),
           ("el", "Europa League", "europa_league"),
           ("conf", "Conference League", "conference"),
           ("clq", "Champions League, fases previas", "previa_champions"),
           ("elq", "Europa League, fases previas", "previa_europa_league"),
           ("confq", "Conference League, fases previas", "previa_conference"))])
POR_CLAVE = {c.clave: c for c in CATALOGO}

# Carpetas de la fuente que traen otra temporada. La carpeta 2021-22 de Bélgica trae la
# 2020/21: lo dicen su título y sus fechas, de agosto de 2020 a mayo de 2021, y juegan
# Mouscron y Waasland-Beveren, que descendieron en 2021. La 2021/22 no está en la fuente.
CARPETA_CORREGIDA = {("be.1", "2021-22"): "2020-21"}

# Qué temporadas existió cada competición, para no llamar hueco a lo que no se jugó.
PRIMERA_EDICION = {"uefa.conf": "2021-22", "uefa.confq": "2021-22"}


@dataclass(frozen=True)
class PartidoEuropa:
    competicion: str            # clave del catálogo
    nivel: str
    pais: str | None            # país de la competición; vacío en las copas europeas
    temporada: str              # "2024-25"
    ronda: str                  # encabezado de la fuente: "Matchday 3", "Round of 16"
    fecha: date | None          # solo puede faltar en un partido sin jugar
    local: str                  # nombre como lo escribe la fuente, sin el sufijo de país
    visitante: str
    pais_local: str | None      # sufijo de país en las copas europeas: "ENG", "ITA"
    pais_visitante: str | None
    goles_local: int | None     # a los noventa minutos
    goles_visitante: int | None
    prorroga: tuple[int, int] | None = None   # marcador al final de la prórroga
    penaltis: tuple[int, int] | None = None   # tanda de penaltis
    despacho: bool = False      # resultado decidido por la justicia deportiva
    nota: str = ""              # "anulado", "aplazado", "equipos por definir" o
    #                             "noventa minutos por confirmar"

    @property
    def jugado(self) -> bool:
        """Tiene marcador a los noventa minutos."""
        return self.goles_local is not None

    @property
    def jornada(self) -> int | None:
        """Número de jornada en la fase regular de una liga. Vacío en eliminatorias,
        en las fases finales de una liga y en las copas."""
        m = _JORNADA.match(self.ronda)
        return int(m.group(1)) if m and self.nivel in ("primera", "segunda") else None

    @property
    def en_la_cancha(self) -> bool:
        """Jugado y con el marcador que salió del partido. Es lo que ajusta un modelo."""
        return self.jugado and not self.despacho


# ---------------------------------------------------------------------------- líneas

_HORA = re.compile(r"^(?:\d{1,2}[:.]\d{2}|--:--)\s+")
_P = r"\d+-\d+"
_DESCANSO = rf"\({_P}(?:,\s*{_P})?\)"
# Cuatro formas de marcador. En las tres primeras el primer marcador del paréntesis es
# el de los noventa minutos, y el segundo, si está, el del descanso.
_MARCADOR = (rf"(?:{_P}\s+pen\.\s+{_P}\s+a\.e\.t\.\s+{_DESCANSO}"   # penaltis tras la prórroga
             rf"|{_P}\s+pen\.\s+{_DESCANSO}"                        # penaltis sin prórroga
             rf"|{_P}\s+a\.e\.t\.\s+{_DESCANSO}"                    # prórroga
             rf"|{_P}(?:\s*\({_P}\))?)")                            # noventa minutos
# «Local v Visitante [marcador]»
_FMT_V = re.compile(rf"^(?P<l>.+?)\s+v\s+(?P<v>.+?)(?:\s+(?P<m>{_MARCADOR}))?$")
# «Local  marcador  Visitante», o un guion en el lugar del marcador si no se jugó
_FMT_M = re.compile(rf"^(?P<l>.+?)\s+(?:(?P<m>{_MARCADOR})|\s-\s)\s+(?P<v>\S.*?)$")
_ETIQUETA = re.compile(r"\s*\[([a-z]+)\]")
_NOTAS = {"cancelled": "anulado", "postponed": "aplazado"}
_SUFIJO_PAIS = re.compile(r"\s*\(([A-Z]{3})\)$")
_LLAMADA = re.compile(r"\s*\(\*\)$")       # llamada a una nota al pie
_RESTO = re.compile(rf"{_P}|a\.e\.t\.|pen\.|\[|\]")   # rastro de un marcador sin entender
_TITULO = re.compile(r"(\d{4})/(\d{2})")
# «Matchday 3», «Regular Season - 3», «Regular, Matchday 3», «3. Round»
_JORNADA = re.compile(r"^(?:Regular(?: Season)?(?:,| -) )?(?:Matchday )?(\d+)(?:\. Round(?: \(.*\))?)?$")
POR_DEFINIR = "N.N."                       # así escribe la fuente un equipo por definir
_DECLARADOS = re.compile(r"^#\s*Matches\s+(\d+)\s*$")


def marcador(texto: str) -> tuple[tuple[int, int], tuple[int, int] | None, tuple[int, int] | None]:
    """Marcador a los noventa minutos, al final de la prórroga y en los penaltis."""
    pares = [(int(a), int(b)) for a, b in re.findall(r"(\d+)-(\d+)", texto)]
    con_penaltis, con_prorroga = "pen." in texto, "a.e.t." in texto
    penaltis = pares.pop(0) if con_penaltis else None
    prorroga = pares.pop(0) if con_prorroga else None
    return pares[0], prorroga, penaltis


def _equipo(nombre: str) -> tuple[str, str | None]:
    nombre = _LLAMADA.sub("", nombre.strip())
    pais = None
    if m := _SUFIJO_PAIS.search(nombre):
        pais, nombre = m.group(1), nombre[:m.start()]
    nombre = " ".join(nombre.split())
    if not nombre or _RESTO.search(nombre):
        raise ValueError(f"nombre de equipo ilegible: {nombre!r}")
    return nombre, pais


def leer_linea(linea: str) -> dict | None:
    """Los campos de una línea de partido, o nada si la línea no es un partido."""
    texto = _HORA.sub("", linea.strip())
    etiquetas = _ETIQUETA.findall(texto)
    texto = _ETIQUETA.sub("", texto).rstrip()
    m = _FMT_V.match(texto) if re.search(r"\sv\s", texto) else _FMT_M.match(texto)
    if m is None:
        return None
    desconocidas = set(etiquetas) - {"awarded", *_NOTAS}
    if desconocidas:
        raise ValueError(f"etiqueta desconocida {sorted(desconocidas)}: {linea!r}")
    (local, pais_local), (visitante, pais_visitante) = _equipo(m["l"]), _equipo(m["v"])
    noventa, prorroga, penaltis = marcador(m["m"]) if m["m"] else ((None, None), None, None)
    nota = next((_NOTAS[e] for e in etiquetas if e in _NOTAS), "")
    if nota and m["m"]:
        raise ValueError(f"partido {nota} con marcador: {linea!r}")
    return {"local": local, "visitante": visitante, "pais_local": pais_local,
            "pais_visitante": pais_visitante, "goles_local": noventa[0],
            "goles_visitante": noventa[1], "prorroga": prorroga, "penaltis": penaltis,
            "despacho": "awarded" in etiquetas, "nota": nota}


def leer_archivo(archivo: Path, temporada: str, comp: Competicion) -> tuple[list[PartidoEuropa], int | None]:
    """Los partidos de un archivo y el número de partidos que su cabecera declara.

    Cada línea es un comentario, un título, un encabezado de ronda, una fecha, una nota
    entre paréntesis o un partido. Cualquier otra cosa es un error."""
    partidos: list[PartidoEuropa] = []
    declarados = None
    etapa, ronda, fecha, anterior, abiertos = "", "", None, None, 0
    for n, linea in enumerate(archivo.read_text(encoding="utf-8").splitlines(), start=1):
        s = linea.strip()
        if abiertos > 0:                      # sigue una nota de goleadores de varias líneas
            abiertos += s.count("(") - s.count(")")
            continue
        if m := _DECLARADOS.match(s):
            declarados = int(m.group(1))
        if s.startswith("="):
            if (m := _TITULO.search(s)) and f"{m.group(1)}-{m.group(2)}" != temporada:
                raise ValueError(f"{archivo}:{n}: el título no es de la temporada {temporada}: {s!r}")
            continue
        if not s or s.startswith("#"):
            continue
        if s.startswith("▪"):
            texto, fecha = s.lstrip("▪ ").strip(), None
            if s.startswith("▪▪"):            # ronda dentro de una etapa: «Finals, Semifinals»
                ronda = f"{etapa}, {texto}"
            else:
                etapa = ronda = texto
            continue
        if s.startswith("("):
            abiertos = s.count("(") - s.count(")")
            continue
        if m := _FECHA.match(linea):
            mes, dia = _MESES[m.group(1)], int(m.group(2))
            fecha = (date(int(m.group(3)), mes, dia) if m.group(3)
                     else _fecha_sin_año(temporada, mes, dia, anterior))
            anterior = fecha
            continue
        if s.startswith("TBC"):               # fecha por confirmar
            fecha = None
            continue
        try:
            campos = leer_linea(linea)
        except ValueError as e:
            raise ValueError(f"{archivo}:{n}: {e}") from None
        if campos is None:
            raise ValueError(f"{archivo}:{n}: línea que no se entiende: {linea!r}")
        if not ronda:
            raise ValueError(f"{archivo}:{n}: partido sin ronda: {linea!r}")
        if fecha is None and campos["goles_local"] is not None:
            raise ValueError(f"{archivo}:{n}: partido jugado sin fecha: {linea!r}")
        if POR_DEFINIR in (campos["local"], campos["visitante"]):
            if campos["goles_local"] is not None:
                raise ValueError(f"{archivo}:{n}: partido jugado sin equipos: {linea!r}")
            campos["nota"] = "equipos por definir"
        # Una prórroga sin penaltis no puede terminar con el marcador de los noventa
        # minutos si ese marcador tiene ganador. Cuando la fuente lo escribe así, repitió
        # el marcador final, y el de los noventa minutos no se sabe.
        noventa = (campos["goles_local"], campos["goles_visitante"])
        if (campos["prorroga"] == noventa and campos["penaltis"] is None
                and noventa[0] != noventa[1] and comp.nivel == "copa"):
            campos["goles_local"] = campos["goles_visitante"] = None
            campos["nota"] = "noventa minutos por confirmar"
        partidos.append(PartidoEuropa(comp.clave, comp.nivel, comp.pais, temporada, ronda,
                                      fecha, **campos))
    return partidos, declarados


def temporadas() -> list[str]:
    return [f"{a}-{str(a + 1)[2:]}" for a in range(PRIMERA_TEMPORADA, ULTIMA_TEMPORADA + 1)]


def archivo_de(comp: Competicion, temporada: str, datos: Path = DATOS) -> Path | None:
    for ruta in comp.rutas:
        archivo = datos / comp.repo / ruta.format(t=temporada)
        if archivo.exists():
            return archivo
    return None


def archivos_de(comp: Competicion, datos: Path = DATOS) -> dict[str, Path]:
    """{temporada: archivo} de una competición, solo con las temporadas que la fuente trae.

    La temporada es la del contenido, que en `CARPETA_CORREGIDA` no es la de la carpeta."""
    salida = {}
    for carpeta in temporadas():
        if archivo := archivo_de(comp, carpeta, datos):
            temporada = CARPETA_CORREGIDA.get((comp.clave, carpeta), carpeta)
            if temporada in salida:
                raise ValueError(f"dos archivos para {comp.clave} {temporada}")
            salida[temporada] = archivo
    return dict(sorted(salida.items()))


def leer_competicion(comp: Competicion, datos: Path = DATOS) -> dict[str, list[PartidoEuropa]]:
    """{temporada: partidos} de una competición, solo con las temporadas que la fuente trae."""
    return {temporada: leer_archivo(archivo, temporada, comp)[0]
            for temporada, archivo in archivos_de(comp, datos).items()}


def leer_europa(datos: Path = DATOS, claves: list[str] | None = None) -> list[PartidoEuropa]:
    """Todos los partidos del catálogo, o los de las competiciones de `claves`."""
    partidos = []
    for comp in CATALOGO:
        if claves is None or comp.clave in claves:
            for de_la_temporada in leer_competicion(comp, datos).values():
                partidos += de_la_temporada
    return partidos


# ---------------------------------------------------------------------------- tablas

RESULTADOS = RAIZ / "resultados" / "europa"
PRINCIPALES = ("champions", "europa_league", "conference")


def como_tabla(partidos: list[PartidoEuropa], clubes=None):
    """Los partidos en una tabla de pandas, con el identificador de cada club.

    `gl` y `gv` son los goles a los noventa minutos. `en_la_cancha` dice si el partido
    sirve para ajustar un modelo: se jugó y el marcador no lo puso un tribunal."""
    import pandas as pd

    from simulador.clubes import Clubes

    clubes = clubes or Clubes()
    filas = []
    for p in partidos:
        (id_local, origen_local), (id_visitante, origen_visitante) = clubes.de_partido(p)
        filas.append({
            "competicion": p.competicion, "nivel": p.nivel, "pais": p.pais,
            "temporada": p.temporada, "ronda": p.ronda, "jornada": p.jornada,
            "fecha": pd.Timestamp(p.fecha) if p.fecha else pd.NaT,
            "local": p.local, "visitante": p.visitante,
            "id_local": id_local or (None if origen_local == "por definir" else f"{p.pais}:{p.local}"),
            "id_visitante": id_visitante or (None if origen_visitante == "por definir"
                                             else f"{p.pais}:{p.visitante}"),
            "origen_local": origen_local, "origen_visitante": origen_visitante,
            "gl": p.goles_local, "gv": p.goles_visitante,
            "prorroga": "" if p.prorroga is None else f"{p.prorroga[0]}-{p.prorroga[1]}",
            "penaltis": "" if p.penaltis is None else f"{p.penaltis[0]}-{p.penaltis[1]}",
            "despacho": p.despacho, "nota": p.nota, "jugado": p.jugado,
            "en_la_cancha": p.en_la_cancha})
    tabla = pd.DataFrame(filas)
    for columna in ("gl", "gv", "jornada"):
        tabla[columna] = tabla[columna].astype("Int64")
    return tabla


def cobertura(tabla, datos: Path = DATOS):
    """Una fila por competición y temporada, también para las que la fuente no trae.

    `estado` separa tres casos que un modelo no debe confundir: la temporada se leyó,
    la competición se jugó pero no está en la fuente, o la competición no existía."""
    import pandas as pd

    filas = []
    por_grupo = {clave: g for clave, g in tabla.groupby(["competicion", "temporada"])}
    for comp in CATALOGO:
        archivos = archivos_de(comp, datos)
        for temporada in temporadas():
            fila = {"competicion": comp.clave, "nombre": comp.nombre, "pais": comp.pais or "",
                    "nivel": comp.nivel, "temporada": temporada}
            g = por_grupo.get((comp.clave, temporada))
            if g is None:
                existia = temporada >= PRIMERA_EDICION.get(comp.clave, "")
                filas.append(fila | {"estado": "ausente en la fuente" if existia else "no existía"})
                continue
            archivo = archivos[temporada]
            declarados = leer_archivo(archivo, temporada, comp)[1]
            jugados = g[g["jugado"]]
            equipos = pd.concat([g["id_local"], g["id_visitante"]]).dropna()
            sin_ficha = pd.concat([g.loc[g["origen_local"] == "sin ficha", "id_local"],
                                   g.loc[g["origen_visitante"] == "sin ficha", "id_visitante"]])
            filas.append(fila | {
                "estado": "leída", "partidos": len(g),
                "declarados": declarados, "jugados": len(jugados),
                "en_la_cancha": int(g["en_la_cancha"].sum()),
                "sin_jugar": int((~g["jugado"] & (g["nota"] == "") & ~g["despacho"]).sum()),
                "despachos": int(g["despacho"].sum()),
                "anulados_o_aplazados": int(g["nota"].isin(["anulado", "aplazado"]).sum()),
                "equipos_por_definir": int((g["nota"] == "equipos por definir").sum()),
                "noventa_por_confirmar": int((g["nota"] == "noventa minutos por confirmar").sum()),
                "con_prorroga_o_penaltis": int(((g["prorroga"] != "") | (g["penaltis"] != "")).sum()),
                "equipos": equipos.nunique(), "equipos_sin_ficha": sin_ficha.nunique(),
                "primera_fecha": "" if jugados.empty else jugados["fecha"].min().date().isoformat(),
                "ultima_fecha": "" if jugados.empty else jugados["fecha"].max().date().isoformat(),
                "archivo": f"{comp.repo}/{archivo.relative_to(datos / comp.repo)}"})
    salida = pd.DataFrame(filas)
    enteras = [c for c in salida.columns if salida[c].dtype.kind == "f"]
    salida[enteras] = salida[enteras].astype("Int64")
    return salida


def conexiones(tabla):
    """Partidos europeos de los clubes de cada liga, por temporada.

    Un club es de una liga si jugó su primera o su segunda división en alguna de las
    temporadas leídas. Solo cuentan los partidos jugados en la cancha contra un club de
    otro país. `contra_las_otras_ligas` cuenta los que enfrentan a dos de las ligas
    leídas. `liga_leida` dice si esa temporada de la liga está en la fuente: sin ella,
    los partidos europeos de sus clubes no se pueden comparar con los de casa."""
    import pandas as pd

    ligas = tabla[tabla["nivel"].isin(["primera", "segunda"])]
    liga: dict[str, str] = {}                    # club -> país de su liga
    for columna in ("id_local", "id_visitante"):
        for club, pais in ligas[[columna, "pais"]].drop_duplicates().itertuples(index=False):
            if liga.setdefault(club, pais) != pais:
                raise ValueError(f"{club} aparece en las ligas de dos países")
    europa = tabla[tabla["pais"].isna() & tabla["en_la_cancha"]]
    cuenta: dict[tuple[str, str], dict] = {}
    for p in europa.itertuples(index=False):
        liga_local, liga_visitante = liga.get(p.id_local), liga.get(p.id_visitante)
        if p.id_local.split(":")[0] == p.id_visitante.split(":")[0] or (
                liga_local is not None and liga_local == liga_visitante):
            continue                             # dos clubes del mismo país
        for propia, otra, club in ((liga_local, liga_visitante, p.id_local),
                                   (liga_visitante, liga_local, p.id_visitante)):
            if propia is None:
                continue
            c = cuenta.setdefault((propia, p.temporada), {
                "clubes": set(), "partidos": 0, "fase_principal": 0, "fases_previas": 0,
                "contra_las_otras_ligas": 0})
            c["clubes"].add(club)
            c["partidos"] += 1
            c["fase_principal" if p.nivel in PRINCIPALES else "fases_previas"] += 1
            c["contra_las_otras_ligas"] += otra is not None
    paises = list(dict.fromkeys(c.pais for c in CATALOGO if c.pais))
    con_liga = set(zip(ligas["pais"], ligas["temporada"]))
    filas = []
    for pais in paises:
        for temporada in temporadas():
            c = cuenta.get((pais, temporada))
            fila = {"pais": pais, "temporada": temporada,
                    "liga_leida": (pais, temporada) in con_liga}
            if c is None:
                fila |= {"clubes": 0, "partidos": 0, "fase_principal": 0, "fases_previas": 0,
                         "contra_las_otras_ligas": 0}
            else:
                fila |= c | {"clubes": len(c["clubes"])}
            filas.append(fila)
    return pd.DataFrame(filas)


def tabla_de_clubes(tabla):
    """Una fila por identificador, con las formas en que la fuente escribe el club."""
    import pandas as pd

    lados = [tabla[[f"id_{x}", f"origen_{x}", x, "temporada", "nivel"]].set_axis(
        ["club", "origen", "forma", "temporada", "nivel"], axis=1) for x in ("local", "visitante")]
    largo = pd.concat(lados).dropna(subset=["club"])
    filas = []
    for club, g in largo.groupby("club"):
        origenes = set(g["origen"])
        filas.append({"club": club, "pais": club.split(":")[0],
                      "origen": "sin ficha" if origenes == {"sin ficha"} else
                                "manual" if "manual" in origenes else "clubs",
                      "formas": " | ".join(sorted(set(g["forma"]))), "partidos": len(g),
                      "primera_temporada": g["temporada"].min(),
                      "ultima_temporada": g["temporada"].max(),
                      "niveles": " | ".join(n for n in NIVELES if n in set(g["nivel"]))})
    return pd.DataFrame(filas).sort_values("club").reset_index(drop=True)


def commits(datos: Path = DATOS) -> dict[str, str]:
    import subprocess

    repos = sorted({c.repo for c in CATALOGO} | {"openfootball_clubs"})
    return {repo: subprocess.run(["git", "-C", str(datos / repo), "rev-parse", "HEAD"],
                                 capture_output=True, text=True, check=True).stdout.strip()
            for repo in repos}


def main() -> None:
    import json

    tabla = como_tabla(leer_europa())
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    cob = cobertura(tabla)
    cob.to_csv(RESULTADOS / "cobertura.csv", index=False)
    conexiones(tabla).to_csv(RESULTADOS / "conexiones.csv", index=False)
    clubes = tabla_de_clubes(tabla)
    clubes.to_csv(RESULTADOS / "clubes.csv", index=False)
    leidas = cob[cob["estado"] == "leída"]
    meta = {
        "fuente": "openfootball (CC0 1.0), en los commits de herramientas/bajar_datos.sh",
        "commits": commits(),
        "temporadas": [temporadas()[0], temporadas()[-1]],
        "competiciones": len(CATALOGO),
        "archivos_leidos": len(leidas),
        "partidos": int(leidas["partidos"].sum()),
        "jugados": int(leidas["jugados"].sum()),
        "en_la_cancha": int(leidas["en_la_cancha"].sum()),
        "clubes": len(clubes),
        "clubes_por_origen": {k: int(v) for k, v in clubes["origen"].value_counts().items()},
        "carpetas_corregidas": {f"{c} {carpeta}": real for (c, carpeta), real in CARPETA_CORREGIDA.items()},
        "noventa_minutos_por_confirmar": [
            f"{p.competicion} {p.temporada}: {p.local} - {p.visitante}"
            for p in tabla[tabla["nota"] == "noventa minutos por confirmar"].itertuples()],
    }
    (RESULTADOS / "meta.json").write_text(
        json.dumps(meta, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
