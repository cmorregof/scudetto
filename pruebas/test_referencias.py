"""Pruebas de las referencias ingenuas."""
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from simulador.datos import Partido, como_dataframe, leer_todo
from simulador.referencias import Elo, Frecuencias

RAIZ = Path(__file__).resolve().parent.parent / "datos" / "openfootball_italy"


def _df(filas, temporada="2030-31"):
    partidos = [Partido(temporada, j, date(2030, 9, j), l, v, gl, gv, bool(d and d[0]))
                for j, (l, v, gl, gv, *d) in enumerate(filas, start=1)]
    return como_dataframe({temporada: partidos})


def test_frecuencias_cuentan_y_excluyen_despacho():
    hist = _df([("A", "B", 1, 0), ("B", "A", 1, 1), ("A", "B", 0, 2), ("B", "A", 3, 0, True)])
    p = Frecuencias().ajustar(hist).probabilidades(hist.head(2))
    assert np.allclose(p, [[1 / 3, 1 / 3, 1 / 3]] * 2)


def test_elo_suma_cero_y_favorece_al_que_gana():
    hist = _df([("A", "B", 2, 0), ("C", "B", 1, 0), ("A", "C", 1, 0), ("B", "C", 0, 0)] * 3)
    elo = Elo(k=20, ventaja=0).ajustar(hist)
    assert np.isclose(sum(elo.rating.values()), 1500 * 3)
    assert elo.rating["A"] > elo.rating["C"] > elo.rating["B"]


def test_elo_probabilidades_validas_y_ordenadas():
    hist = _df([("A", "B", 3, 0), ("B", "A", 0, 1), ("A", "B", 1, 1), ("B", "A", 1, 2)] * 5)
    elo = Elo().ajustar(hist)
    p = elo.probabilidades(_df([("A", "B", None, None), ("B", "A", None, None)]))
    assert np.allclose(p.sum(1), 1) and (p > 0).all()
    assert p[0, 0] > p[1, 0]   # A gana más en casa que B
    assert p[0, 2] < p[1, 2]


@pytest.fixture(scope="module")
def df():
    if not RAIZ.exists():
        pytest.skip("faltan los datos")
    return como_dataframe(leer_todo(RAIZ))


def test_predecir_no_cambia_el_estado(df):
    hist = df[df.temporada <= "2022-23"]
    elo = Elo().ajustar(hist)
    antes = dict(elo.rating)
    a = elo.probabilidades(df[df.temporada == "2023-24"])
    b = elo.probabilidades(df[df.temporada == "2023-24"])
    assert elo.rating == antes and np.array_equal(a, b)


def test_ascendidos_entran_con_el_rating_de_los_descendidos(df):
    hist = df[df.temporada <= "2023-24"]
    elo = Elo().ajustar(hist)
    nueva = df[df.temporada == "2024-25"].head(10)
    p = elo.probabilidades(nueva)
    assert np.allclose(p.sum(1), 1)
    # Como 1907 no jugó la Serie A 2023/24: su rating de partida es el de los descendidos.
    elo._empezar_temporada("2024-25", set(nueva.local) | set(nueva.visitante))
    assert elo.rating["Como 1907"] == pytest.approx(elo._descendidos)


def test_elo_le_gana_a_las_frecuencias_en_una_temporada_pasada(df):
    """Comprobación de cordura en 2022/23, que no se usa para elegir nada."""
    hist, pred = df[df.temporada < "2022-23"], df[df.temporada == "2022-23"]
    y = np.eye(3)[pred.resultado.astype(int)]

    def rps(p):
        c, o = np.cumsum(p, 1)[:, :2], np.cumsum(y, 1)[:, :2]
        return 0.5 * ((c - o) ** 2).sum(1).mean()

    assert rps(Elo().ajustar(hist).probabilidades(pred)) < rps(
        Frecuencias().ajustar(hist).probabilidades(pred))


def test_multiplicador_de_margen():
    from simulador.referencias import multiplicador_de_margen
    assert [multiplicador_de_margen(d) for d in (0, 1, 2, 3, 5)] == [1, 1, 1.5, 14 / 8, 2]


def test_elo_con_margen_mueve_mas_una_goleada():
    goleada = _df([("A", "B", 5, 0)] * 2)
    corto = _df([("A", "B", 1, 0)] * 2)
    con = Elo(k=20, ventaja=0, margen=True).ajustar(goleada)
    sin = Elo(k=20, ventaja=0).ajustar(goleada)
    assert con.rating["A"] > sin.rating["A"]
    assert Elo(k=20, ventaja=0, margen=True).ajustar(corto).rating == Elo(k=20, ventaja=0).ajustar(corto).rating
