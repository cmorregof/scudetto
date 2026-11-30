"""Sondeo 4 · Bandas de puntos acumulados fijadas antes de la temporada.

Para cada temporada, el modelo de Dixon y Coles del repositorio se ajusta solo con los
partidos de temporadas anteriores, jugados antes del primer partido de la temporada. La
temporada se simula muchas veces con su calendario real. De ahí sale, por equipo y
jornada, la distribución de puntos acumulados y una banda central.

La incertidumbre de los parámetros entra con un bootstrap bayesiano: cada réplica vuelve
a ajustar el modelo con pesos exponenciales de media 1 sobre los partidos de la historia.

Uso:
    python sondeos/umbrales/bandas.py            # escribe bandas/bandas.csv y cache/
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(RAIZ))

from simulador.datos import como_dataframe, leer_todo  # noqa: E402
from simulador.dixon_coles import DixonColes  # noqa: E402

DATOS = RAIZ / "datos" / "openfootball_italy"
HIPERPARAMETROS = RAIZ / "resultados" / "validacion" / "hiperparametros.json"
CACHE = AQUI / "cache"
BANDAS = AQUI / "bandas" / "bandas.csv"

SEMILLA = 20261129
N_REPLICAS = 500           # ajustes del bootstrap bayesiano por temporada
SIMS_POR_REPLICA = 20      # temporadas simuladas con cada ajuste
N_SIMULACIONES = N_REPLICAS * SIMS_POR_REPLICA
TEMPORADAS_DE_PRUEBA = [f"{a}-{str(a + 1)[2:]}" for a in range(2016, 2026)]
BANDA_PRINCIPAL = (0.05, 0.95)
BANDA_ALTERNATIVA = (0.025, 0.975)
JORNADAS = 38


def cargar(adicional: bool = False) -> pd.DataFrame:
    return como_dataframe(leer_todo(DATOS, adicional=adicional))


def hiperparametros() -> dict:
    return json.loads(HIPERPARAMETROS.read_text())["dixon_coles"]


def historia_previa(df: pd.DataFrame, temporada: str) -> tuple[pd.DataFrame, pd.Timestamp]:
    """Partidos jugados de temporadas anteriores a `temporada` y la fecha de su primer
    partido. Falla si algún partido de la historia no es anterior a esa fecha."""
    inicio = df[df.temporada == temporada].fecha.min()
    historia = df[(df.temporada < temporada) & df.jugado]
    if not (historia.fecha < inicio).all():
        raise ValueError(f"hay partidos de la historia que no son anteriores a {inicio}")
    return historia, inicio


def calendario(df: pd.DataFrame, temporada: str) -> tuple[list, pd.DataFrame]:
    cal = df[df.temporada == temporada].sort_values(["jornada", "fecha", "local"])
    equipos = sorted(set(cal.local) | set(cal.visitante))
    return equipos, cal


def acumular(equipos: list, cal: pd.DataFrame, puntos_local: np.ndarray,
             puntos_visitante: np.ndarray) -> np.ndarray:
    """Puntos acumulados por jornada del calendario. `puntos_local` y `puntos_visitante`
    son (n, partidos). Devuelve (n, equipos, 38). Un partido cuenta en su jornada del
    calendario, se haya jugado cuando se haya jugado."""
    idx = {e: i for i, e in enumerate(equipos)}
    n = puntos_local.shape[0]
    por_jornada = np.zeros((n, len(equipos), JORNADAS), dtype=np.int16)
    for m, r in enumerate(cal.itertuples()):
        por_jornada[:, idx[r.local], r.jornada - 1] += puntos_local[:, m]
        por_jornada[:, idx[r.visitante], r.jornada - 1] += puntos_visitante[:, m]
    return np.cumsum(por_jornada, axis=2, dtype=np.int16)


def sortear_puntos(p: np.ndarray, n: int, rng: np.random.Generator):
    """Sortea n veces el resultado de cada partido con probabilidades p (partidos × 3,
    local, empate, visitante). Devuelve los puntos del local y del visitante."""
    u = rng.random((n, len(p)))
    r = (u > p[:, 0]).astype(int) + (u > p[:, 0] + p[:, 1]).astype(int)
    return np.array([3, 1, 0], dtype=np.int16)[r], np.array([0, 1, 3], dtype=np.int16)[r]


def simular_temporada(df: pd.DataFrame, temporada: str, n_replicas: int = N_REPLICAS,
                      sims: int = SIMS_POR_REPLICA, semilla: int = SEMILLA,
                      hp: dict | None = None) -> tuple[list, np.ndarray]:
    """Simula `temporada` con su calendario y con fuerzas ajustadas solo con la historia
    previa. Devuelve los equipos y los puntos acumulados (n_replicas·sims, equipos, 38)."""
    hp = hp or hiperparametros()
    historia, inicio = historia_previa(df, temporada)
    equipos, cal = calendario(df, temporada)
    rng = np.random.default_rng([semilla, int(temporada[:4])])
    bloques = []
    for _ in range(n_replicas):
        pesos = rng.exponential(1.0, len(historia))
        modelo = DixonColes(**hp).ajustar(historia, corte=inicio, pesos_extra=pesos)
        pl, pv = sortear_puntos(modelo.probabilidades(cal), sims, rng)
        bloques.append(acumular(equipos, cal, pl, pv))
    return equipos, np.concatenate(bloques)


def limites(acum: np.ndarray, banda: tuple[float, float]) -> tuple[np.ndarray, np.ndarray]:
    """Límites enteros de la banda central. `inferior` es el mayor valor que deja como
    mucho la fracción banda[0] de las simulaciones estrictamente por debajo. `superior` es
    el menor valor que deja como mucho 1 − banda[1] estrictamente por encima. La banda
    incluye sus dos límites, así que contiene al menos la fracción nominal."""
    n = acum.shape[0]
    orden = np.sort(acum, axis=0)
    inferior = orden[int(np.floor(banda[0] * n))]
    superior = orden[int(np.ceil(banda[1] * n)) - 1]
    return inferior, superior


def tabla_de_bandas(temporada: str, equipos: list, acum: np.ndarray) -> pd.DataFrame:
    """Una fila por equipo y jornada: media, mediana y las dos bandas, con la fracción de
    simulaciones dentro de cada banda y por debajo de ella."""
    datos = {"media": acum.mean(axis=0), "mediana": np.median(acum, axis=0)}
    for nombre, banda in (("", BANDA_PRINCIPAL), ("_alt", BANDA_ALTERNATIVA)):
        inf, sup = limites(acum, banda)
        datos[f"inferior{nombre}"], datos[f"superior{nombre}"] = inf, sup
        datos[f"dentro_esperado{nombre}"] = ((acum >= inf) & (acum <= sup)).mean(axis=0)
        datos[f"debajo_esperado{nombre}"] = (acum < inf).mean(axis=0)
    T = len(equipos)
    filas = {"temporada": temporada, "equipo": np.repeat(equipos, JORNADAS),
             "jornada": np.tile(np.arange(1, JORNADAS + 1), T)}
    filas.update({k: v.reshape(-1) for k, v in datos.items()})
    return pd.DataFrame(filas)


def ruta_cache(temporada: str) -> Path:
    return CACHE / f"simulacion_{temporada}.npz"


def construir(df: pd.DataFrame, temporadas: list[str], registro=print) -> pd.DataFrame:
    """Simula cada temporada, guarda las simulaciones en cache/ y devuelve las bandas."""
    CACHE.mkdir(exist_ok=True)
    tablas = []
    for t in temporadas:
        equipos, acum = simular_temporada(df, t)
        np.savez_compressed(ruta_cache(t), equipos=np.array(equipos), acum=acum)
        tablas.append(tabla_de_bandas(t, equipos, acum))
        registro(f"{t}: {acum.shape[0]} simulaciones")
    return pd.concat(tablas, ignore_index=True)


if __name__ == "__main__":
    bandas = construir(cargar(), TEMPORADAS_DE_PRUEBA)
    BANDAS.parent.mkdir(exist_ok=True)
    bandas.to_csv(BANDAS, index=False, float_format="%.4f")
