"""Lee de Wikipedia en italiano los marcadores de la Serie A 2026/27 y los comprueba.

Escribe `fuentes/serie_a_2026-27_wikipedia.csv` con los partidos que tienen marcador en
la sección «Calendario» del artículo «Serie A 2026-2027», y
`fuentes/serie_a_2026-27_wikipedia_meta.json` con la revisión leída. Solo entra un
marcador que esté escrito en el calendario. Ninguno se deduce de la tabla de posiciones.

Después repite las tres comprobaciones de `fuentes/README.md`:

1. Contra `openfootball/italy`: los partidos que esa fuente tiene jugados coinciden en
   marcador, fecha y jornada.
2. Contra el calendario de `openfootball/italy`: los partidos nuevos existen allí como
   pendientes, con la misma jornada.
3. Contra la tabla de posiciones de la misma página: puntos, partidos, victorias,
   empates, derrotas y goles recalculados con el archivo.

Uso:
    python herramientas/leer_calendario_wikipedia.py            # revisión vigente
    python herramientas/leer_calendario_wikipedia.py 153602364  # una revisión fija

El texto de Wikipedia tiene licencia CC BY-SA 4.0. La petición va por la API, como pide
la política de robots de Wikimedia.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

API = "https://it.wikipedia.org/w/api.php"
PAGINA = "Serie A 2026-2027"
URL = "https://it.wikipedia.org/wiki/Serie_A_2026-2027"
AGENTE = "scudetto-calendario/0.1 (marcadores para un pronostico; uso academico)"
TEMPORADA = "2026-27"
FUENTES = RAIZ / "fuentes"
SALIDA = FUENTES / "serie_a_2026-27_wikipedia.csv"
META = FUENTES / "serie_a_2026-27_wikipedia_meta.json"
NOMBRES = FUENTES / "serie_a_2026-27_wikipedia_nombres.json"
OPENFOOTBALL = RAIZ / "datos" / "openfootball_italy"
COLUMNAS = ["jornada", "fecha", "local", "visitante", "goles_local", "goles_visitante", "nota"]

MESES = {"ago.": 8, "set.": 9, "ott.": 10, "nov.": 11, "dic.": 12, "gen.": 1, "feb.": 2,
         "mar.": 3, "apr.": 4, "mag.": 5, "giu.": 6}
_JORNADA = re.compile(r"'''(\d+)ª giornata'''")
_FECHA = re.compile(r"(\d{1,2})º?\s+([a-z]{3}\.)")
_PARTIDO = re.compile(r"^([^\-|]+)-([^\-|]+)$")
_MARCADOR = re.compile(r"^(\d+)-(\d+)$")
_REF = re.compile(r"<ref[^>]*>.*?</ref>|<ref[^>]*/>", re.S)


def bajar(revision: int | None = None) -> tuple[str, int, str]:
    """Texto de la página, número de revisión y fecha de la revisión (UTC)."""
    params = {"action": "query", "prop": "revisions", "rvprop": "content|ids|timestamp",
              "rvslots": "main", "format": "json", "formatversion": "2"}
    params |= {"revids": revision} if revision else {"titles": PAGINA}
    url = API + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENTE})) as r:
        rev = json.load(r)["query"]["pages"][0]["revisions"][0]
    return rev["slots"]["main"]["content"], int(rev["revid"]), rev["timestamp"]


def seccion(texto: str, titulo: str, nivel: int) -> str:
    """Texto de la sección `titulo`, hasta el siguiente encabezado del mismo nivel o menor."""
    marca = "=" * nivel
    m = re.search(rf"^{marca}\s*{re.escape(titulo)}\s*{marca}\s*$", texto, re.M)
    if m is None:
        raise ValueError(f"la página no tiene la sección {titulo!r}")
    resto = texto[m.end():]
    fin = re.search(rf"^={{1,{nivel}}}[^=].*=+\s*$", resto, re.M)
    return resto[:fin.start()] if fin else resto


def _fecha(dia: str, mes: str) -> date:
    m = MESES[mes]
    return date(int(TEMPORADA[:4]) + (0 if m >= 7 else 1), m, int(dia))


def leer_calendario(texto: str) -> list[dict]:
    """Todos los partidos del calendario. Los que no tienen marcador llevan goles vacíos.

    Cada fila de la tabla es `fecha || Local-Visitante || marcador`. Varias filas pueden
    compartir fecha con `rowspan`, y entonces solo la primera la trae."""
    partidos, jornada, fecha = [], 0, None
    for linea in seccion(texto, "Calendario", 3).splitlines():
        if m := _JORNADA.search(linea):
            jornada, fecha = int(m.group(1)), None
            continue
        if "||" not in linea:
            continue
        nota = "nota al pie en la fuente" if "<ref" in linea else ""
        celdas = [c.strip() for c in _REF.sub("", linea).lstrip("|").split("||")]
        # La fila que abre una fecha tiene tres celdas, y la primera lleva atributos
        # antes de la fecha: `bgcolor=... | 1º nov.`. Una fila que no se entiende es un
        # error, para que ningún partido se pierda en silencio.
        if len(celdas) == 3:
            m = _FECHA.search(celdas[0])
            if m is None:
                raise ValueError(f"fila con fecha ilegible: {linea!r}")
            fecha = _fecha(m.group(1), m.group(2))
            celdas = celdas[1:]
        m = _PARTIDO.match(celdas[0]) if len(celdas) == 2 else None
        if m is None:
            raise ValueError(f"fila ilegible: {linea!r}")
        if fecha is None or not jornada:
            raise ValueError(f"partido sin fecha o sin jornada: {linea!r}")
        marcador = _MARCADOR.match(celdas[1]) if len(celdas) > 1 else None
        partidos.append({
            "jornada": jornada, "fecha": fecha.isoformat(),
            "local": m.group(1).strip(), "visitante": m.group(2).strip(),
            "goles_local": int(marcador.group(1)) if marcador else None,
            "goles_visitante": int(marcador.group(2)) if marcador else None, "nota": nota})
    return partidos


def leer_clasificacion(texto: str) -> dict[str, dict]:
    """Tabla de posiciones de la página: {equipo: pts, pj, v, e, d, gf, gc}."""
    tabla, lineas = {}, seccion(texto, "Classifica", 2).splitlines()
    for i, linea in enumerate(lineas):
        if m := re.search(r"\{\{Calcio ([^}|]+)\}\}", linea):
            numeros = re.findall(r"[+-]?\d+", lineas[i + 1].replace("'''", ""))
            pts, pj, v, e, d, gf, gc = (int(x) for x in numeros[:7])
            tabla[m.group(1).strip()] = {"pts": pts, "pj": pj, "v": v, "e": e, "d": d,
                                         "gf": gf, "gc": gc}
    return tabla


def clasificacion_de(jugados: list[dict]) -> dict[str, dict]:
    tabla: dict[str, dict] = {}
    for p in jugados:
        gl, gv = p["goles_local"], p["goles_visitante"]
        for equipo, favor, contra in ((p["local"], gl, gv), (p["visitante"], gv, gl)):
            t = tabla.setdefault(equipo, dict.fromkeys(("pts", "pj", "v", "e", "d", "gf", "gc"), 0))
            t["pj"] += 1
            t["gf"] += favor
            t["gc"] += contra
            t["v" if favor > contra else "e" if favor == contra else "d"] += 1
            t["pts"] += 3 * (favor > contra) + (favor == contra)
    return tabla


def comprobar(calendario: list[dict], clasificacion: dict[str, dict]) -> dict:
    """Las tres comprobaciones. Devuelve un resumen con las diferencias que encuentre."""
    from simulador.datos import leer_todo

    nombres = json.loads(NOMBRES.read_text(encoding="utf-8"))
    jugados = [p for p in calendario if p["goles_local"] is not None]
    of = {(p.local, p.visitante): p for p in leer_todo(OPENFOOTBALL)[TEMPORADA]}
    resumen = {"en_openfootball": 0, "diferencias_con_openfootball": [],
               "nuevos": 0, "nuevos_fuera_del_calendario": []}
    vistos = set()
    for p in jugados:
        par = (nombres[p["local"]], nombres[p["visitante"]])
        vistos.add(par)
        otro = of.get(par)
        if otro is None:
            resumen["nuevos_fuera_del_calendario"].append(f"{p['local']}-{p['visitante']}")
        elif otro.jugado:
            resumen["en_openfootball"] += 1
            igual = ((otro.goles_local, otro.goles_visitante, otro.fecha.isoformat(), otro.jornada)
                     == (p["goles_local"], p["goles_visitante"], p["fecha"], p["jornada"]))
            if not igual:
                resumen["diferencias_con_openfootball"].append(f"{p['local']}-{p['visitante']}")
        else:
            resumen["nuevos"] += 1
            if otro.jornada != p["jornada"]:
                resumen["nuevos_fuera_del_calendario"].append(f"{p['local']}-{p['visitante']}")
    resumen["de_openfootball_que_faltan"] = sorted(
        f"{a}-{b}" for (a, b), p in of.items() if p.jugado and (a, b) not in vistos)
    propia = clasificacion_de(jugados)
    resumen["equipos_que_coinciden_con_la_tabla"] = sum(
        propia.get(e) == fila for e, fila in clasificacion.items())
    resumen["equipos_que_difieren_de_la_tabla"] = {
        e: {"archivo": propia.get(e), "pagina": fila}
        for e, fila in clasificacion.items() if propia.get(e) != fila}
    empezadas = {p["jornada"] for p in jugados}
    resumen["sin_marcador_en_jornadas_empezadas"] = [
        {"jornada": p["jornada"], "fecha": p["fecha"], "partido": f"{p['local']}-{p['visitante']}"}
        for p in calendario if p["goles_local"] is None and p["jornada"] in empezadas]
    return resumen


def escribir(jugados: list[dict], ruta: Path = SALIDA) -> None:
    with ruta.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS, lineterminator="\n")
        w.writeheader()
        w.writerows(jugados)


def main(args: list[str]) -> None:
    texto, revision, fecha_revision = bajar(int(args[0]) if args else None)
    calendario = leer_calendario(texto)
    jugados = [p for p in calendario if p["goles_local"] is not None]
    resumen = comprobar(calendario, leer_clasificacion(texto))
    escribir(jugados)
    meta = {"pagina": PAGINA, "url": URL, "revision": revision,
            "fecha_de_la_revision_utc": fecha_revision,
            "leida_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "licencia": "CC BY-SA 4.0", "partidos_en_el_calendario": len(calendario),
            "partidos_con_marcador": len(jugados),
            "ultima_fecha_con_marcador": max(p["fecha"] for p in jugados),
            "comprobaciones": resumen}
    META.write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(meta, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1:])
