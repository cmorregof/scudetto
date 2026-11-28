"""Tabla de la Serie A con las reglas de desempate de docs/REGLAS.md.

El orden se arma así:

1. Puntos, ya restadas las sanciones de `simulador/reglas/sanciones.csv`.
2. Entre equipos empatados a puntos, la «classifica avulsa»: puntos en los partidos
   entre ellos, diferencia de goles en esos partidos, diferencia de goles general,
   goles marcados y, al final, sorteo.
3. Desde 2022/23, si dos equipos empatan en el primer puesto o en el límite del
   descenso, decide un partido de desempate (spareggio). En temporadas cerradas el
   resultado se lee de `simulador/reglas/spareggi.csv`. En una simulación lo decide
   la función que se pase como `spareggio`.

El núcleo trabaja con arreglos de numpy para que la simulación sea rápida. La función
`tabla` es la entrada cómoda para una temporada leída con `simulador.datos`.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

import numpy as np
import pandas as pd

from simulador.datos import Partido

REGLAS_DIR = Path(__file__).resolve().parent / "reglas"


# --------------------------------------------------------------------- reglas por temporada

@dataclass(frozen=True)
class Reglas:
    temporada: str
    descensos: int = 3
    puestos_champions: int = 4
    spareggio: bool = False          # partido de desempate por título y descenso
    spareggio_excepcion_europea: bool = False  # 2026/27: sin spareggio si hay final europea


def reglas_de(temporada: str) -> Reglas:
    """Reglas vigentes en cada temporada, según docs/REGLAS.md."""
    inicio = int(temporada[:4])
    return Reglas(
        temporada=temporada,
        spareggio=inicio >= 2022,
        spareggio_excepcion_europea=inicio >= 2026,
    )


def _leer_csv(nombre: str) -> list[dict]:
    with open(REGLAS_DIR / nombre, encoding="utf-8") as f:
        return [fila for fila in csv.DictReader(f) if not fila["temporada"].startswith("#")]


def sanciones_de(temporada: str) -> dict[str, int]:
    """Puntos restados en la tabla final, por equipo (valores positivos)."""
    salida: dict[str, int] = {}
    for fila in _leer_csv("sanciones.csv"):
        if fila["temporada"] == temporada:
            salida[fila["equipo"]] = salida.get(fila["equipo"], 0) + int(fila["puntos"])
    return salida


def spareggi_de(temporada: str) -> dict[frozenset, str]:
    """Ganador de cada partido de desempate jugado, con la pareja como llave."""
    return {frozenset((f["ganador"], f["perdedor"])): f["ganador"]
            for f in _leer_csv("spareggi.csv") if f["temporada"] == temporada}


# --------------------------------------------------------------------- núcleo numérico

def acumular(n: int, local: np.ndarray, visitante: np.ndarray,
             gl: np.ndarray, gv: np.ndarray) -> dict[str, np.ndarray]:
    """Partidos jugados, victorias, empates, derrotas, goles y puntos por equipo."""
    gana_l, empate, gana_v = gl > gv, gl == gv, gl < gv
    cuenta = lambda idx, peso: np.bincount(idx, weights=peso, minlength=n).astype(int)
    pj = cuenta(local, None) + cuenta(visitante, None)
    g = cuenta(local, gana_l) + cuenta(visitante, gana_v)
    e = cuenta(local, empate) + cuenta(visitante, empate)
    gf = cuenta(local, gl) + cuenta(visitante, gv)
    gc = cuenta(local, gv) + cuenta(visitante, gl)
    return {"pj": pj, "g": g, "e": e, "p": pj - g - e, "gf": gf, "gc": gc,
            "pts": 3 * g + e}


def _avulsa(n: int, grupo: np.ndarray, local, visitante, gl, gv, dg, gf,
            rng: np.random.Generator | None) -> np.ndarray:
    """Ordena un grupo de equipos empatados a puntos con la classifica avulsa."""
    dentro = np.isin(local, grupo) & np.isin(visitante, grupo)
    sub = acumular(n, local[dentro], visitante[dentro], gl[dentro], gv[dentro])
    h2h_pts, h2h_dg = sub["pts"][grupo], (sub["gf"] - sub["gc"])[grupo]
    if rng is None:
        sorteo = np.zeros(len(grupo))  # sin sorteo: el orden estable conserva la entrada
    else:
        sorteo = rng.random(len(grupo))
    # np.lexsort ordena por la última llave primero.
    orden = np.lexsort((sorteo, -gf[grupo], -dg[grupo], -h2h_dg, -h2h_pts))
    return grupo[orden]


def ordenar(n: int, local: np.ndarray, visitante: np.ndarray, gl: np.ndarray,
            gv: np.ndarray, sancion: np.ndarray | None = None,
            rng: np.random.Generator | None = None) -> tuple[np.ndarray, dict]:
    """Devuelve los índices de los equipos del primero al último y las estadísticas."""
    est = acumular(n, local, visitante, gl, gv)
    pts = est["pts"] - (0 if sancion is None else sancion)
    est["pts"] = pts
    dg = est["gf"] - est["gc"]
    previo = np.argsort(-pts, kind="stable")
    orden = []
    i = 0
    while i < n:
        j = i
        while j + 1 < n and pts[previo[j + 1]] == pts[previo[i]]:
            j += 1
        grupo = previo[i:j + 1]
        if len(grupo) > 1:
            grupo = _avulsa(n, grupo, local, visitante, gl, gv, dg, est["gf"], rng)
        orden.extend(grupo.tolist())
        i = j + 1
    return np.array(orden), est


Spareggio = Callable[[int, int, str], int]


def aplicar_spareggi(orden: np.ndarray, pts: np.ndarray, reglas: Reglas,
                     spareggio: Spareggio | None, excepcion: Iterable[int] = ()) -> np.ndarray:
    """Corrige el orden con los partidos de desempate por el título y el descenso.

    Si empatan a puntos más de dos equipos en una de esas posiciones, la classifica
    avulsa (ya aplicada en `orden`) elige los dos que juegan, según docs/REGLAS.md.
    `excepcion` son los equipos que juegan una final europea (2026/27 en adelante):
    si uno de los dos está ahí, no hay partido y vale la classifica avulsa.
    """
    if not reglas.spareggio or spareggio is None:
        return orden
    orden = orden.copy()
    n = len(orden)
    limite = n - reglas.descensos  # índice del primer puesto de descenso
    for tipo, (i, k) in (("titulo", (0, 1)), ("descenso", (limite - 1, limite))):
        a, b = orden[i], orden[k]
        if pts[a] != pts[b]:
            continue
        if reglas.spareggio_excepcion_europea and ({int(a), int(b)} & set(excepcion)):
            continue
        ganador = spareggio(int(a), int(b), tipo)
        if ganador == b:
            orden[i], orden[k] = b, a
    return orden


# --------------------------------------------------------------------- entrada cómoda

def tabla(partidos: list[Partido], sanciones: dict[str, int] | None = None,
          spareggio: Spareggio | None = None, rng: np.random.Generator | None = None,
          reglas: Reglas | None = None) -> pd.DataFrame:
    """Tabla con puesto, equipo, pj, g, e, p, gf, gc, dg, sancion y pts.

    Usa solo los partidos jugados. Para una temporada cerrada, `tabla_oficial`
    agrega las sanciones y los partidos de desempate registrados.
    """
    jugados = [p for p in partidos if p.jugado]
    equipos = sorted({p.local for p in partidos} | {p.visitante for p in partidos})
    idx = {e: i for i, e in enumerate(equipos)}
    local = np.array([idx[p.local] for p in jugados], dtype=int)
    visitante = np.array([idx[p.visitante] for p in jugados], dtype=int)
    gl = np.array([p.goles_local for p in jugados], dtype=int)
    gv = np.array([p.goles_visitante for p in jugados], dtype=int)
    sancion = np.array([(sanciones or {}).get(e, 0) for e in equipos], dtype=int)
    orden, est = ordenar(len(equipos), local, visitante, gl, gv, sancion, rng)
    if reglas is not None:
        orden = aplicar_spareggi(orden, est["pts"], reglas, spareggio)
    df = pd.DataFrame({k: v[orden] for k, v in est.items()})
    df.insert(0, "equipo", [equipos[i] for i in orden])
    df.insert(0, "puesto", np.arange(1, len(equipos) + 1))
    df["dg"] = df["gf"] - df["gc"]
    df["sancion"] = sancion[orden]
    return df[["puesto", "equipo", "pj", "g", "e", "p", "gf", "gc", "dg", "sancion", "pts"]]


def tabla_oficial(partidos: list[Partido], temporada: str) -> pd.DataFrame:
    """Tabla final de una temporada cerrada, con sanciones y desempates registrados."""
    jugados = spareggi_de(temporada)
    equipos = sorted({p.local for p in partidos} | {p.visitante for p in partidos})

    def registrado(a: int, b: int, tipo: str) -> int:
        clave = frozenset((equipos[a], equipos[b]))
        if clave not in jugados:
            raise ValueError(f"{temporada}: falta el spareggio {tipo} entre "
                             f"{equipos[a]} y {equipos[b]} en spareggi.csv")
        return a if jugados[clave] == equipos[a] else b

    return tabla(partidos, sanciones_de(temporada), spareggio=registrado,
                 reglas=reglas_de(temporada))
