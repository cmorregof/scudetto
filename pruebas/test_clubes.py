"""Pruebas de los identificadores de club. Las de datos necesitan herramientas/bajar_datos.sh."""
import csv
import re
from collections import defaultdict

import pytest

from simulador import clubes as modulo
from simulador.clubes import CLUBS, EXCEPCIONES, PAIS_UEFA, Clubes, leer_clubs, normal
from simulador.datos import canonico
from simulador.europa import CATALOGO, DATOS, archivos_de, leer_europa, temporadas

HAY_DATOS = CLUBS.exists() and all((DATOS / c.repo).exists() for c in CATALOGO)
con_datos = pytest.mark.skipif(not HAY_DATOS, reason="faltan los datos de las otras ligas")


def test_normal_quita_tildes_mayusculas_y_puntuacion():
    assert normal("Bor. Mönchengladbach") == "bor monchengladbach"
    assert normal("  1. FC   Köln ") == "1 fc koln"
    assert normal("Qarabağ Ağdam FK") == "qarabag agdam fk"
    assert normal("Brøndby IF") == "brondby if"
    assert normal("Śląsk Wrocław") == "slask wroclaw"
    assert normal("L.R. Vicenza") != normal("LR Vicenza")   # por eso hay una excepción a mano


def test_leer_clubs_con_alias_filiales_idiomas_y_comentarios(tmp_path):
    carpeta = tmp_path / "europe" / "portugal"
    carpeta.mkdir(parents=True)
    (carpeta / "pt.clubs.txt").write_text("""====================================
=  Portugal

SL Benfica,       Lisboa
  | Benfica | Benfica Lis. | Benfica Lisboa
  | Sport Lisboa e Benfica
  | Benfica Lissabon [de]
ii) SL Benfica B
  | Benfica B

UD Vilafranquense (-2023),    Vila Franca de Xira   # a municipality in the Lisbon District
  ## nota suelta
Casa Pia,         Lisboa
""", encoding="utf-8")
    (carpeta / "pt.clubs.props.txt").write_text("Name, Web\nSL Benfica, www.slbenfica.pt\n", encoding="utf-8")
    leidos = leer_clubs(tmp_path)
    assert set(leidos) == {"pt:SL Benfica", "pt:SL Benfica B", "pt:UD Vilafranquense (-2023)",
                           "pt:Casa Pia"}
    assert leidos["pt:SL Benfica"].alias == ("Benfica", "Benfica Lis.", "Benfica Lisboa",
                                             "Sport Lisboa e Benfica", "Benfica Lissabon")
    resolutor = Clubes(tmp_path, tmp_path / "no_hay.csv")
    assert resolutor.buscar("Sport Lisboa e Benfica", "pt") == ("pt:SL Benfica", "clubs")
    assert resolutor.buscar("benfica b", "pt") == ("pt:SL Benfica B", "clubs")
    assert resolutor.buscar("UD Vilafranquense", "pt") == ("pt:UD Vilafranquense (-2023)", "clubs")
    assert resolutor.buscar("Benfica", "es") == (None, "sin ficha")
    assert resolutor.buscar("Benfica", "es", ("pt",)) == ("pt:SL Benfica", "clubs")
    assert resolutor.buscar("N.N.", "pt") == (None, "por definir")


def test_el_nombre_canonico_gana_al_alias_y_la_excepcion_gana_a_los_dos(tmp_path):
    carpeta = tmp_path / "europe" / "spain"
    carpeta.mkdir(parents=True)
    (carpeta / "es.clubs.txt").write_text("""Lorca FC
  | Lorca
Lorca FC (2003-2022),   Lorca
  | La Hoya Lorca CF
CF Lorca Deportiva,  2012, Lorca
  | Lorca
""", encoding="utf-8")
    sin_excepciones = Clubes(tmp_path, tmp_path / "no_hay.csv")
    assert sin_excepciones.buscar("Lorca FC", "es") == (None, "ambiguo")
    assert sin_excepciones.buscar("Lorca", "es") == (None, "ambiguo")
    assert sin_excepciones.buscar("CF Lorca Deportiva", "es") == ("es:CF Lorca Deportiva", "clubs")
    manual = tmp_path / "clubes.csv"
    manual.write_text("pais,nombre,club,motivo\nes,Lorca FC,es:Lorca FC (2003-2022),prueba\n",
                      encoding="utf-8")
    assert Clubes(tmp_path, manual).buscar("Lorca FC", "es") == ("es:Lorca FC (2003-2022)", "manual")


