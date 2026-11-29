"""Arma la tabla de llegadas a clubes de la Serie A y su resultado según la vara de Graham.

Unidad: una fila de «List of Italian football transfers summer AAAA» cuyo destino es un club
de la Serie A de la temporada que empieza ese verano.
Resultado: titular en al menos la mitad de los partidos de liga del club en las dos temporadas
siguientes, según las tablas de presencias de las páginas de temporada de cada club.

Uso:
    python sondeos/fichajes/construir.py                # resultado solo de las cohortes de ajuste
    python sondeos/fichajes/construir.py --con-reserva  # también el de las cohortes reservadas
"""
from __future__ import annotations

import csv
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import parsear  # noqa: E402
import wiki  # noqa: E402

AQUI = Path(__file__).resolve().parent
RES = AQUI / "resultados"
COHORTES = list(range(2014, 2025))          # verano de llegada
AJUSTE = list(range(2014, 2019))            # cohortes con las que se ajusta
RESERVA_PRINCIPAL = [2019]
RESERVA_SECUNDARIA = list(range(2020, 2025))
TOLERANCIA = 11                             # titularidades de holgura: un partido
GENERICAS = {"fc", "ac", "as", "ss", "us", "uc", "ssc", "bc", "cfc", "acf", "calcio", "sc", "afc",
             "cf", "ssd", "srl", "spa", "football", "club", "1909", "1913", "1919", "1898", "1907"}
ALIAS = {"internazionale": "inter milan", "fc internazionale milano": "inter milan", "inter": "inter milan",
         "ac chievo verona": "ac chievoverona", "chievo": "ac chievoverona", "verona": "hellas verona",
         "us citta di palermo": "palermo", "ssd palermo": "palermo", "spal 2013": "spal",
         "ars et labor ferrara calcio": "spal", "societa polisportiva ars et labor ferrara": "spal"}
GRANDES = ["Premier League", "La Liga", "Bundesliga", "Ligue 1"]
FRANJAS = [(0, 20, "hasta 20"), (21, 23, "21 a 23"), (24, 26, "24 a 26"), (27, 29, "27 a 29"), (30, 99, "30 o más")]


def temporada(a: int) -> str:
    return f"{a}–{str(a + 1)[2:]}"


def base_club(nombre: str) -> frozenset[str]:
    k = parsear.clave_club(nombre)
    k = ALIAS.get(k, k)
    return frozenset(t for t in k.split() if t not in GENERICAS) or frozenset(k.split())


def partidos_serie_b(a: int) -> int:
    return 42 if a <= 2017 else (36 if a == 2018 else 38)


def paginas_de_clubes() -> dict[tuple[int, frozenset], dict]:
    """Páginas de temporada de cada club, con su tabla de presencias si es legible y completa."""
    salida = {}
    for a in range(2013, 2026):
        serie_a = clubes_de_liga("Serie A", a)
        titulos = [m for m in wiki.categoria(f"Category:Italian football clubs {temporada(a)} season")
                   if m.endswith("season") and not re.search(r"women|Under-23|Next Gen|U23", m)]
        textos = wiki.wikitextos(titulos)
        for t in titulos:
            w = textos[t]
            if not w:
                continue
            cab = re.findall(r"^==+\s*(.*?)\s*==+$", w["texto"], flags=re.M)
            cab = [re.sub(r"[\[\]]", "", c) for c in cab]
            club = re.sub(r"^\d{4}–\d{2} | season$", "", t)
            nivel = "A" if base_club(club) in serie_a else ("B" if "Serie B" in cab else "otro")
            est = parsear.estadisticas(w["texto"])
            suma = sum(j["titular"] for j in est["jugadores"]) if est else 0
            partidos = 38 if nivel == "A" else (partidos_serie_b(a) if nivel == "B" else 0)
            liga_ok = bool(est) and nivel in ("A", "B") and f"Serie {nivel}" in est["liga"]
            usable = liga_ok and abs(suma - 11 * partidos) <= TOLERANCIA
            salida[(a, base_club(club))] = {
                "temporada": temporada(a), "anio": a, "club": club, "titulo": w["titulo"], "url": w["url"],
                "revision": w["revision"], "fecha_revision": w["fecha_revision"], "leida_utc": w["leida_utc"],
                "nivel": nivel, "tiene_tabla": bool(est), "suma_titularidades": suma,
                "partidos": partidos, "usable": usable,
                "jugadores": {j["clave"]: j for j in _con_clave(est["jugadores"])} if est else {},
            }
    return salida


