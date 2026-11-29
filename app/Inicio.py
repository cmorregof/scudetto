"""Scudetto simulator: entry page. Reads only from resultados/ and fits no model."""
from pathlib import Path

import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parent.parent
METRICAS = RAIZ / "resultados" / "validacion" / "metricas.csv"

st.set_page_config(page_title="Anatomy of a Scudetto", layout="wide")
st.title("Anatomy of a Scudetto")
st.write("Walk-forward validation on Serie A 2024/25. Lower RPS is better.")

metricas = pd.read_csv(METRICAS).sort_values("rps")
st.dataframe(metricas, hide_index=True, use_container_width=True)
st.caption("Source: resultados/validacion/metricas.csv. Match data: openfootball/italy (CC0 1.0).")
