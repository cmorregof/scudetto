"""Sistema visual compartido: tipografía, tarjetas, encabezados y tema de las gráficas.

Todo lo que una página necesita para verse como las demás está aquí. `aplicar()` se llama
una vez en Inicio.py, antes de la navegación, y vale para todas las páginas. Las demás
funciones dibujan piezas sueltas, de modo que una página nueva solo tiene que llamarlas.

Código de color de las gráficas: rojo para el modelo principal, morado para el promedio,
gris para la referencia ingenua y azul para los demás modelos.
"""
from __future__ import annotations

from html import escape

import altair as alt
import pandas as pd
import streamlit as st

import comun

# Tintes de la paleta del proyecto y grises neutros para texto y líneas.
TINTA, TINTA_SUAVE, TINTA_TENUE = "#1F2933", "#52606D", "#7B8794"
LINEA, BLANCO = "#E4E7EB", "#FFFFFF"
AZUL_MEDIO = "#6F93BF"
GRIS_LINEA = "#C5CCD3"
COLOR_TARJETA = {"rojo": comun.ROJO, "azul": comun.AZUL, "morado": comun.MORADO, "gris": comun.GRIS}

FUENTE_TEXTO = "Inter, 'Helvetica Neue', Arial, sans-serif"
FUENTE_TITULOS = "Fraunces, Georgia, 'Times New Roman', serif"
FUENTES_URL = ("https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600"
               "&family=Inter:wght@400;500;600;700&display=swap")

# Escudo propio: la forma de un scudetto con una marca de intervalo dentro. No reproduce
# ningún escudo de club ni de la liga.
ESCUDO = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 38" width="{w}" height="{h}" '
    'role="img" aria-label="Shield with an interval mark">'
    f'<path d="M3 3h26v15c0 9-6 14.5-13 18C9 32.5 3 27 3 18z" fill="{comun.ROJO}"/>'
    f'<path d="M8.5 16h15" stroke="{BLANCO}" stroke-width="2.2" stroke-linecap="round"/>'
    f'<circle cx="17.5" cy="16" r="3.4" fill="{BLANCO}"/></svg>'
)

