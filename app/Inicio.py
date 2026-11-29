"""Anatomy of a Scudetto: archivo principal de la aplicación de Streamlit.

Arma la navegación y muestra la portada. La aplicación no ajusta modelos: solo lee
archivos de resultados/, con rutas relativas a este archivo.
"""
import hashlib
import importlib.util
import sys
from pathlib import Path

import streamlit as st

APP = Path(__file__).resolve().parent
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

# Módulos propios de la aplicación, en orden de dependencias: estilo importa comun.
MODULOS_PROPIOS = ("comun", "estilo")


def modulos_frescos() -> None:
    """Deja en sys.modules la versión en disco de los módulos propios.

    Streamlit vuelve a ejecutar los scripts de página en cada corrida, pero los módulos
    importados quedan en sys.modules. Tras un git pull en Streamlit Community Cloud, una
    página nueva podía llamar a una función que el comun viejo no tenía. Aquí cada corrida
    compara el contenido y la ruta de cada archivo con los del módulo cargado. Si cambió,
    o si el módulo cargado viene de otra carpeta, lo saca de sys.modules y lo importa de
    nuevo, junto con todos los que vienen después en MODULOS_PROPIOS, que dependen de él.
    Las páginas hacen `import comun` después de esto, así que reciben el módulo fresco.
    """
    recargar = False
    for nombre in MODULOS_PROPIOS:
        ruta = APP / f"{nombre}.py"
        firma = (str(ruta), hashlib.sha256(ruta.read_bytes()).hexdigest())
        modulo = sys.modules.get(nombre)
        recargar = recargar or modulo is None or getattr(modulo, "_firma_en_disco", None) != firma
        if recargar:
            # Se carga desde la ruta exacta, así no importa qué otra carpeta esté en sys.path.
            spec = importlib.util.spec_from_file_location(nombre, ruta)
            modulo = importlib.util.module_from_spec(spec)
            sys.modules[nombre] = modulo
            try:
                spec.loader.exec_module(modulo)
            except BaseException:
                sys.modules.pop(nombre, None)
                raise
            modulo._firma_en_disco = firma


modulos_frescos()

import comun  # noqa: E402
import estilo  # noqa: E402

RESULTADOS = comun.raiz_resultados(__file__)
PRINCIPAL = comun.MODELO_PRINCIPAL
BASE = "frecuencias"

st.set_page_config(page_title="Anatomy of a Scudetto", layout="wide")
estilo.aplicar()


def intervalo(fila, inf: str = "rps_inf", sup: str = "rps_sup") -> str:
    return f"95 % interval {comun.f4(fila[inf])} to {comun.f4(fila[sup])}"


def cifras_clave(df, papel: str, temporada: str, medida_una_vez: bool) -> None:
    """Tres tarjetas leídas de metricas.csv: la temporada, el modelo principal y la referencia."""
    final = "measured once." if medida_una_vez else "used to choose the settings."
    items = [{"etiqueta": papel, "valor": temporada, "color": "azul",
              "nota": f"{int(df.partidos.max())} matches, predicted round by round and {final}"}]
    for modelo, etiqueta, color in [(PRINCIPAL, "Main model, RPS", "rojo"), (BASE, "Naive baseline, RPS", "gris")]:
        fila = df[df.modelo == modelo]
        if len(fila):
            f = fila.iloc[0]
            items.append({"etiqueta": etiqueta, "valor": comun.f4(f.rps), "color": color,
                          "nota": f"{f.Model}. {intervalo(f)}. Lower is better."})
    estilo.tarjetas(items)


def frases_pareadas(ev: dict) -> str:
    """Una frase por referencia que no sea la ingenua, armada con el intervalo de la diferencia."""
    hiper = ev["hiperparametros"]
    comp = ev["comparacion"]
    filas = comp[(comp.modelo == PRINCIPAL) & (comp.referencia != BASE)]
    frases = []
    for r in filas.itertuples():
        ref = comun.nombre(r.referencia, hiper)
        cifra = (f"{comun.con_signo(r.dif_rps)} (95 % interval {comun.con_signo(r.dif_rps_inf)} "
                 f"to {comun.con_signo(r.dif_rps_sup)})")
        corta = comun.lectura_corta(r.dif_rps_inf, r.dif_rps_sup, True)
        cierre = {"tied": "and the interval includes zero, so the two stay tied",
                  "better": "so the main model scores better",
                  "worse": f"so {ref} scores better"}[corta]
        frases.append(f"Against {ref}, the RPS difference of the main model is {cifra}, {cierre}.")
    return " ".join(frases)


