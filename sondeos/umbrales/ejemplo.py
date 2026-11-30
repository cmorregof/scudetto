"""Sondeo 4 · Ejemplo ilustrativo de 2026/27. No entra en el criterio.

Banda de pretemporada de 2026/27 con el mismo método y la misma semilla del sondeo. Es
retrospectiva: se calcula hoy con partidos anteriores al inicio de la temporada. No es el
pronóstico registrado en `6562028`. Los puntos reales salen de openfootball/italy y de
`fuentes/serie_a_2026-27_wikipedia.csv`, y se cotejan contra el corte del 29 de noviembre.

Uso:
    python sondeos/umbrales/ejemplo.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import bandas as B  # noqa: E402

TEMPORADA, EQUIPO = "2026-27", "AC Milan"
CORTE = B.RAIZ / "resultados" / "corte_2026-11-29" / "probabilidades.csv"
SALIDA = AQUI / "resultados"


def puntos_del_equipo(df: pd.DataFrame, equipo: str) -> pd.DataFrame:
    """Puntos acumulados reales por jornada, solo hasta la última jornada sin huecos."""
    t = df[(df.temporada == TEMPORADA) & ((df.local == equipo) | (df.visitante == equipo))]
    t = t.sort_values("jornada")
    filas, total = [], 0
    for r in t.itertuples():
        if not r.jugado:
            break
        es_local = r.local == equipo
        total += ((3, 1, 0) if es_local else (0, 1, 3))[int(r.resultado)]
        filas.append({"jornada": int(r.jornada), "fecha": r.fecha.date().isoformat(),
                      "rival": r.visitante if es_local else r.local,
                      "condicion": "local" if es_local else "visitante",
                      "marcador": f"{int(r.gl)}-{int(r.gv)}", "puntos": total})
    return pd.DataFrame(filas)


if __name__ == "__main__":
    df = B.cargar(adicional=True)
    historia, inicio = B.historia_previa(df, TEMPORADA)
    equipos, acum = B.simular_temporada(df, TEMPORADA)
    banda = B.tabla_de_bandas(TEMPORADA, equipos, acum)
    banda = banda[banda.equipo == EQUIPO].reset_index(drop=True)
    real = puntos_del_equipo(df, EQUIPO)

    corte = pd.read_csv(CORTE).set_index("equipo").loc[EQUIPO]
    if (int(real.puntos.iloc[-1]), len(real)) != (int(corte.puntos_actuales), int(corte.partidos_jugados)):
        raise RuntimeError("los puntos reales no coinciden con el corte del 29 de noviembre")

    tabla = banda.merge(real, on="jornada", how="left")
    tabla["lectura"] = np.where(tabla.puntos.isna(), "", np.where(
        tabla.puntos < tabla.inferior, "debajo", np.where(tabla.puntos > tabla.superior, "encima", "dentro")))
    SALIDA.mkdir(exist_ok=True)
    tabla.to_csv(SALIDA / "ejemplo_2026-27_milan.csv", index=False, float_format="%.4f")
    leidas = tabla[tabla.lectura != ""]
    ultima = leidas.iloc[-1]
    resumen = {
        "temporada": TEMPORADA, "equipo": EQUIPO,
        "caracter": "banda retrospectiva, calculada el 29 de noviembre de 2026 con partidos "
                    "anteriores al inicio de la temporada. No es el pronóstico registrado en 6562028.",
        "ultimo_partido_de_la_historia": historia.fecha.max().date().isoformat(),
        "inicio_de_la_temporada": inicio.date().isoformat(),
        "semilla": B.SEMILLA, "n_simulaciones": int(acum.shape[0]),
        "partidos_leidos": int(len(leidas)), "puntos_reales": int(ultima.puntos),
        "cotejo_con_el_corte": {"archivo": "resultados/corte_2026-11-29/probabilidades.csv",
                                "puntos_actuales": int(corte.puntos_actuales),
                                "partidos_jugados": int(corte.partidos_jugados), "coincide": True},
        "ultima_lectura": {"jornada": int(ultima.jornada), "puntos": int(ultima.puntos),
                           "media": float(ultima.media), "inferior": int(ultima.inferior),
                           "superior": int(ultima.superior), "lectura": ultima.lectura},
        "lecturas": {k: int(v) for k, v in leidas.lectura.value_counts().items()},
        "banda_final": {"media": float(banda.media.iloc[-1]), "inferior": int(banda.inferior.iloc[-1]),
                        "superior": int(banda.superior.iloc[-1])},
    }
    (SALIDA / "ejemplo_2026-27_milan.json").write_text(
        json.dumps(resumen, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(resumen, indent=2, ensure_ascii=False))
