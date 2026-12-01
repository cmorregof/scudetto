"""Puntos sobre lo esperado en los tramos de un entrenador (docs/ENCARGO_ENTRENADOR.md).

Uso:
    python -m simulador.entrenador          # una sola vez, con el código fijo en un commit

Un tramo es un club y una temporada, solo en liga. Cuentan los partidos del club jugados
entre las fechas `desde` y `hasta` de `simulador/reglas/tramos_entrenador.csv`, que son
las del cargo y están documentadas en `simulador/reglas/entrenador_fechas.csv`.

Para cada partido del tramo, un modelo da la probabilidad de ganar, empatar y perder.
Los puntos esperados del partido son 3 por la de ganar más 1 por la de empatar, y los del
tramo son la suma. Hay dos esperados:

* **Congelado.** El modelo se ajusta una vez, con los partidos anteriores al día del
  primer partido del tramo, y pronostica todos los partidos del tramo.
* **Partido a partido.** El modelo se vuelve a ajustar antes de cada partido, con los
  partidos anteriores al día de ese partido.

En los dos casos el modelo nunca ve el partido que pronostica ni ninguno del mismo día.

El percentil de un tramo sale de simular 10.000 tramos con las probabilidades de cada
partido. Es la proporción de simulaciones con menos puntos que los obtenidos, contando
los empates como medio.

Los modelos son el Elo, Dixon y Coles y el jerárquico, cada uno ajustado solo con la
primera división de la liga del tramo. Los hiperparámetros son los que se eligieron con
la Serie A 2024/25 (`resultados/validacion/hiperparametros.json`). No se vuelven a elegir
para Portugal ni para Inglaterra, y así ningún número de este cálculo decide un ajuste.

El cálculo no separa al entrenador de la plantilla. El esperado sale de un modelo que
solo ve marcadores: no hay cuotas, goles esperados, gasto ni edad de la plantilla.
"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
from scipy.stats import binom

RAIZ = Path(__file__).resolve().parent.parent
TRAMOS = Path(__file__).resolve().parent / "reglas" / "tramos_entrenador.csv"
FECHAS = Path(__file__).resolve().parent / "reglas" / "entrenador_fechas.csv"
HIPERPARAMETROS = RAIZ / "resultados" / "validacion" / "hiperparametros.json"
RESULTADOS = RAIZ / "resultados" / "entrenador"
MODELOS = ("elo", "dixon_coles", "jerarquico")
MODOS = ("congelado", "partido_a_partido")
N_SIMULACIONES = 10_000
SEMILLA = 20261128
COLA = 0.10
# Sensibilidad del arranque: el mismo tramo con la historia recortada para que empiece en
# la temporada indicada. Los dos tramos de Portugal 2019/20 solo tienen una temporada
# previa en la fuente, así que el recorte los deja sin ninguna. El tercero es una
# referencia: el mismo recorte, a una temporada previa, en una liga con historia larga.
SENSIBILIDAD = (("braga_2019-20", "2019-20"), ("sporting_2019-20", "2019-20"),
                ("manutd_2024-25", "2023-24"))


@dataclass(frozen=True)
class Tramo:
    tramo: str
    liga: str
    club: str
    temporada: str
    desde: pd.Timestamp
    hasta: pd.Timestamp | None
    partidos_encargo: int
    puntos_encargo: int


def leer_tramos(archivo: Path = TRAMOS) -> list[Tramo]:
    with archivo.open(encoding="utf-8", newline="") as f:
        return [Tramo(r["tramo"], r["liga"], r["club"], r["temporada"], pd.Timestamp(r["desde"]),
                      pd.Timestamp(r["hasta"]) if r["hasta"] else None,
                      int(r["partidos_encargo"]), int(r["puntos_encargo"]))
                for r in csv.DictReader(f)]


# ---------------------------------------------------------------------------- datos

def liga(clave: str, adicional: bool = True) -> pd.DataFrame:
    """La fase regular de una primera división, con la forma de `datos.como_dataframe`
    y con el identificador de cada club en `local` y `visitante`.

    La Serie A sale del lector del simulador. Con `adicional` lleva los marcadores de
    2026/27 de `fuentes/`, que es lo que usó el corte del 29 de noviembre."""
    from simulador.clubes import Clubes

    if clave == "it.1":
        from simulador.validacion import cargar

        df = cargar(adicional=adicional)
        clubes = Clubes()
        nombres = {n: clubes.buscar(n, "it")[0] for n in set(df.local) | set(df.visitante)}
        return df.assign(local=df.local.map(nombres), visitante=df.visitante.map(nombres))
    from simulador.europa import como_tabla, leer_europa

    t = como_tabla(leer_europa(claves=[clave]))
    t = t[t.jornada.notna()]
    df = pd.DataFrame({
        "temporada": t.temporada, "jornada": t.jornada.astype(int), "fecha": t.fecha,
        "local": t.id_local, "visitante": t.id_visitante, "gl": t.gl, "gv": t.gv,
        "despacho": t.despacho, "jugado": t.jugado})
    df = df.sort_values(["fecha", "temporada", "jornada", "local"], kind="stable").reset_index(drop=True)
    df["resultado"] = pd.Series(pd.NA, index=df.index, dtype="Int64")
    j = df["jugado"]
    df.loc[j, "resultado"] = ((df.loc[j, "gl"] < df.loc[j, "gv"]).astype(int) * 2
                              + (df.loc[j, "gl"] == df.loc[j, "gv"]).astype(int))
    return df


def partidos_del_tramo(df: pd.DataFrame, tramo: Tramo) -> pd.DataFrame:
    """Partidos de liga del club jugados en la cancha dentro de las fechas del tramo."""
    del_club = (df.local == tramo.club) | (df.visitante == tramo.club)
    en_fechas = (df.fecha >= tramo.desde) & ((df.fecha <= tramo.hasta) if tramo.hasta is not None else True)
    g = df[(df.temporada == tramo.temporada) & del_club & en_fechas & df.jugado & ~df.despacho].copy()
    g["es_local"] = g.local == tramo.club
    g["rival"] = np.where(g.es_local, g.visitante, g.local)
    g["gf"] = np.where(g.es_local, g.gl, g.gv).astype(int)
    g["gc"] = np.where(g.es_local, g.gv, g.gl).astype(int)
    g["puntos"] = 3 * (g.gf > g.gc) + (g.gf == g.gc)
    if g.empty:
        raise ValueError(f"el tramo {tramo.tramo} no tiene partidos: revisa el club y las fechas")
    return g.sort_values("fecha", kind="stable")


# ---------------------------------------------------------------------------- esperados

def del_club(p: np.ndarray, es_local: np.ndarray) -> np.ndarray:
    """Probabilidades de ganar, empatar y perder del club, a partir de las del partido."""
    return np.where(es_local[:, None], p, p[:, ::-1])


def puntos_esperados(p_club: np.ndarray) -> np.ndarray:
    return 3 * p_club[:, 0] + p_club[:, 1]


def congelado(df: pd.DataFrame, partidos: pd.DataFrame, construir: Callable):
    """Un solo ajuste, con lo jugado antes del día del primer partido del tramo.
    Devuelve las probabilidades del club en cada partido y los modelos ajustados."""
    corte = partidos.fecha.min()
    modelo = construir().ajustar(df[(df.fecha < corte) & df.jugado], corte=corte)
    return del_club(modelo.probabilidades(partidos), partidos.es_local.to_numpy()), [modelo]


def partido_a_partido(df: pd.DataFrame, partidos: pd.DataFrame, construir: Callable):
    """Un ajuste antes de cada partido, con lo jugado antes del día de ese partido."""
    filas, modelos = [], []
    for corte, grupo in partidos.groupby("fecha", sort=True):
        modelo = construir().ajustar(df[(df.fecha < corte) & df.jugado], corte=corte)
        filas.append(pd.DataFrame(del_club(modelo.probabilidades(grupo), grupo.es_local.to_numpy()),
                                  index=grupo.index))
        modelos.append(modelo)
    return pd.concat(filas).loc[partidos.index].to_numpy(), modelos


def simular_puntos(p_club: np.ndarray, rng: np.random.Generator, n: int = N_SIMULACIONES) -> np.ndarray:
    """Puntos de `n` tramos simulados con las probabilidades de cada partido."""
    u = rng.random((n, len(p_club)))
    gana = u < p_club[:, 0]
    empata = ~gana & (u < p_club[:, 0] + p_club[:, 1])
    return (3 * gana + empata).sum(axis=1)


def percentil(simulados: np.ndarray, puntos: int) -> float:
    """Proporción de simulaciones con menos puntos, contando los empates como medio."""
    return float(np.mean(simulados < puntos) + 0.5 * np.mean(simulados == puntos))


def distribucion_exacta(p_club: np.ndarray) -> np.ndarray:
    """Probabilidad de cada total de puntos, por convolución. Sirve de comprobación."""
    dist = np.array([1.0])
    for gana, empata, pierde in p_club:
        nueva = np.zeros(len(dist) + 3)
        nueva[:len(dist)] += dist * pierde
        nueva[1:len(dist) + 1] += dist * empata
        nueva[3:len(dist) + 3] += dist * gana
        dist = nueva
    return dist


def colas(percentiles: pd.Series, cola: float = COLA) -> dict:
    """Tramos en cada cola y la probabilidad de ver tantos o más solo por azar."""
    n = len(percentiles)
    arriba, abajo = int((percentiles > 1 - cola).sum()), int((percentiles < cola).sum())
    return {"tramos": n, "sobre_90": arriba, "bajo_10": abajo,
            "esperados_por_azar": n * cola,
            "p_tantos_o_mas_sobre_90": float(binom.sf(arriba - 1, n, cola)),
            "p_tantos_o_mas_bajo_10": float(binom.sf(abajo - 1, n, cola))}


# ---------------------------------------------------------------------------- corrida

def constructores(hiper: dict) -> dict[str, Callable]:
    from simulador.validacion import CONSTRUCTORES

    return {m: (lambda m=m: CONSTRUCTORES[m](**hiper[m])) for m in MODELOS}


def calcular_tramo(df: pd.DataFrame, tramo: Tramo, construir: dict[str, Callable],
                   rng: np.random.Generator, registro: Callable = print):
    """Filas por partido, filas por tramo y diagnósticos del jerárquico de un tramo."""
    partidos = partidos_del_tramo(df, tramo)
    puntos = int(partidos.puntos.sum())
    por_partido, por_tramo, diagnosticos = [], [], []
    for nombre, crear in construir.items():
        fila = {"tramo": tramo.tramo, "liga": tramo.liga, "club": tramo.club,
                "temporada": tramo.temporada,
                "primer_partido": partidos.fecha.min().date().isoformat(),
                "ultimo_partido": partidos.fecha.max().date().isoformat(),
                "partidos": len(partidos), "puntos": puntos, "modelo": nombre}
        for modo, funcion in (("congelado", congelado), ("partido_a_partido", partido_a_partido)):
            t = time.time()
            p, modelos = funcion(df, partidos, crear)
            esperado = puntos_esperados(p)
            fila[f"esperado_{modo}"] = float(esperado.sum())
            fila[f"sobre_lo_esperado_{modo}"] = float(puntos - esperado.sum())
            fila[f"percentil_{modo}"] = percentil(simular_puntos(p, rng), puntos)
            por_partido.append(partidos[["fecha", "jornada", "rival", "es_local", "gf", "gc", "puntos"]]
                               .assign(tramo=tramo.tramo, modelo=nombre, modo=modo, p_gana=p[:, 0],
                                       p_empata=p[:, 1], p_pierde=p[:, 2], esperado=esperado))
            for m in modelos:
                if getattr(m, "posterior", None) is not None:
                    diagnosticos.append({"tramo": tramo.tramo, "modo": modo,
                                         "corte": m.corte.date().isoformat(),
                                         **m.posterior.diagnosticos})
            registro(f"{tramo.tramo:18} {nombre:12} {modo:18} esperado {esperado.sum():6.2f} "
                     f"puntos {puntos:3d}  {time.time() - t:6.1f} s")
        fila["distancia_entre_esperados"] = fila["esperado_congelado"] - fila["esperado_partido_a_partido"]
        por_tramo.append(fila)
    return por_partido, por_tramo, diagnosticos


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, cwd=RAIZ,
                          check=True).stdout.strip()


def codigo_sin_cambios() -> bool:
    """True si el código, los tramos, los hiperparámetros y `fuentes/` están en un commit."""
    return _git("status", "--porcelain", "--", "simulador", "fuentes", str(HIPERPARAMETROS)) == ""


def main(carpeta: Path = RESULTADOS, registro: Callable = print) -> None:
    """Calcula todos los tramos una sola vez. Se niega a correr si la carpeta ya tiene
    `meta.json` o si el código y los tramos tienen cambios sin commit."""
    if (carpeta / "meta.json").exists():
        sys.exit("Los tramos ya están calculados. No se repite.")
    if not codigo_sin_cambios():
        sys.exit("El código, los tramos y los hiperparámetros deben estar guardados con commit.")
    commit = _git("rev-parse", "HEAD")
    hiper = json.loads(HIPERPARAMETROS.read_text(encoding="utf-8"))
    construir = constructores(hiper)
    tramos = leer_tramos()
    rng = np.random.default_rng(SEMILLA)
    ligas = {clave: liga(clave) for clave in dict.fromkeys(t.liga for t in tramos)}
    inicio = time.time()

    por_partido, por_tramo, diagnosticos = [], [], []
    for tramo in tramos:
        a, b, c = calcular_tramo(ligas[tramo.liga], tramo, construir, rng, registro)
        por_partido += a
        por_tramo += b
        diagnosticos += c
    tabla = pd.DataFrame(por_tramo)

    sensibilidad = []
    de_nombre = {t.tramo: t for t in tramos}
    for nombre, arranque in SENSIBILIDAD:
        tramo = de_nombre[nombre]
        df = ligas[tramo.liga]
        recortada = df[df.temporada >= arranque]
        base = tabla[tabla.tramo == nombre].set_index("modelo")
        for modelo, crear in construir.items():
            fila = {"tramo": nombre, "modelo": modelo, "arranque_base": df.temporada.min(),
                    "arranque_recortado": arranque}
            partidos = partidos_del_tramo(recortada, tramo)
            for modo, funcion in (("congelado", congelado), ("partido_a_partido", partido_a_partido)):
                fila[f"esperado_{modo}_base"] = base.loc[modelo, f"esperado_{modo}"]
                fila[f"percentil_{modo}_base"] = base.loc[modelo, f"percentil_{modo}"]
                # El Elo usa su primera temporada solo para calentar los ratings. Si el
                # tramo cae en esa temporada, no tiene con qué ajustar sus probabilidades.
                if modelo == "elo" and arranque == tramo.temporada:
                    fila[f"esperado_{modo}_recortado"] = fila[f"percentil_{modo}_recortado"] = np.nan
                    continue
                p, modelos = funcion(recortada, partidos, crear)
                fila[f"esperado_{modo}_recortado"] = float(puntos_esperados(p).sum())
                fila[f"percentil_{modo}_recortado"] = percentil(simular_puntos(p, rng),
                                                                 int(partidos.puntos.sum()))
                diagnosticos += [{"tramo": f"{nombre} (arranque {arranque})", "modo": modo,
                                  "corte": m.corte.date().isoformat(), **m.posterior.diagnosticos}
                                 for m in modelos if getattr(m, "posterior", None) is not None]
                registro(f"sensibilidad {nombre} {modelo} {modo} {fila[f'esperado_{modo}_recortado']:.2f}")
            sensibilidad.append(fila)

    filas_colas = [{"modelo": modelo, "modo": modo,
                    **colas(tabla.loc[tabla.modelo == modelo, f"percentil_{modo}"])}
                   for modelo in MODELOS for modo in MODOS]

    carpeta.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(carpeta / "tramos.csv", index=False)
    partidos = pd.concat(por_partido)
    partidos["fecha"] = partidos.fecha.dt.date
    columnas = ["tramo", "modelo", "modo", "fecha", "jornada", "rival", "es_local", "gf", "gc",
                "puntos", "p_gana", "p_empata", "p_pierde", "esperado"]
    partidos[columnas].to_csv(carpeta / "partidos.csv", index=False)
    pd.DataFrame(filas_colas).to_csv(carpeta / "colas.csv", index=False)
    pd.DataFrame(sensibilidad).to_csv(carpeta / "sensibilidad.csv", index=False)
    diag = pd.DataFrame(diagnosticos)
    diag.to_csv(carpeta / "diagnosticos_mcmc.csv", index=False)
    milan = next(t for t in tramos if t.liga == "it.1")
    meta = {
        "commit_previo": commit,
        "tramos": len(tramos),
        "modelos": list(MODELOS),
        "hiperparametros": {m: hiper[m] for m in MODELOS},
        "hiperparametros_elegidos_con": "Serie A 2024/25; no se vuelven a elegir para otras ligas",
        "simulaciones_por_tramo": N_SIMULACIONES,
        "semilla": SEMILLA,
        "partidos": int(tabla.drop_duplicates("tramo").partidos.sum()),
        "ultima_fecha_por_liga": {clave: df[df.jugado].fecha.max().date().isoformat()
                                  for clave, df in ligas.items()},
        "tramo_del_milan": {
            "fuente": "openfootball/italy hasta el 20 de septiembre de 2026 y, después, "
                      "fuentes/serie_a_2026-27_wikipedia.csv",
            "partidos_en_el_encargo": milan.partidos_encargo,
            "partidos_calculados": int(tabla.loc[tabla.tramo == milan.tramo, "partidos"].iloc[0])},
        "ajustes_del_jerarquico": len(diag),
        "rhat_max": float(diag.rhat_max.max()) if len(diag) else None,
        "ess_bulk_min": float(diag.ess_bulk_min.min()) if len(diag) else None,
        "divergencias": int(diag.divergencias.sum()) if len(diag) else None,
        "minutos": round((time.time() - inicio) / 60, 1),
    }
    (carpeta / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n",
                                       encoding="utf-8")
    registro(json.dumps(meta, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
