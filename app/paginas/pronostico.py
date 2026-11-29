"""2026/27 forecast: probabilidades, puestos y franjas de puntos del pronóstico registrado.

Lee resultados/probabilidades.csv, resultados/puestos.csv, resultados/meta.json y
resultados/calibracion.csv. Si falta un archivo, la página lo dice y no se rompe.

Si existe un corte nuevo en resultados/corte_<fecha>/, lo muestra junto al registrado. Cada
uno lleva su fecha, y el lector elige de cuál ver el detalle. El registrado no se reemplaza.
"""
import altair as alt
import pandas as pd
import streamlit as st

import comun
import estilo

RESULTADOS = comun.raiz_resultados(__file__)
ANTETITULO = "Serie A season simulator"


def tabla(prob: pd.DataFrame) -> None:
    t = prob.sort_values(["p_titulo", "p_champions", "puntos_p50"], ascending=False)
    # Las probabilidades van primero y el equipo queda fijo, para leerlas en un teléfono sin desplazar.
    vista = pd.DataFrame({
        "Team": t.equipo,
        "Title": 100 * t.p_titulo,
        "Top four": 100 * t.p_champions,
        "Relegation": 100 * t.p_descenso,
        "Points now": t.puntos_actuales.astype(int),
        "Played": t.partidos_jugados.astype(int),
        "Final points, median": t.puntos_p50.round().astype(int),
        "Final points, 90 % band": [f"{a:.0f} to {b:.0f}" for a, b in zip(t.puntos_p05, t.puntos_p95)],
    })
    barra = {c: st.column_config.ProgressColumn(c, format="%.1f %%", min_value=0.0, max_value=100.0)
             for c in ["Title", "Top four", "Relegation"]}
    barra["Team"] = st.column_config.TextColumn("Team", pinned=True)
    st.dataframe(vista, hide_index=True, width="stretch", column_config=barra, height=36 * len(vista) + 40)


def franjas(prob: pd.DataFrame) -> alt.LayerChart:
    # Orden por mediana de puntos; a igual mediana, primero quien tiene más probabilidad de título.
    df = prob.sort_values(["puntos_p50", "p_titulo"], ascending=False).rename(columns={
        "equipo": "Team", "puntos_p05": "Low", "puntos_p50": "Median", "puntos_p95": "High",
        "puntos_actuales": "Now"})
    return estilo.grafica_intervalos(
        df, "Median", "Low", "High", "Points at the end of the season", ascendente=None,
        nombre="Team", resaltar=None, banda=False, color_fijo=comun.AZUL, formato=".0f",
        marca="Now", alto_fila=40, extremos=("5th percentile", "95th percentile"))


def mapa_puestos(puestos: pd.DataFrame) -> alt.Chart:
    df = puestos.rename(columns={"equipo": "Team", "puesto": "Position", "probabilidad": "Probability"})
    esperado = (df.Position * df.Probability).groupby(df.Team).sum().sort_values()
    return alt.Chart(df).mark_rect(stroke=comun.FONDO, strokeWidth=1).encode(
        x=alt.X("Position:O", title="Final position",
                axis=alt.Axis(labelAngle=0, domain=False, ticks=False, labelOverlap="greedy")),
        y=alt.Y("Team:N", sort=list(esperado.index), title=None,
                axis=alt.Axis(labelLimit=150, labelOverlap=False, domain=False, ticks=False,
                              labelColor=estilo.TINTA)),
        color=alt.Color("Probability:Q", title="Probability",
                        scale=alt.Scale(range=[comun.FONDO, comun.AZUL], interpolate="rgb",
                                        domain=[0, float(df.Probability.max())]),
                        legend=alt.Legend(format="%", orient="top", direction="horizontal",
                                          gradientLength=180, title=None)),
        tooltip=[alt.Tooltip("Team:N"), alt.Tooltip("Position:O"),
                 alt.Tooltip("Probability:Q", format=".1%")],
    ).properties(height=alt.Step(24))


