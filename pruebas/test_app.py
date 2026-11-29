"""Pruebas de la aplicación de Streamlit con AppTest.

Cada página se carga dos veces: con los resultados reales del repositorio y con resultados
sintéticos que cumplen el contrato completo de resultados/. Los sintéticos se escriben en
tmp_path junto a una copia de app/, así que la aplicación que se despliega nunca los ve.
"""
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

RAIZ = Path(__file__).resolve().parent.parent
APP = RAIZ / "app"
PAGINAS = ["pages/comparacion_modelos.py"]
MODELOS = ["elo", "dixon_coles", "jerarquico", "elo_margen", "frecuencias", "dixon_coles_local",
           "promedio"]
REFERENCIAS = ["frecuencias", "elo", "dixon_coles"]
EQUIPOS = [f"Team {chr(65 + i)}" for i in range(20)]


# ------------------------------------------------------------------ datos sintéticos

def _evaluacion(carpeta: Path, temporada: str, rng: np.random.Generator, meta: dict) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    filas = []
    for m in MODELOS:
        r = 0.23 if m == "frecuencias" else 0.19 + rng.normal(0, 0.002)
        lv = -1.09 if m == "frecuencias" else -0.97 + rng.normal(0, 0.005)
        filas.append({"modelo": m, "partidos": 380, "rps": r, "log_verosimilitud": lv,
                      "rps_inf": r - 0.01, "rps_sup": r + 0.01, "logv_inf": lv - 0.04, "logv_sup": lv + 0.04})
    metricas = pd.DataFrame(filas)
    metricas.to_csv(carpeta / "metricas.csv", index=False)
    comp = []
    for m in MODELOS:
        for ref in REFERENCIAS:
            if m == ref:
                continue
            d = float(metricas.set_index("modelo").rps[m] - metricas.set_index("modelo").rps[ref])
            comp.append({"modelo": m, "referencia": ref, "dif_rps": d, "dif_rps_inf": d - 0.004,
                         "dif_rps_sup": d + 0.004, "dif_logv": -d * 3, "dif_logv_inf": -d * 3 - 0.01,
                         "dif_logv_sup": -d * 3 + 0.01})
    pd.DataFrame(comp).to_csv(carpeta / "comparacion.csv", index=False)
    p = np.linspace(0.05, 0.85, 9)
    pd.concat([pd.DataFrame({"probabilidad_pronosticada": p, "frecuencia_observada": p + rng.normal(0, 0.03, 9),
                             "n": rng.integers(10, 300, 9), "modelo": m}) for m in MODELOS]).to_csv(
        carpeta / "calibracion.csv", index=False)
    pd.DataFrame({"modelo": "elo", "temporada": temporada, "jornada": [1], "fecha": ["2025-08-23"],
                  "local": EQUIPOS[0], "visitante": EQUIPOS[1], "gl": [1], "gv": [0], "resultado": [0],
                  "p_local": [0.5], "p_empate": [0.3], "p_visitante": [0.2]}).to_csv(
        carpeta / "pronosticos.csv", index=False)
    (carpeta / "meta.json").write_text(json.dumps({"temporada": temporada, **meta}))