def test_los_codigos_de_pais_son_unicos():
    assert len(set(PAIS_UEFA.values())) == len(PAIS_UEFA)


# ------------------------------------------------------------------- los datos

@pytest.fixture(scope="module")
def resueltos():
    """(partido, (identificador, origen) del local, lo mismo del visitante)."""
    clubes = Clubes()
    return [(p, *clubes.de_partido(p)) for p in leer_europa()]


@con_datos
def test_todos_los_equipos_de_todos_los_partidos_tienen_identificador_unico(resueltos):
    """En ligas y copas europeas el identificador sale de `clubs` o de la tabla manual.
    En las copas nacionales se admite un club sin ficha, con su nombre como identificador.
    Ningún nombre queda ambiguo, y un mismo nombre nunca da dos identificadores."""
    de_un_nombre = defaultdict(set)
    por_origen = defaultdict(int)
    for p, local, visitante in resueltos:
        for nombre, codigo, (club, origen) in ((p.local, p.pais_local, local),
                                               (p.visitante, p.pais_visitante, visitante)):
            por_origen[origen] += 1
            assert origen != "ambiguo", (p.competicion, p.temporada, nombre)
            if origen == "por definir":
                assert not p.jugado and club is None
                continue
            if origen == "sin ficha":
                assert p.nivel == "copa", (p.competicion, p.temporada, nombre)
                club = f"{p.pais}:{nombre}"
            assert club
            de_un_nombre[(p.pais or PAIS_UEFA[codigo], nombre)].add(club)
    assert all(len(ids) == 1 for ids in de_un_nombre.values())
    assert por_origen["clubs"] > 140_000 and por_origen["manual"] > 2_000
    assert por_origen["sin ficha"] == 1_043 and por_origen["por definir"] == 6


@con_datos
def test_cada_liga_tiene_los_equipos_que_declara_su_archivo(resueltos):
    """Dos nombres del mismo club con identificadores distintos darían un equipo de más,
    y dos clubes con el mismo identificador darían uno de menos."""
    equipos = defaultdict(set)
    for p, (local, _), (visitante, _) in resueltos:
        if p.nivel in ("primera", "segunda"):
            equipos[(p.competicion, p.temporada)] |= {local, visitante}
    comprobadas = 0
    for comp in CATALOGO:
        if comp.nivel not in ("primera", "segunda"):
            continue
        for temporada, archivo in archivos_de(comp).items():
            declarados = re.search(r"^# Teams\s+(\d+)", archivo.read_text(encoding="utf-8"), re.M)
            if declarados:
                assert len(equipos[(comp.clave, temporada)]) == int(declarados.group(1)), (
                    comp.clave, temporada)
                comprobadas += 1
    assert comprobadas > 150


@con_datos
def test_entre_dos_temporadas_seguidas_solo_cambian_los_ascensos(resueltos):
    """Un club con dos identificadores parecería un descenso y un ascenso de más."""
    equipos = defaultdict(set)
    for p, (local, _), (visitante, _) in resueltos:
        if p.nivel == "primera":
            equipos[(p.competicion, p.temporada)] |= {local, visitante}
    orden = temporadas()
    pares = 0
    for (clave, temporada), ahora in equipos.items():
        antes = equipos.get((clave, orden[orden.index(temporada) - 1])) if temporada != orden[0] else None
        if antes:
            assert len(ahora - antes) <= 3, (clave, temporada, sorted(ahora - antes))
            pares += 1
    assert pares > 90


