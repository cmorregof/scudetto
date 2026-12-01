"""Pruebas del lector de otras ligas y copas. Las de datos necesitan
herramientas/bajar_datos.sh; las de formato no necesitan nada."""
import re
from collections import defaultdict
from datetime import date
from pathlib import Path

import pytest

from simulador import europa
from simulador.datos import canonico, leer_temporada
from simulador.europa import (CATALOGO, DATOS, POR_CLAVE, archivo_de, archivos_de,
                              leer_archivo, leer_competicion, leer_linea, marcador)

REPOS = sorted({c.repo for c in CATALOGO})
HAY_DATOS = all((DATOS / repo).exists() for repo in REPOS)
con_datos = pytest.mark.skipif(not HAY_DATOS, reason="faltan los datos de las otras ligas")
SERIE_A = POR_CLAVE["it.1"]
COPA = POR_CLAVE["de.copa"]


# ------------------------------------------------------------------- una línea

def test_linea_de_la_champions_con_sufijo_de_pais():
    p = leer_linea("    20:45  Manchester United (ENG) v Bayer Leverkusen (GER)   4-2 (1-0)")
    assert (p["local"], p["pais_local"]) == ("Manchester United", "ENG")
    assert (p["visitante"], p["pais_visitante"]) == ("Bayer Leverkusen", "GER")
    assert (p["goles_local"], p["goles_visitante"]) == (4, 2)
    assert p["prorroga"] is None and p["penaltis"] is None


def test_linea_con_nombre_largo_y_un_solo_espacio_antes_de_la_v():
    p = leer_linea("    21:00  Sporting Clube de Portugal (POR) v Lille OSC (FRA)          2-0 (1-0)")
    assert (p["local"], p["visitante"]) == ("Sporting Clube de Portugal", "Lille OSC")
    assert (p["pais_local"], p["pais_visitante"]) == ("POR", "FRA")


def test_prorroga_el_marcador_es_el_de_los_noventa_minutos():
    p = leer_linea("  Bristol Rovers          v Weston-super-Mare AFC    3-1 a.e.t. (1-1, 1-0)")
    assert (p["goles_local"], p["goles_visitante"]) == (1, 1)
    assert p["prorroga"] == (3, 1) and p["penaltis"] is None


def test_prorroga_sin_marcador_del_descanso():
    p = leer_linea("  Carlisle United         v Wigan Athletic           0-2 a.e.t. (0-0)")
    assert (p["goles_local"], p["goles_visitante"], p["prorroga"]) == (0, 0, (0, 2))


def test_penaltis_despues_de_la_prorroga():
    p = leer_linea("  Hednesford Town         v Gainsborough Trinity     4-5 pen. 4-4 a.e.t. (3-3, 2-0)")
    assert (p["goles_local"], p["goles_visitante"]) == (3, 3)
    assert p["prorroga"] == (4, 4) and p["penaltis"] == (4, 5)


def test_penaltis_sin_prorroga():
    p = leer_linea("    18:00  US Cremonese            v SSC Bari                 5-4 pen. (1-1, 0-0)")
    assert (p["goles_local"], p["goles_visitante"]) == (1, 1)
    assert p["prorroga"] is None and p["penaltis"] == (5, 4)
    q = leer_linea("    21:15  AC Monza                v FC Südtirol              9-8 pen. (0-0)")
    assert (q["goles_local"], q["goles_visitante"], q["penaltis"]) == (0, 0, (9, 8))


def test_prorroga_con_el_marcador_en_el_medio():
    p = leer_linea("  21:00  Venezia FC               3-2 a.e.t. (1-1, 0-1)  Chievo Verona")
    assert (p["local"], p["visitante"]) == ("Venezia FC", "Chievo Verona")
    assert (p["goles_local"], p["goles_visitante"], p["prorroga"]) == (1, 1, (3, 2))
    q = leer_linea("  15:30  Delfino Pescara          8-7 pen. 1-1 a.e.t. (1-1, 1-1)  SN Notaresco")
    assert (q["goles_local"], q["goles_visitante"]) == (1, 1) and q["penaltis"] == (8, 7)


