"""Validación hacia adelante de los modelos de resultado.

Partición (docs/ESPECIFICACION_SIMULADOR.md):

* Selección con 2013/14 a 2023/24: es la historia con la que se ajustan los modelos.
* Validación en 2024/25: ahí se eligen los hiperparámetros.
* Prueba en 2025/26: se mide una sola vez, con los hiperparámetros ya guardados con commit.

En cada jornada el modelo se ajusta con los partidos jugados antes del primer partido de
esa jornada y pronostica los partidos de la jornada. Un partido aplazado se pronostica
con la información de su jornada original, que es la opción conservadora.

Métricas por partido: puntaje de probabilidad ordenada (RPS, menor es mejor) y
log-verosimilitud del resultado (mayor es mejor). La diferencia frente a cada referencia
lleva un intervalo del 95 % por bootstrap sobre jornadas.

Uso:
    python -m simulador.validacion seleccion [modelos]   # rejilla en 2024/25 y hiperparámetros
    python -m simulador.validacion prueba      # una sola vez: 2025/26
"""
from __future__ import annotations

import itertools
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from simulador.datos import como_dataframe, leer_todo
from simulador.dixon_coles import DixonColes
from simulador.jerarquico_stan import JerarquicoStan
from simulador.referencias import Elo, Frecuencias

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos" / "openfootball_italy"
SALIDA = RAIZ / "resultados" / "validacion"
HIPERPARAMETROS = SALIDA / "hiperparametros.json"
PRUEBA = RAIZ / "resultados" / "prueba"
VALIDACION, TEST = "2024-25", "2025-26"
SEMILLA = 20261128
N_BOOTSTRAP = 2000

# Rejillas de hiperparámetros.
#
# La primera rejilla (commit 9da728b) se fijó antes de mirar la validación:
#   elo:          k en [10, 15, 20, 25, 30], ventaja en [0, 50, 100], regresion en [0.1, 0.25, 0.5]
#   dixon_coles:  xi en [0, 0.001, 0.0019, 0.003, 0.005], penalizacion en [0.1, 1, 5], ventana 1095
# En esa rejilla los dos modelos quedaron en el borde: el Elo en el menor k y la menor
# regresión, y Dixon y Coles en ξ = 0 y en la mayor penalización. El 28-nov-2026 Carlos
# decidió ampliarla una sola vez, en los bordes y para los dos modelos. Como ξ no puede
# bajar de 0, para Dixon y Coles se amplía también la ventana, que es la otra forma de dar
# más peso a la historia. Esta ampliación se hizo después de ver la validación de 2024/25,
# y así queda dicho en el informe. No se vuelve a ampliar.
REJILLAS: dict[str, dict[str, list]] = {
    "elo": {"k": [4, 6, 8, 10, 15, 20, 25, 30], "ventaja": [0, 50, 100],
            "regresion": [0.0, 0.05, 0.1, 0.25, 0.5]},
    "dixon_coles": {"xi": [0.0, 0.0005, 0.001, 0.0019, 0.003, 0.005],
                    "penalizacion": [0.1, 1.0, 5.0, 10.0, 20.0, 50.0],
                    "ventana": [730, 1095, 1460, 1825]},
    # Paso 5. Se fijó antes de correr el jerárquico en la validación. Se ajusta con Stan
    # (ver docs/INFORME_SIMULADOR.md para la razón).
    "jerarquico": {"version": ["basica", "mezcla"], "ventana": [365, 730, 1095, 1460]},
    # Pedido de Carlos el 29-nov-2026, antes de medir la prueba. Es la misma rejilla
    # ampliada del Elo, fijada antes de correr esta variante.
    "elo_margen": {"k": [4, 6, 8, 10, 15, 20, 25, 30], "ventaja": [0, 50, 100],
                   "regresion": [0.0, 0.05, 0.1, 0.25, 0.5]},
}
# Pedido de Carlos el 29-nov-2026: ventaja de local con tendencia en el tiempo y efecto
# propio de los partidos sin público. Es Dixon y Coles con su misma rejilla, más la
# variante. Se fijó antes de correrla.
VARIANTES_LOCAL = {"tendencia": (True, False), "sin_publico": (False, True), "ambas": (True, True)}
REJILLAS["dixon_coles_local"] = {**REJILLAS["dixon_coles"], "variante": list(VARIANTES_LOCAL)}

