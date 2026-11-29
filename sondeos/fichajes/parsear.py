"""Lee del texto de Wikipedia las titularidades de liga y la lista de traspasos."""
from __future__ import annotations

import re
import unicodedata

_INICIO = re.compile(r"\{\{\s*(?:Efs start|Extended football squad start)\s*\|([^{}]*)\}\}", re.I)
_FILA = re.compile(r"\{\{\s*(?:Efs player|Extended football squad player)\s*\|", re.I)


def clave(nombre: str) -> str:
    """Nombre sin tildes, sin paréntesis de desambiguación y en minúsculas."""
    n = re.sub(r"\s*\([^)]*\)\s*$", "", nombre.replace("_", " ")).strip()
    n = unicodedata.normalize("NFKD", n)
    n = "".join(c for c in n if not unicodedata.combining(c))
    n = n.replace("ø", "o").replace("đ", "d").replace("ł", "l").replace("ı", "i").replace("ß", "ss")
    return re.sub(r"[^a-z0-9]+", " ", n.lower()).strip()


def _cortar_plantilla(texto: str, i: int) -> str:
    """Devuelve la plantilla que empieza en i, hasta la llave que la cierra."""
    nivel, j = 0, i
    while j < len(texto) - 1:
        par = texto[j:j + 2]
        if par == "{{":
            nivel += 1
            j += 2
        elif par == "}}":
            nivel -= 1
            j += 2
            if nivel == 0:
                return texto[i:j]
        else:
            j += 1
    return texto[i:]


def _partir(plantilla: str) -> list[str]:
    """Parte los argumentos de una plantilla por barras que no estén dentro de [[ ]] ni {{ }}."""
    cuerpo = plantilla[2:-2]
    args, actual, nivel = [], "", 0
    j = 0
    while j < len(cuerpo):
        par = cuerpo[j:j + 2]
        if par in ("[[", "{{"):
            nivel += 1
            actual += par
            j += 2
        elif par in ("]]", "}}"):
            nivel -= 1
            actual += par
            j += 2
        elif cuerpo[j] == "|" and nivel == 0:
            args.append(actual)
            actual = ""
            j += 1
        else:
            actual += cuerpo[j]
            j += 1
    args.append(actual)
    return args[1:]


def enlace(celda: str) -> tuple[str, str]:
    """(destino del enlace, texto visible) del primer enlace de una celda que no sea archivo."""
    for m in re.finditer(r"\[\[([^\]|]+)(?:\|([^\]]*))?\]\]", celda):
        destino = m.group(1).strip()
        if destino.lower().startswith(("file:", "image:", "category:")):
            continue
        return destino, (m.group(2) or destino).strip()
    limpio = re.sub(r"\{\{[^{}]*\}\}|<[^>]*>|'''?", "", celda).strip()
    return "", limpio


def _presencias(celda: str) -> tuple[int, int] | None:
    celda = re.sub(r"<[^>]*>|\{\{[^{}]*\}\}|'''?", "", celda).strip()
    m = re.fullmatch(r"(\d+)\s*(?:\+\s*(\d+))?", celda)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2) or 0)


def estadisticas(texto: str) -> dict | None:
    """Tabla de presencias de una página de temporada de un club.

    Devuelve {'liga': nombre de la primera competición, 'jugadores': [...]} o None si la
    página no usa la plantilla de presencias. Cada jugador trae destino del enlace,
    nombre visible, posición, titularidades y entradas como suplente en la liga.
    """
    m = _INICIO.search(texto)
    if not m:
        return None
    liga = re.sub(r"[\[\]]", "", m.group(1).split("|")[0]).strip()
    jugadores = []
    for f in _FILA.finditer(texto, m.end()):
        args = _partir(_cortar_plantilla(texto, f.start()))
        con_nombre = {a.split("=", 1)[0].strip().lower(): a.split("=", 1)[1].strip()
                      for a in args if re.match(r"\s*[a-z]+\s*=", a)}
        sueltos = [a for a in args if not re.match(r"\s*[a-z]+\s*=", a)]
        if "name" not in con_nombre or not sueltos:
            continue
        pres = _presencias(sueltos[0])
        if pres is None:
            continue
        destino, visible = enlace(con_nombre["name"])
        jugadores.append({"enlace": destino, "nombre": visible, "pos": con_nombre.get("pos", ""),
                          "titular": pres[0], "suplente": pres[1]})
    if not jugadores:
        return None
    return {"liga": liga, "jugadores": jugadores}