def test_marcador_en_sus_cuatro_formas():
    assert marcador("2-1 (1-1)") == ((2, 1), None, None)
    assert marcador("0-0") == ((0, 0), None, None)
    assert marcador("3-1 a.e.t. (1-1, 1-0)") == ((1, 1), (3, 1), None)
    assert marcador("1-3 pen. 1-1 a.e.t. (0-0)") == ((0, 0), (1, 1), (1, 3))
    assert marcador("4-2 pen. (1-1, 1-0)") == ((1, 1), None, (4, 2))


def test_despacho_con_marcador_y_sin_marcador():
    p = leer_linea("  Tottenham Hotspur (ENG) v Stade Rennais (FRA)      0-3    [awarded]")
    assert p["despacho"] and (p["goles_local"], p["goles_visitante"]) == (0, 3)
    assert p["visitante"] == "Stade Rennais"
    q = leer_linea("  20:45  Hellas Verona FC         3-0  AS Roma                  [awarded]")
    assert q["despacho"] and (q["local"], q["visitante"]) == ("Hellas Verona FC", "AS Roma")
    r = leer_linea("           Leyton Orient           v Tottenham Hotspur        [awarded]")
    assert r["despacho"] and r["goles_local"] is None


def test_partido_anulado_o_aplazado():
    p = leer_linea("    20:45  Giugliano               v Taranto FC               [cancelled]")
    assert p["nota"] == "anulado" and p["goles_local"] is None and p["visitante"] == "Taranto FC"
    q = leer_linea("  Sporting Clube de Braga v Gil Vicente FC           [postponed]")
    assert q["nota"] == "aplazado" and q["visitante"] == "Gil Vicente FC"


def test_etiqueta_desconocida_es_un_error():
    with pytest.raises(ValueError, match="etiqueta desconocida"):
        leer_linea("  Hellas Verona v AS Roma  3-0  [abandoned]")


def test_marcador_pegado_al_nombre_con_un_espacio():
    # Así viene el único partido jugado del archivo belga de 2026/27.
    p = leer_linea("    20:45  Club Brugge             v KV Kortrijk 3-0")
    assert (p["visitante"], p["goles_local"], p["goles_visitante"]) == ("KV Kortrijk", 3, 0)


def test_hora_por_confirmar_y_llamada_a_nota_al_pie():
    p = leer_linea("    --:--  STVV                    v Royale Union Saint-Gilloise")
    assert (p["local"], p["visitante"], p["goles_local"]) == ("STVV", "Royale Union Saint-Gilloise", None)
    q = leer_linea("    20:45  Royale Union Saint-Gilloise v Lommel SK (*)")
    assert q["visitante"] == "Lommel SK"


def test_guion_en_el_lugar_del_marcador():
    p = leer_linea("         CD Cardassar             -  AD CF Épila")
    assert (p["local"], p["visitante"], p["goles_local"]) == ("CD Cardassar", "AD CF Épila", None)


def test_un_marcador_que_no_se_entiende_no_se_queda_en_el_nombre():
    # El lector de la Serie A dejaría «0-2 a.e.t.» dentro del nombre del visitante.
    with pytest.raises(ValueError, match="ilegible"):
        leer_linea("  Carlisle United         v Wigan Athletic           0-2 a.e.t.")
    with pytest.raises(ValueError, match="ilegible"):
        leer_linea("  Carlisle United         v Wigan Athletic           2-1 n.V. (1-1)")


def test_nombres_con_numeros_y_guiones():
    p = leer_linea("    15:30  FC 08 Villingen         v 1. FC Heidenheim 1846    0-4 (0-1)")
    assert (p["local"], p["visitante"]) == ("FC 08 Villingen", "1. FC Heidenheim 1846")
    q = leer_linea("  1. FC Köln               2-1 (1-0)  FC Schalke 04")
    assert (q["local"], q["visitante"], q["goles_local"]) == ("1. FC Köln", "FC Schalke 04", 2)