CSS = f"""
<style>
@import url('{FUENTES_URL}');
:root {{
  --rojo: {comun.ROJO}; --azul: {comun.AZUL}; --morado: {comun.MORADO}; --gris: {comun.GRIS};
  --fondo: {comun.FONDO}; --tinta: {TINTA}; --tinta-suave: {TINTA_SUAVE}; --tinta-tenue: {TINTA_TENUE};
  --linea: {LINEA}; --titulos: {FUENTE_TITULOS}; --texto: {FUENTE_TEXTO};
}}
.block-container {{ max-width: 1040px; padding-top: 3.5rem; padding-bottom: 3rem; }}
.stMarkdown p, .stMarkdown li {{ font-size: 1.02rem; line-height: 1.62; color: var(--tinta); }}
.stMarkdown p {{ max-width: 46rem; }}
.stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {{ font-family: var(--titulos); color: var(--tinta);
  letter-spacing: -0.01em; font-weight: 600; }}
.stMarkdown h3 {{ font-size: 1.35rem; }}
.stMarkdown h4 {{ font-family: var(--texto); font-size: 1.05rem; font-weight: 600; letter-spacing: 0;
  color: var(--tinta); padding: 1rem 0 0.2rem 0; }}

/* Encabezado de página */
.sc-cabeza {{ margin: 0 0 1.6rem 0; }}
.sc-antetitulo {{ display: flex; align-items: center; gap: 0.55rem; font-size: 0.78rem;
  font-weight: 600; letter-spacing: 0.14em; text-transform: uppercase; color: var(--azul); }}
.sc-antetitulo svg {{ flex: none; }}
.sc-titulo {{ font-family: var(--titulos); font-weight: 600; color: var(--tinta);
  font-size: clamp(2.1rem, 6vw, 3.5rem); line-height: 1.05; letter-spacing: -0.02em;
  margin: 0.7rem 0 0.9rem 0; }}
.sc-titulo em {{ font-style: italic; color: var(--rojo); }}
.stMarkdown p.sc-bajada {{ font-size: clamp(1.08rem, 2.4vw, 1.28rem); line-height: 1.5;
  color: var(--tinta-suave); max-width: 42rem; margin: 0; }}

/* Sección */
.sc-seccion {{ border-top: 1px solid var(--linea); margin: 1.8rem 0 0.5rem 0; padding-top: 1.3rem; }}
.sc-seccion .sc-marca {{ font-size: 0.74rem; font-weight: 600; letter-spacing: 0.14em;
  text-transform: uppercase; color: var(--tinta-tenue); margin-bottom: 0.3rem; }}
.sc-seccion .sc-h2 {{ font-family: var(--titulos); font-weight: 600; color: var(--tinta);
  font-size: clamp(1.45rem, 3.6vw, 1.85rem); line-height: 1.2; letter-spacing: -0.01em; }}
.stMarkdown .sc-seccion p {{ color: var(--tinta-suave); max-width: 44rem; margin: 0.5rem 0 0 0; }}

/* Tarjetas de cifras */
.sc-tarjetas {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 0.9rem; margin: 0.4rem 0 0.6rem 0; }}
.sc-tarjeta {{ background: {BLANCO}; border: 1px solid var(--linea); border-top: 3px solid var(--acento);
  border-radius: 6px; padding: 1rem 1.1rem 1.05rem 1.1rem; }}
.sc-tarjeta .sc-etiqueta {{ font-size: 0.74rem; font-weight: 600; letter-spacing: 0.1em;
  text-transform: uppercase; color: var(--tinta-suave); }}
.sc-tarjeta .sc-valor {{ font-family: var(--titulos); font-weight: 600; color: var(--tinta);
  font-size: 2.3rem; line-height: 1.1; margin: 0.35rem 0 0.4rem 0;
  font-variant-numeric: tabular-nums lining-nums; }}
.sc-tarjeta .sc-nota {{ font-size: 0.88rem; line-height: 1.45; color: var(--tinta-suave); }}

/* Texto destacado con la lectura de una gráfica */
.sc-destacado {{ border-left: 3px solid var(--acento); background: {BLANCO}; border-radius: 0 6px 6px 0;
  padding: 0.85rem 1.1rem; margin: 0.6rem 0 0.9rem 0; max-width: 46rem;
  font-size: 1.02rem; line-height: 1.6; color: var(--tinta); }}
.sc-destacado b {{ font-weight: 600; }}
.sc-destacado a {{ color: var(--azul); }}
.sc-leyenda {{ display: flex; flex-wrap: wrap; gap: 0.35rem 1.1rem; font-size: 0.86rem;
  color: var(--tinta-suave); margin: 0.2rem 0 0.3rem 0; }}
.sc-leyenda span::before {{ content: ""; display: inline-block; width: 0.62rem; height: 0.62rem;
  border-radius: 50%; background: var(--c); margin-right: 0.4rem; }}

/* Piezas de Streamlit */
[data-testid="stSidebar"] {{ border-right: 1px solid var(--linea); }}
.stTabs [data-baseweb="tab-list"] {{ gap: 1.4rem; }}
.stTabs [data-baseweb="tab"] p {{ font-size: 0.98rem; font-weight: 600; }}
[data-testid="stExpander"] details {{ border: 1px solid var(--linea); border-radius: 6px; background: {BLANCO}; }}
[data-testid="stExpander"] summary p {{ font-weight: 600; font-size: 0.96rem; }}
[data-testid="stPageLink"] a {{ border: 1px solid var(--linea); border-radius: 6px; background: {BLANCO};
  padding: 0.65rem 0.9rem; }}
[data-testid="stPageLink"] a:hover {{ border-color: var(--azul); }}
[data-testid="stPageLink"] p {{ font-weight: 600; color: var(--azul); }}
[data-testid="stCaptionContainer"] {{ opacity: 1; }}
[data-testid="stCaptionContainer"] p {{ color: var(--tinta-suave); line-height: 1.5; max-width: 46rem; }}
@media (max-width: 640px) {{
  .block-container {{ padding-left: 1.1rem; padding-right: 1.1rem; padding-top: 4.2rem; }}
  .sc-tarjeta .sc-valor {{ font-size: 2rem; }}
}}
</style>
"""


def aplicar() -> None:
    """Inyecta la hoja de estilo. Se llama una vez, en Inicio.py, antes de la navegación."""
    st.html(CSS)


def escudo(alto: int = 20) -> str:
    return ESCUDO.format(w=round(alto * 32 / 38), h=alto)


def encabezado(antetitulo: str, titulo: str, bajada: str | None = None) -> None:
    """Cabecera de página. `titulo` y `bajada` admiten HTML sencillo, como <em>."""
    partes = ['<div class="sc-cabeza">',
              f'<div class="sc-antetitulo">{escudo()}<span>{escape(antetitulo)}</span></div>',
              f'<div class="sc-titulo" role="heading" aria-level="1">{titulo}</div>']
    if bajada:
        partes.append(f'<p class="sc-bajada">{bajada}</p>')
    st.markdown("".join(partes) + "</div>", unsafe_allow_html=True)


