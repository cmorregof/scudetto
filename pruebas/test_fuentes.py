"""Pruebas del lector del calendario de Wikipedia y de los archivos de `fuentes/`."""
import csv
import importlib.util
import json
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
FUENTES = RAIZ / "fuentes"
_spec = importlib.util.spec_from_file_location(
    "leer_calendario_wikipedia", RAIZ / "herramientas" / "leer_calendario_wikipedia.py")
lc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lc)

PAGINA = """
== Classifica ==
{| class="wikitable"
|- style="background:#99CBFF"
| {{Simbolo|Scudetto.svg|15}} ||1.|| style="text-align:left;" | {{Calcio Lazio}}
|'''4'''||2||1||1||0|||3||1||+2
|-
| ||2.|| style="text-align:left;" |{{Calcio Roma}}
|'''1'''||1||0||1||0||1||1||0
|}
== Risultati ==
=== Tabellone ===
| Lazio || 1-1 || 9-9
=== Calendario ===
==== Girone di andata ====
{|
| bgcolor=#d3d3d3 |'''1ª giornata'''
|-
| bgcolor=#e0f0ff | 23 ago. || Lazio-Roma<ref>Una nota, cfr. {{cita web|url=https://x.y/a-b|titolo=N. 1-0}}</ref> || 1-1
|- bgcolor=#f5f5f5
| rowspan=2 bgcolor=#f0ffff | 1º nov. || Lazio-Milan || 2-0
|-
| Roma-Milan || 20:45
|}
==== Girone di ritorno ====
{|
| bgcolor=#d3d3d3 |'''20ª giornata'''
|-
| rowspan="2" bgcolor="#e0f0ff" | 17 gen. || Roma-Lazio||
|-
|| Milan-Lazio||
|}
== Statistiche ==
| 1 gen. || Milan-Roma || 9-9
"""


def test_calendario_lee_fechas_marcadores_y_pendientes():
    cal = lc.leer_calendario(PAGINA)
    assert [(p["jornada"], p["fecha"], p["local"], p["visitante"], p["goles_local"],
             p["goles_visitante"]) for p in cal] == [
        (1, "2026-08-23", "Lazio", "Roma", 1, 1),
        (1, "2026-11-01", "Lazio", "Milan", 2, 0),
        (1, "2026-11-01", "Roma", "Milan", None, None),
        (20, "2027-01-17", "Roma", "Lazio", None, None),
        (20, "2027-01-17", "Milan", "Lazio", None, None)]
    assert [p["nota"] for p in cal] == ["nota al pie en la fuente", "", "", "", ""]


def test_calendario_no_calla_una_fila_que_no_entiende():
    with pytest.raises(ValueError, match="ilegible"):
        lc.leer_calendario(PAGINA.replace("1º nov.", "primo nov."))


def test_clasificacion_de_la_pagina_y_recalculada():
    pagina = lc.leer_clasificacion(PAGINA)
    assert pagina["Lazio"] == {"pts": 4, "pj": 2, "v": 1, "e": 1, "d": 0, "gf": 3, "gc": 1}
    jugados = [p for p in lc.leer_calendario(PAGINA) if p["goles_local"] is not None]
    propia = lc.clasificacion_de(jugados)
    assert propia["Lazio"] == pagina["Lazio"] and propia["Roma"] == pagina["Roma"]
    assert propia["Milan"] == {"pts": 0, "pj": 1, "v": 0, "e": 0, "d": 1, "gf": 0, "gc": 2}


def test_el_archivo_de_fuentes_cuadra_con_su_registro():
    """El CSV guardado es el que describe el registro de la lectura, y las tres
    comprobaciones de fuentes/README.md quedaron sin diferencias."""
    meta = json.loads((FUENTES / "serie_a_2026-27_wikipedia_meta.json").read_text(encoding="utf-8"))
    with (FUENTES / "serie_a_2026-27_wikipedia.csv").open(encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    nombres = json.loads((FUENTES / "serie_a_2026-27_wikipedia_nombres.json").read_text(encoding="utf-8"))
    assert len(filas) == meta["partidos_con_marcador"]
    assert max(r["fecha"] for r in filas) == meta["ultima_fecha_con_marcador"]
    assert len({(r["local"], r["visitante"]) for r in filas}) == len(filas)
    assert {r["local"] for r in filas} | {r["visitante"] for r in filas} == set(nombres)
    c = meta["comprobaciones"]
    assert c["en_openfootball"] == 50 and c["nuevos"] == len(filas) - 50
    assert not c["diferencias_con_openfootball"] and not c["nuevos_fuera_del_calendario"]
    assert not c["de_openfootball_que_faltan"] and not c["equipos_que_difieren_de_la_tabla"]
    assert c["equipos_que_coinciden_con_la_tabla"] == 20
