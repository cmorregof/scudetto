"""Simulación del resto de la temporada con el modelo jerárquico de Baio y Blangiardo.

El modelo se ajusta con los partidos jugados antes de una fecha de corte. Cada simulación
toma un sorteo distinto de la posterior, simula los goles de los partidos pendientes con
ese sorteo y arma la tabla final con `simulador/tabla.py`. Así la incertidumbre de los
parámetros llega hasta la probabilidad de título, de Champions y de descenso.

**Partidos de desempate.** Desde 2022/23, si dos equipos empatan a puntos en el primer
puesto o en el límite del descenso, decide un partido de desempate (docs/REGLAS.md). En la
simulación lo decide el mismo modelo de goles con el mismo sorteo de la posterior:

* Título: un partido en casa del mejor clasificado según la classifica avulsa. Si empatan,
  los penales se deciden con probabilidad 1/2.
* Permanencia: ida en casa del peor clasificado y vuelta en casa del mejor. Gana quien
  marque más goles en total, sin valor doble del gol de visitante. Con igualdad, penales
  con probabilidad 1/2.

El simulador no sabe qué equipos jugarán una final europea, así que supone que ninguno la
juega y siempre aplica el partido de desempate (simplificación de docs/REGLAS.md).

**Sanciones.** Se restan las sanciones de `simulador/reglas/sanciones.csv` que ya se
conocían en la fecha de corte (`sanciones_conocidas`). En las temporadas cerradas, la
tabla real con la que se compara lleva todas las sanciones.

**Fecha de corte.** Internamente el corte es el primer día que el modelo no ve, como en
`simulador/validacion.py`. En los archivos de `resultados/`, `fecha_de_corte` es la fecha
del último partido que vio el modelo.

**Número de sorteos.** La validación usó 4 cadenas de 500 sorteos. Aquí se usan 4 cadenas
de 2500 para tener 10 000 sorteos y una simulación por sorteo. Es la misma posterior con
más precisión de Monte Carlo. La versión y la ventana del modelo son las de
`resultados/validacion/hiperparametros.json` y no se tocan.

Uso:
    python -m simulador.simular evolucion 2025-26   # probabilidades por jornada
    python -m simulador.simular retrospectiva       # jornada 13 de 2014/15 a 2024/25
    python -m simulador.simular posicion_final 2025-26
    python -m simulador.simular pronostico          # pronóstico registrado de 2026/27
    python -m simulador.simular corte               # corte nuevo de 2026/27, con fuentes/
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from simulador.datos import Partido
from simulador.jerarquico import Jerarquico
from simulador.tabla import Reglas, aplicar_spareggi, ordenar, reglas_de, sanciones_de, tabla_oficial

RAIZ = Path(__file__).resolve().parent.parent
RESULTADOS = RAIZ / "resultados"
DATOS = RAIZ / "datos" / "openfootball_italy"
HIPERPARAMETROS = RESULTADOS / "validacion" / "hiperparametros.json"
SEMILLA = 20261128
N_SIMULACIONES = 10_000
CADENAS, CALENTAMIENTO, SORTEOS_POR_CADENA = 4, 500, 2500
TEMPORADA_EN_CURSO = "2026-27"
RETROSPECTIVA = [f"{a}-{str(a + 1)[2:]}" for a in range(2014, 2025)]
JORNADA_RETROSPECTIVA = 13
MODELO = "jerarquico"
EVENTOS = ("titulo", "champions", "descenso")

# Fecha de imposición de cada sanción de sanciones.csv, para saber si ya se conocía en el
# corte. Fuentes en docs/REGLAS.md. Parma: la primera de sus tres quitas, que Sky reportó
# el 9-dic-2014; se toma la quita entera desde esa fecha. Chievo: tribunal federal
# nacional, 13-sep-2018. Juventus: corte federal de apelación, 22-may-2023 (la quita
# anterior, de 15 puntos y luego anulada, también fue posterior a noviembre de 2022).
FECHA_SANCION = {
    ("2014-15", "Parma Calcio 1913"): pd.Timestamp("2014-12-09"),
    ("2018-19", "Chievo Verona"): pd.Timestamp("2018-09-13"),
    ("2022-23", "Juventus FC"): pd.Timestamp("2023-05-22"),
}


def sanciones_conocidas(temporada: str, corte: pd.Timestamp) -> dict[str, int]:
    """Sanciones de `temporada` impuestas antes de `corte`."""
    salida = {}
    for equipo, puntos in sanciones_de(temporada).items():
        fecha = FECHA_SANCION.get((temporada, equipo))
        if fecha is None:
            raise ValueError(f"falta la fecha de la sanción de {equipo} en {temporada}")
        if fecha < corte:
            salida[equipo] = puntos
    return salida


# ------------------------------------------------------------------------- estado

@dataclass
class Estado:
    """Equipos de la temporada, partidos ya jugados y partidos pendientes en el corte."""
    temporada: str
    corte: pd.Timestamp
    equipos: list
    jugados: pd.DataFrame
    pendientes: pd.DataFrame


def estado(df: pd.DataFrame, temporada: str, corte: pd.Timestamp) -> Estado:
    temp = df[df.temporada == temporada]
    equipos = sorted(set(temp.local) | set(temp.visitante))
    ya = temp.jugado & (temp.fecha < corte)
    return Estado(temporada, corte, equipos, temp[ya], temp[~ya])


def ultima_fecha_vista(df: pd.DataFrame, corte: pd.Timestamp) -> pd.Timestamp:
    """Fecha del último partido jugado antes del corte, de cualquier temporada."""
    return df[df.jugado & (df.fecha < corte)].fecha.max()


# ------------------------------------------------------------------------- parámetros

@dataclass
class Fuerzas:
    """Sorteos de la posterior por equipo de la temporada: ataque y defensa (S × T)."""
    ataque: np.ndarray
    defensa: np.ndarray
    local: np.ndarray
    intercepto: np.ndarray

    @property
    def sorteos(self) -> int:
        return len(self.local)

    def log_medias(self, d: np.ndarray, h: np.ndarray, a: np.ndarray):
        """log θ1 y log θ2 del partido h contra a (h en casa) en los sorteos d."""
        b = self.intercepto[d]
        return (b + self.local[d] + self.ataque[d, h] + self.defensa[d, a],
                b + self.ataque[d, a] + self.defensa[d, h])


def fuerzas(modelo: Jerarquico, equipos: list, temporada: str) -> Fuerzas:
    """Los parámetros que el modelo usa para cada equipo de `temporada`, con
    `Jerarquico.parametros`, que ya resuelve los ascendidos."""
    pares = [modelo.parametros(e, temporada) for e in equipos]
    post = modelo.posterior
    return Fuerzas(np.column_stack([p[0] for p in pares]), np.column_stack([p[1] for p in pares]),
                   np.asarray(post.local), np.asarray(post.intercepto))


def asignar_sorteos(n_sim: int, n_sorteos: int, rng: np.random.Generator) -> np.ndarray:
    """Índice del sorteo de la posterior que usa cada simulación. Si hay sorteos de sobra,
    cada simulación usa uno distinto. Si no, se reparten por igual."""
    if n_sim <= n_sorteos:
        return rng.choice(n_sorteos, size=n_sim, replace=False)
    return rng.permutation(np.resize(np.arange(n_sorteos), n_sim))


# ------------------------------------------------------------------------- desempates

def _penales(rng: np.random.Generator, a: int, b: int) -> int:
    return a if rng.random() < 0.5 else b


def spareggio_con_modelo(f: Fuerzas, d: int, rng: np.random.Generator) -> Callable[[int, int, str], int]:
    """Función de desempate para `tabla.aplicar_spareggi` con el sorteo d de la posterior.
    `a` es el mejor clasificado según la classifica avulsa."""
    def decidir(a: int, b: int, tipo: str) -> int:
        idx = np.array([d])
        if tipo == "titulo":
            ll, lm = f.log_medias(idx, np.array([a]), np.array([b]))
            ga, gb = rng.poisson(np.exp(ll[0])), rng.poisson(np.exp(lm[0]))
        else:
            ida_b, ida_a = f.log_medias(idx, np.array([b]), np.array([a]))
            vuelta_a, vuelta_b = f.log_medias(idx, np.array([a]), np.array([b]))
            ga = rng.poisson(np.exp(ida_a[0])) + rng.poisson(np.exp(vuelta_a[0]))
            gb = rng.poisson(np.exp(ida_b[0])) + rng.poisson(np.exp(vuelta_b[0]))
        if ga != gb:
            return a if ga > gb else b
        return _penales(rng, a, b)
    return decidir


# ------------------------------------------------------------------------- simulación

@dataclass
class Simulacion:
    temporada: str
    equipos: list
    puesto: np.ndarray            # n_sim × T, puesto final (1 = campeón) de cada equipo
    puntos: np.ndarray            # n_sim × T, puntos finales con sanciones
    puntos_actuales: np.ndarray   # T, con las sanciones conocidas
    partidos_jugados: np.ndarray  # T
    reglas: Reglas

    def probabilidades(self) -> pd.DataFrame:
        T = len(self.equipos)
        p = lambda m: m.mean(axis=0)
        q = np.percentile(self.puntos, [5, 50, 95], axis=0)
        return pd.DataFrame({
            "equipo": self.equipos,
            "p_titulo": p(self.puesto == 1),
            "p_champions": p(self.puesto <= self.reglas.puestos_champions),
            "p_descenso": p(self.puesto > T - self.reglas.descensos),
            "puntos_p05": q[0], "puntos_p50": q[1], "puntos_p95": q[2],
            "puntos_actuales": self.puntos_actuales, "partidos_jugados": self.partidos_jugados,
        }).sort_values(["p_titulo", "p_champions", "p_descenso", "puntos_p50"],
                       ascending=[False, False, True, False]).reset_index(drop=True)

    def puestos(self) -> pd.DataFrame:
        T = len(self.equipos)
        filas = [{"equipo": e, "puesto": k, "probabilidad": float(np.mean(self.puesto[:, i] == k))}
                 for i, e in enumerate(self.equipos) for k in range(1, T + 1)]
        return pd.DataFrame(filas)


def simular(modelo: Jerarquico | None, df: pd.DataFrame, temporada: str, corte: pd.Timestamp,
            n_sim: int = N_SIMULACIONES, semilla: int = SEMILLA,
            sanciones: dict[str, int] | None = None, reglas: Reglas | None = None) -> Simulacion:
    """Simula `n_sim` veces el resto de `temporada` desde `corte`.

    `modelo` es un `Jerarquico` ya ajustado con los partidos anteriores al corte. Si no
    quedan partidos pendientes ni hace falta un desempate, puede ser None."""
    rng = np.random.default_rng(semilla)
    reglas = reglas or reglas_de(temporada)
    est = estado(df, temporada, corte)
    eq = est.equipos
    T, idx = len(eq), {e: i for i, e in enumerate(eq)}
    sanciones = sanciones_conocidas(temporada, corte) if sanciones is None else sanciones
    sancion = np.array([sanciones.get(e, 0) for e in eq], dtype=int)

    jh = est.jugados.local.map(idx).to_numpy(dtype=int)
    ja = est.jugados.visitante.map(idx).to_numpy(dtype=int)
    jgl, jgv = est.jugados.gl.astype(int).to_numpy(), est.jugados.gv.astype(int).to_numpy()
    ph = est.pendientes.local.map(idx).to_numpy(dtype=int)
    pa = est.pendientes.visitante.map(idx).to_numpy(dtype=int)
    actuales = (np.bincount(jh, 3 * (jgl > jgv) + (jgl == jgv), T)
                + np.bincount(ja, 3 * (jgv > jgl) + (jgl == jgv), T)).astype(int) - sancion
    jugados = (np.bincount(jh, minlength=T) + np.bincount(ja, minlength=T)).astype(int)

    f = None
    if modelo is not None:
        f = fuerzas(modelo, eq, temporada)
        sorteo = asignar_sorteos(n_sim, f.sorteos, rng)
        ll, lm = f.log_medias(sorteo[:, None], ph[None, :], pa[None, :])
        gl_sim, gv_sim = rng.poisson(np.exp(ll)), rng.poisson(np.exp(lm))
    elif len(ph):
        raise ValueError("hay partidos pendientes y no hay modelo")
    else:
        sorteo = np.zeros(n_sim, dtype=int)
        gl_sim = gv_sim = np.zeros((n_sim, 0), dtype=int)

    local, visitante = np.concatenate([jh, ph]), np.concatenate([ja, pa])
    puesto = np.empty((n_sim, T), dtype=np.int16)
    puntos = np.empty((n_sim, T), dtype=np.int16)
    for s in range(n_sim):
        gl, gv = np.concatenate([jgl, gl_sim[s]]), np.concatenate([jgv, gv_sim[s]])
        orden, e = ordenar(T, local, visitante, gl, gv, sancion, rng)
        desempate = None if f is None else spareggio_con_modelo(f, int(sorteo[s]), rng)
        if desempate is None and reglas.spareggio:
            desempate = _sin_modelo
        orden = aplicar_spareggi(orden, e["pts"], reglas, desempate)
        puesto[s, orden] = np.arange(1, T + 1)
        puntos[s] = e["pts"]
    return Simulacion(temporada, eq, puesto, puntos, actuales, jugados, reglas)


def _sin_modelo(a: int, b: int, tipo: str) -> int:
    raise ValueError("hace falta un partido de desempate y no hay modelo para decidirlo")


# ------------------------------------------------------------------------- ajustes

def hiperparametros() -> dict:
    return json.loads(HIPERPARAMETROS.read_text())[MODELO]


def construir(sorteos_por_cadena: int = SORTEOS_POR_CADENA):
    from simulador.jerarquico_stan import JerarquicoStan
    hp = hiperparametros()
    return JerarquicoStan(version=hp["version"], ventana=hp["ventana"], cadenas=CADENAS,
                          calentamiento=CALENTAMIENTO, sorteos=sorteos_por_cadena, nombre=MODELO)


def ajustar(df: pd.DataFrame, corte: pd.Timestamp, crear: Callable = construir) -> Jerarquico:
    historia = df[(df.fecha < corte) & df.jugado]
    return crear().ajustar(historia, corte=corte)


def cortes_por_jornada(df: pd.DataFrame, temporada: str) -> list[tuple[int, pd.Timestamp]]:
    """(jornadas antes del corte, corte) para el corte previo a cada jornada con partidos
    jugados. El corte es el día del primer partido de la jornada, como en la validación.
    Un partido aplazado de una jornada anterior queda pendiente hasta que se juega."""
    temp = df[df.temporada == temporada]
    inicio = temp.groupby("jornada").fecha.min()
    jugadas = sorted(temp[temp.jugado].jornada.unique())
    return [(int(j) - 1, inicio[j]) for j in jugadas]


# ------------------------------------------------------------------------- evolución

COLUMNAS_EVOLUCION = ["temporada", "jornada", "fecha_de_corte", "equipo", "p_titulo",
                      "p_champions", "p_descenso", "modelo"]


def filas_evolucion(sim: Simulacion, jornada: int, fecha_vista: pd.Timestamp) -> pd.DataFrame:
    p = sim.probabilidades()
    return p.assign(temporada=sim.temporada, jornada=jornada,
                    fecha_de_corte=fecha_vista.date().isoformat(), modelo=MODELO)[COLUMNAS_EVOLUCION]


def evolucion(df: pd.DataFrame, temporada: str, crear: Callable = construir,
              n_sim: int = N_SIMULACIONES, cortes: list | None = None,
              registro: Callable[[str], None] = print) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Probabilidades de cada equipo desde el corte previo a cada jornada jugada. Si la
    temporada terminó, agrega la fila final con la tabla real. Devuelve también los
    diagnósticos de cada ajuste."""
    filas, diagnosticos = [], []
    for jornada, corte in (cortes if cortes is not None else cortes_por_jornada(df, temporada)):
        t = time.time()
        modelo = ajustar(df, corte, crear)
        sim = simular(modelo, df, temporada, corte, n_sim=n_sim, semilla=SEMILLA + jornada)
        filas.append(filas_evolucion(sim, jornada, ultima_fecha_vista(df, corte)))
        diagnosticos.append({"temporada": temporada, "jornada": jornada,
                             "corte": corte.date().isoformat(), **modelo.posterior.diagnosticos})
        registro(f"{temporada} jornada {jornada}: {time.time() - t:.0f} s {diagnosticos[-1]}")
    temp = df[df.temporada == temporada]
    if temp.jugado.all():
        fin = temp.fecha.max() + pd.Timedelta(days=1)
        final = resultado_real(df, temporada)
        filas.append(final.assign(temporada=temporada, jornada=int(temp.jornada.max()),
                                  fecha_de_corte=(fin - pd.Timedelta(days=1)).date().isoformat(),
                                  modelo=MODELO)[COLUMNAS_EVOLUCION])
    return pd.concat(filas, ignore_index=True), pd.DataFrame(diagnosticos)