# ------------------------------------------------------------------- un archivo

def _leer(tmp_path, texto, comp=COPA, temporada="2024-25"):
    archivo = tmp_path / "x.txt"
    archivo.write_text(texto, encoding="utf-8")
    return leer_archivo(archivo, temporada, comp)


def test_archivo_con_rondas_fechas_sin_año_y_partidos_declarados(tmp_path):
    partidos, declarados = _leer(tmp_path, """= DFB Pokal 2024/25

# Date       Fri Aug 16 2024 - Sat May 24 2025 (281d)
# Matches    3

▪ Round 1
  Fri Aug 16 2024
    18:00  Würzburger Kickers      v 1899 Hoffenheim          3-5 pen. 2-2 a.e.t. (1-1, 1-1)
  Sat Aug 17
           SSV Ulm 1846            v Bayern München           0-4 (0-2)

▪ Quarterfinals
  Tue Feb 4 2025
           VfB Stuttgart           v FC Augsburg              1-0 (1-0)

▪ Final
  Sat May 24
           Arminia Bielefeld       v VfB Stuttgart            2-4 (0-3)
""")
    assert declarados == 3 and len(partidos) == 4
    assert [p.ronda for p in partidos] == ["Round 1", "Round 1", "Quarterfinals", "Final"]
    # Una fecha sin año toma el año que la deja más cerca de la fecha anterior.
    assert [p.fecha for p in partidos] == [date(2024, 8, 16), date(2024, 8, 17),
                                           date(2025, 2, 4), date(2025, 5, 24)]
    assert partidos[0].competicion == "de.copa" and partidos[0].nivel == "copa"
    assert all(p.jornada is None for p in partidos)


def test_goleadores_en_varias_lineas_no_son_partidos(tmp_path):
    partidos, _ = _leer(tmp_path, """= Serie A 2025/26

▪ Regular Season - 1
Sat Aug 23 2025
  20:45   Milan  1-2 (1-1)  Cremonese
                  (Strahinja PAVLOVIC 45+1';
                   Federico Baschirotto 28', Federico Bonazzoli 61')
  18:30   Genoa  0-0 (0-0)  Lecce
                  (Domenico BERARDI 73'(p), Martin Frese 90+3'(og))
Sun Aug 24
  18:30   Como  2-0 (0-0)  Lazio
""", comp=SERIE_A, temporada="2025-26")
    assert [(p.local, p.visitante) for p in partidos] == [
        ("Milan", "Cremonese"), ("Genoa", "Lecce"), ("Como", "Lazio")]
    assert [p.jornada for p in partidos] == [1, 1, 1]
    assert partidos[2].fecha == date(2025, 8, 24)


def test_ronda_dentro_de_una_etapa(tmp_path):
    partidos, _ = _leer(tmp_path, """= English Championship 2023/24

▪ Matchday 46
  Sat May 4 2024
    Leeds United  v Southampton FC  1-2 (1-2)

▪ Finals
▪▪ Semifinals
  Sun May 12
    Norwich City  v Leeds United  0-0
▪▪ Final
  Sun May 26
    Leeds United  v Southampton FC  0-1 (0-1)
""", comp=POR_CLAVE["eng.2"], temporada="2023-24")
    assert [p.ronda for p in partidos] == ["Matchday 46", "Finals, Semifinals", "Finals, Final"]
    assert [p.jornada for p in partidos] == [46, None, None]


def test_una_linea_que_no_se_entiende_es_un_error(tmp_path):
    with pytest.raises(ValueError, match="no se entiende"):
        _leer(tmp_path, "= DFB Pokal 2024/25\n\n▪ Round 1\n  Fri Aug 16 2024\n  Bayern München gegen Ulm\n")


def test_el_titulo_debe_ser_de_la_temporada(tmp_path):
    with pytest.raises(ValueError, match="título"):
        _leer(tmp_path, "= DFB Pokal 2023/24\n\n▪ Round 1\n", temporada="2024-25")