def barras_equipo(puestos: pd.DataFrame, equipo: str) -> alt.Chart:
    df = puestos[puestos.equipo == equipo].rename(columns={"puesto": "Position", "probabilidad": "Probability"})
    return alt.Chart(df).mark_bar(color=comun.AZUL, cornerRadiusTopLeft=2, cornerRadiusTopRight=2).encode(
        x=alt.X("Position:O", title="Final position",
                axis=alt.Axis(labelAngle=0, domain=False, ticks=False, labelOverlap="greedy")),
        y=alt.Y("Probability:Q", axis=estilo.eje_porcentaje()),
        tooltip=[alt.Tooltip("Position:O"), alt.Tooltip("Probability:Q", format=".1%")],
    ).properties(height=260)


def calibracion(cal: pd.DataFrame) -> alt.Chart:
    df = cal.assign(Outcome=cal.evento.map(comun.EVENTOS_CALIBRACION).fillna(cal.evento))
    eventos = list(dict.fromkeys(df.Outcome))
    color = alt.Color("Outcome:N", title=None, sort=eventos,
                      scale=alt.Scale(domain=eventos, range=comun.RESALTADOS[:len(eventos)]),
                      legend=alt.Legend(orient="top", direction="vertical", columns=1,
                                        symbolType="circle", labelLimit=260))
    x = alt.X("probabilidad_pronosticada:Q", title="Forecast probability", scale=alt.Scale(domain=[0, 1]),
              axis=estilo.eje_porcentaje())
    y = alt.Y("frecuencia_observada:Q", title="Observed frequency", scale=alt.Scale(domain=[0, 1]),
              axis=estilo.eje_porcentaje())
    tooltip = [alt.Tooltip("Outcome:N"),
               alt.Tooltip("probabilidad_pronosticada:Q", title="Average forecast", format=".3f"),
               alt.Tooltip("frecuencia_observada:Q", title="Observed frequency", format=".3f"),
               alt.Tooltip("n:Q", title="Forecasts in bin")]
    diagonal = alt.Chart(pd.DataFrame({"x": [0, 1], "y": [0, 1]})).mark_line(
        color=estilo.TINTA_TENUE, strokeDash=[3, 3], strokeWidth=1.2).encode(x="x:Q", y="y:Q")
    lineas = alt.Chart(df).mark_line(strokeWidth=2).encode(x=x, y=y, color=color)
    puntos = alt.Chart(df).mark_point(filled=True, opacity=1, stroke=comun.FONDO, strokeWidth=1).encode(
        x=x, y=y, color=color, tooltip=tooltip,
        size=alt.Size("n:Q", legend=None, scale=alt.Scale(range=[30, 280])))
    return (diagonal + lineas + puntos).properties(height=400)


def corte_nuevo() -> tuple[dict, pd.DataFrame, pd.DataFrame | None] | None:
    """El corte más reciente de resultados/corte_<fecha>/, si hay alguno completo."""
    for carpeta in sorted(RESULTADOS.glob("corte_*"), reverse=True):
        m, p = comun.leer_json(carpeta / "meta.json"), comun.leer_csv(carpeta / "probabilidades.csv")
        if m is not None and p is not None:
            return m, p, comun.leer_csv(carpeta / "puestos.csv")
    return None


def fecha_corta(f: str | None) -> str:
    """'2026-09-20' -> '20 Sep'."""
    t = pd.Timestamp(f)
    return f"{t.day} {t:%b}"


def dos_cortes(prob: pd.DataFrame, meta: dict, prob_n: pd.DataFrame, meta_n: dict) -> None:
    """Tabla con las probabilidades de los dos cortes, lado a lado."""
    a, b = fecha_corta(meta.get("fecha_de_corte")), fecha_corta(meta_n.get("fecha_de_corte"))
    t = prob_n.merge(prob, on="equipo", suffixes=("", "_reg")).sort_values(
        ["p_champions", "p_titulo", "puntos_p50"], ascending=False)
    vista = pd.DataFrame({
        "Team": t.equipo,
        f"Top four, {a}": 100 * t.p_champions_reg,
        f"Top four, {b}": 100 * t.p_champions,
        "Change": 100 * (t.p_champions - t.p_champions_reg),
        f"Title, {a}": 100 * t.p_titulo_reg,
        f"Title, {b}": 100 * t.p_titulo,
        f"Relegation, {a}": 100 * t.p_descenso_reg,
        f"Relegation, {b}": 100 * t.p_descenso,
    })
    columnas = {c: st.column_config.NumberColumn(c, format="%.1f %%") for c in vista.columns[1:]}
    columnas["Change"] = st.column_config.NumberColumn(
        "Change", format="%+.1f", help="Change in the top-four probability, in percentage points.")
    columnas["Team"] = st.column_config.TextColumn("Team", pinned=True)
    st.dataframe(vista, hide_index=True, width="stretch", column_config=columnas,
                 height=36 * len(vista) + 40)


