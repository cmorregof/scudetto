"""Pruebas del lector. Necesitan los datos: herramientas/bajar_datos.sh"""
from collections import defaultdict
from pathlib import Path

import pytest

from simulador.datos import leer_todo

RAIZ = Path(__file__).resolve().parent.parent / "datos" / "openfootball_italy"
pytestmark = pytest.mark.skipif(not RAIZ.exists(), reason="faltan los datos")
COMPLETAS = [f"{a}-{str(a + 1)[2:]}" for a in range(2013, 2026)]


@pytest.fixture(scope="module")
def todo():
    return leer_todo(RAIZ)


def test_trece_temporadas_completas(todo):
    for temporada in COMPLETAS:
        partidos = todo[temporada]
        assert len(partidos) == 380, temporada
        assert all(p.jugado for p in partidos), temporada


def test_veinte_equipos_y_todos_contra_todos(todo):
    for temporada in COMPLETAS:
        partidos = todo[temporada]
        equipos = {p.local for p in partidos} | {p.visitante for p in partidos}
        assert len(equipos) == 20, temporada
        assert len({(p.local, p.visitante) for p in partidos}) == 380, temporada
        locales = defaultdict(int)
        for p in partidos:
            locales[p.local] += 1
        assert set(locales.values()) == {19}, temporada


def test_nombres_unicos_entre_temporadas(todo):
    nombres = {x for ps in todo.values() for p in ps for x in (p.local, p.visitante)}
    assert len(nombres) == 38
    assert "Inter" not in nombres and "Milan" not in nombres


def test_partidos_de_despacho(todo):
    despacho = [(p.temporada, p.local, p.visitante) for ps in todo.values() for p in ps if p.despacho]
    assert despacho == [
        ("2016-17", "US Sassuolo Calcio", "Delfino Pescara"),
        ("2020-21", "Hellas Verona FC", "AS Roma"),
    ]


def test_fechas_dentro_de_la_temporada(todo):
    for temporada in COMPLETAS:
        inicio = int(temporada[:4])
        for p in todo[temporada]:
            assert (p.fecha.year, p.fecha.month) >= (inicio, 7), (temporada, p)
            assert (p.fecha.year, p.fecha.month) <= (inicio + 1, 8), (temporada, p)


def test_temporada_en_curso_a_medias(todo):
    actual = todo["2026-27"]
    assert len(actual) == 380
    assert sum(p.jugado for p in actual) == 50


def test_la_2019_20_termina_en_agosto_de_2020(todo):
    """La temporada se interrumpió en marzo de 2020 y terminó el 2 de agosto de 2020."""
    from datetime import date
    partidos = todo["2019-20"]
    assert min(p.fecha for p in partidos) == date(2019, 8, 24)
    assert max(p.fecha for p in partidos) == date(2020, 8, 2)
    assert not [p for p in partidos if date(2020, 3, 10) <= p.fecha <= date(2020, 6, 19)]


def test_ninguna_temporada_dura_mas_de_un_año(todo):
    for temporada in COMPLETAS:
        fechas = [p.fecha for p in todo[temporada]]
        assert (max(fechas) - min(fechas)).days < 366, temporada
        por_jornada = {}
        for p in todo[temporada]:
            por_jornada.setdefault(p.jornada, []).append(p.fecha)
        assert min(por_jornada[38]) > min(por_jornada[1]), temporada
