"""Pruebas del sondeo de fichajes. Corren sin red: leen los archivos de resultados/.

La muestra a mano se leyó el 29 de noviembre de 2026 en el texto de las páginas de Wikipedia,
en las revisiones que guarda resultados/fuentes_leidas.csv. Cada caso anota lo que dice la fuente.
"""
import csv
from pathlib import Path

import parsear

RES = Path(__file__).resolve().parent / "resultados"

# (cohorte, jugador, club, edad al 1 de julio, titular en t, titular en t+1, funcionó)
# Entre paréntesis, la celda de la fuente: «titular+suplente» en la liga.
MUESTRA_A_MANO = [
    (2016, "Artur Ioniță", "Cagliari Calcio", 25, 14, 31, 1),      # 2016-17: 14+4 · 2017-18: 31+5
    (2014, "Javier Saviola", "Hellas Verona FC", 32, 4, 0, 0),      # 2014-15: 4+11 · 2015-16: no figura
    (2016, "Luca Rossettini", "Torino FC", 31, 29, 0, 0),           # 2016-17: 29+1 · 2017-18: no figura
    (2018, "Jens Odgaard", "US Sassuolo Calcio", 19, 0, 0, 0),      # 2018-19: 0+1 · 2019-20: no figura
    (2014, "Álvaro Morata", "Juventus FC", 21, 11, 16, 0),          # 2014-15: 11+18 · 2015-16: 16+18
    (2017, "Mattia De Sciglio", "Juventus FC", 24, 10, 19, 0),      # 2017-18: 10+2 · 2018-19: 19+3
    (2014, "José María Basanta", "ACF Fiorentina", 30, 23, 0, 0),   # 2014-15: 23+1 · 2015-16: no figura
    (2014, "Octávio Melo Meira", "ACF Fiorentina", "", 0, 0, 0),    # no figura en ninguna de las dos tablas
]


def _llegadas():
    with open(RES / "llegadas.csv", newline="") as f:
        return list(csv.DictReader(f))


def test_muestra_a_mano_contra_la_fuente():
    filas = {(int(r["cohorte"]), r["jugador"], r["club"]): r for r in _llegadas() if not r["excluida"]}
    for cohorte, jugador, club, edad, t, t1, funciono in MUESTRA_A_MANO:
        r = filas[(cohorte, jugador, club)]
        assert r["edad"] == str(edad), jugador
        assert (int(r["titular_t"]), int(r["titular_t1"]), int(r["funciono"])) == (t, t1, funciono), jugador
        assert int(r["vara"]) == 38, jugador


def test_la_vara_es_la_mitad_de_los_partidos():
    for r in _llegadas():
        if r["funciono"] != "":
            assert int(r["funciono"]) == int(int(r["titular_t"]) + int(r["titular_t1"]) >= int(r["vara"]))


def test_las_tablas_usadas_suman_once_titulares_por_partido():
    with open(RES / "cobertura_paginas.csv", newline="") as f:
        paginas = list(csv.DictReader(f))
    usables = [p for p in paginas if p["usable"] == "True"]
    assert len(usables) > 100
    for p in usables:
        assert abs(int(p["suma_titularidades"]) - 11 * int(p["partidos"])) <= 11, p["club"]


def test_ninguna_llegada_repetida_ni_sin_fuente():
    dentro = [r for r in _llegadas() if not r["excluida"]]
    claves = [(r["cohorte"], r["club"], r["articulo"] or r["jugador"]) for r in dentro]
    assert len(claves) == len(set(claves))
    assert all(r["pagina_club"].startswith("https://en.wikipedia.org/wiki/") for r in dentro)


def test_lee_la_plantilla_de_presencias():
    texto = """{{Efs start|Serie A|Coppa Italia}}
{{Efs player|no=1 |name=[[Uno Dos]]|pos=GK|nat=ITA |22+3 |0 |1 |0 }}
{{Efs player|no=9 |name=[[Tres Cuatro (footballer)|Tres Cuatro]]|pos=FW|nat=ITA |0+1|0|0|0}}
{{Efs player|no=7 |name=Cinco Seis|pos=MF|nat=ITA |38|4|0|0}}"""
    est = parsear.estadisticas(texto)
    assert est["liga"] == "Serie A"
    assert [(j["nombre"], j["titular"], j["suplente"]) for j in est["jugadores"]] == [
        ("Uno Dos", 22, 3), ("Tres Cuatro", 0, 1), ("Cinco Seis", 38, 0)]
    assert est["jugadores"][1]["enlace"] == "Tres Cuatro (footballer)"


def test_lee_la_lista_de_traspasos_con_fechas_y_jugadores_que_abarcan_filas():
    texto = """{| class="wikitable sortable"
|-
! Date !! Name !! Moving from !! Moving to !! Fee
|-
| {{dts|2018-07-01|format=dmy}} || {{sortname|Uno|Dos}} || {{flagicon|ESP}} [[Club X]] || [[Torino F.C.|Torino]] || €6M<ref>x</ref>
|-
|rowspan="2"|'''{{dts|format=dmy|2018|7|2}}'''
|rowspan="2"|{{Sort|Cuatro, Tres|[[Tres Cuatro]]}}
|[[Club Y]]
|[[Club Z]]
|Undisclosed<ref group="nb" name="loan"/>
|-
|''[[Club Z]]''
|[[Club W]]
|Loan
|}"""
    filas = parsear.traspasos(texto)
    assert [(f["fecha"], f["jugador"], f["destino"], f["pago"]) for f in filas] == [
        ("2018-07-01", "Uno Dos", "Torino F.C.", "€6M"),
        ("2018-07-02", "Tres Cuatro", "Club Z", "Undisclosed"),
        ("2018-07-02", "Tres Cuatro", "Club W", "Loan"),
    ]
    assert filas[0]["origen_extranjero"] and not filas[1]["origen_extranjero"]
    assert [f["ya_estaba"] for f in filas] == [False, True, False]
