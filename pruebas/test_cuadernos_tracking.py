"""Los cuadernos de las preguntas A, B y C del tracking se ejecutan de principio a fin.

Solo leen archivos de resultados/tracking/, así que no necesitan los datos crudos. Corren
con CUADERNO_SOLO_LECTURA=1, que les impide reescribir las figuras, y la copia ejecutada
no se guarda.
"""
import os
from pathlib import Path

import nbformat
import pytest
from nbconvert.preprocessors import ExecutePreprocessor

RAIZ = Path(__file__).resolve().parent.parent
CUADERNOS = ["02_tracking_a_confiabilidad", "03_tracking_b_espacio", "04_tracking_c_presion"]


@pytest.mark.parametrize("nombre", CUADERNOS)
def test_cuaderno_de_tracking_se_ejecuta(nombre, monkeypatch):
    ruta = RAIZ / "cuadernos" / f"{nombre}.ipynb"
    assert ruta.is_file()
    assert ruta.stat().st_size < 3_000_000  # sin salidas pesadas
    monkeypatch.setenv("CUADERNO_SOLO_LECTURA", "1")
    nb = nbformat.read(ruta, as_version=4)
    ExecutePreprocessor(timeout=300, kernel_name="python3").preprocess(
        nb, {"metadata": {"path": str(RAIZ / "cuadernos")}})
    errores = [o for c in nb.cells for o in c.get("outputs", []) if o.get("output_type") == "error"]
    assert not errores


def test_los_cuadernos_dan_credito_y_no_hablan_de_la_serie_a():
    for nombre in CUADERNOS:
        texto = (RAIZ / "cuadernos" / f"{nombre}.ipynb").read_text()
        assert "SkillCorner" in texto and "PySport" in texto
        assert "Nada de este cuaderno habla de la Serie A" in texto