def resultado_real(df: pd.DataFrame, temporada: str) -> pd.DataFrame:
    """Tabla final oficial con los eventos ocurridos, como probabilidades 0 o 1."""
    t = tabla_oficial(_partidos(df[df.temporada == temporada]), temporada)
    r = reglas_de(temporada)
    T = len(t)
    return pd.DataFrame({"equipo": t.equipo, "puesto": t.puesto, "puntos": t.pts,
                         "p_titulo": (t.puesto == 1).astype(float),
                         "p_champions": (t.puesto <= r.puestos_champions).astype(float),
                         "p_descenso": (t.puesto > T - r.descensos).astype(float)})


def _partidos(temp: pd.DataFrame) -> list[Partido]:
    return [Partido(r.temporada, int(r.jornada), r.fecha.date(), r.local, r.visitante,
                    None if pd.isna(r.gl) else int(r.gl), None if pd.isna(r.gv) else int(r.gv),
                    bool(r.despacho)) for r in temp.itertuples()]


def guardar_evolucion(nuevas: pd.DataFrame, ruta: Path | None = None) -> None:
    """Escribe `resultados/evolucion.csv`, reemplazando solo las temporadas de `nuevas`."""
    ruta = ruta or RESULTADOS / "evolucion.csv"
    if ruta.exists():
        previas = pd.read_csv(ruta)
        nuevas = pd.concat([previas[~previas.temporada.isin(nuevas.temporada.unique())], nuevas])
    nuevas = nuevas.sort_values(["temporada", "jornada", "p_titulo", "p_champions", "p_descenso"],
                                ascending=[True, True, False, False, True])
    nuevas[COLUMNAS_EVOLUCION].to_csv(ruta, index=False, float_format="%.5f")


