"""Pruebas del simulador de temporada. No ajustan Stan: usan una posterior falsa.

Ninguna lee resultados/prueba/.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from simulador import simular as sm
from simulador.jerarquico import Jerarquico, Posterior
from simulador.tabla import Reglas

RAIZ = Path(__file__).resolve().parent.parent / "datos" / "openfootball_italy"


class Falso(Jerarquico):
    """Jerárquico con una posterior inventada, para no correr Stan en las pruebas."""

    def _muestrear(self, datos):
        rng = np.random.default_rng(0)
        S, T = 400, len(datos.equipos)
        return Posterior(rng.normal(0, 0.2, (S, T)), rng.normal(0, 0.2, (S, T)),
                         np.full(S, 0.2), np.full(S, 0.1), {"sorteos": S})


@pytest.fixture(scope="module")
def df():
    if not RAIZ.exists():
        pytest.skip("faltan los datos")
    from simulador.datos import como_dataframe, leer_todo
    return como_dataframe(leer_todo(RAIZ))


# ------------------------------------------------------------------ sin datos

def test_asignar_sorteos_distintos_si_alcanzan():
    rng = np.random.default_rng(1)
    d = sm.asignar_sorteos(300, 400, rng)
    assert len(set(d)) == 300
    d = sm.asignar_sorteos(1000, 400, rng)
    assert np.bincount(d).min() >= 2 and np.bincount(d).max() <= 3


def _fuerzas(ataque, defensa, local=0.0, intercepto=0.0, S=1):
    return sm.Fuerzas(np.tile(ataque, (S, 1)), np.tile(defensa, (S, 1)),
                      np.full(S, local), np.full(S, intercepto))


def test_spareggio_lo_gana_el_mucho_mejor():
    f = _fuerzas(np.array([3.0, -3.0]), np.array([-3.0, 3.0]))
    rng = np.random.default_rng(2)
    for tipo in ("titulo", "descenso"):
        decidir = sm.spareggio_con_modelo(f, 0, rng)
        assert all(decidir(0, 1, tipo) == 0 for _ in range(50))
        assert all(decidir(1, 0, tipo) == 0 for _ in range(50))


def test_spareggio_entre_iguales_sin_local_es_mitad_y_mitad():
    f = _fuerzas(np.zeros(2), np.zeros(2))
    rng = np.random.default_rng(3)
    decidir = sm.spareggio_con_modelo(f, 0, rng)
    gana_a = np.mean([decidir(0, 1, "titulo") == 0 for _ in range(4000)])
    assert gana_a == pytest.approx(0.5, abs=0.03)


def test_spareggio_de_titulo_da_ventaja_al_local():
    # El mejor clasificado (a) juega en casa: con ventaja de local gana más de la mitad.
    f = _fuerzas(np.zeros(2), np.zeros(2), local=0.4)
    rng = np.random.default_rng(4)
    decidir = sm.spareggio_con_modelo(f, 0, rng)
    assert np.mean([decidir(0, 1, "titulo") == 0 for _ in range(4000)]) > 0.55
    # A doble partido la ventaja de local se compensa.
    assert np.mean([decidir(0, 1, "descenso") == 0 for _ in range(4000)]) == pytest.approx(0.5, abs=0.03)


def _liga(n_eq=6, temporada="2030-31"):
    """Una liga de ida y vuelta sin jugar, con fechas."""
    eq = [f"E{i}" for i in range(n_eq)]
    filas, dia = [], pd.Timestamp("2030-09-01")
    for k, (h, a) in enumerate((h, a) for h in eq for a in eq if h != a):
        filas.append({"temporada": temporada, "jornada": k // (n_eq // 2) + 1,
                      "fecha": dia + pd.Timedelta(days=k), "local": h, "visitante": a,
                      "gl": pd.NA, "gv": pd.NA, "despacho": False, "jugado": False})
    return pd.DataFrame(filas)


def test_simulacion_usa_el_spareggio_del_modelo():
    # E0 y E1 empatan entre ellos y les ganan a E2 y E3; E1 por más goles. Terminan
    # empatados a puntos arriba y la avulsa pone primero a E1. E0 es muchísimo mejor en
    # el modelo, así que gana siempre el partido de desempate por el título.
    liga = _liga(4)
    goles = {("E0", "E1"): (1, 1), ("E1", "E0"): (1, 1), ("E2", "E3"): (0, 0), ("E3", "E2"): (0, 0)}
    for h in ("E0", "E1"):
        for a in ("E2", "E3"):
            g = 1 if h == "E0" else 3
            goles[(h, a)], goles[(a, h)] = (g, 0), (0, g)
    liga["gl"] = pd.array([goles[(r.local, r.visitante)][0] for r in liga.itertuples()], dtype="Int64")
    liga["gv"] = pd.array([goles[(r.local, r.visitante)][1] for r in liga.itertuples()], dtype="Int64")
    liga["jugado"] = True

    class Fijo:
        posterior = Posterior(np.zeros((10, 4)), np.zeros((10, 4)), np.zeros(10), np.zeros(10))

        def parametros(self, equipo, temporada):
            fuerte = equipo == "E0"
            return np.full(10, 5.0 if fuerte else -5.0), np.full(10, -5.0 if fuerte else 5.0)

    corte = liga.fecha.max() + pd.Timedelta(days=1)
    con = sm.simular(Fijo(), liga, "2030-31", corte, n_sim=200, sanciones={},
                     reglas=Reglas("2030-31", descensos=1, spareggio=True))
    sin = sm.simular(Fijo(), liga, "2030-31", corte, n_sim=200, sanciones={},
                     reglas=Reglas("2030-31", descensos=1))
    assert (con.puesto[:, con.equipos.index("E0")] == 1).all()
    assert (sin.puesto[:, sin.equipos.index("E1")] == 1).all()
    # E2 y E3 empatan a puntos en el límite del descenso: con desempate se reparte.
    assert 0.3 < np.mean(con.puesto[:, con.equipos.index("E3")] == 4) < 0.7


# ------------------------------------------------------------------ con datos

def test_temporada_terminada_da_uno_a_lo_que_paso(df):
    corte = pd.Timestamp("2025-07-01")
    sim = sm.simular(None, df, "2024-25", corte, n_sim=20)
    p = sim.probabilidades().set_index("equipo")
    real = sm.resultado_real(df, "2024-25").set_index("equipo")
    assert real.loc[real.puesto == 1].index[0] == "SSC Napoli"
    assert p.loc["SSC Napoli", "p_titulo"] == 1 and p.p_titulo.sum() == 1
    assert set(p[p.p_descenso == 1].index) == set(real[real.p_descenso == 1].index)
    assert set(p[p.p_champions == 1].index) == set(real[real.p_champions == 1].index)
    # Cada equipo queda en su puesto real en todas las simulaciones.
    for e, puesto in real.puesto.items():
        assert (sim.puesto[:, sim.equipos.index(e)] == puesto).all()
    assert (p.puntos_p05 == p.puntos_actuales).all() and (p.partidos_jugados == 38).all()


def test_con_partidos_pendientes_las_probabilidades_suman_lo_que_deben(df):
    corte = df[(df.temporada == "2025-26") & (df.jornada == 20)].fecha.min()
    m = sm.ajustar(df, corte, lambda: Falso(ventana=1095))
    sim = sm.simular(m, df, "2025-26", corte, n_sim=300)
    p = sim.probabilidades()
    assert p.p_titulo.sum() == pytest.approx(1)
    assert p.p_champions.sum() == pytest.approx(4)
    assert p.p_descenso.sum() == pytest.approx(3)
    assert (p.puntos_p05 >= p.puntos_actuales).all()
    assert (p.puntos_p95 <= p.puntos_actuales + 3 * (38 - p.partidos_jugados)).all()
    pu = sim.puestos()
    assert np.allclose(pu.groupby("equipo").probabilidad.sum(), 1)
    assert np.allclose(pu.groupby("puesto").probabilidad.sum(), 1)
    # La misma semilla da lo mismo.
    otra = sm.simular(m, df, "2025-26", corte, n_sim=300)
    assert (otra.puesto == sim.puesto).all()


def test_fuerzas_coinciden_con_log_medias_del_modelo(df):
    corte = pd.Timestamp("2025-08-23")
    m = sm.ajustar(df, corte, lambda: Falso(ventana=1095))
    est = sm.estado(df, "2025-26", corte)
    f = sm.fuerzas(m, est.equipos, "2025-26")
    idx = {e: i for i, e in enumerate(est.equipos)}
    p = est.pendientes.iloc[:30]
    h, a = p.local.map(idx).to_numpy(), p.visitante.map(idx).to_numpy()
    d = np.arange(f.sorteos)[:, None]
    ll, lm = f.log_medias(d, h[None, :], a[None, :])
    ll2, lm2 = m.log_medias(p)
    assert np.allclose(ll, ll2) and np.allclose(lm, lm2)


def test_sanciones_conocidas_en_el_corte():
    assert sm.sanciones_conocidas("2018-19", pd.Timestamp("2018-12-01")) == {"Chievo Verona": 3}
    assert sm.sanciones_conocidas("2014-15", pd.Timestamp("2014-12-05")) == {}
    assert sm.sanciones_conocidas("2014-15", pd.Timestamp("2015-06-01")) == {"Parma Calcio 1913": 7}
    assert sm.sanciones_conocidas("2022-23", pd.Timestamp("2022-11-08")) == {}
    assert sm.sanciones_conocidas("2025-26", pd.Timestamp("2025-11-01")) == {}


def test_sancion_conocida_resta_puntos(df):
    corte = pd.Timestamp("2018-12-01")
    sim = sm.simular(sm.ajustar(df, corte, lambda: Falso(ventana=1095)), df, "2018-19", corte, n_sim=10)
    sin = sm.simular(sm.ajustar(df, corte, lambda: Falso(ventana=1095)), df, "2018-19", corte,
                     n_sim=10, sanciones={})
    i = sim.equipos.index("Chievo Verona")
    assert sim.puntos_actuales[i] == sin.puntos_actuales[i] - 3


def test_cortes_por_jornada(df):
    cortes = sm.cortes_por_jornada(df, "2026-27")
    assert [j for j, _ in cortes] == [0, 1, 2, 3, 4]
    assert cortes[0][1] == pd.Timestamp("2026-08-22")
    assert len(sm.cortes_por_jornada(df, "2025-26")) == 38


def test_evolucion_y_guardar(df, tmp_path):
    cortes = sm.cortes_por_jornada(df, "2025-26")[-2:]
    evo, diag = sm.evolucion(df, "2025-26", lambda: Falso(ventana=1095), n_sim=50, cortes=cortes,
                             registro=lambda *_: None)
    assert list(evo.columns) == sm.COLUMNAS_EVOLUCION
    assert sorted(evo.jornada.unique()) == [36, 37, 38]
    final = evo[evo.jornada == 38]
    assert final.p_titulo.sum() == 1 and final.p_descenso.sum() == 3
    for _, g in evo.groupby("jornada"):
        assert len(g) == 20 and g.p_titulo.sum() == pytest.approx(1)
    ruta = tmp_path / "evolucion.csv"
    otra = evo.assign(temporada="2026-27")
    sm.guardar_evolucion(otra, ruta)
    sm.guardar_evolucion(evo, ruta)
    sm.guardar_evolucion(evo, ruta)     # reemplaza, no duplica
    leido = pd.read_csv(ruta)
    assert len(leido) == 2 * len(evo) and list(leido.columns) == sm.COLUMNAS_EVOLUCION


def test_calibracion_por_evento():
    pares = pd.DataFrame({"p_titulo": [0.0, 0.0, 0.95, 0.05], "titulo": [0, 0, 1, 0],
                          "p_champions": [0.5, 0.5, 0.5, 0.5], "champions": [1, 0, 1, 0],
                          "p_descenso": [0.1, 0.1, 0.9, 0.9], "descenso": [0, 0, 1, 1]})
    cal = sm.calibracion_por_evento(pares)
    assert set(cal.evento) == set(sm.EVENTOS)
    assert list(cal.columns) == ["probabilidad_pronosticada", "frecuencia_observada", "n", "evento"]
    ch = cal[cal.evento == "champions"].iloc[0]
    assert (ch.probabilidad_pronosticada, ch.frecuencia_observada, ch.n) == (0.5, 0.5, 4)
    assert cal.groupby("evento").n.sum().eq(4).all()
    pares["temporada"] = "2030-31"
    res = sm.resumen_retrospectiva(pares).set_index("evento")
    # Descenso: ocurrió a los dos con 0,9, que son los dos más probables.
    assert res.loc["descenso", "ocurridos"] == 2
    assert res.loc["descenso", "aciertos_entre_los_mas_probables"] == 2
    assert res.loc["titulo", "aciertos_entre_los_mas_probables"] == 1
    assert res.loc["descenso", "brier"] == pytest.approx(0.01)


def test_cobertura_de_puntos():
    pares = pd.DataFrame({"puntos_p05": [10, 10, 10], "puntos_p95": [20, 20, 20],
                          "puntos_reales": [9, 15, 20]})
    c = sm.cobertura_de_puntos(pares).iloc[0]
    assert (c.dentro, c.por_debajo, c.por_encima) == (2, 1, 0)


def test_pronostico_no_se_repite(df, tmp_path):
    (tmp_path / "meta.json").write_text("{}")
    with pytest.raises(SystemExit):
        sm.pronostico(df, carpeta=tmp_path)


def test_commit_de_datos_es_el_fijado():
    if not RAIZ.exists():
        pytest.skip("faltan los datos")
    fijado = (Path(__file__).resolve().parent.parent / "herramientas" / "bajar_datos.sh").read_text()
    assert sm.commit_de_datos() in fijado


# ------------------------------------------------------------------ corte nuevo

@pytest.fixture(scope="module")
def df_adicional():
    if not RAIZ.exists():
        pytest.skip("faltan los datos")
    from simulador.datos import como_dataframe, leer_todo
    return como_dataframe(leer_todo(RAIZ, adicional=True))


def _registrado() -> dict:
    return {n: (sm.RESULTADOS / n).read_bytes()
            for n in ("probabilidades.csv", "puestos.csv", "meta.json", "evolucion.csv")}


def test_corte_nuevo_escribe_aparte_y_dice_lo_que_falta(df_adicional, tmp_path, monkeypatch):
    monkeypatch.setattr(sm, "codigo_sin_cambios", lambda: True)
    monkeypatch.setattr(sm, "_git", lambda *a: "" if a[0] == "status" else "abc123")
    antes = _registrado()
    fuente = {"pagina": "Serie A 2026-2027", "revision": 1, "licencia": "CC BY-SA 4.0"}
    carpeta = sm.corte_nuevo(df_adicional, crear=lambda: Falso(ventana=1095), n_sim=50,
                             carpeta=tmp_path / "corte", fuente=fuente, registro=lambda *_: None)
    assert _registrado() == antes
    assert sorted(p.name for p in carpeta.iterdir()) == ["meta.json", "probabilidades.csv", "puestos.csv"]
    meta = json.loads((carpeta / "meta.json").read_text())
    temp = df_adicional[df_adicional.temporada == "2026-27"]
    assert meta["partidos_jugados"] == int(temp.jugado.sum()) > 50
    assert meta["partidos_jugados"] + meta["partidos_pendientes"] == 380
    assert meta["fecha_de_corte"] == temp[temp.jugado].fecha.max().date().isoformat()
    assert meta["commit_previo"] == meta["commit_del_codigo"] == "abc123"
    assert meta["fuente_adicional"]["revision"] == 1
    assert meta["hiperparametros"] == sm.hiperparametros() and meta["semilla"] == sm.SEMILLA
    # Lo que falta de las jornadas empezadas es lo que no llega a 10 partidos por jornada.
    por_jornada = temp[temp.jugado].groupby("jornada").size()
    assert len(meta["partidos_sin_marcador"]) == int((10 - por_jornada).sum())
    assert all(f["jornada"] <= meta["ultima_jornada_empezada"] for f in meta["partidos_sin_marcador"])
    prob = pd.read_csv(carpeta / "probabilidades.csv")
    assert len(prob) == 20 and prob.p_titulo.sum() == pytest.approx(1)
    assert prob.p_champions.sum() == pytest.approx(4) and prob.p_descenso.sum() == pytest.approx(3)
    assert prob.partidos_jugados.sum() == 2 * meta["partidos_jugados"]
    assert (prob.puntos_p05 >= prob.puntos_actuales).all()


def test_corte_nuevo_no_se_repite_ni_corre_con_cambios(df_adicional, tmp_path, monkeypatch):
    monkeypatch.setattr(sm, "_git", lambda *a: "" if a[0] == "status" else "abc123")
    monkeypatch.setattr(sm, "codigo_sin_cambios", lambda: False)
    with pytest.raises(SystemExit, match="commit"):
        sm.corte_nuevo(df_adicional, crear=lambda: Falso(ventana=1095), carpeta=tmp_path, fuente={})
    monkeypatch.setattr(sm, "codigo_sin_cambios", lambda: True)
    (tmp_path / "meta.json").write_text("{}")
    with pytest.raises(SystemExit, match="No se repite"):
        sm.corte_nuevo(df_adicional, crear=lambda: Falso(ventana=1095), carpeta=tmp_path, fuente={})


def test_el_pronostico_registrado_sigue_en_su_corte(df):
    """Sin la fuente adicional, 2026/27 sigue con los 50 partidos del corte registrado."""
    from simulador.validacion import cargar
    temp = cargar()
    temp = temp[temp.temporada == "2026-27"]
    assert int(temp.jugado.sum()) == 50 and temp[temp.jugado].fecha.max() == pd.Timestamp("2026-09-20")
    meta = json.loads((sm.RESULTADOS / "meta.json").read_text())
    assert (meta["partidos_jugados"], meta["fecha_de_corte"]) == (50, "2026-09-20")
    assert meta["commit_previo"].startswith("6562028")