def resultados_sinteticos(raiz: Path) -> None:
    """Escribe en raiz/resultados/ archivos sintéticos con el contrato completo."""
    rng = np.random.default_rng(1)
    res = raiz / "resultados"
    _evaluacion(res / "validacion", "2024-25", rng, {"commit_del_codigo": "a" * 40})
    _evaluacion(res / "prueba", "2025-26", rng, {"commit_previo": "b" * 40, "commit_del_codigo": "c" * 40})
    fuerza = np.sort(rng.dirichlet(np.ones(20)))[::-1]
    pd.DataFrame({"equipo": EQUIPOS, "puesto": range(1, 21),
                  "puntos": np.sort(rng.integers(20, 90, 20))[::-1]}).to_csv(
        res / "prueba" / "posicion_final.csv", index=False)
    evol = []
    for t, jornadas in [("2025-26", range(0, 39)), ("2026-27", range(0, 6))]:
        for j in jornadas:
            for e, f in zip(EQUIPOS, fuerza):
                evol.append({"temporada": t, "jornada": j, "fecha_de_corte": f"2025-09-{1 + j % 28:02d}",
                             "equipo": e, "p_titulo": f, "p_champions": min(1, 4 * f),
                             "p_descenso": max(0, 0.15 - f), "modelo": "jerarquico"})
    pd.DataFrame(evol).to_csv(res / "evolucion.csv", index=False)
    pts = np.sort(rng.integers(20, 90, 20))[::-1]
    pd.DataFrame({"equipo": EQUIPOS, "p_titulo": fuerza, "p_champions": np.minimum(1, 4 * fuerza),
                  "p_descenso": np.maximum(0, 0.15 - fuerza), "puntos_p05": pts - 10, "puntos_p50": pts,
                  "puntos_p95": pts + 10, "puntos_actuales": pts // 8, "partidos_jugados": 5}).to_csv(
        res / "probabilidades.csv", index=False)
    pd.DataFrame([{"equipo": e, "puesto": k, "probabilidad": 1 / 20} for e in EQUIPOS
                  for k in range(1, 21)]).to_csv(res / "puestos.csv", index=False)
    pd.concat([pd.DataFrame({"probabilidad_pronosticada": np.linspace(0.05, 0.95, 10),
                             "frecuencia_observada": np.linspace(0.05, 0.95, 10), "n": 30, "evento": ev})
               for ev in ["titulo", "champions", "descenso"]]).to_csv(res / "calibracion.csv", index=False)
    (res / "meta.json").write_text(json.dumps({
        "fecha_de_corte": "2026-09-21", "modelo": "jerarquico", "n_simulaciones": 10000,
        "commit_de_datos": "d" * 40, "commit_del_codigo": "e" * 40, "commit_previo": "f" * 40,
        "partidos_jugados": 50}))


def copia_de_app(raiz: Path) -> Path:
    shutil.copytree(APP, raiz / "app", ignore=shutil.ignore_patterns("__pycache__"))
    return raiz / "app" / "Inicio.py"


@pytest.fixture
def app_sintetica(tmp_path):
    resultados_sinteticos(tmp_path)
    return copia_de_app(tmp_path)


@pytest.fixture
def app_solo_validacion(tmp_path):
    """Solo resultados/validacion/, como antes de medir la prueba y de simular."""
    shutil.copytree(RAIZ / "resultados" / "validacion", tmp_path / "resultados" / "validacion")
    return copia_de_app(tmp_path)


def correr(principal: Path, pagina: str | None = None) -> AppTest:
    at = AppTest.from_file(str(principal), default_timeout=60).run()
    if pagina:
        at.switch_page(pagina).run()
    assert not at.exception, at.exception
    return at


def textos(at: AppTest) -> str:
    return "\n".join([m.value for m in at.markdown] + [m.value for m in at.caption]
                     + [m.value for m in at.info])


# ------------------------------------------------------------------ pruebas

@pytest.mark.parametrize("pagina", [None, *PAGINAS])
def test_paginas_con_resultados_reales(pagina):
    at = correr(APP / "Inicio.py", pagina)
    assert "openfootball/italy" in textos(at)
    assert "github.com/cmorregof/scudetto" in textos(at)


@pytest.mark.parametrize("pagina", [None, *PAGINAS])
def test_paginas_con_resultados_sinteticos(app_sintetica, pagina):
    at = correr(app_sintetica, pagina)
    assert "openfootball/italy" in textos(at)


@pytest.mark.parametrize("pagina", [None, *PAGINAS])
def test_paginas_sin_prueba_ni_simulacion(app_solo_validacion, pagina):
    correr(app_solo_validacion, pagina)


def test_comparacion_lee_los_sinteticos_y_no_los_reales(app_sintetica):
    at = correr(app_sintetica, "pages/comparacion_modelos.py")
    assert [t.label for t in at.tabs] == ["Test season 2025/26 (main result)",
                                          "Validation season 2024/25 (secondary result)"]
    assert "bbbbbbb" in textos(at)


def test_comparacion_sin_prueba_avisa_que_esta_pendiente(app_solo_validacion):
    at = correr(app_solo_validacion, "pages/comparacion_modelos.py")
    assert [t.label for t in at.tabs] == ["Validation season 2024/25 (current result)"]
    assert any("pending" in m.value for m in at.info)


def test_veredicto_sale_de_los_intervalos():
    """Con los resultados reales, la frase sobre el modelo principal sigue a los intervalos."""
    at = correr(APP / "Inicio.py", "pages/comparacion_modelos.py")
    texto = textos(at)
    metricas = pd.read_csv(RAIZ / "resultados" / "validacion" / "metricas.csv").set_index("modelo")
    j = metricas.loc["jerarquico"]
    solapan = metricas[(metricas.rps_inf <= j.rps_sup) & (metricas.rps_sup >= j.rps_inf)].index
    assert f"RPS {j.rps:.4f}" in texto
    if len(solapan) > 1:
        assert "so on this measure they are tied" in texto
