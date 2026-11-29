"""Pruebas de las cuentas del capítulo 1 (cuadernos/capitulo1.py)."""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("capitulo1", RAIZ / "cuadernos" / "capitulo1.py")
c1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(c1)


def _tablas_inventadas():
    """Dos temporadas de 20 equipos con puntos conocidos."""
    filas = []
    for t, base in (("2030-31", 0), ("2031-32", 5)):
        for puesto in range(1, 21):
            filas.append({"temporada": t, "puesto": puesto, "equipo": f"E{puesto}",
                          "pts": 100 - 4 * puesto + base})
    return pd.DataFrame(filas)


def test_umbrales_logrado_y_bastaba():
    u = c1.umbrales_por_temporada(_tablas_inventadas()).set_index("temporada")
    assert u.loc["2030-31", "titulo_logrado"] == 96 and u.loc["2030-31", "titulo_bastaba"] == 93
    assert u.loc["2030-31", "cuarto_bastaba"] == 100 - 20 + 1
    assert u.loc["2031-32", "permanencia_logrado"] == 100 - 68 + 5
    assert u.loc["2031-32", "permanencia_bastaba"] == 100 - 72 + 5 + 1


def test_curva_es_creciente_y_llega_a_uno():
    u = c1.umbrales_por_temporada(_tablas_inventadas())
    curva = c1.curva_suficiencia(u, puntos=range(0, 121))
    for nombre in c1.UMBRALES:
        p = curva[f"p_{nombre}"].to_numpy()
        assert np.all(np.diff(p) >= 0) and p[0] == 0 and p[-1] == 1
    # Con 93 puntos se aseguraba el título en la primera temporada y no en la segunda.
    assert curva.set_index("puntos").p_titulo[93] == 0.5


@pytest.fixture(scope="module")
def tablas():
    if not c1.DATOS.exists():
        pytest.skip("faltan los datos")
    return c1.tablas_finales()


def test_solo_temporadas_completas(tablas):
    assert (tablas.groupby("temporada").size() == 20).all()
    assert (tablas.groupby("temporada").pj.min() == 38).all()
    assert "2026-27" not in set(tablas.temporada)


def test_coincide_con_la_posicion_final_de_la_prueba(tablas):
    ruta = RAIZ / "resultados" / "prueba" / "posicion_final.csv"
    if not ruta.exists():
        pytest.skip("falta resultados/prueba/posicion_final.csv")
    ref = pd.read_csv(ruta).sort_values("puesto")
    t = tablas[tablas.temporada == "2025-26"].sort_values("puesto")
    assert t.equipo.tolist() == ref.equipo.tolist() and t.pts.tolist() == ref.puntos.tolist()
