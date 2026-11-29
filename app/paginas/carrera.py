"""Title and Champions race: probabilidades por jornada, una línea por equipo.

Lee resultados/evolucion.csv y, cuando existe, resultados/prueba/posicion_final.csv con la
tabla final real de 2025/26. Si falta un archivo, la página lo dice y no se rompe.
"""
from html import escape

import altair as alt
import pandas as pd
import streamlit as st

import comun
import estilo

RESULTADOS = comun.raiz_resultados(__file__)
TEMPORADA_PRUEBA = (comun.leer_json(RESULTADOS / "prueba" / "meta.json") or {}).get("temporada")


def grafica(df: pd.DataFrame, col: str, resaltados: list[str], titulo: str) -> alt.Chart:
    df = df.assign(Probability=df[col], Team=df.equipo, Round=df.jornada,
                   Cutoff=df.fecha_de_corte.astype(str))
    x = alt.X("Round:Q", title="Rounds completed before the cutoff",
              scale=alt.Scale(domain=[int(df.Round.min()), int(df.Round.max())], nice=False),
              axis=alt.Axis(tickMinStep=1, domain=False, ticks=False, grid=False, labelOverlap="greedy"))
    y = alt.Y("Probability:Q", title=titulo, scale=alt.Scale(domain=[0, 1]), axis=estilo.eje_porcentaje())
    tooltip = [alt.Tooltip("Team:N"), alt.Tooltip("Round:Q"), alt.Tooltip("Cutoff:N", title="Data cutoff"),
               alt.Tooltip("Probability:Q", format=".1%")]
    fondo = alt.Chart(df[~df.Team.isin(resaltados)]).mark_line(
        color=comun.GRIS, strokeWidth=1.2, opacity=0.45).encode(x=x, y=y, detail="Team:N", tooltip=tooltip)
    capas = [fondo]
    if resaltados:
        color = alt.Color("Team:N", title=None, sort=resaltados,
                          scale=alt.Scale(domain=resaltados, range=comun.RESALTADOS[:len(resaltados)]),
                          legend=alt.Legend(orient="top", direction="vertical", columns=1, symbolType="stroke",
                                            symbolStrokeWidth=3, labelLimit=220))
        capas.append(alt.Chart(df[df.Team.isin(resaltados)]).mark_line(strokeWidth=2.8).encode(
            x=x, y=y, color=color, tooltip=tooltip))
    return alt.layer(*capas).properties(height=420)


def tabla_final(evol: pd.DataFrame, final: pd.DataFrame, col: str, jornada: int) -> pd.DataFrame:
    en_jornada = evol[evol.jornada == jornada].set_index("equipo")[col]
    t = final.sort_values("puesto")
    # La probabilidad va antes que los puntos para que se vea sin desplazar en un teléfono.
    return pd.DataFrame({
        "Final position": t.puesto.astype(int),
        "Team": t.equipo,
        f"Probability after round {jornada}": [comun.porcentaje(en_jornada[e]) if e in en_jornada.index
                                               else "not in the file" for e in t.equipo],
        "Points": t.puntos.astype(int),
    })


def frase_desenlace(evol: pd.DataFrame, final: pd.DataFrame, col: str, jornada: int) -> str | None:
    """Qué dijo el modelo en `jornada` sobre quienes cumplieron el evento."""
    final = final.sort_values("puesto")
    if col == "p_titulo":
        quienes, evento = list(final.equipo[:1]), "won the title"
    elif col == "p_champions":
        quienes, evento = list(final.equipo[:4]), "finished in the top four"
    else:
        quienes, evento = list(final.equipo[-3:]), "were relegated"
    p = evol[evol.jornada == jornada].set_index("equipo")[col]
    partes = [f"{e} ({comun.porcentaje(p[e])})" for e in quienes if e in p.index]
    if not partes:
        return None
    if col == "p_titulo" and quienes[0] in p.index:
        e = quienes[0]
        return (f"After round {jornada}, the model gave {e}, the eventual champion, a title "
                f"probability of {comun.porcentaje(p[e])}.")
    return (f"After round {jornada}, the model gave these probabilities to the teams that {evento}: "
            f"{comun.lista(partes)}.")