def clave_club(nombre: str) -> str:
    """Clave de un club: sin puntos, sin tildes, en minúsculas."""
    return clave(nombre.replace(".", ""))


def _celdas(fila: str) -> list[str]:
    """Parte una fila de tabla wiki en celdas, sin romper enlaces ni plantillas."""
    fila = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", "", fila, flags=re.S)
    celdas, actual, nivel = [], "", 0
    j = 0
    fila = fila.strip()
    if fila.startswith("|"):
        fila = fila[1:]
    while j < len(fila):
        par = fila[j:j + 2]
        if par in ("[[", "{{"):
            nivel += 1
            actual += par
            j += 2
        elif par in ("]]", "}}"):
            nivel -= 1
            actual += par
            j += 2
        elif nivel == 0 and (par == "||" or par == "\n|"):
            celdas.append(actual.strip())
            actual = ""
            j += 2
        else:
            actual += fila[j]
            j += 1
    celdas.append(actual.strip())
    return celdas


def _jugador(celda: str) -> tuple[str, str]:
    """(título del artículo o '', nombre visible) de la celda del jugador."""
    m = re.search(r"\{\{\s*sort\s*\|[^|{}]*\|(.*)\}\}", celda, re.I | re.S)
    if m:
        return enlace(m.group(1))
    m = re.search(r"\{\{\s*sortname\s*\|([^{}]*)\}\}", celda, re.I)
    if m:
        args = [a.strip() for a in m.group(1).split("|")]
        con = {a.split("=", 1)[0].strip(): a.split("=", 1)[1].strip() for a in args if "=" in a}
        sueltos = [a for a in args if "=" not in a]
        nombre = " ".join(x for x in sueltos[:2] if x)
        if con.get("nolink"):
            return "", nombre
        destino = sueltos[2] if len(sueltos) > 2 and sueltos[2] else (
            nombre + (f" ({con['dab']})" if con.get("dab") else ""))
        return destino, nombre
    return enlace(celda)


def _fecha(celda: str) -> str:
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", celda)
    if m:
        return m.group(0)
    m = re.search(r"\{\{\s*dts\s*\|(?:format=\w+\|)?(\d{4})\|(\d{1,2})\|(\d{1,2})", celda, re.I)
    if m:
        return f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
    return ""


_YA = re.compile(r'(?:<ref[^>]*|\{\{efn\s*\|\s*)name\s*=\s*"?loan"?\s*[/>|}]', re.I)


def traspasos(texto: str) -> list[dict]:
    """Filas de la lista de traspasos de un verano: fecha, jugador, origen, destino y pago.

    Cuando la fecha o el jugador abarcan varias filas, se repiten los de la fila anterior.
    'ya_estaba' marca la nota de la fuente «the player already played for his new club».
    """
    filas = []
    for tabla in re.findall(r"\{\|[^\n]*wikitable.*?\n\|\}", texto, flags=re.S):
        tabla = tabla[:-3]
        fecha, celda_jugador = "", ""
        for bruto in re.split(r"\n\|-[^\n]*", tabla)[1:]:
            bruto = bruto.strip()
            if not bruto or bruto.startswith("!"):
                continue
            ya = bool(_YA.search(bruto)) or "already played" in bruto.lower()
            c = _celdas(bruto)
            if len(c) == 5:
                fecha, celda_jugador = _fecha(c[0]) or fecha, c[1]
                resto = c[2:]
            elif len(c) == 4:
                celda_jugador, resto = c[0], c[1:]
            elif len(c) == 3:
                resto = c
            else:
                continue
            art, nombre = _jugador(celda_jugador)
            origen, origen_vis = enlace(resto[0])
            destino, destino_vis = enlace(resto[1])
            pago = re.sub(r"\{\{[^{}]*\}\}|'''?", "", resto[2]).strip()
            filas.append({
                "fecha": fecha, "articulo": art, "jugador": nombre,
                "origen": origen, "origen_visible": origen_vis,
                "origen_extranjero": bool(re.search(r"flag|fbaicon", resto[0], re.I)),
                "destino": destino, "destino_visible": destino_vis,
                "destino_extranjero": bool(re.search(r"flag|fbaicon", resto[1], re.I)),
                "pago": pago, "ya_estaba": ya,
            })
    return filas
