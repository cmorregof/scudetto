"""Pruebas del cálculo de puntos sobre lo esperado. Las de datos necesitan
herramientas/bajar_datos.sh, y las de resultados, que el cálculo ya se haya corrido."""
import csv
import json
import subprocess

import numpy as np
import pandas as pd
import pytest

from simulador import entrenador as e
from simulador.europa import DATOS

HAY_DATOS = all((DATOS / r).exists() for r in ("openfootball_italy", "openfootball_england",
                                               "openfootball_europe", "openfootball_clubs"))
con_datos = pytest.mark.skipif(not HAY_DATOS, reason="faltan los datos de las otras ligas")
HAY_RESULTADOS = (e.RESULTADOS / "meta.json").exists()
con_resultados = pytest.mark.skipif(not (HAY_DATOS and HAY_RESULTADOS),
                                    reason="falta correr simulador.entrenador")


# ------------------------------------------------------------------- piezas

def _liga_de_juguete() -> pd.DataFrame:
    """Cuatro equipos, todos contra todos a dos vueltas en dos temporadas."""
    equipos, filas, dia = ["A", "B", "C", "D"], [], pd.Timestamp("2020-08-01")
    for temporada in ("2020-21", "2021-22"):
        jornada = 0
        for vuelta in range(2):
            for i, local in enumerate(equipos):
                for visitante in equipos[i + 1:]:
                    jornada += 1
                    l, v = (local, visitante) if vuelta == 0 else (visitante, local)
                    gl, gv = (len(filas) * 7) % 4, (len(filas) * 5) % 3
                    filas.append({"temporada": temporada, "jornada": jornada, "fecha": dia,
                                  "local": l, "visitante": v, "gl": gl, "gv": gv,
                                  "despacho": False, "jugado": True,
                                  "resultado": 0 if gl > gv else 1 if gl == gv else 2})
                    dia += pd.Timedelta(days=4)
        dia += pd.Timedelta(days=90)
    return pd.DataFrame(filas)


class Espia:
    """Modelo que anota con qué historia lo ajustaron."""
    vistos: list = []

    def ajustar(self, historia, corte=None):
        Espia.vistos.append((corte, historia.fecha.max(), len(historia)))
        return self

    def probabilidades(self, partidos):
        return np.tile([0.5, 0.3, 0.2], (len(partidos), 1))


def test_partidos_del_tramo_respeta_club_temporada_y_fechas():
    df = _liga_de_juguete()
    tramo = e.Tramo("x", "liga", "A", "2021-22", pd.Timestamp("2020-12-01"), None, 0, 0)
    todos = e.partidos_del_tramo(df, tramo)
    assert len(todos) == 6 and set(todos.temporada) == {"2021-22"}
    assert list(todos.es_local) == [True, True, True, False, False, False]
    assert (todos.puntos == 3 * (todos.gf > todos.gc) + (todos.gf == todos.gc)).all()
    corto = e.Tramo("x", "liga", "A", "2021-22", todos.fecha.iloc[1], todos.fecha.iloc[3], 0, 0)
    assert len(e.partidos_del_tramo(df, corto)) == 3
    with pytest.raises(ValueError, match="no tiene partidos"):
        e.partidos_del_tramo(df, e.Tramo("x", "liga", "Z", "2021-22", pd.Timestamp("2020-12-01"), None, 0, 0))


def test_un_despacho_no_cuenta_en_el_tramo():
    df = _liga_de_juguete()
    tramo = e.Tramo("x", "liga", "A", "2021-22", pd.Timestamp("2020-12-01"), None, 0, 0)
    indice = e.partidos_del_tramo(df, tramo).index[0]
    df.loc[indice, "despacho"] = True
    assert len(e.partidos_del_tramo(df, tramo)) == 5


def test_probabilidades_del_club_y_puntos_esperados():
    p = np.array([[0.5, 0.3, 0.2], [0.5, 0.3, 0.2]])
    del_club = e.del_club(p, np.array([True, False]))
    assert np.allclose(del_club, [[0.5, 0.3, 0.2], [0.2, 0.3, 0.5]])
    assert np.allclose(e.puntos_esperados(del_club), [1.8, 0.9])