def resultado(ev: dict, papel: str, temporada: str) -> None:
    df = comun.con_nombres(ev["metricas"], ev["hiperparametros"])
    estilo.seccion(
        "How the models scored",
        "The ranked probability score (RPS) measures how far each forecast of home win, draw and "
        "away win fell from the result. It runs from 0 to 1, and lower is better.",
        marca=f"{papel} {temporada}")
    texto = comun.veredicto(df, "rps_inf", "rps_sup", menor_mejor=True)
    if texto:
        p = df[df.modelo == PRINCIPAL].iloc[0]
        estilo.destacado(f"<b>{p.Model}</b>, the main model, has RPS {comun.f4(p.rps)}, with a 95 % interval "
                         f"from {comun.f4(p.rps_inf)} to {comun.f4(p.rps_sup)}. {texto}")
    estilo.mostrar(estilo.grafica_intervalos(df, "rps", "rps_inf", "rps_sup", "RPS (lower is better)"))
    st.caption(f"Each point is the average over {int(df.partidos.max())} matches, and each bar is a "
               "95 % interval. The shaded band is the interval of the main model, so a bar that "
               "reaches it overlaps with it.")
    pareadas = frases_pareadas(ev)
    if pareadas:
        st.markdown("A paired comparison on the same matches is a sharper test. " + pareadas)


def portada() -> None:
    estilo.encabezado(
        "Serie A season simulator",
        "Anatomy of a <em>Scudetto</em>",
        "A season simulator for Serie A, the Italian top division. It estimates how strong each "
        "team is in attack and in defence from past match results. Then it plays out the rest of "
        "the season many times, so it can say how often each team wins the title, finishes in "
        "the Champions League places or goes down.")

    validacion = comun.cargar_evaluacion(RESULTADOS / "validacion")
    prueba = comun.cargar_evaluacion(RESULTADOS / "prueba")
    ev, papel = (prueba, "Test season") if prueba else (validacion, "Validation season")
    if ev:
        t = comun.temporada(ev["meta"]["temporada"])
        cifras_clave(comun.con_nombres(ev["metricas"], ev["hiperparametros"]), papel, t, bool(prueba))
        resultado(ev, papel, t)

    estilo.seccion("Pages")
    st.page_link(COMPARACION, label="Model comparison", icon=":material/leaderboard:")
    st.caption("How well each model predicted match results, with 95 % intervals, paired "
               "differences and a calibration curve.")
    st.page_link(CARRERA, label="Title and Champions race", icon=":material/show_chart:")
    st.caption("The probability of the title, of the top four and of relegation for every team, "
               "round by round.")
    st.page_link(PRONOSTICO, label="2026/27 forecast", icon=":material/table_chart:")
    st.caption("The registered forecast for the season in progress, with final points and "
               "final positions.")

    estilo.seccion("How it works")
    st.markdown(
        "Several models compete for the job. The main one is the hierarchical Bayesian model of "
        "Baio and Blangiardo (2010), which its authors applied to Serie A. It is compared with the "
        "Dixon-Coles model, with Elo ratings and with a naive baseline that always predicts the "
        "historical shares of home wins, draws and away wins."
    )
    partes = ["Every model predicts each round using only the matches played before it, as a "
              "forecaster would have done at the time."]
    if validacion:
        partes.append("Hyperparameters were chosen on the "
                      f"{comun.temporada(validacion['meta']['temporada'])} season (validation).")
    if prueba:
        partes.append(f"The models were then measured once on the {comun.temporada(prueba['meta']['temporada'])} "
                      "season (test), with settings fixed in an earlier commit.")
    else:
        partes.append("The measurement on the reserved test season is pending.")
    st.markdown(" ".join(partes))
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
