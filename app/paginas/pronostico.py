"""2026/27 forecast: probabilidades, puestos y franjas de puntos del pronóstico registrado.

Lee resultados/probabilidades.csv, resultados/puestos.csv, resultados/meta.json y
resultados/calibracion.csv. Si falta un archivo, la página lo dice y no se rompe.
"""
import altair as alt
import pandas as pd
import streamlit as st

import comun

RESULTADOS = comun.raiz_resultados(__file__)


def tabla(prob: pd.DataFrame) -> None:
    t = prob.sort_values(["p_titulo", "p_champions", "puntos_p50"], ascending=False)
    vista = pd.DataFrame({
        "Team": t.equipo,
        "Points now": t.puntos_actuales.astype(int),
        "Played": t.partidos_jugados.astype(int),
        "Title": 100 * t.p_titulo,
        "Top four": 100 * t.p_champions,
        "Relegation": 100 * t.p_descenso,
        "Final points, median": t.puntos_p50.round().astype(int),
        "Final points, 90 % band": [f"{a:.0f} to {b:.0f}" for a, b in zip(t.puntos_p05, t.puntos_p95)],
    })
    barra = {c: st.column_config.ProgressColumn(c, format="%.1f %%", min_value=0.0, max_value=100.0)
             for c in ["Title", "Top four", "Relegation"]}
    st.dataframe(vista, hide_index=True, width="stretch", column_config=barra, height=36 * len(vista) + 40)


def franjas(prob: pd.DataFrame) -> alt.Chart:
    df = prob.rename(columns={"equipo": "Team", "puntos_p05": "Low", "puntos_p50": "Median",
                              "puntos_p95": "High", "puntos_actuales": "Now"})
    orden = list(df.sort_values("Median", ascending=False).Team)
    y = alt.Y("Team:N", sort=orden, title=None, axis=alt.Axis(labelLimit=220))
    tooltip = [alt.Tooltip("Team:N"), alt.Tooltip("Now:Q", title="Points now"),
               alt.Tooltip("Low:Q", title="5th percentile", format=".0f"),
               alt.Tooltip("Median:Q", format=".0f"),
               alt.Tooltip("High:Q", title="95th percentile", format=".0f")]
    base = alt.Chart(df).encode(y=y, tooltip=tooltip)
    barra = base.mark_rule(strokeWidth=6, color=comun.AZUL, opacity=0.35).encode(
        x=alt.X("Low:Q", title="Points at the end of the season"), x2="High:Q")
    mediana = base.mark_point(filled=True, size=80, color=comun.AZUL, opacity=1).encode(x="Median:Q")
    ahora = base.mark_tick(color=comun.ROJO, thickness=2, size=16).encode(x="Now:Q")
    return (barra + mediana + ahora).properties(height=26 * len(df) + 40)