def guardar_diagnosticos(nuevos: pd.DataFrame, nombre: str) -> None:
    ruta = RESULTADOS / "simulacion" / nombre
    ruta.parent.mkdir(parents=True, exist_ok=True)
    nuevos.to_csv(ruta, index=False, float_format="%.5f")


# ------------------------------------------------------------------------- retrospectiva

def calibracion_por_evento(pares: pd.DataFrame, n_bins: int = 10) -> pd.DataFrame:
    """Curva de calibración de cada evento, en tramos de ancho 1/n_bins. `pares` tiene,
    por evento, la columna p_<evento> y la columna <evento> con 0 o 1."""
    salida = []
    for ev in EVENTOS:
        p, o = pares[f"p_{ev}"].to_numpy(), pares[ev].to_numpy()
        tramo = np.minimum((p * n_bins).astype(int), n_bins - 1)
        g = pd.DataFrame({"tramo": tramo, "p": p, "o": o}).groupby("tramo").agg(
            probabilidad_pronosticada=("p", "mean"), frecuencia_observada=("o", "mean"),
            n=("o", "size"))
        salida.append(g.reset_index(drop=True).assign(evento=ev))
    return pd.concat(salida, ignore_index=True)


def resumen_retrospectiva(pares: pd.DataFrame) -> pd.DataFrame:
    """Por evento: puntaje de Brier del simulador y el de un pronóstico constante con la
    frecuencia del evento (1/20, 4/20 y 3/20), y cuántos de los equipos a los que les
    pasó el evento estaban entre los k más probables de su temporada, con k igual al
    número de equipos a los que les pasó (1, 4 y 3)."""
    filas = []
    for ev in EVENTOS:
        p, o = pares[f"p_{ev}"].to_numpy(), pares[ev].to_numpy()
        aciertos = 0
        for _, g in pares.groupby("temporada"):
            k = int(g[ev].sum())
            aciertos += int(g.nlargest(k, f"p_{ev}")[ev].sum())
        filas.append({"evento": ev, "n": len(p), "brier": float(np.mean((p - o) ** 2)),
                      "brier_constante": float(np.mean((o.mean() - o) ** 2)),
                      "aciertos_entre_los_mas_probables": aciertos, "ocurridos": int(o.sum())})
    return pd.DataFrame(filas)


