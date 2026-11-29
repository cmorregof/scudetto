"""Model comparison: RPS, log-verosimilitud, diferencias frente a las referencias y calibración.

Lee resultados/prueba/ (2025/26, medida una sola vez) como resultado principal cuando
existe, y resultados/validacion/ (2024/25) como secundario. Todo texto con cifras o con
veredictos se arma a partir de esos archivos.
"""
import altair as alt
import pandas as pd
import streamlit as st

import comun

RESULTADOS = comun.raiz_resultados(__file__)
PRINCIPAL = comun.MODELO_PRINCIPAL
EJE_Y = alt.Axis(labelLimit=220, labelFontSize=12)


def f4(x: float) -> str:
    return f"{x:.4f}"


def lista(nombres: list[str]) -> str:
    if len(nombres) <= 1:
        return "".join(nombres)
    return ", ".join(nombres[:-1]) + " and " + nombres[-1]


def con_nombres(metricas: pd.DataFrame, hiper: dict | None) -> pd.DataFrame:
    df = metricas.copy()
    df["Model"] = [comun.nombre(m, hiper) for m in df.modelo]
    df["Group"] = [comun.grupo(m) for m in df.modelo]
    return df


def veredicto(df: pd.DataFrame, col: str, inf: str, sup: str, menor_mejor: bool) -> str | None:
    """Frase sobre el modelo principal, según si su intervalo se solapa con el de cada otro."""
    if PRINCIPAL not in set(df.modelo):
        return None
    p = df[df.modelo == PRINCIPAL].iloc[0]
    otros = df[df.modelo != PRINCIPAL]
    solapa = otros[(otros[inf] <= p[sup]) & (otros[sup] >= p[inf])]
    mejor_que_el = otros[otros[sup] < p[inf]] if menor_mejor else otros[otros[inf] > p[sup]]
    peor_que_el = otros[otros[inf] > p[sup]] if menor_mejor else otros[otros[sup] < p[inf]]
    frases = []
    if len(solapa):
        frases.append(f"Its interval overlaps with those of {lista(list(solapa.Model))}, "
                      "so on this measure they are tied.")
    if len(peor_que_el):
        frases.append(f"It does clearly better than {lista(list(peor_que_el.Model))}, "
                      "because the intervals do not overlap.")
    if len(mejor_que_el):
        frases.append(f"{lista(list(mejor_que_el.Model))} clearly beat it, "
                      "because the intervals do not overlap.")
    return " ".join(frases)


def grafica_intervalos(df: pd.DataFrame, col: str, inf: str, sup: str, titulo: str,
                       menor_mejor: bool) -> alt.Chart:
    orden = list(df.sort_values(col, ascending=menor_mejor).Model)
    color = alt.Color("Group:N", title=None,
                      scale=alt.Scale(domain=list(comun.COLOR_GRUPO), range=list(comun.COLOR_GRUPO.values())),
                      legend=alt.Legend(orient="bottom", labelLimit=200))
    base = alt.Chart(df).encode(y=alt.Y("Model:N", sort=orden, title=None, axis=EJE_Y))
    tooltip = [alt.Tooltip("Model:N"), alt.Tooltip(f"{col}:Q", title=titulo, format=".4f"),
               alt.Tooltip(f"{inf}:Q", title="95 % low", format=".4f"),
               alt.Tooltip(f"{sup}:Q", title="95 % high", format=".4f")]
    barras = base.mark_rule(strokeWidth=2.5).encode(
        x=alt.X(f"{inf}:Q", title=titulo, scale=alt.Scale(zero=False)), x2=f"{sup}:Q", color=color,
        tooltip=tooltip)
    puntos = base.mark_point(filled=True, size=90, opacity=1).encode(
        x=f"{col}:Q", color=color, tooltip=tooltip)
    return (barras + puntos).properties(height=36 * len(df) + 40)


def lectura(inf: float, sup: float, menor_mejor: bool) -> str:
    if inf <= 0 <= sup:
        return "Tied: interval includes zero"
    mejor = sup < 0 if menor_mejor else inf > 0
    return "Better than the reference" if mejor else "Worse than the reference"


