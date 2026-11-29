"""Model comparison: RPS, diferencias pareadas, log-verosimilitud y calibración.

Lee resultados/prueba/ (2025/26, medida una sola vez) como resultado principal cuando
existe, y resultados/validacion/ (2024/25) como secundario. Todo texto con cifras o con
veredictos se arma a partir de esos archivos.
"""
import altair as alt
import pandas as pd
import streamlit as st

import comun
import estilo

RESULTADOS = comun.raiz_resultados(__file__)
PRINCIPAL = comun.MODELO_PRINCIPAL
f4, con_signo = comun.f4, comun.con_signo


def rango(a: float, b: float, signo: bool = False) -> str:
    f = con_signo if signo else f4
    return f"{f(a)} to {f(b)}"


def frase_principal(df: pd.DataFrame, col: str, inf: str, sup: str, medida: str, menor_mejor: bool) -> None:
    """Lectura de la gráfica: la cifra del modelo principal y con quién queda empatado."""
    texto = comun.veredicto(df, inf, sup, menor_mejor=menor_mejor)
    if texto:
        p = df[df.modelo == PRINCIPAL].iloc[0]
        estilo.destacado(f"<b>{p.Model}</b> has {medida} {f4(p[col])}, with a 95 % interval from "
                         f"{rango(p[inf], p[sup])}. {texto}")


def tabla_metricas(df: pd.DataFrame) -> pd.DataFrame:
    t = df.sort_values("rps")
    return pd.DataFrame({
        "Model": t.Model,
        "Matches": t.partidos,
        "RPS": t.rps.map(f4),
        "RPS, 95 % interval": [rango(a, b) for a, b in zip(t.rps_inf, t.rps_sup)],
        "Log-likelihood": t.log_verosimilitud.map(f4),
        "Log-likelihood, 95 % interval": [rango(a, b) for a, b in zip(t.logv_inf, t.logv_sup)],
    })


def seccion_rps(df: pd.DataFrame) -> None:
    estilo.seccion(
        "Ranked probability score",
        "The RPS measures how far each forecast of home win, draw and away win fell from the "
        "result. It runs from 0 to 1, and lower is better.")
    frase_principal(df, "rps", "rps_inf", "rps_sup", "RPS", True)
    estilo.mostrar(estilo.grafica_intervalos(df, "rps", "rps_inf", "rps_sup", "RPS (lower is better)"))
    st.caption(f"Each point is the average over {int(df.partidos.max())} matches. The shaded band is "
               "the 95 % interval of the main model, so a bar that reaches it overlaps with it.")
    with st.expander("How to read the RPS"):
        st.markdown(
            "The ranked probability score compares the predicted probabilities of home win, draw "
            "and away win with what happened, and it respects their order. For example, calling a "
            "draw when the home side wins costs less than calling an away win. The bar is a 95 % "
            "interval from a bootstrap that resamples whole rounds."
        )