def cobertura_de_puntos(pares: pd.DataFrame) -> pd.DataFrame:
    """Fracción de equipos cuyos puntos finales reales cayeron entre los percentiles 5 y
    95 de los puntos simulados. Si el intervalo está bien calibrado, debe rondar 0,9."""
    dentro = (pares.puntos_reales >= pares.puntos_p05) & (pares.puntos_reales <= pares.puntos_p95)
    return pd.DataFrame([{"n": len(pares), "dentro": int(dentro.sum()),
                          "fraccion": float(dentro.mean()),
                          "por_debajo": int((pares.puntos_reales < pares.puntos_p05).sum()),
                          "por_encima": int((pares.puntos_reales > pares.puntos_p95).sum())}])


def escribir_retrospectiva(pares: pd.DataFrame, diag: pd.DataFrame | None = None) -> None:
    pares.to_csv(RESULTADOS / "retrospectiva.csv", index=False, float_format="%.5f")
    calibracion_por_evento(pares).to_csv(RESULTADOS / "calibracion.csv", index=False,
                                         float_format="%.5f")
    guardar_diagnosticos(resumen_retrospectiva(pares), "resumen_retrospectiva.csv")
    guardar_diagnosticos(cobertura_de_puntos(pares), "cobertura_puntos_retrospectiva.csv")
    if diag is not None:
        guardar_diagnosticos(diag, "diagnosticos_retrospectiva.csv")