def tabla_metricas(df: pd.DataFrame) -> pd.DataFrame:
    t = df.sort_values("rps")
    return pd.DataFrame({
        "Model": t.Model,
        "Matches": t.partidos,
        "RPS": t.rps.map(f4),
        "RPS 95 % interval": [f"{f4(a)} to {f4(b)}" for a, b in zip(t.rps_inf, t.rps_sup)],
        "Log-likelihood": t.log_verosimilitud.map(f4),
        "Log-likelihood 95 % interval": [f"{f4(a)} to {f4(b)}" for a, b in zip(t.logv_inf, t.logv_sup)],
    })


def seccion_diferencias(ev: dict, clave: str) -> None:
    hiper = ev["hiperparametros"]
    comp = ev["comparacion"].copy()
    comp["Model"] = [comun.nombre(m, hiper) for m in comp.modelo]
    comp["Reference"] = [comun.nombre(m, hiper) for m in comp.referencia]
    comp["Group"] = [comun.grupo(m) for m in comp.modelo]
    st.subheader("Differences against the references")
    st.markdown(
        "The intervals above treat each model on its own. A paired comparison is sharper, because "
        "both models predict the same matches and the luck of each round cancels out. Each row "
        "below is the average difference per match, model minus reference, with its own 95 % "
        "interval. A negative RPS difference and a positive log-likelihood difference favour the model."
    )
    referencias = list(dict.fromkeys(comp.Reference))
    ref = st.selectbox("Reference", referencias, key=f"ref_{clave}")
    sub = comp[comp.Reference == ref].copy()
    sub["Reading"] = [lectura(a, b, True) for a, b in zip(sub.dif_rps_inf, sub.dif_rps_sup)]

    principal = sub[sub.modelo == PRINCIPAL]
    if len(principal):
        r = principal.iloc[0]
        st.markdown(
            f"**{comun.nombre(PRINCIPAL)} minus {ref}.** RPS difference {f4(r.dif_rps)} "
            f"(95 % interval {f4(r.dif_rps_inf)} to {f4(r.dif_rps_sup)}): "
            f"{lectura(r.dif_rps_inf, r.dif_rps_sup, True).lower()}. "
            f"Log-likelihood difference {f4(r.dif_logv)} "
            f"({f4(r.dif_logv_inf)} to {f4(r.dif_logv_sup)}): "
            f"{lectura(r.dif_logv_inf, r.dif_logv_sup, False).lower()}."
        )

    orden = list(sub.sort_values("dif_rps").Model)
    color = alt.Color("Group:N", title=None,
                      scale=alt.Scale(domain=list(comun.COLOR_GRUPO), range=list(comun.COLOR_GRUPO.values())),
                      legend=alt.Legend(orient="bottom", labelLimit=200))
    base = alt.Chart(sub).encode(y=alt.Y("Model:N", sort=orden, title=None, axis=EJE_Y))
    tooltip = [alt.Tooltip("Model:N"), alt.Tooltip("dif_rps:Q", title="RPS difference", format=".4f"),
               alt.Tooltip("dif_rps_inf:Q", title="95 % low", format=".4f"),
               alt.Tooltip("dif_rps_sup:Q", title="95 % high", format=".4f"), alt.Tooltip("Reading:N")]
    cero = alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(color=comun.GRIS, strokeDash=[4, 3]).encode(x="x:Q")
    barras = base.mark_rule(strokeWidth=2.5).encode(
        x=alt.X("dif_rps_inf:Q", title="RPS difference, model minus reference"),
        x2="dif_rps_sup:Q", color=color, tooltip=tooltip)
    puntos = base.mark_point(filled=True, size=90, opacity=1).encode(x="dif_rps:Q", color=color,
                                                                     tooltip=tooltip)
    st.altair_chart((cero + barras + puntos).properties(height=36 * len(sub) + 40), width="stretch")

    tabla = pd.DataFrame({
        "Model": sub.Model,
        "RPS difference": sub.dif_rps.map(f4),
        "RPS 95 % interval": [f"{f4(a)} to {f4(b)}" for a, b in zip(sub.dif_rps_inf, sub.dif_rps_sup)],
        "RPS reading": sub.Reading,
        "Log-likelihood difference": sub.dif_logv.map(f4),
        "Log-likelihood 95 % interval": [f"{f4(a)} to {f4(b)}"
                                         for a, b in zip(sub.dif_logv_inf, sub.dif_logv_sup)],
        "Log-likelihood reading": [lectura(a, b, False) for a, b in zip(sub.dif_logv_inf, sub.dif_logv_sup)],
    })
    st.dataframe(tabla, hide_index=True, width="stretch")