def seccion_diferencias(ev: dict, clave: str) -> None:
    hiper = ev["hiperparametros"]
    comp = ev["comparacion"].copy()
    comp["Model"] = [comun.nombre(m, hiper) for m in comp.modelo]
    comp["Reference"] = [comun.nombre(m, hiper) for m in comp.referencia]
    comp["Reading"] = [comun.lectura(a, b, True) for a, b in zip(comp.dif_rps_inf, comp.dif_rps_sup)]
    comp["_rotulo"] = [f"{con_signo(d)} · {comun.lectura_corta(a, b, True)}"
                       for d, a, b in zip(comp.dif_rps, comp.dif_rps_inf, comp.dif_rps_sup)]
    estilo.seccion(
        "Paired differences",
        "The intervals above treat each model on its own. A paired comparison is sharper, because "
        "both models predict the same matches and the luck of each round cancels out.")
    st.markdown(
        "Each row is the average RPS difference per match, model minus reference, with its own "
        "95 % interval. A negative difference favours the model. When the interval includes zero, "
        "the two are tied."
    )

    principal = comp[comp.modelo == PRINCIPAL]
    if len(principal):
        nombre_p = comun.nombre(PRINCIPAL, hiper)
        st.markdown(f"#### {nombre_p} against each reference")
        frases = [f"<b>Minus {r.Reference}</b>, the RPS difference is {con_signo(r.dif_rps)} "
                  f"(95 % interval {rango(r.dif_rps_inf, r.dif_rps_sup, True)}). {r.Reading}."
                  for r in principal.itertuples()]
        estilo.destacado("<br>".join(frases))
        filas = principal.assign(Fila=["minus " + r for r in principal.Reference])
        estilo.mostrar(estilo.grafica_intervalos(
            filas, "dif_rps", "dif_rps_inf", "dif_rps_sup", "RPS difference, main model minus reference",
            etiqueta="_rotulo", nombre="Fila", resaltar=None, banda=False, cero=True,
            color_fijo=comun.ROJO))

    st.markdown("#### Every model against one reference")
    referencias = list(dict.fromkeys(comp.Reference))
    ref = st.selectbox("Reference", referencias, key=f"ref_{clave}")
    sub = comp[comp.Reference == ref].copy()
    estilo.mostrar(estilo.grafica_intervalos(
        sub, "dif_rps", "dif_rps_inf", "dif_rps_sup", f"RPS difference, model minus {ref}",
        etiqueta="_rotulo", banda=False, cero=True))
    with st.expander(f"Table of differences against {ref}"):
        st.markdown("A negative RPS difference and a positive log-likelihood difference favour the model.")
        orden = sub.sort_values("dif_rps")
        tabla = pd.DataFrame({
            "Model": orden.Model,
            "RPS difference": orden.dif_rps.map(con_signo),
            "RPS, 95 % interval": [rango(a, b, True) for a, b in zip(orden.dif_rps_inf, orden.dif_rps_sup)],
            "RPS reading": orden.Reading,
            "Log-likelihood difference": orden.dif_logv.map(con_signo),
            "Log-likelihood, 95 % interval": [rango(a, b, True)
                                              for a, b in zip(orden.dif_logv_inf, orden.dif_logv_sup)],
            "Log-likelihood reading": [comun.lectura(a, b, False)
                                       for a, b in zip(orden.dif_logv_inf, orden.dif_logv_sup)],
        })
        st.dataframe(tabla, hide_index=True, width="stretch")


def seccion_logv(df: pd.DataFrame) -> None:
    estilo.seccion(
        "Log-likelihood",
        "The log-likelihood is the average logarithm of the probability each model gave to the "
        "result that happened. Higher, that is closer to zero, is better.")
    frase_principal(df, "log_verosimilitud", "logv_inf", "logv_sup", "log-likelihood", False)
    estilo.mostrar(estilo.grafica_intervalos(df, "log_verosimilitud", "logv_inf", "logv_sup",
                                             "Log-likelihood (higher is better)", ascendente=False))
    st.caption("It punishes a confident miss much harder than the RPS does.")


def colores_calibracion(modelos: list[str]) -> list[str]:
    """El color de cada grupo; si hay más de un modelo azul, los siguientes van en tintes."""
    tintes = iter([comun.AZUL, estilo.AZUL_MEDIO, "#A9BFD8", "#C9D6E5"])
    return [next(tintes) if comun.grupo(m) == "Other models" else estilo.color_de(m) for m in modelos]