def test_un_partido_jugado_necesita_fecha_y_ronda(tmp_path):
    with pytest.raises(ValueError, match="sin fecha"):
        _leer(tmp_path, "= DFB Pokal 2024/25\n▪ Round 1\n  SSV Ulm 1846  v Bayern München  0-4 (0-2)\n")
    with pytest.raises(ValueError, match="sin ronda"):
        _leer(tmp_path, "= DFB Pokal 2024/25\n  Fri Aug 16 2024\n  SSV Ulm 1846  v Bayern München  0-4 (0-2)\n")


def test_partidos_sin_fecha_y_equipos_por_definir(tmp_path):
    partidos, _ = _leer(tmp_path, """= Belgium First Division A 2026/27

▪ 3. Round
  Sun Aug 23 2026
    18:30  Club Brugge             v Cercle Brugge
  TBC (uitgesteld wegens Europese play-offs, nieuwe datum volgt)
    --:--  STVV                    v Royale Union Saint-Gilloise

  (*) kan nog verschuiven

▪ 8. Round (datum TBC)
  SV Zulte Waregem        v KAA Gent
  N.N.                    v N.N.
""", comp=POR_CLAVE["be.1"], temporada="2026-27")
    assert [p.fecha for p in partidos] == [date(2026, 8, 23), None, None, None]
    assert [p.jornada for p in partidos] == [3, 3, 8, 8]
    assert partidos[3].nota == "equipos por definir"


def test_prorroga_incoherente_deja_los_noventa_minutos_por_confirmar(tmp_path):
    partidos, _ = _leer(tmp_path, """= ÖFB Cup 2023/24

▪ Round 1
  Fri Jul 21 2023
    19:00  ASK Voitsberg            1-2 a.e.t. (1-2, 1-2)  First Vienna FC
           SV Leobendorf            3-2 a.e.t. (2-2, 2-0)  SV Horn
""", comp=POR_CLAVE["at.copa"], temporada="2023-24")
    assert partidos[0].nota == "noventa minutos por confirmar" and not partidos[0].jugado
    assert partidos[0].prorroga == (1, 2)
    assert partidos[1].jugado and (partidos[1].goles_local, partidos[1].goles_visitante) == (2, 2)


def test_catalogo_sin_claves_repetidas_y_con_niveles_conocidos():
    assert len(POR_CLAVE) == len(CATALOGO)
    assert {c.nivel for c in CATALOGO} == set(europa.NIVELES)
    assert all((c.pais is None) == c.clave.startswith("uefa.") for c in CATALOGO)


# ------------------------------------------------------------------- los datos

@pytest.fixture(scope="module")
def todo():
    return {(c.clave, t): ps for c in CATALOGO for t, ps in leer_competicion(c).items()}


@con_datos
def test_la_serie_a_sale_igual_que_con_el_lector_del_simulador(todo):
    for temporada in europa.temporadas():
        viejos = leer_temporada(archivo_de(SERIE_A, temporada), temporada)
        nuevos = todo[("it.1", temporada)]
        assert len(viejos) == len(nuevos), temporada
        for v, n in zip(viejos, nuevos):
            assert (v.jornada, v.fecha, v.local, v.visitante, v.goles_local, v.goles_visitante,
                    v.despacho) == (n.jornada, n.fecha, canonico(n.local), canonico(n.visitante),
                                    n.goles_local, n.goles_visitante, n.despacho), (v, n)


@con_datos
def test_cada_archivo_trae_los_partidos_que_declara():
    leidos = 0
    for comp in CATALOGO:
        for temporada, archivo in archivos_de(comp).items():
            partidos, declarados = leer_archivo(archivo, temporada, comp)
            leidos += 1
            if (comp.clave, temporada) == ("be.1", "2026-27"):   # calendario sin cabecera
                assert declarados is None and len(partidos) == 306
            else:
                assert declarados == len(partidos), (comp.clave, temporada)
    assert leidos == 272