# Promedio simple de las probabilidades de estos modelos, cada uno con los
# hiperparámetros elegidos. No tiene hiperparámetros propios.
PROMEDIO = ["elo", "dixon_coles", "jerarquico"]
CONSTRUCTORES: dict[str, Callable] = {
    "frecuencias": lambda **kw: Frecuencias(**kw),
    "elo": lambda **kw: Elo(**kw),
    "dixon_coles": lambda **kw: DixonColes(**kw),
    "jerarquico": lambda **kw: JerarquicoStan(**kw),
    "elo_margen": lambda **kw: Elo(margen=True, nombre="elo_margen", **kw),
    "dixon_coles_local": lambda variante, **kw: DixonColes(
        tendencia=VARIANTES_LOCAL[variante][0], sin_publico=VARIANTES_LOCAL[variante][1],
        nombre="dixon_coles_local", **kw),
}
REFERENCIAS = ["frecuencias", "elo", "dixon_coles"]


# ------------------------------------------------------------------------- métricas

def rps(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Puntaje de probabilidad ordenada de cada partido, con tres resultados ordenados."""
    o = np.eye(3)[y]
    c, co = np.cumsum(p, axis=1)[:, :2], np.cumsum(o, axis=1)[:, :2]
    return 0.5 * np.sum((c - co) ** 2, axis=1)


def log_verosimilitud(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    return np.log(np.clip(p[np.arange(len(y)), y], 1e-15, None))


def calibracion(p: np.ndarray, y: np.ndarray, n_bins: int = 10) -> pd.DataFrame:
    """Curva de calibración con los tres resultados juntos, en tramos de ancho 1/n_bins."""
    prob = p.ravel()
    ocurrio = (np.eye(3)[y]).ravel()
    tramo = np.minimum((prob * n_bins).astype(int), n_bins - 1)
    df = pd.DataFrame({"tramo": tramo, "p": prob, "o": ocurrio})
    g = df.groupby("tramo").agg(probabilidad_pronosticada=("p", "mean"),
                                frecuencia_observada=("o", "mean"), n=("o", "size"))
    return g.reset_index(drop=True)


def bootstrap_por_jornada(diferencia: np.ndarray, jornada: np.ndarray,
                          n: int = N_BOOTSTRAP, semilla: int = SEMILLA) -> tuple[float, float, float]:
    """Media de `diferencia` por partido e intervalo del 95 % remuestreando jornadas."""
    jornadas = np.unique(jornada)
    suma = np.array([diferencia[jornada == j].sum() for j in jornadas])
    cuenta = np.array([(jornada == j).sum() for j in jornadas])
    rng = np.random.default_rng(semilla)
    idx = rng.integers(0, len(jornadas), size=(n, len(jornadas)))
    medias = suma[idx].sum(axis=1) / cuenta[idx].sum(axis=1)
    return float(suma.sum() / cuenta.sum()), *map(float, np.percentile(medias, [2.5, 97.5]))


# ------------------------------------------------------------------------- pronósticos

def pronosticos_hacia_adelante(df: pd.DataFrame, temporada: str, construir: Callable,
                               jornadas: list[int] | None = None) -> pd.DataFrame:
    """Pronóstico de cada partido de `temporada`, ajustando jornada por jornada."""
    temp = df[(df.temporada == temporada) & df.jugado & ~df.despacho]
    salida, diagnosticos = [], []
    for j, grupo in temp.groupby("jornada", sort=True):
        if jornadas is not None and j not in jornadas:
            continue
        corte = grupo.fecha.min()
        historia = df[(df.fecha < corte) & df.jugado]
        modelo = construir().ajustar(historia, corte=corte)
        p = modelo.probabilidades(grupo)
        salida.append(grupo.assign(p_local=p[:, 0], p_empate=p[:, 1], p_visitante=p[:, 2]))
        if getattr(modelo, "posterior", None) is not None:
            diagnosticos.append({"jornada": j, **modelo.posterior.diagnosticos})
    pron = pd.concat(salida)
    pron.attrs["diagnosticos"] = diagnosticos
    return pron


def _matriz(pron: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    return pron[["p_local", "p_empate", "p_visitante"]].to_numpy(), pron.resultado.astype(int).to_numpy()


def resumen(pron: pd.DataFrame, intervalos: bool = False) -> dict:
    p, y = _matriz(pron)
    r, lv = rps(p, y), log_verosimilitud(p, y)
    salida = {"partidos": len(y), "rps": float(r.mean()), "log_verosimilitud": float(lv.mean())}
    if intervalos:
        jor = pron.jornada.to_numpy()
        _, salida["rps_inf"], salida["rps_sup"] = bootstrap_por_jornada(r, jor)
        _, salida["logv_inf"], salida["logv_sup"] = bootstrap_por_jornada(lv, jor)
    return salida


def promedio(pronosticos: dict[str, pd.DataFrame], modelos=PROMEDIO) -> pd.DataFrame:
    """Promedio simple de las probabilidades de `modelos`, partido por partido."""
    base = pronosticos[modelos[0]].copy()
    cols = ["p_local", "p_empate", "p_visitante"]
    base[cols] = np.mean([pronosticos[m].loc[base.index, cols].to_numpy() for m in modelos], axis=0)
    return base


def comparar(pronosticos: dict[str, pd.DataFrame], referencias=REFERENCIAS) -> pd.DataFrame:
    """Diferencia de RPS y de log-verosimilitud de cada modelo frente a cada referencia."""
    filas = []
    for modelo, pron in pronosticos.items():
        for ref in referencias:
            if ref == modelo or ref not in pronosticos:
                continue
            base = pronosticos[ref].loc[pron.index]
            p, y = _matriz(pron)
            q, _ = _matriz(base)
            jor = pron.jornada.to_numpy()
            d_rps = bootstrap_por_jornada(rps(p, y) - rps(q, y), jor)
            d_lv = bootstrap_por_jornada(log_verosimilitud(p, y) - log_verosimilitud(q, y), jor)
            filas.append({"modelo": modelo, "referencia": ref,
                          "dif_rps": d_rps[0], "dif_rps_inf": d_rps[1], "dif_rps_sup": d_rps[2],
                          "dif_logv": d_lv[0], "dif_logv_inf": d_lv[1], "dif_logv_sup": d_lv[2]})
    return pd.DataFrame(filas)


# ------------------------------------------------------------------------- selección

def cargar(adicional: bool = False) -> pd.DataFrame:
    """Todos los partidos. Con `adicional`, 2026/27 lleva además los marcadores de
    `fuentes/` (ver `simulador.datos.FUENTE_ADICIONAL`)."""
    return como_dataframe(leer_todo(DATOS, adicional=adicional))


def seleccionar(df: pd.DataFrame, temporada: str = VALIDACION,
                modelos: list[str] | None = None) -> tuple[dict, pd.DataFrame]:
    """Recorre las rejillas y elige, por modelo, los hiperparámetros con menor RPS."""
    filas, elegidos = [], {}
    for nombre, rejilla in REJILLAS.items():
        if modelos and nombre not in modelos:
            continue
        claves = list(rejilla)
        for valores in itertools.product(*rejilla.values()):
            params = dict(zip(claves, valores))
            t = time.time()
            pron = pronosticos_hacia_adelante(df, temporada, lambda: CONSTRUCTORES[nombre](**params))
            filas.append({"modelo": nombre, **params, **resumen(pron), "segundos": time.time() - t})
            print(filas[-1], flush=True)
        rej = pd.DataFrame([f for f in filas if f["modelo"] == nombre])
        mejor = rej.sort_values("rps").iloc[0]
        elegidos[nombre] = {c: _nativo(mejor[c]) for c in claves}
    elegidos["frecuencias"] = {}
    return elegidos, pd.DataFrame(filas)


def _nativo(x):
    if isinstance(x, str):
        return x
    return float(x) if isinstance(x, (float, np.floating)) else int(x)


def evaluar(df: pd.DataFrame, temporada: str, hiper: dict) -> dict[str, pd.DataFrame]:
    pron = {nombre: pronosticos_hacia_adelante(df, temporada, lambda n=nombre: CONSTRUCTORES[n](**hiper[n]))
            for nombre in hiper if nombre in CONSTRUCTORES}
    if all(m in pron for m in PROMEDIO):
        pron["promedio"] = promedio(pron)
    return pron


def escribir_evaluacion(pronosticos: dict[str, pd.DataFrame], carpeta: Path, extra: dict) -> None:
    carpeta.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([{"modelo": m, **resumen(p, intervalos=True)} for m, p in pronosticos.items()]).to_csv(
        carpeta / "metricas.csv", index=False)
    comparar(pronosticos).to_csv(carpeta / "comparacion.csv", index=False)
    cal = []
    for m, pron in pronosticos.items():
        cal.append(calibracion(*_matriz(pron)).assign(modelo=m))
    pd.concat(cal).to_csv(carpeta / "calibracion.csv", index=False)
    diag = [pd.DataFrame(p.attrs["diagnosticos"]).assign(modelo=m)
            for m, p in pronosticos.items() if p.attrs.get("diagnosticos")]
    if diag:
        pd.concat(diag).to_csv(carpeta / "diagnosticos_mcmc.csv", index=False, float_format="%.5f")
    todos = pd.concat([p.assign(modelo=m) for m, p in pronosticos.items()])
    columnas = ["modelo", "temporada", "jornada", "fecha", "local", "visitante", "gl", "gv",
                "resultado", "p_local", "p_empate", "p_visitante"]
    todos[columnas].to_csv(carpeta / "pronosticos.csv", index=False, float_format="%.6f")
    (carpeta / "meta.json").write_text(json.dumps(extra, indent=2, ensure_ascii=False) + "\n")


def _commit() -> str:
    return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                          cwd=RAIZ, check=True).stdout.strip()


def _sin_cambios(ruta: Path) -> bool:
    """True si el archivo está en el último commit y no tiene cambios locales."""
    r = subprocess.run(["git", "status", "--porcelain", "--", str(ruta)], capture_output=True,
                       text=True, cwd=RAIZ, check=True)
    seguido = subprocess.run(["git", "ls-files", "--error-unmatch", str(ruta)], cwd=RAIZ,
                             capture_output=True).returncode == 0
    return seguido and r.stdout.strip() == ""


def main(orden: str, modelos: list[str] | None = None) -> None:
    df = cargar()
    if orden == "seleccion":
        elegidos, rejilla = seleccionar(df, modelos=modelos)
        SALIDA.mkdir(parents=True, exist_ok=True)
        if modelos and HIPERPARAMETROS.exists():
            # Solo se corren los modelos pedidos; los demás conservan su rejilla y su elección.
            previa = pd.read_csv(SALIDA / "rejilla.csv")
            rejilla = pd.concat([previa[~previa.modelo.isin(modelos)], rejilla], ignore_index=True)
            elegidos = {**json.loads(HIPERPARAMETROS.read_text()), **elegidos}
        rejilla.to_csv(SALIDA / "rejilla.csv", index=False)
        HIPERPARAMETROS.write_text(json.dumps(elegidos, indent=2) + "\n")
        pron = evaluar(df, VALIDACION, elegidos)
        escribir_evaluacion(pron, SALIDA, {"temporada": VALIDACION, "commit_del_codigo": _commit()})
    elif orden == "prueba":
        if PRUEBA.exists():
            sys.exit("La prueba ya se midió. No se repite (docs/ENCARGO_CLAUDE_CODE.md).")
        if not _sin_cambios(HIPERPARAMETROS):
            sys.exit("Los hiperparámetros deben estar guardados con commit antes de la prueba.")
        hiper = json.loads(HIPERPARAMETROS.read_text())
        commit = _commit()
        pron = evaluar(df, TEST, hiper)
        escribir_evaluacion(pron, PRUEBA, {"temporada": TEST, "commit_previo": commit,
                                           "hiperparametros": hiper})
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2:] or None)