def _con_clave(jugadores: list[dict]) -> list[dict]:
    """Una fila por jugador. Si la fuente repite a un jugador, se suman sus filas."""
    juntos: dict[str, dict] = {}
    for j in jugadores:
        k = parsear.clave(j["enlace"] or j["nombre"])
        if k in juntos:
            juntos[k]["titular"] += j["titular"]
            juntos[k]["suplente"] += j["suplente"]
        else:
            juntos[k] = dict(j, clave=k)
    return list(juntos.values())


def clubes_de_liga(liga: str, a: int) -> set[frozenset]:
    """Clubes de una liga en la temporada que empieza en el año a, leídos de su tabla."""
    w = wiki.wikitexto(f"{temporada(a)} {liga}")
    clubes = set()
    for m in re.finditer(r"\|\s*name_\w+\s*=\s*([^\n]*)", w["texto"] if w else ""):
        destino, visible = parsear.enlace(m.group(1))
        clubes.add(base_club(destino or visible))
    return clubes


def clasificar_origen(fila: dict, a: int, ligas: dict) -> str:
    if not fila["origen"]:
        return "sin club"
    b = base_club(fila["origen"])
    if b in ligas[("Serie A", a - 1)]:
        return "Serie A"
    if not fila["origen_extranjero"]:
        return "Italia, otras categorías"
    if any(b in ligas[(g, a - 1)] for g in GRANDES):
        return "otra liga grande"
    return "extranjero, otras ligas"


def franja(edad: float | None) -> str:
    if edad is None:
        return "sin dato"
    for lo, hi, nombre in FRANJAS:
        if lo <= int(edad) <= hi:
            return nombre
    return "sin dato"


def llegadas(paginas: dict) -> tuple[list[dict], list[dict]]:
    """Filas de llegada con su motivo de exclusión, sin edad y sin resultado."""
    ligas = {(g, a): clubes_de_liga(g, a) for g in GRANDES + ["Serie A"] for a in range(2013, 2024)}
    filas, fuentes = [], []
    for a in COHORTES:
        w = wiki.wikitexto(f"List of Italian football transfers summer {a}")
        fuentes.append(w)
        vistos = set()
        for n, f in enumerate(parsear.traspasos(w["texto"])):
            if f["destino_extranjero"] or not f["destino"]:
                continue
            b = base_club(f["destino"])
            pag = paginas.get((a, b))
            if not pag or pag["nivel"] != "A":
                continue
            sig, ant = paginas.get((a + 1, b)), paginas.get((a - 1, b))
            k = parsear.clave(f["articulo"] or f["jugador"])
            motivo = ""
            if re.search(r"return", f["pago"], re.I):
                motivo = "regreso de cesión"
            elif f["ya_estaba"] or (ant and ant["tiene_tabla"] and k in ant["jugadores"]):
                motivo = "ya estaba en el club"
            elif (a, b, k) in vistos:
                motivo = "fila repetida"
            elif not pag["usable"]:
                motivo = "sin tabla completa en la temporada de llegada"
            elif not (sig and sig["usable"]):
                motivo = "sin tabla completa en la temporada siguiente"
            vistos.add((a, b, k))
            filas.append({
                "cohorte": a, "fila_fuente": n, "fecha": f["fecha"], "jugador": f["jugador"],
                "articulo": f["articulo"], "clave": k, "club": pag["club"], "club_base": b,
                "origen": f["origen"] or f["origen_visible"], "origen_clase": clasificar_origen(f, a, ligas),
                "pago": f["pago"], "cesion": int(bool(re.search(r"loan", f["pago"], re.I))),
                "excluida": motivo,
            })
    return filas, fuentes