def fuente_del_corte(meta: dict, meta_n: dict) -> str:
    """De dónde salen los partidos del corte nuevo y cuáles faltan de la última jornada."""
    fuente = meta_n.get("fuente_adicional") or {}
    jugados, antes = meta_n.get("partidos_jugados"), meta.get("partidos_jugados")
    texto = (f"The update uses the {jugados} matches played up to "
             f"{comun.fecha(meta_n.get('fecha_de_corte'))}. ")
    if fuente:
        nuevos = (f"{jugados - antes} of them" if isinstance(jugados, int) and isinstance(antes, int)
                  else "The newer ones")
        texto += (f"{nuevos} are not in openfootball/italy, which stops on "
                  f"{comun.fecha(meta.get('fecha_de_corte'))}. Their scores come from the calendar of "
                  f"the Italian Wikipedia article [{fuente.get('pagina')}]({fuente.get('url')}), "
                  f"revision {fuente.get('revision')}, under the {fuente.get('licencia')} licence. ")
    faltan = meta_n.get("partidos_sin_marcador") or []
    if faltan:
        jornada = meta_n.get("ultima_jornada_empezada")
        partidos = comun.lista([f"{f['local']} v {f['visitante']}" for f in faltan])
        cuantos = "One match" if len(faltan) == 1 else f"{len(faltan)} matches"
        verbo = "had no score in that source and is" if len(faltan) == 1 else "had no score in that source and are"
        texto += f"{cuantos} of round {jornada} {verbo} simulated like the rest of the season: {partidos}."
    else:
        texto += f"Every match up to round {meta_n.get('ultima_jornada_empezada')} is in."
    return texto


meta = comun.leer_json(RESULTADOS / "meta.json")
prob = comun.leer_csv(RESULTADOS / "probabilidades.csv")
puestos = comun.leer_csv(RESULTADOS / "puestos.csv")

if meta is None or prob is None:
    estilo.encabezado(ANTETITULO, "2026/27 forecast")
    comun.pendiente("This page needs `resultados/probabilidades.csv` and `resultados/meta.json`, "
                    "with the 2026/27 forecast.")
    comun.lo_que_no_ve()
    comun.pie()
    st.stop()

nuevo = corte_nuevo()
bajada = (f"The forecast uses the matches played up to {comun.fecha(meta.get('fecha_de_corte'))}. "
          f"Only {meta.get('partidos_jugados', 'a few')} matches of the season had been played by then, "
          "so most of what the model knows about each team comes from earlier seasons.")
if nuevo is not None:
    bajada += (f" An update with the matches played up to {comun.fecha(nuevo[0].get('fecha_de_corte'))} "
               "is shown next to it.")
estilo.encabezado(ANTETITULO, "2026/27 forecast", bajada)
estilo.destacado("Read these numbers as a statistical exercise with wide uncertainty, not as a "
                 "prediction about any club.", color="azul")

es_registrado = True
if nuevo is not None:
    meta_n, prob_n, puestos_n = nuevo
    estilo.seccion("Two cuts of the same forecast")
    st.markdown(
        f"The registered forecast saw the season up to {comun.fecha(meta.get('fecha_de_corte'))}, "
        f"with {meta.get('partidos_jugados')} matches played. The update sees it up to "
        f"{comun.fecha(meta_n.get('fecha_de_corte'))}, with {meta_n.get('partidos_jugados')}. "
        "Both use the same model with the same settings, so the two differ only in the matches "
        "they have seen. The registered forecast is kept as it was."
    )
    dos_cortes(prob, meta, prob_n, meta_n)
    st.markdown(f"**Where the newer matches come from.** {fuente_del_corte(meta, meta_n)}")
    opciones = [f"Registered forecast, {comun.fecha(meta.get('fecha_de_corte'))}",
                f"Update, {comun.fecha(meta_n.get('fecha_de_corte'))}"]
    elegido = st.radio("The rest of the page shows", opciones, horizontal=True)
    es_registrado = elegido == opciones[0]
    if not es_registrado:
        meta, prob, puestos = meta_n, prob_n, puestos_n