estilo.encabezado(
    "Serie A season simulator",
    "Title and Champions race",
    "Each line follows one team through the season. It shows the share of simulations in which "
    "the team wins the title, finishes in the top four or goes down.")
st.markdown(
    "At every cutoff the simulator refits the model with the matches played so far and simulates "
    "the rest of the season many times. The simulator uses four Champions League places."
)

evol = comun.leer_csv(RESULTADOS / "evolucion.csv")
if evol is None:
    comun.pendiente("This page needs `resultados/evolucion.csv`, with the probabilities round by round.")
    comun.pie()
    st.stop()

temporadas = sorted(evol.temporada.unique())
defecto = temporadas.index(TEMPORADA_PRUEBA) if TEMPORADA_PRUEBA in temporadas else len(temporadas) - 1
c1, c2 = st.columns(2)
temporada = c1.selectbox("Season", temporadas, index=defecto, format_func=comun.temporada)
col = c2.selectbox("Outcome", list(comun.EVENTOS), format_func=comun.EVENTOS.get)
modelos = sorted(evol.modelo.unique())
modelo = modelos[0]
if len(modelos) > 1:
    principal = modelos.index(comun.MODELO_PRINCIPAL) if comun.MODELO_PRINCIPAL in modelos else 0
    modelo = st.selectbox("Model", modelos, index=principal, format_func=comun.nombre)

sub = evol[(evol.temporada == temporada) & (evol.modelo == modelo)].sort_values(["equipo", "jornada"])
if not len(sub):
    st.info("There are no rows for this season and model in `resultados/evolucion.csv`.")
    comun.pie()
    st.stop()

es_prueba = temporada == TEMPORADA_PRUEBA
if es_prueba:
    estilo.destacado(
        f"<b>{comun.temporada(temporada)} is the test season, and it is already over.</b> These "
        "probabilities were computed after the season ended, as a retrospective exercise. Each "
        "cutoff uses only the matches played before it, so the lines show what the model would "
        "have said at the time, not forecasts that were registered then.", color="azul")
else:
    ultima = sub.jornada.max()
    estilo.destacado(
        f"<b>{comun.temporada(temporada)}.</b> The lines stop after round {ultima}, the last round "
        f"complete in the data (cutoff {comun.fecha(sub[sub.jornada == ultima].fecha_de_corte.iloc[0])}).",
        color="azul")

estilo.seccion(comun.EVENTOS[col], marca=f"Season {comun.temporada(temporada)}")
orden = sub.groupby("equipo")[col].mean().sort_values(ascending=False)
resaltados = st.multiselect("Highlight up to three teams", list(orden.index), default=list(orden.index[:3]),
                            max_selections=3, key=f"resaltar_{temporada}_{col}")
estilo.mostrar(grafica(sub, col, resaltados, "Probability"))
st.caption(f"Model: {comun.nombre(modelo)}. Gray lines are the other teams. "
           "Hover over a line to read the team, the round and the probability.")

if es_prueba:
    estilo.seccion("How the season ended")
    final = comun.leer_csv(RESULTADOS / "prueba" / "posicion_final.csv")
    if final is None:
        comun.pendiente("The real final table needs `resultados/prueba/posicion_final.csv`.")
    else:
        jornadas = sorted(sub.jornada.unique())
        jornada = st.select_slider("Compare with the probabilities after round", jornadas,
                                   value=jornadas[len(jornadas) // 2])
        frase = frase_desenlace(sub, final, col, jornada)
        if frase:
            estilo.destacado(escape(frase))
        st.dataframe(tabla_final(sub, final, col, jornada), hide_index=True, width="stretch",
                     height=36 * len(final) + 40,
                     column_config={"Final position": st.column_config.NumberColumn("Pos.", width="small"),
                                    "Points": st.column_config.NumberColumn("Points", width="small")})
        st.caption("Real final positions and points, read from `resultados/prueba/posicion_final.csv`.")

comun.pie()