def resultado(fila: dict, paginas: dict) -> dict:
    a, b, k = fila["cohorte"], fila["club_base"], fila["clave"]
    p1, p2 = paginas[(a, b)], paginas[(a + 1, b)]
    t1 = p1["jugadores"].get(k, {}).get("titular", 0)
    t2 = p2["jugadores"].get(k, {}).get("titular", 0)
    vara = math.ceil((p1["partidos"] + p2["partidos"]) / 2)
    return {"titular_t": t1, "titular_t1": t2, "partidos_dos_temporadas": p1["partidos"] + p2["partidos"],
            "vara": vara, "funciono": int(t1 + t2 >= vara)}


def _wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    z, ph = 1.96, k / n
    centro = (ph + z * z / (2 * n)) / (1 + z * z / n)
    radio = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centro - radio, centro + radio


def _escribir(nombre: str, filas: list[dict]) -> None:
    with open(RES / nombre, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]), extrasaction="ignore")
        w.writeheader()
        w.writerows(filas)


def tasas(filas: list[dict], ambito: str) -> list[dict]:
    salida = []
    cortes = [("todas", lambda r: True)]
    cortes += [(f"edad: {n}", lambda r, n=n: r["franja_edad"] == n) for *_, n in FRANJAS] + [("edad: sin dato", lambda r: r["franja_edad"] == "sin dato")]
    cortes += [(f"origen: {o}", lambda r, o=o: r["origen_clase"] == o)
               for o in ["Serie A", "otra liga grande", "Italia, otras categorías", "extranjero, otras ligas", "sin club"]]
    cortes += [("compra o libre", lambda r: r["cesion"] == 0), ("cesión", lambda r: r["cesion"] == 1)]
    for nombre, filtro in cortes:
        sel = [r for r in filas if filtro(r)]
        k, n = sum(r["funciono"] for r in sel), len(sel)
        lo, hi = _wilson(k, n)
        salida.append({"ambito": ambito, "grupo": nombre, "llegadas": n, "funcionaron": k,
                       "tasa": round(k / n, 4) if n else "", "ic95_bajo": round(lo, 4) if n else "",
                       "ic95_alto": round(hi, 4) if n else ""})
    return salida