def retrospectiva(df: pd.DataFrame, temporadas: list[str] = RETROSPECTIVA,
                  jornada: int = JORNADA_RETROSPECTIVA, crear: Callable = construir,
                  n_sim: int = N_SIMULACIONES, registro: Callable = print):
    """Simula cada temporada desde el corte posterior a `jornada` jornadas y la compara
    con la tabla final real."""
    pares, diagnosticos = [], []
    for temporada in temporadas:
        t = time.time()
        temp = df[df.temporada == temporada]
        corte = temp[temp.jornada == jornada + 1].fecha.min()
        modelo = ajustar(df, corte, crear)
        sim = simular(modelo, df, temporada, corte, n_sim=n_sim, semilla=SEMILLA)
        real = resultado_real(df, temporada).set_index("equipo")
        p = sim.probabilidades().set_index("equipo")
        pares.append(pd.DataFrame({
            "temporada": temporada, "jornada": jornada,
            "fecha_de_corte": ultima_fecha_vista(df, corte).date().isoformat(),
            "equipo": p.index, "p_titulo": p.p_titulo, "p_champions": p.p_champions,
            "p_descenso": p.p_descenso, "puntos_p05": p.puntos_p05, "puntos_p50": p.puntos_p50,
            "puntos_p95": p.puntos_p95,
            "titulo": real.loc[p.index, "p_titulo"].astype(int).to_numpy(),
            "champions": real.loc[p.index, "p_champions"].astype(int).to_numpy(),
            "descenso": real.loc[p.index, "p_descenso"].astype(int).to_numpy(),
            "puesto_real": real.loc[p.index, "puesto"].to_numpy(),
            "puntos_reales": real.loc[p.index, "puntos"].to_numpy()}))
        diagnosticos.append({"temporada": temporada, "jornada": jornada,
                             "corte": corte.date().isoformat(), **modelo.posterior.diagnosticos})
        registro(f"retrospectiva {temporada}: {time.time() - t:.0f} s {diagnosticos[-1]}")
    pares = pd.concat(pares, ignore_index=True)
    return pares, calibracion_por_evento(pares), resumen_retrospectiva(pares), pd.DataFrame(diagnosticos)