simulaciones = f"{meta['n_simulaciones']:,}" if "n_simulaciones" in meta else "to be confirmed"
st.markdown(
    f"**Data cutoff** {comun.fecha(meta.get('fecha_de_corte'))}  \n"
    f"**Matches played** {meta.get('partidos_jugados', 'to be confirmed')}  \n"
    f"**Simulated seasons** {simulaciones}  \n"
    f"**Model** {comun.rotulo_modelo_pronostico(meta)}"
)
que = "forecast" if es_registrado else "update"
if meta.get("commit_previo") and meta.get("commit_previo") == meta.get("commit_del_codigo"):
    codigo = (f"The code was fixed in commit {comun.enlace_commit(meta.get('commit_previo'))} before "
              f"the {que} was run, and the {que} was produced with that same code.")
else:
    codigo = (f"The settings were fixed in commit {comun.enlace_commit(meta.get('commit_previo'))} "
              f"before the {que} was run. The {que} was produced by code at commit "
              f"{comun.enlace_commit(meta.get('commit_del_codigo'))}.")
if es_registrado:
    st.markdown(
        f"**A registered forecast.** {codigo} It used openfootball/italy data at commit "
        f"`{comun.commit_corto(meta.get('commit_de_datos'))}`. "
        "It will be scored once the season's results are known."
    )
else:
    st.markdown(
        f"**An update, fixed before it was run.** {codigo} It was run once. "
        "It does not replace the registered forecast."
    )

estilo.seccion("Probabilities by team")
st.markdown(
    "**Champions League places.** The table gives the probability of finishing in the top four. "
    "Serie A may also earn a fifth place for 2027/28 through UEFA's European Performance Spot, "
    "if the current format is kept. It goes to the two associations with the best coefficient "
    "this season, so it will only be known when the season ends. That fifth place is possible "
    "and still to be confirmed, so it is not in the numbers."
)
tabla(prob)

estilo.seccion("Final points")
estilo.mostrar(franjas(prob))
st.caption("The bar spans the 5th to the 95th percentile of final points across the simulations. "
           "The dot and the number on the right are the median, and the dark mark shows the points "
           "each team has now.")

estilo.seccion("Final position")
if puestos is None:
    comun.pendiente("The distribution of final positions needs `resultados/puestos.csv`.")
else:
    st.markdown("Each row shows how often a team finished in each position across the simulations. "
                "Darker cells are more likely. Teams are sorted by their average position.")
    estilo.mostrar(mapa_puestos(puestos))
    equipos = list(prob.sort_values("puntos_p50", ascending=False).equipo)
    equipo = st.selectbox("One team in detail", equipos)
    estilo.mostrar(barras_equipo(puestos, equipo))

estilo.seccion("Limits")
comun.lo_que_no_ve()

estilo.seccion("Has the simulator been right before?")
cal = comun.leer_csv(RESULTADOS / "calibracion.csv")
retro = comun.leer_csv(RESULTADOS / "retrospectiva.csv")
if cal is None or "evento" not in cal:
    comun.pendiente("The back-test of the simulator needs `resultados/calibracion.csv`.")
else:
    if retro is not None and retro.jornada.nunique() == 1:
        cuando = (f"after round {int(retro.jornada.iloc[0])} of the seasons "
                  f"{comun.temporada(retro.temporada.min())} to {comun.temporada(retro.temporada.max())}")
    else:
        cuando = "part way through past seasons"
    st.markdown(
        f"To check the simulator, it was run {cuando}, and its probabilities were compared with "
        "what happened. When it gives an outcome some probability, that outcome should happen "
        "about that often."
    )
    estilo.mostrar(calibracion(cal))
    st.caption("Points on the dashed diagonal are perfectly calibrated, and larger points hold more "
               f"forecasts. The check covers {int(cal.n.sum())} forecasts in all.")

comun.pie()