def seccion_calibracion(ev: dict, clave: str) -> None:
    hiper = ev["hiperparametros"]
    cal = ev["calibracion"].copy()
    cal["Model"] = [comun.nombre(m, hiper) for m in cal.modelo]
    st.subheader("Calibration")
    st.markdown(
        "A well calibrated model is right about as often as it says. Every predicted probability "
        "of home win, draw and away win goes into a bin of width one tenth, and the curve compares "
        "the average forecast in each bin with how often that outcome happened. Points on the "
        "dashed diagonal are perfectly calibrated. Larger points hold more forecasts, and small "
        "bins at the extremes are noisy."
    )
    modelos = list(dict.fromkeys(cal.modelo))
    nombres = [comun.nombre(m, hiper) for m in modelos]
    defecto = [comun.nombre(m, hiper) for m in [PRINCIPAL, "dixon_coles", "frecuencias"] if m in modelos]
    elegidos = st.multiselect("Models (up to four)", nombres, default=defecto, max_selections=4,
                              key=f"cal_{clave}")
    if not elegidos:
        st.caption("Pick at least one model to draw the curve.")
        return
    if comun.nombre(PRINCIPAL, hiper) in elegidos:
        elegidos = [comun.nombre(PRINCIPAL, hiper)] + [e for e in elegidos if e != comun.nombre(PRINCIPAL, hiper)]
    sub = cal[cal.Model.isin(elegidos)]
    color = alt.Color("Model:N", title=None, sort=elegidos,
                      scale=alt.Scale(domain=elegidos,
                                      range=[comun.ROJO, comun.AZUL, comun.MORADO, comun.GRIS][:len(elegidos)]),
                      legend=alt.Legend(orient="bottom", columns=2))
    diagonal = alt.Chart(pd.DataFrame({"x": [0, 1], "y": [0, 1]})).mark_line(
        color=comun.GRIS, strokeDash=[4, 3]).encode(x="x:Q", y="y:Q")
    tooltip = [alt.Tooltip("Model:N"),
               alt.Tooltip("probabilidad_pronosticada:Q", title="Average forecast", format=".3f"),
               alt.Tooltip("frecuencia_observada:Q", title="Observed frequency", format=".3f"),
               alt.Tooltip("n:Q", title="Forecasts in bin")]
    x = alt.X("probabilidad_pronosticada:Q", title="Forecast probability", scale=alt.Scale(domain=[0, 1]))
    y = alt.Y("frecuencia_observada:Q", title="Observed frequency", scale=alt.Scale(domain=[0, 1]))
    lineas = alt.Chart(sub).mark_line(strokeWidth=2).encode(x=x, y=y, color=color, detail="Model:N")
    puntos = alt.Chart(sub).mark_point(filled=True, opacity=1).encode(
        x=x, y=y, color=color, size=alt.Size("n:Q", title="Forecasts in bin", legend=None,
                                             scale=alt.Scale(range=[20, 260])), tooltip=tooltip)
    st.altair_chart((diagonal + lineas + puntos).properties(height=420), width="stretch")


def seccion_diagnosticos(ev: dict) -> None:
    diag = ev.get("diagnosticos")
    if diag is None or not len(diag):
        return
    d = diag[diag.modelo == PRINCIPAL] if "modelo" in diag else diag
    if not len(d):
        return
    with st.expander("MCMC diagnostics of the hierarchical model"):
        st.markdown(
            f"The hierarchical model was refitted before each of {d.jornada.nunique()} rounds. "
            f"Across those fits the largest R-hat is {d.rhat_max.max():.3f}, "
            f"the smallest bulk effective sample size is {d.ess_bulk_min.min():.0f}, "
            f"the smallest tail effective sample size is {d.ess_tail_min.min():.0f}, "
            f"and there were {int(d.divergencias.sum())} divergent transitions in total."
        )
        st.dataframe(d.drop(columns=["modelo"], errors="ignore").rename(columns={
            "jornada": "Round", "rhat_max": "Max R-hat", "ess_bulk_min": "Min bulk ESS",
            "ess_tail_min": "Min tail ESS", "divergencias": "Divergences", "sorteos": "Draws"}),
            hide_index=True, width="stretch")


def glosario(ev: dict) -> None:
    hiper = ev["hiperparametros"]
    with st.expander("The models in this comparison"):
        for m in ev["metricas"].modelo:
            texto = comun.descripcion(m, hiper)
            if m == PRINCIPAL and hiper and hiper.get(m, {}).get("version") == "mezcla":
                texto += " This is the mixture version of the paper, which limits how far team effects shrink to the average."
            st.markdown(f"**{comun.nombre(m, hiper)}.** {texto}")