def mapa_puestos(puestos: pd.DataFrame) -> alt.Chart:
    df = puestos.rename(columns={"equipo": "Team", "puesto": "Position", "probabilidad": "Probability"})
    esperado = (df.Position * df.Probability).groupby(df.Team).sum().sort_values()
    return alt.Chart(df).mark_rect(stroke=comun.FONDO, strokeWidth=1).encode(
        x=alt.X("Position:O", title="Final position", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("Team:N", sort=list(esperado.index), title=None,
                axis=alt.Axis(labelLimit=220, labelOverlap=False)),
        color=alt.Color("Probability:Q", title="Probability",
                        scale=alt.Scale(range=[comun.FONDO, comun.AZUL], interpolate="rgb",
                                        domain=[0, float(df.Probability.max())]),
                        legend=alt.Legend(format="%", orient="bottom")),
        tooltip=[alt.Tooltip("Team:N"), alt.Tooltip("Position:O"),
                 alt.Tooltip("Probability:Q", format=".1%")],
    ).properties(height=alt.Step(24))


def barras_equipo(puestos: pd.DataFrame, equipo: str) -> alt.Chart:
    df = puestos[puestos.equipo == equipo].rename(columns={"puesto": "Position", "probabilidad": "Probability"})
    return alt.Chart(df).mark_bar(color=comun.AZUL).encode(
        x=alt.X("Position:O", title="Final position", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("Probability:Q", axis=alt.Axis(format="%")),
        tooltip=[alt.Tooltip("Position:O"), alt.Tooltip("Probability:Q", format=".1%")],
    ).properties(height=260)


def calibracion(cal: pd.DataFrame) -> alt.Chart:
    df = cal.assign(Outcome=cal.evento.map(comun.EVENTOS_CALIBRACION).fillna(cal.evento))
    eventos = list(dict.fromkeys(df.Outcome))
    color = alt.Color("Outcome:N", title=None, sort=eventos,
                      scale=alt.Scale(domain=eventos, range=comun.RESALTADOS[:len(eventos)]),
                      legend=alt.Legend(orient="bottom", labelLimit=260))
    x = alt.X("probabilidad_pronosticada:Q", title="Forecast probability", scale=alt.Scale(domain=[0, 1]))
    y = alt.Y("frecuencia_observada:Q", title="Observed frequency", scale=alt.Scale(domain=[0, 1]))
    tooltip = [alt.Tooltip("Outcome:N"),
               alt.Tooltip("probabilidad_pronosticada:Q", title="Average forecast", format=".3f"),
               alt.Tooltip("frecuencia_observada:Q", title="Observed frequency", format=".3f"),
               alt.Tooltip("n:Q", title="Forecasts in bin")]
    diagonal = alt.Chart(pd.DataFrame({"x": [0, 1], "y": [0, 1]})).mark_line(
        color=comun.GRIS, strokeDash=[4, 3]).encode(x="x:Q", y="y:Q")
    lineas = alt.Chart(df).mark_line(strokeWidth=2).encode(x=x, y=y, color=color)
    puntos = alt.Chart(df).mark_point(filled=True, opacity=1).encode(
        x=x, y=y, color=color, tooltip=tooltip,
        size=alt.Size("n:Q", legend=None, scale=alt.Scale(range=[20, 260])))
    return (diagonal + lineas + puntos).properties(height=400)


st.title("2026/27 forecast")

meta = comun.leer_json(RESULTADOS / "meta.json")
prob = comun.leer_csv(RESULTADOS / "probabilidades.csv")
puestos = comun.leer_csv(RESULTADOS / "puestos.csv")

if meta is None or prob is None:
    comun.pendiente("This page needs `resultados/probabilidades.csv` and `resultados/meta.json`, "
                    "with the 2026/27 forecast.")
    comun.lo_que_no_ve()
    comun.pie()
    st.stop()

simulaciones = f"{meta['n_simulaciones']:,}" if "n_simulaciones" in meta else "to be confirmed"
st.markdown(
    f"**Data cutoff** {comun.fecha(meta.get('fecha_de_corte'))}  \n"
    f"**Matches played** {meta.get('partidos_jugados', 'to be confirmed')}  \n"
    f"**Simulated seasons** {simulaciones}  \n"
    f"**Model** {comun.nombre(meta.get('modelo', '')) or 'to be confirmed'}"
)

st.markdown(
    f"The forecast uses the matches played up to {comun.fecha(meta.get('fecha_de_corte'))}. "
    f"Only {meta.get('partidos_jugados', 'a few')} matches of the season had been played by then, "
    "so most of what the model knows about each team comes from earlier seasons. Read these "
    "numbers as a statistical exercise with wide uncertainty, not as a prediction about any club."
)
st.markdown(
    "**A registered forecast.** The settings were fixed in commit "
    f"{comun.enlace_commit(meta.get('commit_previo'))} before the forecast was run. The forecast "
    f"was produced by code at commit {comun.enlace_commit(meta.get('commit_del_codigo'))}, with "
    f"openfootball/italy data at commit `{comun.commit_corto(meta.get('commit_de_datos'))}`. "
    "It will be scored once the season's results are known."
)
st.markdown(
    "**Champions League places.** The table gives the probability of finishing in the top four. "
    "Serie A may also earn a fifth place for 2027/28 through UEFA's European Performance Spot, "
    "if the current format is kept. It goes to the two associations with the best coefficient "
    "this season, so it will only be known when the season ends. That fifth place is possible "
    "and still to be confirmed, so it is not in the numbers."
)

st.subheader("Probabilities by team")
tabla(prob)

st.subheader("Final points")
st.altair_chart(franjas(prob), width="stretch")
st.caption("The bar spans the 5th to the 95th percentile of final points across the simulations, "
           "the dot is the median and the red mark shows the points each team has now.")

st.subheader("Final position")
if puestos is None:
    comun.pendiente("The distribution of final positions needs `resultados/puestos.csv`.")
else:
    st.markdown("Each row shows how often a team finished in each position across the simulations. "
                "Darker cells are more likely. Teams are sorted by their average position.")
    st.altair_chart(mapa_puestos(puestos), width="stretch")
    equipos = list(prob.sort_values("puntos_p50", ascending=False).equipo)
    equipo = st.selectbox("One team in detail", equipos)
    st.altair_chart(barras_equipo(puestos, equipo), width="stretch")

comun.lo_que_no_ve()

st.subheader("Has the simulator been right before?")
cal = comun.leer_csv(RESULTADOS / "calibracion.csv")
if cal is None or "evento" not in cal:
    comun.pendiente("The back-test of the simulator needs `resultados/calibracion.csv`.")
else:
    st.markdown(
        "To check the simulator, it was run after round 13 of past seasons, and its probabilities "
        "were compared with what happened. When it gives an outcome some probability, that "
        "outcome should happen about that often. Points on the dashed diagonal are perfectly calibrated, and larger points "
        f"hold more forecasts. The check covers {int(cal.n.sum())} forecasts in all."
    )
    st.altair_chart(calibracion(cal), width="stretch")

comun.pie()