@con_datos
def test_las_fechas_leidas_cubren_las_que_declara_cada_archivo():
    """La cabecera da el primer y el último día. Si el año de una fecha se dedujera mal,
    el rango leído no coincidiría."""
    from datetime import datetime

    comprobados = 0
    for comp in CATALOGO:
        for temporada, archivo in archivos_de(comp).items():
            cabecera = re.search(r"^# Date\s+(.+?)\s+-\s+(.+?)\s+\(\d+d\)",
                                 archivo.read_text(encoding="utf-8"), re.M)
            fechas = [p.fecha for p in leer_archivo(archivo, temporada, comp)[0] if p.fecha]
            if cabecera is None:
                continue
            fin = datetime.strptime(cabecera.group(2), "%a %b %d %Y").date()
            inicio = cabecera.group(1)
            if not re.search(r"\d{4}$", inicio):
                inicio += f" {fin.year}"
            inicio = datetime.strptime(inicio, "%a %b %d %Y").date()
            assert (min(fechas), max(fechas)) == (inicio, fin), (comp.clave, temporada)
            comprobados += 1
    assert comprobados == 264


@con_datos
def test_todas_las_fechas_caen_dentro_de_su_temporada(todo):
    """Vale también para los ocho archivos que no declaran sus fechas en la cabecera."""
    for (clave, temporada), partidos in todo.items():
        año = int(temporada[:4])
        for p in partidos:
            if p.fecha is not None:
                assert date(año, 6, 1) <= p.fecha <= date(año + 1, 8, 31), (clave, temporada, p)


@con_datos
def test_temporadas_completas_de_las_ligas_que_usa_el_encargo_del_entrenador(todo):
    for clave, primera, partidos in (("it.1", 2013, 380), ("eng.1", 2013, 380), ("pt.1", 2018, 306)):
        for año in range(primera, 2026):
            temporada = f"{año}-{str(año + 1)[2:]}"
            liga = [p for p in todo[(clave, temporada)] if p.jornada is not None]
            assert len(liga) == partidos and all(p.jugado for p in liga), (clave, temporada)
            assert len({(p.local, p.visitante) for p in liga}) == partidos, (clave, temporada)


@con_datos
def test_la_carpeta_belga_2021_22_trae_la_temporada_2020_21(todo):
    assert ("be.1", "2021-22") not in todo and ("be.1", "2022-23") not in todo
    partidos = todo[("be.1", "2020-21")]
    assert len(partidos) == 330
    assert min(p.fecha for p in partidos) == date(2020, 8, 8)
    assert max(p.fecha for p in partidos) == date(2021, 5, 23)


@con_datos
def test_prorrogas_y_penaltis_son_coherentes(todo):
    con_extra = [p for ps in todo.values() for p in ps if p.prorroga or p.penaltis]
    assert len(con_extra) > 900
    por_confirmar = [p for p in con_extra if p.nota == "noventa minutos por confirmar"]
    assert len(por_confirmar) == 4
    for p in con_extra:
        if p.penaltis:
            assert p.penaltis[0] != p.penaltis[1], p
        if p.prorroga and p.jugado:
            assert p.prorroga[0] >= p.goles_local and p.prorroga[1] >= p.goles_visitante, p
    # En las copas a un partido, la prórroga solo llega con empate a los noventa minutos.
    a_un_partido = [p for p in con_extra if p.jugado
                    and p.competicion in ("eng.copa", "de.copa", "fr.copa", "nl.copa", "pt.copa",
                                          "be.copa", "it.copa", "at.copa")]
    assert len(a_un_partido) > 500
    assert all(p.goles_local == p.goles_visitante for p in a_un_partido)


