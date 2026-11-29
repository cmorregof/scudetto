"""Piezas compartidas por las páginas: lectura de resultados/, paleta, nombres y pie.

La aplicación no ajusta modelos. Solo lee archivos de resultados/. Las rutas se calculan
en cada página a partir de su propio __file__, así que este módulo no guarda ninguna ruta.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

ROJO, AZUL, MORADO, GRIS = "#D7263D", "#1D4E89", "#6C4AB6", "#9AA5B1"
FONDO, TEXTO = "#FBFAF7", "#1F2933"
REPOSITORIO = "https://github.com/cmorregof/scudetto"
FUENTE = "https://github.com/openfootball/italy"

MODELO_PRINCIPAL = "jerarquico"

NOMBRES = {
    "jerarquico": "Hierarchical Bayesian",
    "dixon_coles": "Dixon-Coles",
    "dixon_coles_local": "Dixon-Coles with home variant",
    "elo": "Elo",
    "elo_margen": "Elo with goal margin",
    "promedio": "Average of three models",
    "frecuencias": "Historical frequencies",
}
VARIANTES_LOCAL = {
    "tendencia": "Dixon-Coles with home trend",
    "sin_publico": "Dixon-Coles with no-crowd term",
    "ambas": "Dixon-Coles with trend and no-crowd term",
}
DESCRIPCIONES = {
    "jerarquico": "Baio and Blangiardo (2010). Goals are Poisson, with attack and defence "
                  "effects per team drawn from common distributions, so that teams with little "
                  "data borrow strength from the rest. Fitted by MCMC with Stan.",
    "dixon_coles": "Dixon and Coles (1997). Goals are Poisson, with attack, defence and home "
                   "advantage, a correction for low scores and more weight on recent matches. "
                   "Fitted by maximum likelihood.",
    "dixon_coles_local": "Dixon-Coles with a different treatment of home advantage, chosen in "
                         "validation among three variants.",
    "elo": "Elo ratings, updated after every match. A naive reference.",
    "elo_margen": "Elo ratings whose update grows with the goal margin.",
    "promedio": "The simple average of the probabilities of Elo, Dixon-Coles and the "
                "hierarchical model, match by match.",
    "frecuencias": "Always predicts the historical shares of home wins, draws and away wins. "
                   "Any useful model must beat it.",
}
DESCRIPCIONES_VARIANTE = {
    "tendencia": "Dixon-Coles whose home advantage changes linearly over time.",
    "sin_publico": "Dixon-Coles with its own home-advantage term for the matches played "
                   "behind closed doors during the pandemic.",
    "ambas": "Dixon-Coles with a home advantage that changes over time and its own term for "
             "the matches played behind closed doors.",
}
# Grupo de cada modelo, para el color de las gráficas.
GRUPOS = {"jerarquico": "Main model", "promedio": "Average", "frecuencias": "Baseline"}
COLOR_GRUPO = {"Main model": ROJO, "Other models": AZUL, "Average": MORADO, "Baseline": GRIS}


def raiz_resultados(archivo: str) -> Path:
    """Carpeta resultados/ del repositorio, a partir del __file__ de la página que llama."""
    ruta = Path(archivo).resolve()
    app = next(p for p in ruta.parents if p.name == "app")
    return app.parent / "resultados"


def leer_csv(ruta: Path) -> pd.DataFrame | None:
    return pd.read_csv(ruta) if ruta.is_file() else None


def leer_json(ruta: Path) -> dict | None:
    return json.loads(ruta.read_text()) if ruta.is_file() else None


def cargar_evaluacion(carpeta: Path) -> dict | None:
    """metricas, comparacion, calibracion y meta de una evaluación, o None si falta alguno."""
    piezas = {"metricas": leer_csv(carpeta / "metricas.csv"),
              "comparacion": leer_csv(carpeta / "comparacion.csv"),
              "calibracion": leer_csv(carpeta / "calibracion.csv"),
              "meta": leer_json(carpeta / "meta.json")}
    if any(v is None for v in piezas.values()):
        return None
    # La validación guarda los hiperparámetros aparte; la prueba los trae en meta.json.
    piezas["hiperparametros"] = (leer_json(carpeta / "hiperparametros.json")
                                 or piezas["meta"].get("hiperparametros"))
    piezas["diagnosticos"] = leer_csv(carpeta / "diagnosticos_mcmc.csv")
    return piezas


def nombre(modelo: str, hiper: dict | None = None) -> str:
    if modelo == "dixon_coles_local" and hiper and modelo in hiper:
        return VARIANTES_LOCAL.get(hiper[modelo].get("variante"), NOMBRES[modelo])
    return NOMBRES.get(modelo, modelo)


def descripcion(modelo: str, hiper: dict | None = None) -> str:
    if modelo == "dixon_coles_local" and hiper and modelo in hiper:
        return DESCRIPCIONES_VARIANTE.get(hiper[modelo].get("variante"), DESCRIPCIONES[modelo])
    return DESCRIPCIONES.get(modelo, "")


def grupo(modelo: str) -> str:
    return GRUPOS.get(modelo, "Other models")


def temporada(t: str) -> str:
    """'2024-25' -> '2024/25'."""
    return str(t).replace("-", "/")


def commit_corto(c: str | None) -> str:
    return str(c)[:7] if c else "to be confirmed"


def enlace_commit(c: str | None) -> str:
    if not c:
        return "to be confirmed"
    return f"[`{commit_corto(c)}`]({REPOSITORIO}/commit/{c})"


def pendiente(que: str) -> None:
    st.info(f"{que} The result is pending: the file has not been produced yet. "
            "This page will fill in once it is committed to the repository.")


def pie() -> None:
    st.divider()
    st.caption(
        f"Match data: [openfootball/italy]({FUENTE}), CC0 1.0. "
        f"Code and results: [github.com/cmorregof/scudetto]({REPOSITORIO}). "
        "Every number on this page is read from a file in `resultados/`. "
        "Probabilities are a statistical exercise, not a statement about any club."
    )


# ------------------------------------------------- piezas de las páginas de simulación

RESALTADOS = [ROJO, AZUL, MORADO]
EVENTOS = {"p_titulo": "Title", "p_champions": "Champions League places (top four)",
           "p_descenso": "Relegation"}
EVENTOS_CALIBRACION = {"titulo": "Title", "champions": "Champions League places (top four)",
                       "descenso": "Relegation"}


def fecha(f: str | None) -> str:
    """'2026-09-21' -> '21 September 2026'."""
    if not f:
        return "to be confirmed"
    t = pd.Timestamp(f)
    return f"{t.day} {t:%B %Y}"


def porcentaje(p: float) -> str:
    """Probabilidad como porcentaje legible, sin redondear a cero lo que no es cero."""
    if p <= 0:
        return "0 %"
    if p >= 1:
        return "100 %"
    if p < 0.001:
        return "below 0.1 %"
    if p > 0.999:
        return "above 99.9 %"
    return f"{100 * p:.1f} %"


def lo_que_no_ve() -> None:
    st.markdown(
        "**What the model does not see.** It knows only match results. So it ignores injuries "
        "and suspensions, January transfers, changes of coach and the extra load of European "
        "fixtures. It also assumes that each team's strength stays the same for the rest of the season."
    )