@con_datos
def test_los_clubes_de_las_copas_europeas_son_los_de_su_liga(resueltos):
    """Lo que conecta a las ligas es que el club tenga el mismo identificador en su
    liga y en Europa. Se comprueba con las ligas leídas: quien juega en Europa jugó en la
    primera o la segunda división de su país esa temporada o la anterior."""
    orden = temporadas()
    liga = defaultdict(set)
    for p, (local, _), (visitante, _) in resueltos:
        if p.nivel in ("primera", "segunda"):
            liga[(p.pais, p.temporada)] |= {local, visitante}
    de_la_liga = {"MCO": "fr"}        # el Mónaco juega la liga francesa
    casan, fuera = 0, set()
    for p, (local, _), (visitante, _) in resueltos:
        if p.pais is not None:
            continue
        for codigo, club in ((p.pais_local, local), (p.pais_visitante, visitante)):
            pais = de_la_liga.get(codigo, PAIS_UEFA[codigo])
            i = orden.index(p.temporada)
            cerca = liga.get((pais, p.temporada), set()) | liga.get((pais, orden[i - 1]), set())
            if not cerca:
                continue              # país o temporadas sin liga leída
            if club in cerca:
                casan += 1
            else:
                fuera.add((club, p.temporada))
    assert casan == 4040
    assert fuera == set()


@con_datos
def test_los_identificadores_respetan_los_nombres_del_simulador(resueltos):
    """En la Serie A, dos formas del mismo club según `simulador.datos.canonico` tienen
    el mismo identificador, y dos clubes distintos tienen identificadores distintos."""
    de_canonico, de_club = defaultdict(set), defaultdict(set)
    for p, (local, _), (visitante, _) in resueltos:
        if p.competicion == "it.1":
            for nombre, club in ((p.local, local), (p.visitante, visitante)):
                de_canonico[canonico(nombre)].add(club)
                de_club[club].add(canonico(nombre))
    assert len(de_canonico) == 38 and len(de_club) == 38
    assert all(len(v) == 1 for v in de_canonico.values())
    assert all(len(v) == 1 for v in de_club.values())


@con_datos
def test_clubes_que_la_fuente_junta_y_son_distintos():
    clubes = Clubes()
    assert clubes.buscar("CSKA Sofia", "bg")[0] != clubes.buscar("CSKA 1948 Sofia", "bg")[0]
    assert clubes.buscar("Belenenses SAD", "pt")[0] == clubes.buscar("B-SAD", "pt")[0]
    assert clubes.buscar("Belenenses SAD", "pt")[0] != clubes.buscar("Os Belenenses", "pt")[0]
    assert clubes.buscar("AS Monaco", "fr", ("mc",)) == ("mc:AS Monaco", "clubs")
    assert clubes.buscar("Swansea City", "eng", ("wal",)) == ("wal:Swansea City AFC", "clubs")
    assert clubes.buscar("Milan", "it")[0] == clubes.buscar("AC Milan", "it")[0] == "it:AC Milan"


@con_datos
def test_cada_excepcion_manual_se_usa_y_apunta_a_un_club_que_existe(resueltos):
    clubes = Clubes()
    with EXCEPCIONES.open(encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))
    assert len({(r["pais"], normal(r["nombre"])) for r in filas}) == len(filas)
    usadas = set()
    for p, local, visitante in resueltos:
        for nombre, codigo, (club, origen) in ((p.local, p.pais_local, local),
                                               (p.visitante, p.pais_visitante, visitante)):
            if origen == "manual":
                usadas.add((p.pais or PAIS_UEFA[codigo], normal(nombre)))
    nuevos = set()
    for r in filas:
        assert (r["pais"], normal(r["nombre"])) in usadas, r
        assert r["motivo"].strip(), r
        if r["club"] not in clubes.clubes:
            nuevos.add(r["club"])
    # Un club que `clubs` no trae debe decirlo en algún motivo.
    for club in nuevos:
        assert any(r["club"] == club and ("no está en clubs" in r["motivo"] or "clubs la junta" in r["motivo"])
                   for r in filas), club
    assert nuevos == {"be:RAAL La Louvière", "by:FK Isloch Minsk", "es:AD Ceuta FC",
                      "ge:Spaeri FC", "bg:FC CSKA 1948 Sofia", "pt:B-SAD"}
    assert modulo.POR_DEFINIR == "N.N."