def _tablas_de_inglaterra(archivo: Path) -> dict[str, dict[str, tuple]]:
    """Las clasificaciones finales de un `.conf.txt` de openfootball/england."""
    fila = re.compile(r"^\s*\d+\s+(.+?)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)-(\d+)\s+(\d+)"
                      r"(?:\s+\[(-\d+)\])?\s*$")
    tablas, actual = {}, None
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        if linea.startswith("="):
            actual = tablas.setdefault(re.sub(r"\s+#.*$", "", linea.lstrip("= ").strip()), {})
        elif m := fila.match(linea):
            actual[m.group(1)] = tuple(int(x) for x in m.groups()[1:8]) + (int(m.group(9) or 0),)
    return tablas


@con_datos
def test_las_tablas_de_inglaterra_coinciden_con_las_de_la_fuente(todo):
    """openfootball/england trae hasta 2018/19 un `.conf.txt` con las clasificaciones.
    No es un archivo de partidos. Sirve para comprobar los partidos leídos."""
    from simulador.clubes import Clubes

    clubes = Clubes()
    comprobadas = 0
    for año in range(2013, 2019):
        temporada = f"{año}-{str(año + 1)[2:]}"
        conf = _tablas_de_inglaterra(DATOS / "openfootball_england" / temporada / ".conf.txt")
        for clave, titulo in (("eng.1", "English Premier League"), ("eng.2", "English Championship")):
            tabla = next((t for nombre, t in conf.items() if nombre.startswith(titulo)), None)
            if tabla is None:
                continue
            propia = defaultdict(lambda: [0] * 7)
            for p in todo[(clave, temporada)]:
                if p.jornada is None:
                    continue
                for equipo, favor, contra in ((p.local, p.goles_local, p.goles_visitante),
                                              (p.visitante, p.goles_visitante, p.goles_local)):
                    f = propia[clubes.buscar(equipo, "eng", ("wal",))[0]]
                    f[0] += 1
                    f[1 if favor > contra else 2 if favor == contra else 3] += 1
                    f[4] += favor
                    f[5] += contra
                    f[6] += 3 * (favor > contra) + (favor == contra)
            for equipo, (pj, v, e, d, gf, gc, pts, sancion) in tabla.items():
                esperado = (pj, v, e, d, gf, gc, pts - sancion)
                if (temporada, equipo) in (("2014-15", "Huddersfield Town"), ("2014-15", "Blackpool")):
                    # Blackpool - Huddersfield se suspendió con 0-0 y el resultado quedó.
                    # El archivo de partidos lo trae y la tabla de la fuente no lo cuenta.
                    esperado = (pj + 1, v, e + 1, d, gf, gc, pts + 1 - sancion)
                assert tuple(propia[clubes.buscar(equipo, "eng", ("wal",))[0]]) == esperado, (
                    temporada, clave, equipo)
            comprobadas += 1
    assert comprobadas == 9


@con_datos
def test_los_resultados_guardados_salen_del_codigo(tmp_path):
    """resultados/europa/ se vuelve a calcular y debe salir igual."""
    import pandas as pd

    tabla = europa.como_tabla(europa.leer_europa())
    for nombre, calculada in (("cobertura.csv", europa.cobertura(tabla)),
                              ("conexiones.csv", europa.conexiones(tabla)),
                              ("clubes.csv", europa.tabla_de_clubes(tabla))):
        calculada.to_csv(tmp_path / nombre, index=False)
        assert (tmp_path / nombre).read_text(encoding="utf-8") == \
            (europa.RESULTADOS / nombre).read_text(encoding="utf-8"), nombre
    cobertura = pd.read_csv(europa.RESULTADOS / "cobertura.csv")
    assert len(cobertura) == len(CATALOGO) * len(europa.temporadas())
    assert set(cobertura["estado"]) == {"leída", "ausente en la fuente", "no existía"}
    leidas = cobertura[cobertura["estado"] == "leída"]
    assert len(leidas) == 272 and (leidas["partidos"] >= leidas["jugados"]).all()
    # La Conference League empezó en 2021/22: antes no es un hueco.
    conference = cobertura[cobertura["competicion"] == "uefa.conf"].set_index("temporada")["estado"]
    assert conference["2020-21"] == "no existía" and conference["2021-22"] == "leída"
    assert conference["2025-26"] == "ausente en la fuente"
