"""Lector del tracking y los eventos de SkillCorner Open Data.

Datos: SkillCorner Open Data (https://github.com/SkillCorner/opendata), licencia MIT,
20 partidos de la A-League australiana 2024/25 con tracking a 10 cuadros por segundo
obtenido de la transmisión de TV. Se bajan con herramientas/bajar_tracking.sh.

Cada partido trae cuatro archivos:

    {id}_match.json                     metadatos, plantillas, lados por periodo
    {id}_tracking_extrapolated.jsonl    un cuadro por línea
    {id}_dynamic_events.csv             eventos dinámicos de SkillCorner
    {id}_phases_of_play.csv             fases de juego de SkillCorner

Coordenadas en metros con el origen en el centro de la cancha. El eje x va a lo largo
y el eje y a lo ancho. Cada posición de jugador trae `is_detected`: verdadero si el
jugador se vio en la imagen y falso si la posición es una extrapolación del proveedor.

El lector guarda las posiciones en formato ancho, un arreglo (cuadros, jugadores, 2),
porque así las velocidades y el control del campo se calculan sin bucles por jugador.

Uso:
    python -m tracking.datos ID_PARTIDO
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ_DATOS = Path(__file__).resolve().parent.parent / "datos" / "skillcorner_opendata"
FPS = 10  # cuadros por segundo del tracking de SkillCorner
LOCAL, VISITANTE = "local", "visitante"
_GRUPO = {"home team": LOCAL, "away team": VISITANTE}


def ids_partidos(raiz: Path = RAIZ_DATOS) -> list[int]:
    """Partidos con los cuatro archivos presentes, en orden."""
    ids = []
    for d in sorted((Path(raiz) / "matches").iterdir()):
        if d.is_dir() and (d / f"{d.name}_tracking_extrapolated.jsonl").exists():
            ids.append(int(d.name))
    return ids


def _ruta(match_id: int, sufijo: str, raiz: Path) -> Path:
    return Path(raiz) / "matches" / str(match_id) / f"{match_id}_{sufijo}"


def leer_metadatos(match_id: int, raiz: Path = RAIZ_DATOS) -> dict:
    with open(_ruta(match_id, "match.json", raiz)) as f:
        return json.load(f)


def tabla_jugadores(meta: dict) -> pd.DataFrame:
    """Una fila por jugador de la planilla, con su equipo y su rol en el partido."""
    local = meta["home_team"]["id"]
    filas = []
    for p in meta["players"]:
        rol = p.get("player_role") or {}
        tiempo = (p.get("playing_time") or {}).get("total") or {}
        filas.append({
            "player_id": int(p["id"]),
            "team_id": int(p["team_id"]),
            "equipo": LOCAL if p["team_id"] == local else VISITANTE,
            "numero": p.get("number"),
            "rol": rol.get("name"),
            "grupo_posicion": rol.get("position_group"),
            "es_portero": rol.get("name") == "Goalkeeper",
            "minutos": tiempo.get("minutes_played"),
        })
    return pd.DataFrame(filas)


@dataclass
class Partido:
    """Un partido leído. Las filas de `cuadros` y el primer eje de `xy` coinciden.

    En `cuadros`, `periodo` vale 0 en los cuadros fuera de los dos tiempos.
    """
    match_id: int
    meta: dict
    jugadores: pd.DataFrame      # una fila por columna de xy, en el mismo orden
    cuadros: pd.DataFrame        # una fila por cuadro del archivo
    xy: np.ndarray               # (cuadros, jugadores, 2) float32, NaN si no hay posición
    detectado: np.ndarray        # (cuadros, jugadores) bool
    eventos: pd.DataFrame = field(default_factory=pd.DataFrame)
    fases: pd.DataFrame = field(default_factory=pd.DataFrame)

    @property
    def presente(self) -> np.ndarray:
        """(cuadros, jugadores) bool: el cuadro trae una posición de ese jugador."""
        return ~np.isnan(self.xy[..., 0])

    @property
    def largo(self) -> float:
        return float(self.meta["pitch_length"])

    @property
    def ancho(self) -> float:
        return float(self.meta["pitch_width"])

    def sentido_local(self, periodo: int) -> int:
        """+1 si el local ataca hacia x positivo en ese periodo, -1 si ataca hacia x negativo."""
        lado = self.meta["home_team_side"][periodo - 1]
        return {"left_to_right": 1, "right_to_left": -1}[lado]

    def sentido_ataque(self) -> np.ndarray:
        """(cuadros, jugadores) con +1 o -1: hacia dónde ataca el equipo de cada jugador.

        Vale 0 en los cuadros sin periodo.
        """
        per = self.cuadros["periodo"].to_numpy()
        s_local = np.zeros(len(per), dtype=np.int8)
        for k in (1, 2):
            s_local[per == k] = self.sentido_local(k)
        es_local = (self.jugadores["equipo"] == LOCAL).to_numpy()
        return np.where(es_local[None, :], s_local[:, None], -s_local[:, None]).astype(np.int8)

    def indice(self, player_id: int) -> int:
        """Columna de xy que corresponde a un player_id."""
        return self._indices[int(player_id)]

    def __post_init__(self):
        self._indices = {int(pid): i for i, pid in enumerate(self.jugadores["player_id"])}


def leer_tracking(ruta: Path, ids_validos: set[int] | None = None):
    """Lee el JSONL de tracking.

    Devuelve (cuadros, ids, xy, detectado). `ids` son los player_id en el orden de las
    columnas, en orden de primera aparición. Si `ids_validos` se da, un player_id que no
    esté en la planilla es un error.
    """
    frames, periodos, bola, pos_grupo, pos_jugador, n_jug = [], [], [], [], [], []
    filas = []  # (i_cuadro, player_id, x, y, detectado)
    with open(ruta) as f:
        for i, linea in enumerate(f):
            r = json.loads(linea)
            frames.append(r["frame"])
            periodos.append(r["period"])
            b = r["ball_data"]
            bola.append((b["x"], b["y"], b["z"], b["is_detected"]))
            pos_grupo.append(_GRUPO.get(r["possession"]["group"]))
            pos_jugador.append(r["possession"]["player_id"])
            n_jug.append(len(r["player_data"]))
            for p in r["player_data"]:
                filas.append((i, p["player_id"], p["x"], p["y"], p["is_detected"]))

    ids: list[int] = []
    columna: dict[int, int] = {}
    for _, pid, *_ in filas:
        if pid not in columna:
            if ids_validos is not None and pid not in ids_validos:
                raise ValueError(f"player_id {pid} del tracking no está en la planilla")
            columna[pid] = len(ids)
            ids.append(pid)

    n = len(frames)
    xy = np.full((n, len(ids), 2), np.nan, dtype=np.float32)
    det = np.zeros((n, len(ids)), dtype=bool)
    if filas:
        i_c = np.fromiter((f[0] for f in filas), dtype=np.int64, count=len(filas))
        i_j = np.fromiter((columna[f[1]] for f in filas), dtype=np.int64, count=len(filas))
        xy[i_c, i_j, 0] = np.fromiter((f[2] for f in filas), dtype=np.float64, count=len(filas))
        xy[i_c, i_j, 1] = np.fromiter((f[3] for f in filas), dtype=np.float64, count=len(filas))
        det[i_c, i_j] = np.fromiter((bool(f[4]) for f in filas), dtype=bool, count=len(filas))

    bola = np.array(bola, dtype=object)
    cuadros = pd.DataFrame({
        "frame": np.asarray(frames, dtype=np.int64),
        "periodo": np.array([0 if x is None else x for x in periodos], dtype=np.int8),
        "balon_x": pd.to_numeric(bola[:, 0], errors="coerce").astype(float),
        "balon_y": pd.to_numeric(bola[:, 1], errors="coerce").astype(float),
        "balon_z": pd.to_numeric(bola[:, 2], errors="coerce").astype(float),
        "balon_detectado": pd.array(bola[:, 3], dtype="boolean"),
        "posesion_equipo": pd.array(pos_grupo, dtype="string"),
        "posesion_jugador": pd.array(pos_jugador, dtype="Int64"),
        "n_jugadores": np.asarray(n_jug, dtype=np.int16),
    })
    return cuadros, ids, xy, det


def leer_eventos(match_id: int, raiz: Path = RAIZ_DATOS) -> pd.DataFrame:
    return pd.read_csv(_ruta(match_id, "dynamic_events.csv", raiz), low_memory=False)


def leer_fases(match_id: int, raiz: Path = RAIZ_DATOS) -> pd.DataFrame:
    return pd.read_csv(_ruta(match_id, "phases_of_play.csv", raiz), low_memory=False)


def cargar_partido(match_id: int, raiz: Path = RAIZ_DATOS, eventos: bool = True) -> Partido:
    """Lee los cuatro archivos de un partido.

    Las columnas de `xy` son los jugadores que aparecen en el tracking, en el orden de
    la planilla de match.json. Los suplentes que no jugaron no tienen columna.
    """
    meta = leer_metadatos(match_id, raiz)
    plantilla = tabla_jugadores(meta)
    cuadros, ids, xy, det = leer_tracking(
        _ruta(match_id, "tracking_extrapolated.jsonl", raiz), set(plantilla["player_id"]))
    frames = cuadros["frame"].to_numpy()
    if not np.array_equal(frames, np.arange(len(frames))):
        raise ValueError(f"{match_id}: los cuadros no van de 0 en 0 de uno en uno")

    orden = [pid for pid in plantilla["player_id"] if pid in set(ids)]
    col = [ids.index(pid) for pid in orden]
    jugadores = plantilla.set_index("player_id").loc[orden].reset_index()
    per = cuadros["periodo"].to_numpy()
    inicio = {p["period"]: p["start_frame"] for p in meta["match_periods"]}
    t = np.full(len(cuadros), np.nan)
    for k, f0 in inicio.items():
        t[per == k] = (frames[per == k] - f0) / FPS
    cuadros["t"] = t  # segundos desde el inicio del periodo

    p = Partido(match_id, meta, jugadores, cuadros, xy[:, col], det[:, col])
    if eventos:
        p.eventos = leer_eventos(match_id, raiz)
        p.fases = leer_fases(match_id, raiz)
    return p


def en_juego(p: Partido) -> np.ndarray:
    """(cuadros,) bool: cuadros con periodo y con posiciones de jugadores.

    Los cuadros sin jugadores son, sobre todo, repeticiones y planos donde la transmisión
    no muestra la cancha. No entran en ninguna fracción de detección.
    """
    return (p.cuadros["periodo"].to_numpy() > 0) & (p.cuadros["n_jugadores"].to_numpy() > 0)


def deteccion_por_cuadro(p: Partido) -> pd.DataFrame:
    """Cuántos jugadores hay y cuántos están detectados en cada cuadro, por equipo."""
    pres, det = p.presente, p.detectado & p.presente
    es_local = (p.jugadores["equipo"] == LOCAL).to_numpy()
    return pd.DataFrame({
        "frame": p.cuadros["frame"].to_numpy(),
        "en_juego": en_juego(p),
        "n_presentes": pres.sum(1),
        "n_detectados": det.sum(1),
        "n_detectados_local": det[:, es_local].sum(1),
        "n_detectados_visitante": det[:, ~es_local].sum(1),
        "balon_detectado": p.cuadros["balon_detectado"].to_numpy(dtype=bool, na_value=False),
    })


def fase_por_cuadro(p: Partido) -> pd.DataFrame:
    """Fase de juego de SkillCorner en cada cuadro, para el equipo con y sin balón.

    Cada fase cubre de frame_start a frame_end, ambos incluidos. Dos fases seguidas
    comparten el cuadro del extremo, y ese cuadro queda en la fase que empieza. Los
    cuadros fuera de toda fase quedan vacíos (NaN).
    """
    n = len(p.cuadros)
    con, sin, eq = (np.full(n, None, dtype=object) for _ in range(3))
    local = p.meta["home_team"]["id"]
    for r in p.fases.itertuples(index=False):
        a, b = int(r.frame_start), min(int(r.frame_end) + 1, n)
        con[a:b] = r.team_in_possession_phase_type
        sin[a:b] = r.team_out_of_possession_phase_type
        eq[a:b] = LOCAL if r.team_in_possession_id == local else VISITANTE
    return pd.DataFrame({"frame": p.cuadros["frame"].to_numpy(), "fase_con_balon": con,
                         "fase_sin_balon": sin, "equipo_con_balon": eq})


def eventos_con_deteccion(p: Partido, columna_cuadro: str = "frame_start") -> pd.DataFrame:
    """Une cada evento con el cuadro de tracking indicado y su estado de detección.

    Agrega el número de jugadores detectados en ese cuadro, si el balón estaba
    detectado, y si el jugador del evento y el poseedor estaban detectados.
    """
    ev = p.eventos.copy()
    f = ev[columna_cuadro].to_numpy(dtype=np.int64)
    dentro = (f >= 0) & (f < len(p.cuadros))
    fc = np.where(dentro, f, 0)
    por_cuadro = deteccion_por_cuadro(p)
    ev["n_detectados_cuadro"] = np.where(dentro, por_cuadro["n_detectados"].to_numpy()[fc], -1)
    ev["n_presentes_cuadro"] = np.where(dentro, por_cuadro["n_presentes"].to_numpy()[fc], -1)
    ev["balon_detectado_cuadro"] = dentro & por_cuadro["balon_detectado"].to_numpy()[fc]
    det = p.detectado & p.presente
    for col, nuevo in (("player_id", "jugador_detectado_cuadro"),
                       ("player_in_possession_id", "poseedor_detectado_cuadro")):
        ids = ev[col].to_numpy(dtype=float, na_value=np.nan)
        j = np.array([p._indices.get(int(x), -1) if np.isfinite(x) else -1 for x in ids])
        ok = dentro & (j >= 0)
        ev[nuevo] = pd.array(np.where(ok, det[fc, np.maximum(j, 0)], False), dtype="boolean")
        ev.loc[~ok, nuevo] = pd.NA
    return ev


def main(argv: list[str]) -> None:
    match_id = int(argv[1])
    p = cargar_partido(match_id)
    dc = deteccion_por_cuadro(p)
    j = dc[dc["en_juego"]]
    print(f"{match_id}: {len(p.cuadros)} cuadros, {int(dc['en_juego'].sum())} en juego, "
          f"{p.xy.shape[1]} jugadores con posición")
    print(f"posiciones detectadas en juego: {j['n_detectados'].sum() / j['n_presentes'].sum():.3f}")
    print(f"eventos: {len(p.eventos)}, fases: {len(p.fases)}")


if __name__ == "__main__":
    main(sys.argv)
