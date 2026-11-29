"""Pruebas del lector de tracking y del conteo de detección.

Las pruebas con un partido sintético corren siempre. Las que leen SkillCorner Open Data
se saltan si falta datos/skillcorner_opendata (se baja con herramientas/bajar_tracking.sh).
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tracking import datos, deteccion
from tracking.datos import (cargar_partido, deteccion_por_cuadro, en_juego,
                            eventos_con_deteccion, fase_por_cuadro, ids_partidos)

RAIZ = Path(__file__).resolve().parent.parent / "datos" / "skillcorner_opendata"
HAY_DATOS = (RAIZ / "matches").exists()
con_datos = pytest.mark.skipif(not HAY_DATOS, reason="faltan los datos de SkillCorner: "
                               "herramientas/bajar_tracking.sh")


# --- Partido sintético -------------------------------------------------------------

def _escribir_sintetico(raiz: Path) -> int:
    """Un partido de 6 cuadros: dos sin periodo, cuatro en juego, uno de ellos sin jugadores."""
    mid = 99
    d = raiz / "matches" / str(mid)
    d.mkdir(parents=True)
    meta = {
        "id": mid, "pitch_length": 105, "pitch_width": 68,
        "home_team": {"id": 1}, "away_team": {"id": 2},
        "home_team_side": ["left_to_right", "right_to_left"],
        "match_periods": [{"period": 1, "start_frame": 2}, {"period": 2, "start_frame": 100}],
        "players": [
            {"id": 10, "team_id": 1, "number": 1, "player_role": {"name": "Goalkeeper",
             "position_group": "Other"}, "playing_time": {"total": {"minutes_played": 90}}},
            {"id": 11, "team_id": 1, "number": 9, "player_role": {"name": "Center Forward",
             "position_group": "Center Forward"}, "playing_time": {"total": {"minutes_played": 90}}},
            {"id": 20, "team_id": 2, "number": 4, "player_role": {"name": "Center Back",
             "position_group": "Central Defender"}, "playing_time": {"total": {"minutes_played": 90}}},
            {"id": 21, "team_id": 2, "number": 14, "player_role": {"name": "Substitute",
             "position_group": "Other"}, "playing_time": None},
        ],
    }
    (d / f"{mid}_match.json").write_text(json.dumps(meta))

    def cuadro(f, periodo, jugadores, balon=(0.0, 0.0, 0.1, True), grupo="home team"):
        return {"frame": f, "timestamp": None, "period": periodo,
                "ball_data": dict(zip(("x", "y", "z", "is_detected"), balon)),
                "possession": {"player_id": None, "group": grupo},
                "player_data": [{"x": x, "y": y, "player_id": pid, "is_detected": det}
                                for pid, x, y, det in jugadores]}

    vacio = (None, None, None, None)
    filas = [
        cuadro(0, None, [], vacio, None),
        cuadro(1, None, [], vacio, None),
        cuadro(2, 1, [(10, -50.0, 0.0, False), (11, 1.0, 0.0, True), (20, 2.0, 1.0, True)]),
        cuadro(3, 1, [(10, -50.0, 0.0, False), (11, 1.5, 0.0, True), (20, 2.5, 1.0, False)]),
        cuadro(4, 1, [], vacio, None),
        cuadro(5, 1, [(10, -50.0, 0.0, True), (11, 2.0, 0.0, True), (20, 3.0, 1.0, False)],
               (20.0, 0.0, 0.1, False), "away team"),
    ]
    with open(d / f"{mid}_tracking_extrapolated.jsonl", "w") as f:
        for r in filas:
            f.write(json.dumps(r) + "\n")
    pd.DataFrame({"event_id": ["a", "b"], "frame_start": [2, 5], "frame_end": [3, 5],
                  "player_id": [20, 11], "player_in_possession_id": [11, np.nan]}
                 ).to_csv(d / f"{mid}_dynamic_events.csv", index=False)
    pd.DataFrame({"frame_start": [2, 4], "frame_end": [4, 5], "team_in_possession_id": [1, 2],
                  "team_in_possession_phase_type": ["build_up", "create"],
                  "team_out_of_possession_phase_type": ["high_block", "medium_block"]}
                 ).to_csv(d / f"{mid}_phases_of_play.csv", index=False)
    return mid


@pytest.fixture
def sintetico(tmp_path):
    mid = _escribir_sintetico(tmp_path)
    return cargar_partido(mid, tmp_path)


def test_sintetico_forma_y_orden(sintetico):
    p = sintetico
    assert p.xy.shape == (6, 3, 2)  # el suplente que no jugó no tiene columna
    assert list(p.jugadores["player_id"]) == [10, 11, 20]
    assert p.indice(20) == 2
    assert np.isnan(p.xy[0]).all() and np.isnan(p.xy[4]).all()
    assert p.xy[3, 1].tolist() == [1.5, 0.0]
    assert p.detectado[3].tolist() == [False, True, False]
    assert list(p.cuadros["periodo"]) == [0, 0, 1, 1, 1, 1]
    assert p.cuadros["t"].tolist()[2:] == [0.0, 0.1, 0.2, 0.3]


def test_sintetico_en_juego_y_detectados(sintetico):
    assert en_juego(sintetico).tolist() == [False, False, True, True, False, True]
    dc = deteccion_por_cuadro(sintetico)
    assert dc["n_detectados"].tolist() == [0, 0, 2, 1, 0, 2]
    assert dc["n_detectados_local"].tolist() == [0, 0, 1, 1, 0, 2]


def test_sintetico_sentido(sintetico):
    assert sintetico.sentido_local(1) == 1 and sintetico.sentido_local(2) == -1
    s = sintetico.sentido_ataque()
    assert s[2].tolist() == [1, 1, -1] and s[0].tolist() == [0, 0, 0]


def test_sintetico_fases(sintetico):
    f = fase_por_cuadro(sintetico)
    assert f["fase_con_balon"].isna().tolist() == [True, True, False, False, False, False]
    assert f["fase_con_balon"].tolist()[2:] == ["build_up", "build_up", "create", "create"]
    assert f["equipo_con_balon"].tolist()[2:] == ["local", "local", "visitante", "visitante"]


def test_sintetico_eventos(sintetico):
    ev = eventos_con_deteccion(sintetico)
    assert ev["n_detectados_cuadro"].tolist() == [2, 2]
    assert ev["jugador_detectado_cuadro"].tolist() == [True, True]
    assert ev["poseedor_detectado_cuadro"].iloc[0] == True  # noqa: E712
    assert pd.isna(ev["poseedor_detectado_cuadro"].iloc[1])
    assert ev["balon_detectado_cuadro"].tolist() == [True, False]


def test_sintetico_jugador_fuera_de_planilla(tmp_path):
    mid = _escribir_sintetico(tmp_path)
    ruta = tmp_path / "matches" / str(mid) / f"{mid}_tracking_extrapolated.jsonl"
    with pytest.raises(ValueError, match="no está en la planilla"):
        datos.leer_tracking(ruta, {10, 11})


def test_sintetico_conteos(sintetico):
    c = deteccion.conteos(sintetico).set_index(["dimension", "categoria"])
    # 9 posiciones en juego (3 cuadros x 3 jugadores), 5 detectadas.
    assert tuple(c.loc[("total", "todas"), ["n_posiciones", "n_detectadas"]]) == (9, 5)
    assert tuple(c.loc[("rol", "Portero"), ["n_posiciones", "n_detectadas"]]) == (3, 1)
    # Delantero en (1,0),(1.5,0),(2,0): a 1, 1.5 y 18 m del balón. Defensor a 2.2, 2.7 y 17 m.
    assert tuple(c.loc[("distancia_balon", "0-3"), ["n_posiciones", "n_detectadas"]]) == (4, 3)
    assert tuple(c.loc[("distancia_balon", "15-20"), ["n_posiciones", "n_detectadas"]]) == (2, 1)
    # El más cercano es el delantero en los cuadros 2 y 3 y el defensor extrapolado en el 5.
    assert tuple(c.loc[("rango_cercania", "1"), ["n_posiciones", "n_detectadas"]]) == (3, 2)
    assert tuple(c.loc[("posesion", "con_balon"), ["n_posiciones", "n_detectadas"]]) == (5, 2)
    assert tuple(c.loc[("fase", "sin:high_block"), ["n_posiciones", "n_detectadas"]]) == (2, 1)
    assert ("muestra", "1_de_100") not in c.index


def test_celda_recorta_bordes():
    assert deteccion._celda(np.array([-60.0, -52.5, 0.0, 52.5, 60.0]),
                            deteccion.BORDES_X).tolist() == [0, 0, 10, 20, 20]


# --- Datos reales ------------------------------------------------------------------

@con_datos
def test_veinte_partidos():
    assert len(ids_partidos(RAIZ)) == 20


@con_datos
def test_partido_real():
    mid = ids_partidos(RAIZ)[0]
    p = cargar_partido(mid, RAIZ)
    juego = en_juego(p)
    # En cada cuadro en juego hay 22 jugadores con posición.
    assert (p.presente[juego].sum(1) == 22).all()
    assert not p.presente[~juego].any()
    # Los porteros defienden el arco contrario al sentido de ataque de su equipo.
    s = p.sentido_ataque()
    for i in np.flatnonzero(p.jugadores["es_portero"]):
        for k in (1, 2):
            m = (p.cuadros["periodo"] == k).to_numpy() & p.presente[:, i]
            if m.sum() > 100:
                assert np.sign(np.nanmedian(p.xy[m, i, 0])) == -s[m, i][0]
    # Los jugadores de los eventos están en la planilla del tracking o en la del partido.
    ids_eventos = set(p.eventos["player_id"].dropna().astype(int))
    planilla = {int(x["id"]) for x in p.meta["players"]}
    assert ids_eventos <= planilla
