"""Compara la posterior de PyMC con la de Stan en el mismo ajuste.

Para cada versión del modelo, las dos herramientas ajustan los mismos partidos con las
mismas previas y más sorteos que en la validación. Se comparan la media y el intervalo
del 95 % de cada efecto de ataque y defensa, del intercepto y de la ventaja de local.

**Criterio, fijado antes de correr.** Las dos posteriores se consideran compatibles si,
para todos los parámetros, la diferencia de medias y la de cada extremo del intervalo
es menor que 0,1 desviaciones estándar posteriores.

**Primera corrida, con 2000 sorteos por cadena.** No pasó el criterio: las medias
difirieron a lo sumo 0,05 desviaciones estándar, pero nueve extremos de intervalo
difirieron entre 0,10 y 0,15. Con unos 4500 sorteos efectivos en las colas, el error de
Monte Carlo de un percentil 2,5 es de unas 0,04 desviaciones estándar por herramienta, y
el máximo esperado de 192 comparaciones de extremos ronda 0,15. Por eso se repitió con
8000 sorteos por cadena y el mismo criterio. Los archivos de la primera corrida llevan
el sufijo `_2000`.

**Segunda corrida, con 8000 sorteos.** Volvió a fallar por poco (0,101), y mostró algo
que la primera escondía: en la versión básica las medias seguían difiriendo unas 0,05
desviaciones estándar, igual que con 2000 sorteos. Eso no es ruido de Monte Carlo. La
causa estaba en el archivo de Stan: `ataque ~ normal(0, σ)` sobre un
`sum_to_zero_vector` da una densidad con σ^−T, y la de T normales centradas lleva
σ^−(T−1), que es la que usa PyMC. Se corrigió el archivo de Stan y se repitió con el
mismo criterio. Los archivos de esa corrida llevan el sufijo `_8000_sin_corregir`.

**Fechas corregidas.** Las tres corridas anteriores usaron el lector con el error de
fechas de 2019/20 que se corrigió en el commit fb6a536. Esa ventana no tocaba esos
partidos, pero la comparación se repitió igual con el lector corregido; su resultado es
el que queda en los archivos con sufijo `_8000`.

Uso:
    python -m simulador.comparar_herramientas [AAAA-MM-DD] [ventana]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from simulador.jerarquico import VERSIONES
from simulador.jerarquico_pymc import JerarquicoPyMC
from simulador.jerarquico_stan import JerarquicoStan
from simulador.validacion import RAIZ, cargar

SALIDA = RAIZ / "resultados" / "jerarquico"
SORTEOS = 8000
UMBRAL = 0.1


def resumen(m) -> pd.DataFrame:
    p = m.posterior
    columnas = {**{f"ataque[{e}]": p.ataque[:, i] for i, e in enumerate(m.equipos)},
                **{f"defensa[{e}]": p.defensa[:, i] for i, e in enumerate(m.equipos)},
                "local": p.local, "intercepto": p.intercepto}
    return pd.DataFrame([{"parametro": k, "media": v.mean(), "sd": v.std(),
                          "q025": np.quantile(v, 0.025), "q975": np.quantile(v, 0.975)}
                         for k, v in columnas.items()])


def comparar(df: pd.DataFrame, corte: pd.Timestamp, ventana: int):
    filas, diag = [], []
    for version in VERSIONES:
        res = {}
        for nombre, clase in (("pymc", JerarquicoPyMC), ("stan", JerarquicoStan)):
            m = clase(version=version, ventana=ventana, sorteos=SORTEOS, calentamiento=1000)
            m.ajustar(df, corte=corte)
            res[nombre] = resumen(m)
            diag.append({"version": version, "herramienta": nombre, **m.posterior.diagnosticos})
        t = res["pymc"].merge(res["stan"], on="parametro", suffixes=("_pymc", "_stan"))
        sd = (t.sd_pymc + t.sd_stan) / 2
        for c in ("media", "q025", "q975"):
            t[f"dif_{c}_en_sd"] = (t[f"{c}_pymc"] - t[f"{c}_stan"]).abs() / sd
        filas.append(t.assign(version=version))
    tabla = pd.concat(filas)
    peor = tabla[[c for c in tabla if c.startswith("dif_")]].max(axis=1)
    tabla["compatible"] = peor < UMBRAL
    return tabla, pd.DataFrame(diag)


def main(corte: str = "2024-08-17", ventana: int = 730) -> None:
    df = cargar()
    c = pd.Timestamp(corte)
    tabla, diag = comparar(df[df.fecha < c], c, ventana)
    SALIDA.mkdir(parents=True, exist_ok=True)
    tabla.to_csv(SALIDA / f"comparacion_pymc_stan_{SORTEOS}.csv", index=False, float_format="%.5f")
    diag.to_csv(SALIDA / f"diagnosticos_{SORTEOS}.csv", index=False, float_format="%.5f")
    resumen_ = {"corte": corte, "ventana": ventana, "sorteos_por_cadena": SORTEOS,
                "umbral_en_sd": UMBRAL, "compatibles": bool(tabla.compatible.all()),
                "peor_diferencia_en_sd": float(tabla.filter(like="dif_").max().max())}
    (SALIDA / f"comparacion_meta_{SORTEOS}.json").write_text(json.dumps(resumen_, indent=2) + "\n")
    print(diag.to_string(), json.dumps(resumen_, indent=2), sep="\n")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(*([a[0]] if a else []), *([int(a[1])] if len(a) > 1 else []))