def test_el_congelado_ajusta_una_vez_y_antes_del_primer_partido():
    df = _liga_de_juguete()
    partidos = e.partidos_del_tramo(df, e.Tramo("x", "l", "A", "2021-22", pd.Timestamp("2020-12-01"), None, 0, 0))
    Espia.vistos = []
    p, modelos = e.congelado(df, partidos, Espia)
    assert len(Espia.vistos) == 1 and len(modelos) == 1
    corte, ultima, _ = Espia.vistos[0]
    assert corte == partidos.fecha.min() and ultima < corte
    assert np.allclose(p[partidos.es_local.to_numpy()], [0.5, 0.3, 0.2])
    assert np.allclose(p[~partidos.es_local.to_numpy()], [0.2, 0.3, 0.5])


def test_el_partido_a_partido_ajusta_antes_de_cada_partido_sin_ver_ese_dia():
    df = _liga_de_juguete()
    partidos = e.partidos_del_tramo(df, e.Tramo("x", "l", "A", "2021-22", pd.Timestamp("2020-12-01"), None, 0, 0))
    Espia.vistos = []
    p, modelos = e.partido_a_partido(df, partidos, Espia)
    assert len(Espia.vistos) == len(partidos) == len(modelos) == 6
    assert [corte for corte, _, _ in Espia.vistos] == list(partidos.fecha)
    assert all(ultima < corte for corte, ultima, _ in Espia.vistos)
    tamaños = [n for _, _, n in Espia.vistos]
    assert tamaños == sorted(tamaños) and len(set(tamaños)) == 6    # la historia crece
    assert p.shape == (6, 3)


def test_percentil_cuenta_los_empates_como_medio():
    simulados = np.array([0, 1, 1, 3, 4])
    assert e.percentil(simulados, 1) == pytest.approx(0.2 + 0.5 * 0.4)
    assert e.percentil(simulados, 5) == 1.0 and e.percentil(simulados, -1) == 0.0


def test_la_simulacion_coincide_con_la_distribucion_exacta():
    rng = np.random.default_rng(3)
    p = rng.dirichlet([3, 2, 2], size=20)
    exacta = e.distribucion_exacta(p)
    assert exacta.sum() == pytest.approx(1) and len(exacta) == 61
    assert (exacta * np.arange(61)).sum() == pytest.approx(e.puntos_esperados(p).sum())
    simulados = e.simular_puntos(p, np.random.default_rng(e.SEMILLA))
    assert simulados.shape == (e.N_SIMULACIONES,) and simulados.mean() == pytest.approx(
        e.puntos_esperados(p).sum(), abs=0.2)
    for puntos in (20, 30, 40):
        exacto = exacta[:puntos].sum() + 0.5 * exacta[puntos]
        assert e.percentil(simulados, puntos) == pytest.approx(exacto, abs=0.02)


def test_colas_cuenta_tramos_y_da_la_probabilidad_binomial():
    c = e.colas(pd.Series([0.95, 0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8, 0.05, 0.02]))
    assert (c["tramos"], c["sobre_90"], c["bajo_10"]) == (10, 1, 2)
    assert c["esperados_por_azar"] == pytest.approx(1.0)
    assert c["p_tantos_o_mas_sobre_90"] == pytest.approx(1 - 0.9 ** 10)
    assert c["p_tantos_o_mas_bajo_10"] == pytest.approx(1 - 0.9 ** 10 - 10 * 0.1 * 0.9 ** 9)
    sin_colas = e.colas(pd.Series([0.5] * 10))
    assert sin_colas["p_tantos_o_mas_sobre_90"] == pytest.approx(1.0)


