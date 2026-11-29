"""Anatomy of a Scudetto: archivo principal de la aplicación de Streamlit.

Arma la navegación y muestra la portada. La aplicación no ajusta modelos: solo lee
archivos de resultados/, con rutas relativas a este archivo.
"""
import sys
from pathlib import Path

import streamlit as st

APP = Path(__file__).resolve().parent
sys.path.insert(0, str(APP))

import comun  # noqa: E402

RESULTADOS = comun.raiz_resultados(__file__)

st.set_page_config(page_title="Anatomy of a Scudetto", layout="wide")


def portada() -> None:
    st.title("Anatomy of a Scudetto")
    st.markdown(
        "This is a season simulator for Serie A, the Italian top division. "
        "It estimates how strong each team is in attack and in defence from past match results. "
        "With those estimates it simulates the rest of the season many times, so it can say how "
        "often each team wins the title, finishes in the Champions League places or goes down."
    )
    st.markdown(
        "Several models compete for that job. The main one is the hierarchical Bayesian model of "
        "Baio and Blangiardo (2010), which its authors applied to Serie A. It is compared with the "
        "Dixon-Coles model, with Elo ratings and with a naive baseline that always predicts the "
        "historical shares of home wins, draws and away wins. Every model predicts each round "
        "using only the matches played before it, as a forecaster would have done at the time."
    )

    validacion = comun.leer_json(RESULTADOS / "validacion" / "meta.json")
    prueba = comun.leer_json(RESULTADOS / "prueba" / "meta.json")
    partes = []
    if validacion:
        partes.append(f"Hyperparameters were chosen on the {comun.temporada(validacion['temporada'])} "
                      "season (validation).")
    if prueba:
        partes.append(f"The models were then measured once on the {comun.temporada(prueba['temporada'])} "
                      "season (test), with settings fixed in an earlier commit.")
    else:
        partes.append("The measurement on the reserved test season is pending.")
    st.markdown(" ".join(partes))

    st.subheader("Pages")
    st.page_link(COMPARACION, label="Model comparison", icon=":material/leaderboard:")
    st.caption("How well each model predicted match results, with 95 % intervals and a "
               "calibration curve.")
    st.markdown(
        "This app fits no model. It reads the result files committed to the repository, so "
        "every number on screen can be traced back to code and a commit."
    )
    comun.pie()


COMPARACION = st.Page(APP / "paginas" / "comparacion_modelos.py", title="Model comparison",
                      url_path="model-comparison", icon=":material/leaderboard:")
CARRERA = st.Page(APP / "paginas" / "carrera.py", title="Title and Champions race",
                  url_path="title-race", icon=":material/show_chart:")
PRONOSTICO = st.Page(APP / "paginas" / "pronostico.py", title="2026/27 forecast",
                     url_path="forecast", icon=":material/table_chart:")
INICIO = st.Page(portada, title="Home", icon=":material/home:", default=True)

st.navigation([INICIO, COMPARACION, CARRERA, PRONOSTICO]).run()