def seccion_calibracion(ev: dict, clave: str) -> None:
    hiper = ev["hiperparametros"]
    cal = ev["calibracion"].copy()
    cal["Model"] = [comun.nombre(m, hiper) for m in cal.modelo]
    estilo.seccion(
        "Calibration",
        "A well calibrated model is right about as often as it says. Points on the dashed "
        "diagonal are perfectly calibrated.")
    modelos = list(dict.fromkeys(cal.modelo))
    por_nombre = {comun.nombre(m, hiper): m for m in modelos}
    defecto = [comun.nombre(m, hiper) for m in [PRINCIPAL, "dixon_coles", "frecuencias"] if m in modelos]
    elegidos = st.multiselect("Models (up to four)", list(por_nombre), default=defecto, max_selections=4,
                              key=f"cal_{clave}")
    if not elegidos:
        st.caption("Pick at least one model to draw the curve.")
        return
    if comun.nombre(PRINCIPAL, hiper) in elegidos:
        elegidos = [comun.nombre(PRINCIPAL, hiper)] + [e for e in elegidos if e != comun.nombre(PRINCIPAL, hiper)]
    sub = cal[cal.Model.isin(elegidos)]
    color = alt.Color("Model:N", title=None, sort=elegidos,
                      scale=alt.Scale(domain=elegidos, range=colores_calibracion([por_nombre[e] for e in elegidos])),
                      legend=alt.Legend(orient="top", direction="horizontal", columns=2, symbolType="circle"))
    diagonal = alt.Chart(pd.DataFrame({"x": [0, 1], "y": [0, 1]})).mark_line(
        color=estilo.TINTA_TENUE, strokeDash=[3, 3], strokeWidth=1.2).encode(x="x:Q", y="y:Q")
    tooltip = [alt.Tooltip("Model:N"),
               alt.Tooltip("probabilidad_pronosticada:Q", title="Average forecast", format=".3f"),
               alt.Tooltip("frecuencia_observada:Q", title="Observed frequency", format=".3f"),
               alt.Tooltip("n:Q", title="Forecasts in bin")]
    eje = alt.Axis(format="%", tickCount=5, domain=False, ticks=False)
    x = alt.X("probabilidad_pronosticada:Q", title="Forecast probability", scale=alt.Scale(domain=[0, 1]), axis=eje)
    y = alt.Y("frecuencia_observada:Q", title="Observed frequency", scale=alt.Scale(domain=[0, 1]), axis=eje)
    lineas = alt.Chart(sub).mark_line(strokeWidth=2).encode(x=x, y=y, color=color, detail="Model:N")
    puntos = alt.Chart(sub).mark_point(filled=True, opacity=1, stroke=comun.FONDO, strokeWidth=1).encode(
        x=x, y=y, color=color, size=alt.Size("n:Q", title="Forecasts in bin", legend=None,
                                             scale=alt.Scale(range=[30, 280])), tooltip=tooltip)
    estilo.mostrar((diagonal + lineas + puntos).properties(height=400))
    st.caption("Larger points hold more forecasts, and small bins at the extremes are noisy.")
    with st.expander("How the curve is built"):
        st.markdown(
            "Every predicted probability of home win, draw and away win goes into a bin of width "
            "one tenth. The curve compares the average forecast in each bin with how often that "
            "outcome happened."
        )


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
        st.dataframe(
            d.drop(columns=["modelo"], errors="ignore").rename(columns={
                "jornada": "Round", "rhat_max": "Max R-hat", "ess_bulk_min": "Min bulk ESS",
                "ess_tail_min": "Min tail ESS", "divergencias": "Divergences", "sorteos": "Draws"}),
            hide_index=True, width="stretch",
            column_config={"Max R-hat": st.column_config.NumberColumn(format="%.3f"),
                           "Min bulk ESS": st.column_config.NumberColumn(format="%.0f"),
                           "Min tail ESS": st.column_config.NumberColumn(format="%.0f")})


def glosario(ev: dict) -> None:
    hiper = ev["hiperparametros"]
    with st.expander("The models in this comparison"):
        for m in ev["metricas"].modelo:
            texto = comun.descripcion(m, hiper)
            if m == PRINCIPAL and hiper and hiper.get(m, {}).get("version") == "mezcla":
                texto += " This is the mixture version of the paper, which limits how far team effects shrink to the average."
            st.markdown(f"**{comun.nombre(m, hiper)}.** {texto}")


def evaluacion(ev: dict, descripcion: str, clave: str) -> None:
    hiper = ev["hiperparametros"]
    df = comun.con_nombres(ev["metricas"], hiper)
    st.markdown(descripcion)
    estilo.leyenda([g for g in comun.COLOR_GRUPO if g in set(df.Group)])

    seccion_rps(df)
    seccion_diferencias(ev, clave)
    seccion_logv(df)
    seccion_calibracion(ev, clave)

    estilo.seccion("Detail")
    with st.expander("Table of scores"):
        st.dataframe(tabla_metricas(df), hide_index=True, width="stretch")
    glosario(ev)
    seccion_diagnosticos(ev)


estilo.encabezado(
    "Serie A season simulator",
    "Model comparison",
    "The main model is the hierarchical Bayesian model of Baio and Blangiardo (2010). It is judged "
    "against Dixon-Coles and Elo, with a variant of each, against the average of three of them, "
    "and against a naive baseline of historical frequencies.")
st.markdown(
    "Before each round, every model is fitted only with the matches played earlier, and then it "
    "predicts that round. When the intervals of two models overlap, this page calls them tied. "
    "The paired differences further down are a sharper test."
)

prueba = comun.cargar_evaluacion(RESULTADOS / "prueba")
validacion = comun.cargar_evaluacion(RESULTADOS / "validacion")

pestañas, contenidos = [], []
if prueba:
    t = comun.temporada(prueba["meta"]["temporada"])
    pestañas.append(f"Test season {t} (main result)")
    contenidos.append((prueba, "prueba",
        f"**Test season {t}, the main result.** This season was held out while the models were "
        "built and tuned, and it was measured a single time. The code and settings it used are "
        f"those of commit {comun.enlace_commit(prueba['meta'].get('commit_previo'))}, recorded "
        "before that run."))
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
            evaluacion(ev, descripcion, clave)

comun.pie()
