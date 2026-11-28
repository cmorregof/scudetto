"""Baja de Wikipedia en inglés las tablas finales de la Serie A, 2013/14 a 2025/26.

Sirven de referencia para pruebas/test_tabla.py. El texto de Wikipedia tiene licencia
CC BY-SA 4.0. El archivo que produce este script cita cada página y su revisión.

Uso:
    python herramientas/bajar_tablas_wikipedia.py          # revisiones fijas de REVISIONES
    python herramientas/bajar_tablas_wikipedia.py --ultima # revisiones vigentes, y las imprime

Las peticiones van una tras otra, con pausa, y por la API, como pide la política de
robots de Wikimedia.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://en.wikipedia.org/w/api.php"
AGENTE = "scudetto-tablas/0.1 (tablas de referencia para pruebas; uso academico)"
SALIDA = Path(__file__).resolve().parent.parent / "pruebas" / "referencia" / "tablas_finales_wikipedia.csv"
TEMPORADAS = [f"{a}-{str(a + 1)[2:]}" for a in range(2013, 2026)]

# Revisión de la página con la tabla de cada temporada, fijada el 28-nov-2026.
REVISIONES: dict[str, int] = {
    "2013-14": 1385154650, "2014-15": 1388257134, "2015-16": 1386693705,
    "2016-17": 1385004598, "2017-18": 1386553866, "2018-19": 1386553953,
    "2019-20": 1386554075, "2020-21": 1386554163, "2021-22": 1286346285,
    "2022-23": 1385085691, "2023-24": 1360229651, "2024-25": 1385843231,
    "2025-26": 1381888013,
}


def _api(**params) -> dict:
    params |= {"format": "json", "formatversion": "2"}
    url = API + "?" + urllib.parse.urlencode(params)
    for intento in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENTE})) as r:
                datos = json.load(r)
            time.sleep(3)
            return datos
        except urllib.error.HTTPError as e:
            if e.code != 429 or intento == 4:
                raise
            espera = int(e.headers.get("Retry-After") or 30 * (intento + 1))
            print(f"  Wikipedia pide esperar: {espera} s")
            time.sleep(espera)


def _contenido(**params) -> tuple[str, int, str]:
    datos = _api(action="query", prop="revisions", rvprop="content|ids", rvslots="main",
                 redirects=1, **params)
    pagina = datos["query"]["pages"][0]
    rev = pagina["revisions"][0]
    return rev["slots"]["main"]["content"], rev["revid"], pagina["title"]


def _pagina_de_la_tabla(temporada: str) -> str:
    """La tabla está en el artículo de la temporada o en una plantilla aparte."""
    a, b = temporada.split("-")
    articulo = f"{a}–{b} Serie A"
    texto, _, _ = _contenido(titles=articulo)
    m = re.search(r"\{\{\s*(\d{4}[–-]\d{2} Serie A table)\s*\}\}", texto)
    if m:
        return "Template:" + m.group(1)
    if "{{#invoke:Sports table" in texto:
        return articulo
    raise ValueError(f"{temporada}: no se encontró la tabla")


def _leer_tabla(texto: str) -> list[dict]:
    texto = texto[texto.index("{{#invoke:Sports table"):]
    nivel, fin = 0, len(texto)  # corta en la llave que cierra la tabla
    for i in range(len(texto) - 1):
        par = texto[i:i + 2]
        nivel += (par == "{{") - (par == "}}")
        if nivel == 0:
            fin = i + 2
            break
    texto = texto[:fin]
    texto = re.sub(r"<!--.*?-->", "", texto, flags=re.S)
    valor = lambda clave: re.search(rf"\|\s*{clave}\s*=\s*([^|\n]*)", texto)
    if m := valor("team_order"):
        orden = [c.strip() for c in m.group(1).split(",") if c.strip()]
    else:  # formato viejo: |team1=JUV|team2=ROM...
        pares = re.findall(r"\|\s*team(\d+)\s*=\s*([A-Za-z0-9_]+)", texto)
        orden = [c for _, c in sorted(pares, key=lambda x: int(x[0]))]
    filas = []
    for puesto, c in enumerate(orden, start=1):
        num = {k: int(valor(f"{k}_{c}").group(1)) for k in ("win", "draw", "loss", "gf", "ga")}
        ajuste = valor(f"adjust_points_{c}")
        ajuste = int(ajuste.group(1).replace("−", "-")) if ajuste else 0
        enlace = re.match(r"\s*\[\[([^|\]]+)", valor(f"name_{c}").group(1)).group(1).strip()
        filas.append({"puesto": puesto, "club": enlace, "ajuste": ajuste,
                      "pts": 3 * num["win"] + num["draw"] + ajuste,
                      "pj": num["win"] + num["draw"] + num["loss"], "g": num["win"],
                      "e": num["draw"], "p": num["loss"], "gf": num["gf"], "gc": num["ga"]})
    return filas


def main(ultima: bool) -> None:
    filas, revisiones = [], {}
    for temporada in TEMPORADAS:
        if not ultima and temporada in REVISIONES:
            texto, revid, titulo = _contenido(revids=REVISIONES[temporada])
        else:
            texto, revid, titulo = _contenido(titles=_pagina_de_la_tabla(temporada))
        revisiones[temporada] = revid
        tabla = _leer_tabla(texto)
        if len(tabla) != 20:
            raise ValueError(f"{temporada}: {len(tabla)} equipos")
        enlace = f"https://en.wikipedia.org/w/index.php?title={urllib.parse.quote(titulo)}&oldid={revid}"
        filas += [{"temporada": temporada, **f, "fuente": enlace} for f in tabla]
        print(temporada, titulo, revid)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    with open(SALIDA, "w", newline="", encoding="utf-8") as f:
        f.write("# Tablas finales de la Serie A según Wikipedia en inglés, licencia CC BY-SA 4.0.\n")
        f.write("# Autores: colaboradores de Wikipedia; cada fila enlaza la revisión usada.\n")
        f.write("# Generado por herramientas/bajar_tablas_wikipedia.py\n")
        escritor = csv.DictWriter(f, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)
    if ultima:
        print("REVISIONES =", json.dumps(revisiones, indent=4))


if __name__ == "__main__":
    main(ultima="--ultima" in sys.argv)