def seccion(titulo: str, bajada: str | None = None, marca: str | None = None) -> None:
    """Título de sección con una línea encima, una marca opcional y una frase de entrada."""
    partes = ['<div class="sc-seccion">']
    if marca:
        partes.append(f'<div class="sc-marca">{escape(marca)}</div>')
    partes.append(f'<div class="sc-h2" role="heading" aria-level="2">{escape(titulo)}</div>')
    if bajada:
        partes.append(f'<p>{bajada}</p>')
    st.markdown("".join(partes) + "</div>", unsafe_allow_html=True)


def tarjetas(items: list[dict]) -> None:
    """Fila de tarjetas. Cada una es {'etiqueta', 'valor', 'nota', 'color'}; el valor ya viene con formato."""
    bloques = []
    for it in items:
        acento = COLOR_TARJETA.get(it.get("color", "azul"), comun.AZUL)
        bloques.append(
            f'<div class="sc-tarjeta" style="--acento:{acento}">'
            f'<div class="sc-etiqueta">{escape(str(it["etiqueta"]))}</div>'
            f'<div class="sc-valor">{escape(str(it["valor"]))}</div>'
            f'<div class="sc-nota">{escape(str(it.get("nota", "")))}</div></div>')
    st.markdown(f'<div class="sc-tarjetas">{"".join(bloques)}</div>', unsafe_allow_html=True)


def destacado(html: str, color: str = "rojo") -> None:
    """Párrafo destacado con una barra de color a la izquierda. Recibe HTML."""
    acento = COLOR_TARJETA.get(color, comun.ROJO)
    st.markdown(f'<div class="sc-destacado" style="--acento:{acento}">{html}</div>', unsafe_allow_html=True)


def leyenda(grupos: list[str]) -> None:
    """Clave de color en una línea de texto, para las gráficas que colorean por grupo."""
    trozos = [f'<span style="--c:{comun.COLOR_GRUPO[g]}">{escape(g)}</span>' for g in grupos]
    st.markdown(f'<div class="sc-leyenda">{"".join(trozos)}</div>', unsafe_allow_html=True)


# ------------------------------------------------------------------ gráficas

def tema(grafica):
    """Aplica el tema del proyecto a una gráfica de Altair ya armada."""
    return (grafica
            .configure(font="Inter", background="transparent",
                       padding={"left": 2, "right": 6, "top": 4, "bottom": 2})
            .configure_view(stroke=None)
            .configure_axis(labelFont="Inter", titleFont="Inter", labelFontSize=12, titleFontSize=12,
                            labelColor=TINTA_SUAVE, titleColor=TINTA_SUAVE, titleFontWeight="normal",
                            titlePadding=10, gridColor=LINEA, domainColor=LINEA, tickColor=LINEA,
                            labelPadding=6)
            .configure_legend(labelFont="Inter", titleFont="Inter", labelFontSize=12.5, labelColor=TINTA,
                              symbolSize=110, orient="top", direction="horizontal", title=None,
                              labelLimit=260, columnPadding=18)
            .configure_text(font="Inter"))


def mostrar(grafica) -> None:
    """Dibuja la gráfica con el tema del proyecto y el ancho del contenedor."""
    st.altair_chart(tema(grafica), theme=None, width="stretch")


def color_de(modelo: str) -> str:
    return comun.COLOR_GRUPO[comun.grupo(modelo)]