def test_no_se_repite_ni_corre_con_cambios_sin_commit(tmp_path, monkeypatch):
    (tmp_path / "meta.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit, match="No se repite"):
        e.main(carpeta=tmp_path)
    monkeypatch.setattr(e, "codigo_sin_cambios", lambda: False)
    with pytest.raises(SystemExit, match="commit"):
        e.main(carpeta=tmp_path / "otra")
    assert not (tmp_path / "otra").exists()


# ------------------------------------------------------------------- los tramos

def test_cada_fecha_de_los_tramos_esta_documentada_con_su_enlace():
    tramos = e.leer_tramos()
    assert len(tramos) == 10 and len({t.tramo for t in tramos}) == 10
    with e.FECHAS.open(encoding="utf-8", newline="") as f:
        hechos = list(csv.DictReader(f))
    assert all(h["enlace"].startswith("https://") and h["fuente"] and h["comprobacion"] for h in hechos)
    documentadas = {pd.Timestamp(h["fecha"]) for h in hechos}
    for t in tramos:
        assert t.desde in documentadas, t
        assert t.hasta is None or t.hasta in documentadas, t


@con_datos
def test_los_tramos_coinciden_con_la_tabla_del_encargo():
    """Con openfootball solo, cada tramo tiene los partidos y los puntos del encargo."""
    ligas = {clave: e.liga(clave, adicional=False) for clave in ("pt.1", "eng.1", "it.1")}
    extremos = {}
    for tramo in e.leer_tramos():
        partidos = e.partidos_del_tramo(ligas[tramo.liga], tramo)
        assert (len(partidos), int(partidos.puntos.sum())) == (
            tramo.partidos_encargo, tramo.puntos_encargo), tramo.tramo
        extremos[tramo.tramo] = (partidos.fecha.min().date().isoformat(),
                                 partidos.fecha.max().date().isoformat())
    # Primer y último partido de cada cargo, como los da el encargo.
    assert extremos["braga_2019-20"] == ("2020-01-04", "2020-03-01")
    assert extremos["sporting_2019-20"][0] == "2020-03-08"
    assert extremos["sporting_2024-25"][1] == "2024-11-10"
    assert extremos["manutd_2024-25"][0] == "2024-11-24"
    assert extremos["manutd_2025-26"][1] == "2026-01-04"
    assert extremos["milan_2026-27"][0] == "2026-08-23"


@con_datos
def test_el_tramo_del_milan_usa_tambien_los_marcadores_de_fuentes():
    milan = next(t for t in e.leer_tramos() if t.liga == "it.1")
    partidos = e.partidos_del_tramo(e.liga("it.1"), milan)
    assert (len(partidos), int(partidos.puntos.sum())) == (12, 27)
    assert partidos.fecha.min() == pd.Timestamp("2026-08-23")
    assert partidos.rival.iloc[0] == "it:Torino FC" and not partidos.es_local.iloc[0]
    assert (partidos.gf.iloc[0], partidos.gc.iloc[0]) == (2, 1)


@con_datos
def test_la_liga_tiene_la_forma_que_esperan_los_modelos():
    from simulador.validacion import cargar

    italia, propia = cargar(adicional=True), e.liga("it.1")
    assert list(propia.columns) == list(italia.columns) and len(propia) == len(italia)
    assert (propia[["gl", "gv", "resultado"]].fillna(-1) == italia[["gl", "gv", "resultado"]].fillna(-1)).all().all()
    portugal = e.liga("pt.1")
    assert list(portugal.columns) == list(italia.columns)
    assert portugal.fecha.is_monotonic_increasing
    assert portugal[portugal.temporada == "2023-24"].jugado.sum() == 306
    assert set(portugal.resultado.dropna().unique()) == {0, 1, 2}
    assert portugal.local.str.startswith("pt:").all()


# ------------------------------------------------------------------- los resultados

@pytest.fixture(scope="module")
def resultados():
    return {nombre: pd.read_csv(e.RESULTADOS / f"{nombre}.csv")
            for nombre in ("tramos", "partidos", "colas", "sensibilidad", "diagnosticos_mcmc")}


@con_resultados
def test_la_tabla_de_tramos_es_coherente(resultados):
    tramos, partidos = resultados["tramos"], resultados["partidos"]
    assert len(tramos) == 30 and set(tramos.modelo) == set(e.MODELOS)
    de_config = {t.tramo: t for t in e.leer_tramos()}
    for fila in tramos.itertuples():
        t = de_config[fila.tramo]
        if t.liga != "it.1":
            assert (fila.partidos, fila.puntos) == (t.partidos_encargo, t.puntos_encargo)
        for modo in e.MODOS:
            g = partidos[(partidos.tramo == fila.tramo) & (partidos.modelo == fila.modelo)
                         & (partidos.modo == modo)]
            assert len(g) == fila.partidos and g.puntos.sum() == fila.puntos
            assert np.allclose(g[["p_gana", "p_empata", "p_pierde"]].sum(axis=1), 1)
            assert np.allclose(g.esperado, 3 * g.p_gana + g.p_empata)
            esperado = getattr(fila, f"esperado_{modo}")
            assert g.esperado.sum() == pytest.approx(esperado)
            assert getattr(fila, f"sobre_lo_esperado_{modo}") == pytest.approx(fila.puntos - esperado)
            # El percentil guardado sale de una simulación. Debe quedar cerca del exacto.
            exacta = e.distribucion_exacta(g[["p_gana", "p_empata", "p_pierde"]].to_numpy())
            exacto = exacta[:fila.puntos].sum() + 0.5 * exacta[fila.puntos]
            assert getattr(fila, f"percentil_{modo}") == pytest.approx(exacto, abs=0.02)
        assert fila.distancia_entre_esperados == pytest.approx(
            fila.esperado_congelado - fila.esperado_partido_a_partido)


@con_resultados
def test_el_elo_y_dixon_y_coles_se_reproducen(resultados):
    """Los dos modelos sin muestreo se vuelven a calcular y dan lo guardado."""
    hiper = json.loads(e.HIPERPARAMETROS.read_text(encoding="utf-8"))
    construir = e.constructores(hiper)
    guardado = resultados["tramos"].set_index(["tramo", "modelo"])
    ligas = {}
    for tramo in e.leer_tramos():
        if tramo.tramo not in ("braga_2019-20", "manutd_2025-26", "milan_2026-27"):
            continue
        df = ligas.setdefault(tramo.liga, e.liga(tramo.liga))
        partidos = e.partidos_del_tramo(df, tramo)
        for modelo in ("elo", "dixon_coles"):
            for modo, funcion in (("congelado", e.congelado), ("partido_a_partido", e.partido_a_partido)):
                p, _ = funcion(df, partidos, construir[modelo])
                assert e.puntos_esperados(p).sum() == pytest.approx(
                    guardado.loc[(tramo.tramo, modelo), f"esperado_{modo}"], abs=1e-6), (tramo.tramo, modelo, modo)


@con_resultados
def test_colas_sensibilidad_y_registro(resultados):
    tramos, colas = resultados["tramos"], resultados["colas"]
    assert len(colas) == 6
    for fila in colas.itertuples():
        percentiles = tramos.loc[tramos.modelo == fila.modelo, f"percentil_{fila.modo}"]
        esperado = e.colas(percentiles)
        assert (fila.tramos, fila.sobre_90, fila.bajo_10) == (10, esperado["sobre_90"], esperado["bajo_10"])
        assert fila.p_tantos_o_mas_sobre_90 == pytest.approx(esperado["p_tantos_o_mas_sobre_90"])
    sensibilidad = resultados["sensibilidad"]
    assert len(sensibilidad) == 9 and set(sensibilidad.tramo) == {s[0] for s in e.SENSIBILIDAD}
    elo_portugal = sensibilidad[(sensibilidad.modelo == "elo") & (sensibilidad.arranque_recortado == "2019-20")]
    assert elo_portugal.esperado_congelado_recortado.isna().all()
    resto = sensibilidad.drop(elo_portugal.index)
    assert resto.esperado_congelado_recortado.notna().all()
    meta = json.loads((e.RESULTADOS / "meta.json").read_text(encoding="utf-8"))
    assert meta["tramos"] == 10 and meta["simulaciones_por_tramo"] == 10_000
    assert meta["partidos"] == int(tramos.drop_duplicates("tramo").partidos.sum()) == 226
    diag = resultados["diagnosticos_mcmc"]
    assert meta["ajustes_del_jerarquico"] == len(diag)
    assert meta["rhat_max"] == pytest.approx(diag.rhat_max.max())
    # El código se fijó en un commit anterior a los resultados.
    assert subprocess.run(["git", "merge-base", "--is-ancestor", meta["commit_previo"], "HEAD"],
                          cwd=e.RAIZ).returncode == 0
