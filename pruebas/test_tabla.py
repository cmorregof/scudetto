"""Pruebas de la tabla. Las de datos reales necesitan herramientas/bajar_datos.sh.

La referencia es la tabla final publicada por la Lega Serie A para cada temporada,
leída el 28-nov-2026. El archivo no está en el repositorio mientras Carlos decide si
puede estarlo (docs/REGLAS.md); sin él, esas pruebas se saltan.
"""
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from simulador.datos import Partido, leer_todo
from simulador.tabla import (Reglas, aplicar_spareggi, ordenar, reglas_de, sanciones_de,
                             tabla, tabla_oficial)

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent / "datos" / "openfootball_italy"
COMPLETAS = [f"{a}-{str(a + 1)[2:]}" for a in range(2013, 2026)]

# Nombre corto de legaseriea.it -> nombre canónico de simulador.datos
OFICIAL = {
    "ATALANTA": "Atalanta BC", "BENEVENTO": "Benevento Calcio", "BOLOGNA": "Bologna FC 1909",
    "BRESCIA": "Brescia Calcio", "CAGLIARI": "Cagliari Calcio", "CARPI": "Carpi FC",
    "CATANIA": "Calcio Catania", "CESENA": "AC Cesena", "CHIEVOVERONA": "Chievo Verona",
    "COMO": "Como 1907", "CREMONESE": "US Cremonese", "CROTONE": "FC Crotone",
    "EMPOLI": "Empoli FC", "FIORENTINA": "ACF Fiorentina", "FROSINONE": "Frosinone Calcio",
    "GENOA": "Genoa CFC", "INTER": "FC Internazionale Milano", "JUVENTUS": "Juventus FC",
    "LAZIO": "SS Lazio", "LECCE": "US Lecce", "LIVORNO": "AS Livorno", "MILAN": "AC Milan",
    "MONZA": "AC Monza", "NAPOLI": "SSC Napoli", "PALERMO": "US Palermo",
    "PARMA": "Parma Calcio 1913", "PESCARA": "Delfino Pescara", "PISA": "Pisa",
    "ROMA": "AS Roma", "SALERNITANA": "US Salernitana 1919", "SAMPDORIA": "UC Sampdoria",
    "SASSUOLO": "US Sassuolo Calcio", "SPAL": "SPAL 2013 Ferrara", "SPEZIA": "Spezia Calcio",
    "TORINO": "Torino FC", "UDINESE": "Udinese Calcio", "VENEZIA": "Venezia FC",
    "VERONA": "Hellas Verona FC",
}


# ------------------------------------------------------------------ casos pequeños sin datos

def _p(local, visitante, gl, gv):
    return Partido("2030-31", 1, date(2030, 9, 1), local, visitante, gl, gv)


def test_puntos_y_goles():
    df = tabla([_p("A", "B", 2, 0), _p("B", "C", 1, 1), _p("C", "A", 0, 3)])
    a = df.set_index("equipo").loc["A"]
    assert (a.pts, a.g, a.gf, a.gc, a.pj) == (6, 2, 5, 0, 2)
    assert list(df.equipo) == ["A", "B", "C"] or list(df.equipo) == ["A", "C", "B"]


def test_enfrentamiento_directo_antes_que_diferencia_de_goles():
    # A y B empatan a 5 puntos. B tiene mejor diferencia general, pero A ganó el duelo.
    partidos = [_p("A", "B", 1, 0), _p("B", "C", 5, 0), _p("A", "D", 0, 1), _p("C", "D", 0, 0)]
    df = tabla(partidos).set_index("equipo")
    assert df.loc["A", "pts"] == df.loc["B", "pts"] == 3
    assert df.loc["B", "dg"] > df.loc["A", "dg"]
    assert df.loc["A", "puesto"] < df.loc["B", "puesto"]


def test_sancion_resta_puntos():
    df = tabla([_p("A", "B", 1, 0), _p("B", "A", 1, 0)], sanciones={"A": 1})
    assert list(df.equipo) == ["B", "A"]
    assert df.set_index("equipo").loc["A", "pts"] == 2


def test_sorteo_con_semilla_es_reproducible():
    partidos = [_p("A", "B", 1, 1), _p("B", "A", 1, 1)]
    a = tabla(partidos, rng=np.random.default_rng(7)).equipo.tolist()
    b = tabla(partidos, rng=np.random.default_rng(7)).equipo.tolist()
    assert a == b


def test_spareggio_cambia_el_orden_y_respeta_la_excepcion_europea():
    # Seis equipos y dos descensos: el límite está entre el 4.º y el 5.º.
    pts = np.array([10, 10, 7, 5, 5, 1])
    reglas = Reglas("2030-31", descensos=2, spareggio=True, spareggio_excepcion_europea=True)
    orden = np.arange(6)
    gana_el_segundo = lambda a, b, tipo: b
    assert aplicar_spareggi(orden, pts, reglas, gana_el_segundo).tolist() == [1, 0, 2, 4, 3, 5]
    # Si el equipo 0 juega una final europea no hay partido por el título.
    assert (aplicar_spareggi(orden, pts, reglas, gana_el_segundo, excepcion=[0]).tolist()
            == [0, 1, 2, 4, 3, 5])
    sin = Reglas("2020-21", descensos=2)
    assert aplicar_spareggi(orden, pts, sin, gana_el_segundo).tolist() == list(range(6))


def test_reglas_por_temporada():
    assert not reglas_de("2021-22").spareggio
    assert reglas_de("2022-23").spareggio and not reglas_de("2022-23").spareggio_excepcion_europea
    assert reglas_de("2026-27").spareggio_excepcion_europea
    assert reglas_de("2026-27").descensos == 3 and reglas_de("2026-27").puestos_champions == 4


# ------------------------------------------------------------------ contra la tabla oficial

@pytest.fixture(scope="module")
def todo():
    if not RAIZ.exists():
        pytest.skip("faltan los datos")
    return leer_todo(RAIZ)


@pytest.fixture(scope="module")
def oficial():
    archivo = AQUI / "referencia" / "tablas_finales_legaseriea.csv"
    if not archivo.exists():
        pytest.skip("falta la tabla oficial de referencia (ver docs/REGLAS.md)")
    df = pd.read_csv(archivo, comment="#")
    df["equipo"] = df.club.map(OFICIAL)
    assert df.equipo.notna().all(), df[df.equipo.isna()].club.unique()
    return df


def test_sanciones_registradas():
    assert sanciones_de("2014-15") == {"Parma Calcio 1913": 7}
    assert sanciones_de("2018-19") == {"Chievo Verona": 3}
    assert sanciones_de("2022-23") == {"Juventus FC": 10}
    assert sanciones_de("2025-26") == {}


@pytest.mark.parametrize("temporada", COMPLETAS)
def test_tabla_final_igual_a_la_oficial(todo, oficial, temporada):
    calculada = tabla_oficial(todo[temporada], temporada)
    ref = oficial[oficial.temporada == temporada].sort_values("puesto")
    assert calculada.equipo.tolist() == ref.equipo.tolist()
    for col in ["pts", "pj", "g", "e", "p", "gf", "gc"]:
        assert calculada[col].tolist() == ref[col].tolist(), col