def grafica_intervalos(df: pd.DataFrame, col: str, inf: str, sup: str, titulo: str, *,
                       ascendente: bool | None = True, etiqueta: str | None = None,
                       nombre: str = "Model", resaltar: str | None = comun.MODELO_PRINCIPAL,
                       banda: bool = True, cero: bool = False, color_fijo: str | None = None,
                       formato: str = ".4f", marca: str | None = None, alto_fila: int = 48,
                       extremos: tuple[str, str] = ("95 % low", "95 % high")) -> alt.LayerChart:
    """Puntos con su intervalo, una fila por modelo, con el nombre y la cifra escritos en la fila.

    df trae las columnas `modelo`, la de `nombre`, col, inf y sup. La fila de `resaltar` va más
    gruesa y en negrita. `banda` sombrea el intervalo de esa fila a todo lo alto, para ver de un
    vistazo qué otros intervalos lo tocan. `cero` dibuja una línea en cero, para diferencias.
    `etiqueta` es la columna con el texto de la derecha; si falta, se escribe la cifra de `col`.
    `color_fijo` pinta todas las filas de un color en vez de usar el del grupo de cada modelo.
    `marca` es una columna que se dibuja como una raya vertical oscura en cada fila, y `extremos`
    son los nombres de inf y sup en la etiqueta emergente.
    """
    d = df.reset_index(drop=True).copy()
    d["_color"] = color_fijo or [color_de(m) for m in d.modelo]
    principal = (d.modelo == resaltar).tolist() if resaltar else [False] * len(d)
    d["_principal"] = principal
    d["_grosor"] = [3.6 if p else 2.2 for p in principal]
    d["_tam"] = [130 if p else 80 for p in principal]
    d["_etiqueta"] = d[etiqueta] if etiqueta else d[col].map(lambda v: format(v, formato).replace("-", "\u2212"))
    # Con ascendente=None se respeta el orden de df. El eje y usa el número de fila y no el
    # nombre, porque en un gráfico de capas con filtros Vega-Lite puede perder un orden por nombre.
    orden = list(d[nombre]) if ascendente is None else list(
        d.sort_values(col, ascending=ascendente, kind="stable")[nombre])
    d["_fila"] = d[nombre].map({n: i for i, n in enumerate(orden)})

    # El eje deja libre el borde derecho, donde va escrita la cifra de cada fila.
    reserva = 124 if etiqueta else 60
    escala = alt.Scale(zero=False, nice=True, padding=14, range=[0, alt.ExprRef(f"width - {reserva}")])
    ejex = alt.X(f"{inf}:Q", title=titulo, scale=escala,
                 axis=alt.Axis(tickCount=5, domain=False, ticks=False, titleAnchor="start", labelOverlap="greedy"))
    y = alt.Y("_fila:O", sort="ascending", axis=None, scale=alt.Scale(paddingInner=0, paddingOuter=0))
    color = alt.Color("_color:N", scale=None, legend=None)
    tooltip = [alt.Tooltip(f"{nombre}:N"), alt.Tooltip(f"{col}:Q", title=titulo, format=formato),
               alt.Tooltip(f"{inf}:Q", title=extremos[0], format=formato),
               alt.Tooltip(f"{sup}:Q", title=extremos[1], format=formato)]
    base = alt.Chart(d).encode(y=y)
    capas = []
    if banda and any(principal):
        fila = d[d["_principal"]]
        capas.append(alt.Chart(fila).mark_rect(color=fila["_color"].iloc[0], opacity=0.09).encode(
            x=ejex, x2=f"{sup}:Q"))
    if cero:
        capas.append(alt.Chart(pd.DataFrame({"x": [0]})).mark_rule(
            color=TINTA_TENUE, strokeDash=[3, 3], strokeWidth=1.2).encode(x="x:Q"))
    capas.append(base.mark_rule(strokeCap="round", yOffset=8).encode(
        x=ejex, x2=f"{sup}:Q", color=color, tooltip=tooltip,
        strokeWidth=alt.StrokeWidth("_grosor:Q", scale=None, legend=None)))
    capas.append(base.mark_point(filled=True, opacity=1, stroke=comun.FONDO, strokeWidth=1.5, yOffset=8).encode(
        x=f"{col}:Q", color=color, tooltip=tooltip, size=alt.Size("_tam:Q", scale=None, legend=None)))
    if marca:
        # Una línea tenue une la raya con el comienzo del intervalo, para leerlas como una fila.
        capas.insert(0, base.mark_rule(color=GRIS_LINEA, strokeWidth=1.5, strokeDash=[2, 3], yOffset=8).encode(
            x=f"{marca}:Q", x2=f"{inf}:Q"))
        capas.append(base.mark_tick(color=TINTA, thickness=2, size=14, yOffset=8).encode(
            x=f"{marca}:Q", tooltip=tooltip))
    for es_principal, peso in [(True, 700), (False, 500)]:
        filtro = alt.datum._principal if es_principal else ~alt.datum._principal
        capas.append(base.transform_filter(filtro).mark_text(
            align="left", baseline="bottom", dy=-4, fontSize=13, fontWeight=peso, color=TINTA,
            limit=230).encode(x=alt.value(0), text=f"{nombre}:N"))
        capas.append(base.transform_filter(filtro).mark_text(
            align="right", baseline="bottom", dy=-4, fontSize=13, fontWeight=peso).encode(
            x=alt.value("width"), text="_etiqueta:N", color=color))
    # Streamlit cuenta el eje dentro del alto, así que se suma aparte del alto de las filas.
    return alt.layer(*capas).properties(height=alto_fila * len(d) + 56)


def eje_porcentaje(**kw) -> alt.Axis:
    """Eje de probabilidades, en porcentaje y sin línea de dominio."""
    return alt.Axis(format="%", tickCount=5, domain=False, ticks=False, **kw)