def principal(con_reserva: bool) -> None:
    RES.mkdir(exist_ok=True)
    paginas = paginas_de_clubes()
    filas, listas = llegadas(paginas)
    qid = wiki.elementos_wikidata([f["articulo"] for f in filas if not f["excluida"]])
    nac = wiki.nacimientos([q for q in qid.values() if q])
    for f in filas:
        f["temporada"] = temporada(f["cohorte"])
        q = qid.get(f["articulo"]) if not f["excluida"] else None
        dato = nac.get(q) if q else None
        f["wikidata"] = q or ""
        f["nacimiento"], f["edad"] = "", ""
        if dato and dato["humano"] and dato["nacimiento"]:
            y, m, d = (int(x) for x in dato["nacimiento"].split("-"))
            edad = f["cohorte"] - y - ((7, 1) < (m, d))        # años cumplidos al 1 de julio
            if 15 <= edad <= 42:
                f["nacimiento"], f["edad"] = dato["nacimiento"], edad
        f["franja_edad"] = franja(f["edad"] if f["edad"] != "" else None)
        f.update({"titular_t": "", "titular_t1": "", "vara": "", "funciono": ""})
        if not f["excluida"]:
            f["pagina_club"] = paginas[(f["cohorte"], f["club_base"])]["url"]
            if con_reserva or f["cohorte"] in AJUSTE:
                f.update(resultado(f, paginas))
    columnas = ["cohorte", "temporada", "fila_fuente", "fecha", "jugador", "articulo", "wikidata", "club", "origen",
                "origen_clase", "pago", "cesion", "nacimiento", "edad", "franja_edad", "excluida",
                "titular_t", "titular_t1", "vara", "funciono", "pagina_club"]
    _escribir("llegadas.csv", [{c: f.get(c, "") for c in columnas} for f in filas])

    cobertura = [{k: p[k] for k in ("temporada", "club", "nivel", "tiene_tabla", "suma_titularidades", "partidos",
                                    "usable", "url", "revision", "fecha_revision", "leida_utc")}
                 for (a, _), p in sorted(paginas.items(), key=lambda x: (x[0][0], x[1]["club"])) if p["nivel"] in ("A", "B")]
    _escribir("cobertura_paginas.csv", cobertura)

    licencia = "CC BY-SA 4.0: «Text is available under the Creative Commons Attribution-ShareAlike 4.0 License»"
    fuentes = [{"que": "lista de traspasos", "titulo": w["titulo"], "url": w["url"], "revision": w["revision"],
                "fecha_revision": w["fecha_revision"], "leida_utc": w["leida_utc"], "licencia": licencia} for w in listas]
    fuentes += [{"que": "presencias del club", "titulo": p["titulo"], "url": p["url"], "revision": p["revision"],
                 "fecha_revision": p["fecha_revision"], "leida_utc": p["leida_utc"], "licencia": licencia}
                for p in paginas.values() if p["tiene_tabla"]]
    for g in GRANDES + ["Serie A"]:
        for a in range(2013, 2026 if g == "Serie A" else 2024):
            w = wiki.wikitexto(f"{temporada(a)} {g}")
            fuentes.append({"que": "clubes de la liga", "titulo": w["titulo"], "url": w["url"], "revision": w["revision"],
                            "fecha_revision": w["fecha_revision"], "leida_utc": w["leida_utc"], "licencia": licencia})
    _escribir("fuentes_leidas.csv", fuentes)

    resumen = []
    for a in COHORTES:
        de_a = [f for f in filas if f["cohorte"] == a]
        clubes_a = {b for (y, b), p in paginas.items() if y == a and p["nivel"] == "A"}
        con_dos = {b for b in clubes_a if paginas[(a, b)]["usable"] and paginas.get((a + 1, b), {}).get("usable")}
        fila = {"cohorte": a, "papel": "ajuste" if a in AJUSTE else ("reserva principal" if a in RESERVA_PRINCIPAL else "reserva secundaria"),
                "clubes_serie_a_con_pagina": len(clubes_a), "clubes_con_dos_temporadas_completas": len(con_dos),
                "filas_hacia_la_serie_a": len(de_a), "entran": sum(not f["excluida"] for f in de_a)}
        for motivo in ("ya estaba en el club", "regreso de cesión", "fila repetida",
                       "sin tabla completa en la temporada de llegada", "sin tabla completa en la temporada siguiente"):
            fila[motivo] = sum(f["excluida"] == motivo for f in de_a)
        fila["entran_sin_fecha_de_nacimiento"] = sum(not f["excluida"] and f["edad"] == "" for f in de_a)
        resumen.append(fila)
    _escribir("cobertura_cohortes.csv", resumen)

    dentro = [f for f in filas if not f["excluida"] and f["funciono"] != ""]
    t = tasas([f for f in dentro if f["cohorte"] in AJUSTE], "ajuste, 2014 a 2018")
    if con_reserva:
        t += tasas([f for f in dentro if f["cohorte"] in RESERVA_PRINCIPAL], "reserva principal, 2019")
        t += tasas([f for f in dentro if f["cohorte"] in RESERVA_SECUNDARIA], "reserva secundaria, 2020 a 2024")
        t += tasas(dentro, "todas, 2014 a 2024")
    _escribir("tasas_base.csv", t)


if __name__ == "__main__":
    principal("--con-reserva" in sys.argv)
