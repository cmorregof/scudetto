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
PAGINAS = ["paginas/comparacion_modelos.py", "paginas/carrera.py", "paginas/pronostico.py"]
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
    pd.DataFrame({"equipo": EQUIPOS, "puesto": range(1, 21),
                  "puntos": np.sort(rng.integers(20, 90, 20))[::-1]}).to_csv(
        res / "prueba" / "posicion_final.csv", index=False)

    def simular(fuerza: np.ndarray, ruido: float) -> np.ndarray:
        """Matriz equipo × puesto con la frecuencia de cada puesto en 2000 temporadas falsas."""
        orden = np.argsort(-(fuerza + rng.normal(0, ruido, (2000, 20))), axis=1)
        puestos = np.empty_like(orden)
        np.put_along_axis(puestos, orden, np.arange(20), axis=1)
        return np.stack([(puestos == k).mean(axis=0) for k in range(20)], axis=1)

    evol = []
    for t, jornadas in [("2025-26", range(0, 39)), ("2026-27", range(0, 6))]:
        fuerza = np.linspace(2, -2, 20)
        for j in jornadas:
            fuerza = fuerza + rng.normal(0, 0.15, 20)
            m = simular(fuerza, 1.5 * (1 - j / 40))
            for i, e in enumerate(EQUIPOS):
                evol.append({"temporada": t, "jornada": j,
                             "fecha_de_corte": str(pd.Timestamp("2025-08-20") + pd.Timedelta(weeks=j)),
                             "equipo": e, "p_titulo": m[i, 0], "p_champions": m[i, :4].sum(),
                             "p_descenso": m[i, 17:].sum(), "modelo": "jerarquico"})
    pd.DataFrame(evol).to_csv(res / "evolucion.csv", index=False)
    m = simular(np.linspace(2, -2, 20), 1.5)
    pts = np.linspace(80, 30, 20).round()
    pd.DataFrame({"equipo": EQUIPOS, "p_titulo": m[:, 0], "p_champions": m[:, :4].sum(axis=1),
                  "p_descenso": m[:, 17:].sum(axis=1), "puntos_p05": pts - 12, "puntos_p50": pts,
                  "puntos_p95": pts + 12, "puntos_actuales": (pts // 8).astype(int),
                  "partidos_jugados": 5}).to_csv(res / "probabilidades.csv", index=False)
    pd.DataFrame([{"equipo": e, "puesto": k + 1, "probabilidad": m[i, k]} for i, e in enumerate(EQUIPOS)
                  for k in range(20)]).to_csv(res / "puestos.csv", index=False)
    pd.concat([pd.DataFrame({"probabilidad_pronosticada": np.linspace(0.05, 0.95, 10),
                             "frecuencia_observada": np.linspace(0.05, 0.95, 10), "n": 30, "evento": ev})
               for ev in ["titulo", "champions", "descenso"]]).to_csv(res / "calibracion.csv", index=False)
    (res / "meta.json").write_text(json.dumps({
        "fecha_de_corte": "2026-09-21", "modelo": "Baio y Blangiardo (2010), versión mezcla",
        "hiperparametros": {"version": "mezcla", "ventana": 1095}, "n_simulaciones": 10000,
        "commit_de_datos": "d" * 40, "commit_del_codigo": "e" * 40, "commit_previo": "f" * 40,
        "partidos_jugados": 50}))
    pd.DataFrame({"temporada": ["2014-15", "2024-25"], "jornada": 13, "equipo": EQUIPOS[:2]}).to_csv(
        res / "retrospectiva.csv", index=False)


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
    at = correr(app_sintetica, "paginas/comparacion_modelos.py")
    assert [t.label for t in at.tabs] == ["Test season 2025/26 (main result)",
                                          "Validation season 2024/25 (secondary result)"]
    assert "bbbbbbb" in textos(at)


def test_comparacion_sin_prueba_avisa_que_esta_pendiente(app_solo_validacion):
    at = correr(app_solo_validacion, "paginas/comparacion_modelos.py")
    assert [t.label for t in at.tabs] == ["Validation season 2024/25 (current result)"]
    assert any("pending" in m.value for m in at.info)


def test_veredicto_sale_de_los_intervalos():
    """Con los resultados reales, la frase sobre el modelo principal sigue a los intervalos."""
    at = correr(APP / "Inicio.py", "paginas/comparacion_modelos.py")
    texto = textos(at)
    metricas = pd.read_csv(RAIZ / "resultados" / "validacion" / "metricas.csv").set_index("modelo")
    j = metricas.loc["jerarquico"]
    solapan = metricas[(metricas.rps_inf <= j.rps_sup) & (metricas.rps_sup >= j.rps_inf)].index
    assert f"RPS {j.rps:.4f}" in texto
    if len(solapan) > 1:
        assert "so on this measure they are tied" in texto


def test_no_hay_carpeta_pages():
    """Con app/pages/ junto a st.navigation, la primera sesión de cada servidor corre el modo
    antiguo de páginas, no reconoce la dirección /model-comparison y muestra «Page not found».
    Por eso las páginas viven en app/paginas/."""
    assert not (APP / "pages").exists()


@pytest.mark.parametrize("pagina", ["paginas/carrera.py", "paginas/pronostico.py"])
def test_paginas_de_simulacion_avisan_que_estan_pendientes(app_solo_validacion, pagina):
    at = correr(app_solo_validacion, pagina)
    assert any("pending" in m.value for m in at.info)


def test_carrera_con_el_contrato_completo(app_sintetica):
    at = correr(app_sintetica, "paginas/carrera.py")
    assert not at.info
    assert at.selectbox[0].value == "2025-26"
    assert len(at.multiselect[0].value) == 3
    assert "retrospective exercise" in textos(at)
    assert any("Final position" in d.value.columns for d in at.dataframe)
    # Cambiar de temporada y de resultado no rompe la página.
    at.selectbox[0].select("2026-27").run()
    at.selectbox[1].select("p_descenso").run()
    assert not at.exception
    assert "The lines stop after round 5" in textos(at)


def test_carrera_sin_tabla_final(app_sintetica):
    (app_sintetica.parent.parent / "resultados" / "prueba" / "posicion_final.csv").unlink()
    at = correr(app_sintetica, "paginas/carrera.py")
    assert any("posicion_final.csv" in m.value for m in at.info)


def test_pronostico_con_el_contrato_completo(app_sintetica):
    at = correr(app_sintetica, "paginas/pronostico.py")
    assert not at.info
    texto = textos(at)
    assert "**Data cutoff** 21 September 2026" in texto
    assert "**Matches played** 50" in texto
    assert "Only 50 matches" in texto
    assert "fffffff" in texto and "eeeeeee" in texto
    assert "to be confirmed" in texto
    assert "January transfers" in texto
    at.selectbox[0].select("Team T").run()
    assert not at.exception


def _corte_sintetico(app: Path, faltan: int = 3) -> None:
    """Un corte nuevo en resultados/corte_2026-11-29/, con otras probabilidades."""
    res = app.parent.parent / "resultados"
    carpeta = res / "corte_2026-11-29"
    carpeta.mkdir()
    prob = pd.read_csv(res / "probabilidades.csv")
    prob.assign(p_champions=prob.p_champions[::-1].to_numpy(), partidos_jugados=13).to_csv(
        carpeta / "probabilidades.csv", index=False)
    shutil.copy(res / "puestos.csv", carpeta / "puestos.csv")
    pares = [("Team A", "Team B"), ("Team C", "Team D"), ("Team E", "Team F")][:faltan]
    (carpeta / "meta.json").write_text(json.dumps({
        "fecha_de_corte": "2026-11-29", "hiperparametros": {"version": "mezcla", "ventana": 1095},
        "n_simulaciones": 10000, "commit_de_datos": "d" * 40, "commit_del_codigo": "9" * 40,
        "commit_previo": "9" * 40, "partidos_jugados": 127, "ultima_jornada_empezada": 13,
        "fuente_adicional": {"pagina": "Serie A 2026-2027", "url": "https://it.wikipedia.org/wiki/x",
                             "revision": 153602364, "licencia": "CC BY-SA 4.0",
                             "partidos_con_marcador": 127},
        "partidos_sin_marcador": [{"jornada": 13, "local": a, "visitante": b} for a, b in pares]}))


def test_pronostico_muestra_el_corte_nuevo_junto_al_registrado(app_sintetica):
    _corte_sintetico(app_sintetica)
    at = correr(app_sintetica, "paginas/pronostico.py")
    texto = textos(at)
    # Los dos cortes, cada uno con su fecha, la fuente del nuevo y lo que falta de la jornada.
    assert "up to 21 September 2026, with 50 matches played" in texto
    assert "up to 29 November 2026, with 127" in texto
    assert "77 of them are not in openfootball/italy" in texto
    assert "Italian Wikipedia" in texto and "revision 153602364" in texto and "CC BY-SA 4.0" in texto
    assert "3 matches of round 13 had no score" in texto
    assert "Team A v Team B, Team C v Team D and Team E v Team F" in texto
    lado = next(d.value for d in at.dataframe if "Top four, 29 Nov" in d.value.columns)
    assert "Top four, 21 Sep" in lado.columns and len(lado) == 20
    assert np.allclose(lado["Change"], lado["Top four, 29 Nov"] - lado["Top four, 21 Sep"])
    # El detalle arranca en el registrado y cambia al corte nuevo sin romperse.
    assert at.radio[0].value == "Registered forecast, 21 September 2026"
    assert "**Matches played** 50" in texto and "A registered forecast" in texto
    at.radio[0].set_value("Update, 29 November 2026").run()
    assert not at.exception
    texto = textos(at)
    assert "**Data cutoff** 29 November 2026" in texto and "**Matches played** 127" in texto
    assert "An update, fixed before it was run" in texto and "9999999" in texto
    assert "It does not replace the registered forecast" in texto


def test_pronostico_con_un_solo_partido_pendiente_o_ninguno(app_sintetica):
    _corte_sintetico(app_sintetica, faltan=1)
    texto = textos(correr(app_sintetica, "paginas/pronostico.py"))
    assert "One match of round 13 had no score in that source and is simulated" in texto
    carpeta = app_sintetica.parent.parent / "resultados" / "corte_2026-11-29"
    meta = json.loads((carpeta / "meta.json").read_text())
    (carpeta / "meta.json").write_text(json.dumps(meta | {"partidos_sin_marcador": []}))
    assert "Every match up to round 13 is in." in textos(correr(app_sintetica, "paginas/pronostico.py"))


def test_pronostico_sin_puestos_ni_calibracion(app_sintetica):
    for nombre in ["puestos.csv", "calibracion.csv"]:
        (app_sintetica.parent.parent / "resultados" / nombre).unlink()
    at = correr(app_sintetica, "paginas/pronostico.py")
    assert sum("pending" in m.value for m in at.info) == 2


def test_pronostico_rotulo_en_ingles_y_jornada_leida(app_sintetica):
    texto = textos(correr(app_sintetica, "paginas/pronostico.py"))
    assert "versión" not in texto
    assert "Hierarchical Bayesian (Baio and Blangiardo, 2010), mixture version" in texto
    assert "after round 13 of the seasons 2014/15 to 2024/25" in texto


def test_franjas_de_puntos_ordenadas_por_mediana():
    """La gráfica de puntos ordena por mediana y desempata por probabilidad de título."""
    import sys
    sys.path.insert(0, str(APP))
    import estilo  # noqa: F401  (lo usa pronostico.franjas)
    prob = pd.DataFrame({"equipo": ["A", "B", "C", "D"], "p_titulo": [0.1, 0.3, 0.0, 0.2],
                         "p_champions": 0.5, "p_descenso": 0.0, "puntos_p05": 30, "puntos_p50": [44, 48, 40, 48],
                         "puntos_p95": 70, "puntos_actuales": 5, "partidos_jugados": 5})
    codigo = (APP / "paginas" / "pronostico.py").read_text()
    espacio: dict = {"__file__": str(APP / "paginas" / "pronostico.py")}
    exec(codigo.split("\nmeta = ")[0], espacio)  # solo las definiciones, sin la página
    datos = espacio["franjas"](prob).to_dict()["datasets"]
    filas = next(v for v in datos.values() if v and "_fila" in v[0])
    assert [f["Team"] for f in sorted(filas, key=lambda f: f["_fila"])] == ["B", "D", "A", "C"]


def test_cada_corrida_usa_los_modulos_en_disco(app_sintetica, monkeypatch):
    """Simula un git pull con la aplicación corriendo: un comun viejo queda en sys.modules,
    el archivo cambia en disco y la corrida siguiente debe ver la versión nueva."""
    import sys
    for nombre in ("comun", "estilo"):
        monkeypatch.delitem(sys.modules, nombre, raising=False)
    comun_py = app_sintetica.parent / "comun.py"
    nuevo = comun_py.read_text()
    assert "def rotulo_modelo_pronostico" in nuevo
    viejo = nuevo.replace("def rotulo_modelo_pronostico", "def _rotulo_retirado")
    comun_py.write_text(viejo)

    at = AppTest.from_file(str(app_sintetica), default_timeout=60).run()
    at.switch_page("paginas/pronostico.py").run()
    assert at.exception and "rotulo_modelo_pronostico" in at.exception[0].message
    assert not hasattr(sys.modules["comun"], "rotulo_modelo_pronostico")

    comun_py.write_text(nuevo)  # el pull trae la función
    at = AppTest.from_file(str(app_sintetica), default_timeout=60).run()
    at.switch_page("paginas/pronostico.py").run()
    assert not at.exception, at.exception
    assert hasattr(sys.modules["comun"], "rotulo_modelo_pronostico")
    # estilo depende de comun, así que también se recarga y apunta al comun nuevo.
    assert sys.modules["estilo"].comun is sys.modules["comun"]
