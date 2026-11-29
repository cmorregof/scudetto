"""Lector de resultados de la Serie A desde openfootball/italy (licencia CC0 1.0).

Uso:
    python -m simulador.datos RUTA_AL_CLON_DE_OPENFOOTBALL_ITALY

El repositorio usa dos formatos de línea según la temporada:

    18:00  Hellas Verona           v AC Milan                 2-1 (1-1)
    16:30   Sassuolo  0-2 (0-1)  Napoli

Los partidos sin marcador (por jugar) se leen con goles vacíos.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

COMMIT_COMPROBADO = "2026-09-21"  # fecha del último commit visto el 28-nov-2026

_FECHA = re.compile(
    r"^\s*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Z][a-z]{2})\s+(\d{1,2})(?:\s+(\d{4}))?\s*$"
)
_JORNADA = re.compile(r"^\s*▪\s*(?:Matchday|Regular Season -)\s*(\d+)\s*$")
_HORA = r"(?:\d{1,2}[:.]\d{2}\s+)?"
_MARCADOR = r"(\d+)-(\d+)(?:\s*\(\d+-\d+\))?"
# Formato A: local v visitante [marcador]
_FMT_V = re.compile(rf"^\s*{_HORA}(.+?)\s+v\s+(.+?)(?:\s{{2,}}{_MARCADOR})?\s*$")
# Formato B: local  marcador  visitante
_FMT_M = re.compile(rf"^\s*{_HORA}(.+?)\s{{2,}}{_MARCADOR}\s{{2,}}(.+?)\s*$")
_MESES = {m: i for i, m in enumerate(
    "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), start=1)}

# openfootball cambia la forma de escribir algunos clubes entre temporadas.
# Cada nombre se lleva a una forma única. La tabla se revisó a mano contra los 62
# nombres distintos que aparecen entre 2013/14 y 2026/27.
ALIAS = {
    "Atalanta": "Atalanta BC", "Bologna": "Bologna FC 1909", "Bologna FC": "Bologna FC 1909",
    "Cagliari": "Cagliari Calcio", "Como": "Como 1907", "Cremonese": "US Cremonese",
    "Fiorentina": "ACF Fiorentina", "Genoa": "Genoa CFC", "Hellas Verona": "Hellas Verona FC",
    "Inter": "FC Internazionale Milano", "Juventus": "Juventus FC", "Lazio": "SS Lazio",
    "Lazio Roma": "SS Lazio", "Lecce": "US Lecce", "Milan": "AC Milan", "Napoli": "SSC Napoli",
    "Parma": "Parma Calcio 1913", "Parma FC": "Parma Calcio 1913", "Sampdoria": "UC Sampdoria",
    "Sassuolo": "US Sassuolo Calcio", "Sassuolo Calcio": "US Sassuolo Calcio",
    "Torino": "Torino FC", "Udinese": "Udinese Calcio",
}


def canonico(nombre: str) -> str:
    nombre = nombre.strip()
    return ALIAS.get(nombre, nombre)


@dataclass(frozen=True)
class Partido:
    temporada: str          # "2025-26"
    jornada: int
    fecha: date
    local: str
    visitante: str
    goles_local: int | None
    goles_visitante: int | None
    despacho: bool = False  # resultado decidido por la justicia deportiva, no en la cancha

    @property
    def jugado(self) -> bool:
        return self.goles_local is not None


def _fecha_sin_año(temporada: str, mes: int, dia: int, anterior: date | None) -> date:
    """Elige el año de una fecha que el archivo trae sin año.

    Una temporada cubre dos años. La 2019/20 terminó en agosto de 2020, así que el mes
    no basta para decidir. Se toma el año que deja la fecha más cerca de la anterior.
    """
    inicio = int(temporada[:4])
    if anterior is None:
        return date(inicio if mes >= 7 else inicio + 1, mes, dia)
    candidatas = []
    for año in (inicio, inicio + 1):
        try:
            candidatas.append(date(año, mes, dia))
        except ValueError:  # 29 de febrero en año no bisiesto
            continue
    return min(candidatas, key=lambda f: abs((f - anterior).days))


def leer_temporada(archivo: Path, temporada: str) -> list[Partido]:
    partidos: list[Partido] = []
    jornada, fecha = 0, None
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        if not linea.strip() or linea.lstrip().startswith(("#", "=", "(")):
            continue
        if m := _JORNADA.match(linea):
            jornada = int(m.group(1))
            continue
        if m := _FECHA.match(linea):
            mes = _MESES[m.group(1)]
            if m.group(3):
                fecha = date(int(m.group(3)), mes, int(m.group(2)))
            else:
                fecha = _fecha_sin_año(temporada, mes, int(m.group(2)), fecha)
            continue
        despacho = "[awarded]" in linea
        linea = linea.replace("[awarded]", "").rstrip()
        if m := _FMT_M.match(linea):
            local, gl, gv, visitante = m.group(1), m.group(2), m.group(3), m.group(4)
        elif m := _FMT_V.match(linea):
            local, visitante, gl, gv = m.group(1), m.group(2), m.group(3), m.group(4)
        else:
            continue
        if fecha is None:
            raise ValueError(f"{archivo}: partido sin fecha previa: {linea!r}")
        partidos.append(Partido(
            temporada, jornada, fecha, canonico(local), canonico(visitante),
            None if gl is None else int(gl), None if gv is None else int(gv), despacho))
    return partidos


def leer_todo(raiz: Path) -> dict[str, list[Partido]]:
    """Devuelve {temporada: partidos} para cada carpeta AAAA-AA con 1-seriea.txt."""
    salida = {}
    for carpeta in sorted(p for p in raiz.iterdir() if re.fullmatch(r"\d{4}-\d{2}", p.name)):
        archivo = carpeta / "1-seriea.txt"
        if archivo.exists():
            salida[carpeta.name] = leer_temporada(archivo, carpeta.name)
    return salida


def resumen(partidos: list[Partido]) -> dict:
    equipos = {p.local for p in partidos} | {p.visitante for p in partidos}
    jugados = [p for p in partidos if p.jugado]
    pares = {(p.local, p.visitante) for p in partidos}
    return {
        "partidos": len(partidos),
        "jugados": len(jugados),
        "equipos": len(equipos),
        "pares_distintos": len(pares),
        "goles": sum(p.goles_local + p.goles_visitante for p in jugados),
    }


if __name__ == "__main__":
    raiz = Path(sys.argv[1])
    print(f"{'temporada':10} {'partidos':>8} {'jugados':>8} {'equipos':>8} {'pares':>6} {'goles':>6}")
    for temporada, partidos in leer_todo(raiz).items():
        r = resumen(partidos)
        print(f"{temporada:10} {r['partidos']:>8} {r['jugados']:>8} {r['equipos']:>8} "
              f"{r['pares_distintos']:>6} {r['goles']:>6}")


def como_dataframe(todo: dict[str, list[Partido]]):
    """Todos los partidos en una tabla de pandas, ordenada por fecha.

    Columnas: temporada, jornada, fecha, local, visitante, gl, gv, despacho, jugado y
    resultado (0 gana el local, 1 empate, 2 gana el visitante; vacío si no se jugó).
    """
    import pandas as pd

    filas = [{"temporada": p.temporada, "jornada": p.jornada, "fecha": pd.Timestamp(p.fecha),
              "local": p.local, "visitante": p.visitante, "gl": p.goles_local,
              "gv": p.goles_visitante, "despacho": p.despacho, "jugado": p.jugado}
             for partidos in todo.values() for p in partidos]
    df = pd.DataFrame(filas).sort_values(["fecha", "temporada", "jornada", "local"],
                                         kind="stable").reset_index(drop=True)
    df["gl"] = df["gl"].astype("Int64")
    df["gv"] = df["gv"].astype("Int64")
    df["resultado"] = pd.Series(pd.NA, index=df.index, dtype="Int64")
    j = df["jugado"]
    df.loc[j, "resultado"] = ((df.loc[j, "gl"] < df.loc[j, "gv"]).astype(int) * 2
                              + (df.loc[j, "gl"] == df.loc[j, "gv"]).astype(int))
    return df