def evaluacion(ev: dict, clave: str, descripcion: str) -> None:
    hiper = ev["hiperparametros"]
    df = con_nombres(ev["metricas"], hiper)
    st.markdown(descripcion)
    glosario(ev)

    st.subheader("Ranked probability score")
    st.markdown(
        "The ranked probability score (RPS) compares the predicted probabilities of home win, draw "
        "and away win with what happened, and it respects their order: calling a draw when the "
        "home side wins costs less than calling an away win. It runs from 0 to 1, and lower is "
        f"better. Each point is the average over {int(df.partidos.max())} matches. The bar is a 95 % "
        "interval from a bootstrap that resamples whole rounds."
    )
    texto = veredicto(df, "rps", "rps_inf", "rps_sup", menor_mejor=True)
    if texto:
        p = df[df.modelo == PRINCIPAL].iloc[0]
        st.markdown(f"**{p.Model}:** RPS {f4(p.rps)}, 95 % interval {f4(p.rps_inf)} to "
                    f"{f4(p.rps_sup)}. {texto}")
    st.altair_chart(grafica_intervalos(df, "rps", "rps_inf", "rps_sup", "RPS (lower is better)", True),
                    width="stretch")

    st.subheader("Log-likelihood")
    st.markdown(
        "The log-likelihood is the average logarithm of the probability each model gave to the "
        "result that happened. Higher, that is closer to zero, is better. It punishes a confident "
        "miss much harder than the RPS does."
    )
    texto = veredicto(df, "log_verosimilitud", "logv_inf", "logv_sup", menor_mejor=False)
    if texto:
        p = df[df.modelo == PRINCIPAL].iloc[0]
        st.markdown(f"**{p.Model}:** log-likelihood {f4(p.log_verosimilitud)}, 95 % interval "
                    f"{f4(p.logv_inf)} to {f4(p.logv_sup)}. {texto}")
    st.altair_chart(grafica_intervalos(df, "log_verosimilitud", "logv_inf", "logv_sup",
                                       "Log-likelihood (higher is better)", False), width="stretch")

    with st.expander("Table of scores"):
        st.dataframe(tabla_metricas(df), hide_index=True, width="stretch")

    seccion_diferencias(ev, clave)
    seccion_calibracion(ev, clave)
    seccion_diagnosticos(ev)


st.title("Model comparison")
st.markdown(
    "The main model is the hierarchical Bayesian model of Baio and Blangiardo (2010). "
    "It is judged against two other models of match results, Dixon-Coles and Elo, with a "
    "variant of each, against the average of three of them, and against a naive baseline of "
    "historical frequencies. Before each round, every model is fitted only with the matches "
    "played earlier, and then it predicts that round. When the intervals of two models overlap, "
    "this page calls them tied. The paired differences further down are a sharper test."
)

prueba = comun.cargar_evaluacion(RESULTADOS / "prueba")
validacion = comun.cargar_evaluacion(RESULTADOS / "validacion")

pestañas, contenidos = [], []
if prueba:
    t = comun.temporada(prueba["meta"]["temporada"])
    pestañas.append(f"Test season {t} (main result)")
    contenidos.append((prueba, "prueba",
        f"**Test season {t}, the main result.** This season was held out while the models were "
        "built and tuned, and it was measured a single time. The settings it used were fixed "
        f"before that run, in commit {comun.enlace_commit(prueba['meta'].get('commit_previo'))}."))
if validacion:
    t = comun.temporada(validacion["meta"]["temporada"])
    papel = "secondary result" if prueba else "current result"
    pestañas.append(f"Validation season {t} ({papel})")
    contenidos.append((validacion, "validacion",
        f"**Validation season {t}, the {papel}.** The settings of every model, such as how fast "
        "Elo ratings move or how much weight Dixon-Coles gives to recent matches, were chosen "
        "here by lowest RPS. For that reason these scores can be optimistic."))

if not contenidos:
    comun.pendiente("No model evaluation has been found in `resultados/`.")
else:
    if not prueba:
        comun.pendiente("The test season, measured once, is not in `resultados/prueba/` yet.")
    for pestaña, (ev, clave, descripcion) in zip(st.tabs(pestañas), contenidos):
        with pestaña:
            evaluacion(ev, clave, descripcion)

comun.pie()
