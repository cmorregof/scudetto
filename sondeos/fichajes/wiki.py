"""Lectura de Wikipedia por su API, con caché en datos/fichajes_wikipedia/.

El texto de Wikipedia tiene licencia CC BY-SA 4.0.
Las peticiones van una tras otra, con pausa, por la API y en lotes de varias páginas,
como piden las buenas prácticas de Wikimedia. Si la API responde 429 se espera lo que
indique Retry-After. No se rodea el límite.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CACHE = RAIZ / "datos" / "fichajes_wikipedia"
AGENTE = "sondeo-fichajes/0.1 (lectura academica de tablas; python-urllib)"
PAUSA = 4.0
LOTE = 12


def _pedir(base: str, params: dict) -> dict:
    params = params | {"format": "json", "formatversion": "2", "maxlag": "5"}
    url = base + "?" + urllib.parse.urlencode(sorted(params.items()))
    for intento in range(8):
        try:
            pet = urllib.request.Request(url, headers={"User-Agent": AGENTE})
            with urllib.request.urlopen(pet, timeout=90) as r:
                datos = json.load(r)
            if "error" in datos and datos["error"].get("code") == "maxlag":
                time.sleep(10)
                continue
            time.sleep(PAUSA)
            return datos
        except urllib.error.HTTPError as e:
            if e.code != 429 or intento == 7:
                raise
            espera = int(e.headers.get("Retry-After") or 30) + 2
            print(f"  la API pide esperar {espera} s", flush=True)
            time.sleep(espera)
    raise RuntimeError("la API no respondió")


def _archivo(idioma: str, titulo: str) -> Path:
    return CACHE / "paginas" / (idioma + "_" + hashlib.sha1(titulo.encode()).hexdigest() + ".json")


def wikitextos(titulos: list[str], idioma: str = "en") -> dict[str, dict | None]:
    """Texto vigente de varias páginas. None para las que no existen. Usa la caché."""
    (CACHE / "paginas").mkdir(parents=True, exist_ok=True)
    base = f"https://{idioma}.wikipedia.org/w/api.php"
    salida: dict[str, dict | None] = {}
    faltan = []
    for t in titulos:
        a = _archivo(idioma, t)
        if a.exists():
            salida[t] = json.loads(a.read_text())
        else:
            faltan.append(t)
    for i in range(0, len(faltan), LOTE):
        lote = faltan[i:i + LOTE]
        hallados: dict[str, dict] = {}
        alias: dict[str, str] = {}
        cont: dict = {}
        while True:
            d = _pedir(base, {"action": "query", "prop": "revisions", "rvprop": "content|ids|timestamp",
                              "rvslots": "main", "redirects": "1", "titles": "|".join(lote)} | cont)
            q = d.get("query", {})
            for par in q.get("normalized", []) + q.get("redirects", []):
                alias[par["from"]] = par["to"]
            for p in q.get("pages", []):
                if p.get("missing") or "revisions" not in p:
                    continue
                rev = p["revisions"][0]
                if "content" not in rev["slots"]["main"]:
                    continue
                hallados[p["title"]] = {
                    "titulo": p["title"], "revision": rev["revid"], "fecha_revision": rev["timestamp"],
                    "texto": rev["slots"]["main"]["content"],
                    "leida_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "url": f"https://{idioma}.wikipedia.org/wiki/" + urllib.parse.quote(p["title"].replace(" ", "_")),
                }
            if "continue" not in d:
                break
            cont = d["continue"]
        for t in lote:
            final = t
            for _ in range(3):
                final = alias.get(final, final)
            salida[t] = hallados.get(final)
            _archivo(idioma, t).write_text(json.dumps(salida[t], ensure_ascii=False))
    return salida


def wikitexto(titulo: str, idioma: str = "en") -> dict | None:
    return wikitextos([titulo], idioma)[titulo]


def categoria(nombre: str, idioma: str = "en") -> list[str]:
    (CACHE / "categorias").mkdir(parents=True, exist_ok=True)
    a = CACHE / "categorias" / (idioma + "_" + hashlib.sha1(nombre.encode()).hexdigest() + ".json")
    if a.exists():
        return json.loads(a.read_text())
    base = f"https://{idioma}.wikipedia.org/w/api.php"
    d = _pedir(base, {"action": "query", "list": "categorymembers", "cmtitle": nombre, "cmlimit": "500"})
    miembros = [m["title"] for m in d["query"]["categorymembers"]]
    a.write_text(json.dumps(miembros, ensure_ascii=False))
    return miembros


def elementos_wikidata(titulos: list[str], idioma: str = "en") -> dict[str, str | None]:
    """Identificador de Wikidata de cada artículo, siguiendo redirecciones. Usa la caché."""
    a = CACHE / "elementos_wikidata.json"
    cache = json.loads(a.read_text()) if a.exists() else {}
    faltan = sorted({t for t in titulos if t and t not in cache})
    base = f"https://{idioma}.wikipedia.org/w/api.php"
    for i in range(0, len(faltan), 50):
        lote = faltan[i:i + 50]
        d = _pedir(base, {"action": "query", "prop": "pageprops", "ppprop": "wikibase_item|disambiguation",
                          "redirects": "1", "titles": "|".join(lote)})
        q = d.get("query", {})
        alias = {p["from"]: p["to"] for p in q.get("normalized", []) + q.get("redirects", [])}
        qid = {p["title"]: (None if "disambiguation" in p.get("pageprops", {})
                            else p.get("pageprops", {}).get("wikibase_item")) for p in q.get("pages", [])}
        for t in lote:
            final = t
            for _ in range(3):
                final = alias.get(final, final)
            cache[t] = qid.get(final)
        a.write_text(json.dumps(cache, ensure_ascii=False))
    return {t: cache.get(t) for t in titulos}


def nacimientos(qids: list[str]) -> dict[str, dict]:
    """Fecha de nacimiento (P569) y si es una persona (P31 = Q5), de Wikidata, CC0."""
    a = CACHE / "nacimientos_wikidata.json"
    cache = json.loads(a.read_text()) if a.exists() else {}
    faltan = sorted({q for q in qids if q and q not in cache})
    for i in range(0, len(faltan), 150):
        lote = faltan[i:i + 150]
        consulta = ("SELECT ?i ?n ?h WHERE { VALUES ?i { " + " ".join("wd:" + q for q in lote) + " } "
                    "OPTIONAL { ?i wdt:P569 ?n } BIND(EXISTS { ?i wdt:P31 wd:Q5 } AS ?h) }")
        d = _pedir("https://query.wikidata.org/sparql", {"query": consulta})
        for q in lote:
            cache[q] = {"nacimiento": None, "humano": False}
        for b in d["results"]["bindings"]:
            q = b["i"]["value"].rsplit("/", 1)[1]
            cache[q]["humano"] = b["h"]["value"] == "true"
            if "n" in b and (cache[q]["nacimiento"] is None or b["n"]["value"] < cache[q]["nacimiento"]):
                cache[q]["nacimiento"] = b["n"]["value"][:10]
        a.write_text(json.dumps(cache, ensure_ascii=False))
    return {q: cache.get(q) for q in qids if q}