# ------------------------------------------------------------------------- pronóstico

def commit_de_datos() -> str:
    """Commit de openfootball/italy, leído del HEAD del clon de datos."""
    cabeza = (DATOS / ".git" / "HEAD")
    if not cabeza.exists():
        return "por confirmar"
    texto = cabeza.read_text().strip()
    if texto.startswith("ref:"):
        ref = DATOS / ".git" / texto.split()[1]
        return ref.read_text().strip() if ref.exists() else "por confirmar"
    return texto


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, cwd=RAIZ,
                          check=True).stdout.strip()


def codigo_sin_cambios() -> bool:
    """True si el código y los hiperparámetros no tienen cambios sin commit."""
    return _git("status", "--porcelain", "--", "simulador", str(HIPERPARAMETROS)) == ""


def pronostico(df: pd.DataFrame, temporada: str = TEMPORADA_EN_CURSO, crear: Callable = construir,
               n_sim: int = N_SIMULACIONES, carpeta: Path = RESULTADOS,
               registro: Callable = print) -> None:
    """Pronóstico registrado de la temporada en curso y su evolución por jornada.

    Se niega a correr si ya existe `meta.json` en `carpeta` o si el código tiene cambios
    sin commit, porque el pronóstico se registra una sola vez con el código fijo."""
    if (carpeta / "meta.json").exists():
        sys.exit("El pronóstico de 2026/27 ya está registrado. No se repite.")
    if not codigo_sin_cambios():
        sys.exit("El código y los hiperparámetros deben estar guardados con commit.")
    commit = _git("rev-parse", "HEAD")
    temp = df[(df.temporada == temporada)]
    ultimo = temp[temp.jugado].fecha.max()
    corte = ultimo + pd.Timedelta(days=1)
    # Evolución: un corte antes de cada jornada jugada, y el corte del pronóstico, que es
    # la última fila. Las jornadas antes del corte final son las que ya empezaron.
    previos = cortes_por_jornada(df, temporada)
    jornadas_final = int(temp[temp.fecha < corte].jornada.max())
    evo, diag = evolucion(df, temporada, crear, n_sim, cortes=previos, registro=registro)
    t = time.time()
    modelo = ajustar(df, corte, crear)
    sim = simular(modelo, df, temporada, corte, n_sim=n_sim, semilla=SEMILLA)
    registro(f"pronóstico {temporada}: {time.time() - t:.0f} s {modelo.posterior.diagnosticos}")
    evo = pd.concat([evo, filas_evolucion(sim, jornadas_final, ultimo)], ignore_index=True)
    diag = pd.concat([diag, pd.DataFrame([{"temporada": temporada, "jornada": jornadas_final,
                                           "corte": corte.date().isoformat(),
                                           **modelo.posterior.diagnosticos}])], ignore_index=True)
    carpeta.mkdir(parents=True, exist_ok=True)
    sim.probabilidades().to_csv(carpeta / "probabilidades.csv", index=False, float_format="%.5f")
    sim.puestos().to_csv(carpeta / "puestos.csv", index=False, float_format="%.5f")
    guardar_evolucion(evo, carpeta / "evolucion.csv")
    guardar_diagnosticos(diag, f"diagnosticos_{temporada}.csv")
    hp = hiperparametros()
    meta = {"fecha_de_corte": ultimo.date().isoformat(),
            "criterio_de_corte": "incluye los partidos jugados hasta fecha_de_corte, inclusive",
            "temporada": temporada,
            "modelo": f"Baio y Blangiardo (2010), versión {hp['version']}, ventana de "
                      f"{hp['ventana']} días, ajustado con Stan",
            "hiperparametros": hp, "n_simulaciones": n_sim,
            "sorteos_de_la_posterior": int(modelo.posterior.diagnosticos.get("sorteos", 0)),
            "commit_de_datos": commit_de_datos(), "commit_del_codigo": commit,
            "commit_previo": commit, "partidos_jugados": int(temp.jugado.sum()),
            "partidos_pendientes": int((~temp.jugado).sum()), "semilla": SEMILLA,
            "diagnosticos": modelo.posterior.diagnosticos,
            "salvedad": f"La fuente trae {int(temp.jugado.sum())} partidos jugados de "
                        f"{temporada}, hasta el {ultimo.date().isoformat()}. El pronóstico no "
                        "ve lo jugado después.",
            "nota_champions": "p_champions es la probabilidad de terminar entre los cuatro "
                              "primeros. Un quinto puesto de Champions está por confirmar "
                              "(docs/REGLAS.md).",
            "nota_desempates": "Los partidos de desempate se simulan siempre, porque el "
                               "simulador no sabe qué equipos jugarán una final europea."}
    (carpeta / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")


# ------------------------------------------------------------------------- corte nuevo

FUENTES = RAIZ / "fuentes"
REGISTRO_DE_LA_FUENTE = FUENTES / "serie_a_2026-27_wikipedia_meta.json"


def corte_nuevo(df: pd.DataFrame, temporada: str = TEMPORADA_EN_CURSO, crear: Callable = construir,
                n_sim: int = N_SIMULACIONES, carpeta: Path | None = None,
                fuente: dict | None = None, registro: Callable = print) -> Path:
    """Corte nuevo del pronóstico de la temporada en curso, con los marcadores de `fuentes/`.

    Usa el mismo modelo, los mismos hiperparámetros, el mismo número de sorteos y la misma
    semilla que el pronóstico registrado. Solo cambian los partidos que ve. Escribe en una
    carpeta propia, `resultados/corte_<fecha de corte>/`, y no toca el pronóstico
    registrado. Se niega a correr si esa carpeta ya tiene `meta.json` o si el código, los
    hiperparámetros o `fuentes/` tienen cambios sin commit."""
    temp = df[df.temporada == temporada]
    ultimo = temp[temp.jugado].fecha.max()
    corte = ultimo + pd.Timedelta(days=1)
    carpeta = carpeta or RESULTADOS / f"corte_{ultimo.date().isoformat()}"
    if (carpeta / "meta.json").exists():
        sys.exit(f"El corte del {ultimo.date().isoformat()} ya está registrado. No se repite.")
    if not codigo_sin_cambios() or _git("status", "--porcelain", "--", str(FUENTES)) != "":
        sys.exit("El código, los hiperparámetros y fuentes/ deben estar guardados con commit.")
    commit = _git("rev-parse", "HEAD")
    if fuente is None:
        fuente = json.loads(REGISTRO_DE_LA_FUENTE.read_text(encoding="utf-8"))
    t = time.time()
    modelo = ajustar(df, corte, crear)
    sim = simular(modelo, df, temporada, corte, n_sim=n_sim, semilla=SEMILLA)
    registro(f"corte {temporada} {ultimo.date()}: {time.time() - t:.0f} s {modelo.posterior.diagnosticos}")
    # Partidos sin marcador de jornadas que ya empezaron: el modelo los simula.
    empezadas = temp[temp.jugado].jornada.unique()
    faltan = temp[~temp.jugado & temp.jornada.isin(empezadas)].sort_values(["jornada", "fecha", "local"])
    carpeta.mkdir(parents=True, exist_ok=True)
    sim.probabilidades().to_csv(carpeta / "probabilidades.csv", index=False, float_format="%.5f")
    sim.puestos().to_csv(carpeta / "puestos.csv", index=False, float_format="%.5f")
    hp = hiperparametros()
    jugados, pendientes = int(temp.jugado.sum()), int((~temp.jugado).sum())
    meta = {"fecha_de_corte": ultimo.date().isoformat(),
            "criterio_de_corte": "incluye los partidos con marcador en la fuente, jugados hasta "
                                 "fecha_de_corte. Los de partidos_sin_marcador no entran, "
                                 "aunque alguno sea de esa fecha",
            "temporada": temporada,
            "modelo": f"Baio y Blangiardo (2010), versión {hp['version']}, ventana de "
                      f"{hp['ventana']} días, ajustado con Stan",
            "hiperparametros": hp, "n_simulaciones": n_sim,
            "sorteos_de_la_posterior": int(modelo.posterior.diagnosticos.get("sorteos", 0)),
            "commit_de_datos": commit_de_datos(),
            "fuente_adicional": {k: fuente.get(k) for k in (
                "pagina", "url", "revision", "fecha_de_la_revision_utc", "leida_utc", "licencia",
                "partidos_con_marcador")},
            "commit_del_codigo": commit, "commit_previo": commit,
            "partidos_jugados": jugados, "partidos_pendientes": pendientes,
            "ultima_jornada_empezada": int(max(empezadas)),
            "partidos_sin_marcador": [
                {"jornada": int(r.jornada), "fecha_prevista": r.fecha.date().isoformat(),
                 "local": r.local, "visitante": r.visitante} for r in faltan.itertuples()],
            "semilla": SEMILLA, "diagnosticos": modelo.posterior.diagnosticos,
            "salvedad": f"El corte usa {jugados} partidos de {temporada}. Los 50 primeros salen "
                        "de openfootball/italy y los demás de Wikipedia en italiano "
                        "(fuentes/README.md). El pronóstico registrado es otro, con corte el "
                        "2026-09-20, y no se reemplaza.",
            "nota_champions": "p_champions es la probabilidad de terminar entre los cuatro "
                              "primeros. Un quinto puesto de Champions está por confirmar "
                              "(docs/REGLAS.md).",
            "nota_desempates": "Los partidos de desempate se simulan siempre, porque el "
                               "simulador no sabe qué equipos jugarán una final europea."}
    (carpeta / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n")
    return carpeta


# ------------------------------------------------------------------------- entrada

def main(orden: str, args: list[str]) -> None:
    from simulador.validacion import cargar
    if orden == "corte":
        corte_nuevo(cargar(adicional=True))
        return
    df = cargar()
    if orden == "evolucion":
        temporada = args[0]
        if temporada == TEMPORADA_EN_CURSO:
            sys.exit("La evolución de 2026/27 sale con `pronostico`.")
        evo, diag = evolucion(df, temporada)
        guardar_evolucion(evo)
        guardar_diagnosticos(diag, f"diagnosticos_{temporada}.csv")
    elif orden == "posicion_final":
        temporada = args[0]
        r = resultado_real(df, temporada)
        r[["equipo", "puesto", "puntos"]].to_csv(RESULTADOS / "prueba" / "posicion_final.csv", index=False)
    elif orden == "retrospectiva":
        pares, _, _, diag = retrospectiva(df)
        escribir_retrospectiva(pares, diag)
    elif orden == "resumen_retrospectiva":
        # Rehace los resúmenes desde resultados/retrospectiva.csv, sin ajustar nada.
        escribir_retrospectiva(pd.read_csv(RESULTADOS / "retrospectiva.csv"))
    elif orden == "pronostico":
        pronostico(df)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2:])
