"""Sondeo 4 · Medición de las alarmas. Se corre una sola vez (PREREGISTRO.md).

Lee las bandas de `bandas/bandas.csv`, que quedaron guardadas con commit antes de medir,
y las compara con los puntos reales de cada temporada de prueba.

Uso:
    python sondeos/umbrales/medir.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import bandas as B  # noqa: E402

RESULTADOS = AQUI / "resultados"

# Definición de alarma (PREREGISTRO.md, sección 4).
K_SEGUIDAS = 3                  # lecturas seguidas por debajo del límite inferior
PRIMERA_LECTURA = 6             # las lecturas anteriores a esta jornada no cuentan
ULTIMA_JORNADA_DE_ALARMA = 30   # una alarma posterior no cuenta
# Regla ingenua (sección 7).
MARGEN_INGENUO = 6              # puntos
PUESTO_DE_REFERENCIA_ASCENDIDO = 17
# Verdad alternativa sin modelo (sección 7).
CAIDA_E2 = 10                   # puntos menos que la referencia ingenua al final
# Criterio de descarte (sección 8).
MAX_FALSAS = 0.25
MAX_DESVIO_COBERTURA = 0.05
MIN_ALARMAS = 10
N_BOOTSTRAP = 10_000


# ------------------------------------------------------------------ piezas

def primera_alarma(debajo: np.ndarray, k: int = K_SEGUIDAS, primera: int = PRIMERA_LECTURA,
                   ultima: int = ULTIMA_JORNADA_DE_ALARMA) -> np.ndarray:
    """Jornada de la primera alarma, o 0 si no hay. `debajo` es (..., 38) y dice si la
    lectura de cada jornada quedó por debajo del límite. Hay alarma en la jornada j si las
    lecturas de j−k+1 a j están todas por debajo, con j−k+1 ≥ primera y j ≤ ultima."""
    d = np.array(debajo, dtype=bool)
    d[..., :primera - 1] = False
    racha = d.copy()
    for paso in range(1, k):
        racha[..., paso:] &= d[..., :-paso]
        racha[..., :paso] = False
    racha[..., ultima:] = False
    hay = racha.any(axis=-1)
    return np.where(hay, racha.argmax(axis=-1) + 1, 0)


def puntos_reales(df: pd.DataFrame, temporada: str) -> tuple[list, np.ndarray]:
    """Puntos acumulados reales por jornada del calendario (equipos × 38). Son los puntos
    de los marcadores de la fuente, sin restar sanciones."""
    equipos, cal = B.calendario(df, temporada)
    if not cal.jugado.all():
        raise ValueError(f"{temporada} no está completa")
    r = cal.resultado.astype(int).to_numpy()
    pl = np.array([3, 1, 0], dtype=np.int16)[r][None, :]
    pv = np.array([0, 1, 3], dtype=np.int16)[r][None, :]
    return equipos, B.acumular(equipos, cal, pl, pv)[0]


def temporada_anterior(temporada: str) -> str:
    a = int(temporada[:4]) - 1
    return f"{a}-{str(a + 1)[2:]}"


def referencia_ingenua(df: pd.DataFrame, temporada: str, equipos: list) -> tuple[np.ndarray, np.ndarray]:
    """Puntos finales de cada equipo en la temporada anterior. A un equipo que no la jugó
    se le dan los puntos del puesto 17 de esa temporada. Devuelve también quién ascendió."""
    previos, acum = puntos_reales(df, temporada_anterior(temporada))
    finales = dict(zip(previos, acum[:, -1]))
    del_17 = sorted(finales.values(), reverse=True)[PUESTO_DE_REFERENCIA_ASCENDIDO - 1]
    ascendido = np.array([e not in finales for e in equipos])
    return np.array([finales.get(e, del_17) for e in equipos], dtype=float), ascendido


def umbral_ingenuo(p_prev: np.ndarray) -> np.ndarray:
    """Límite de la regla ingenua (equipos × 38): el ritmo del año anterior menos el margen."""
    j = np.arange(1, B.JORNADAS + 1)
    return p_prev[:, None] * j[None, :] / B.JORNADAS - MARGEN_INGENUO


def detector(alarma: np.ndarray, verdad: np.ndarray) -> dict:
    """Cuentas de una regla de alarma frente a una verdad, por equipo y temporada."""
    alarma, verdad = np.asarray(alarma) > 0, np.asarray(verdad, dtype=bool)
    n, vp = int(alarma.sum()), int((alarma & verdad).sum())
    falsas = n - vp
    precision = vp / n if n else float("nan")
    sens = vp / int(verdad.sum()) if verdad.any() else float("nan")
    f1 = 2 * vp / (n + int(verdad.sum())) if (n + int(verdad.sum())) else float("nan")
    return {"alarmas": n, "falsas": falsas, "verdaderas": vp, "problemas": int(verdad.sum()),
            "tasa_falsas": falsas / n if n else float("nan"), "precision": precision,
            "sensibilidad": sens, "f1": f1}


def intervalo(valores: np.ndarray) -> list:
    v = np.asarray(valores, dtype=float)
    v = v[~np.isnan(v)]
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))] if len(v) else [None, None]


# ------------------------------------------------------------------ medición

def medir_temporada(df: pd.DataFrame, temporada: str, bandas: pd.DataFrame):
    """Lecturas por equipo y jornada, y una fila por equipo con sus alarmas."""
    equipos, real = puntos_reales(df, temporada)
    b = bandas[bandas.temporada == temporada].set_index(["equipo", "jornada"])
    cubo = lambda col: b[col].unstack("jornada").loc[equipos].to_numpy()
    inf, sup, media = cubo("inferior"), cubo("superior"), cubo("media")
    inf_alt, sup_alt = cubo("inferior_alt"), cubo("superior_alt")
    p_prev, ascendido = referencia_ingenua(df, temporada, equipos)
    lim_ingenuo = umbral_ingenuo(p_prev)

    T = len(equipos)
    lecturas = pd.DataFrame({
        "temporada": temporada, "equipo": np.repeat(equipos, B.JORNADAS),
        "jornada": np.tile(np.arange(1, B.JORNADAS + 1), T), "puntos": real.reshape(-1),
        "media": media.reshape(-1), "inferior": inf.reshape(-1), "superior": sup.reshape(-1),
        "debajo": (real < inf).reshape(-1), "encima": (real > sup).reshape(-1),
        "dentro_esperado": cubo("dentro_esperado").reshape(-1),
        "debajo_esperado": cubo("debajo_esperado").reshape(-1),
        "debajo_alt": (real < inf_alt).reshape(-1), "encima_alt": (real > sup_alt).reshape(-1),
        "dentro_esperado_alt": cubo("dentro_esperado_alt").reshape(-1),
        "limite_ingenuo": lim_ingenuo.reshape(-1), "debajo_ingenuo": (real < lim_ingenuo).reshape(-1),
    })
    a_modelo = primera_alarma(real < inf)
    a_alt = primera_alarma(real < inf_alt)
    a_ingenua = primera_alarma(real < lim_ingenuo)
    filas = np.arange(T)
    j = np.maximum(a_modelo, 1) - 1
    resto_real = real[:, -1] - real[filas, j]
    resto_esperado = media[:, -1] - media[filas, j]
    equipos_df = pd.DataFrame({
        "temporada": temporada, "equipo": equipos, "ascendido": ascendido,
        "puntos_finales": real[:, -1], "media_final": media[:, -1],
        "inferior_final": inf[:, -1], "superior_final": sup[:, -1],
        "inferior_final_alt": inf_alt[:, -1],
        "problema": real[:, -1] < inf[:, -1],
        "problema_alt": real[:, -1] < inf_alt[:, -1],
        "referencia_ingenua": p_prev,
        "problema_sin_modelo": real[:, -1] <= p_prev - CAIDA_E2,
        "alarma_modelo": a_modelo, "alarma_alt": a_alt, "alarma_ingenua": a_ingenua,
        "puntos_en_la_alarma": np.where(a_modelo > 0, real[filas, j], -1),
        "resto_real": np.where(a_modelo > 0, resto_real, np.nan),
        "resto_esperado": np.where(a_modelo > 0, resto_esperado, np.nan),
    })
    return lecturas, equipos_df


def ruido_del_modelo(temporadas: list[str], bandas: pd.DataFrame) -> dict:
    """La misma regla de alarma aplicada a las temporadas simuladas. Dice cuántas alarmas
    y cuántas falsas habría si el modelo fuera exacto y todo desvío fuera azar."""
    alarmas = falsas = total = 0
    for t in temporadas:
        z = np.load(B.ruta_cache(t), allow_pickle=False)
        equipos, acum = list(z["equipos"]), z["acum"]
        b = bandas[bandas.temporada == t].set_index(["equipo", "jornada"])
        inf = b["inferior"].unstack("jornada").loc[equipos].to_numpy()
        a = primera_alarma(acum < inf[None])
        alarmas += int((a > 0).sum())
        falsas += int(((a > 0) & (acum[:, :, -1] >= inf[None, :, -1])).sum())
        total += a.size
    return {"equipos_temporada_simulados": total, "alarmas": alarmas,
            "fraccion_con_alarma": alarmas / total,
            "tasa_falsas": falsas / alarmas if alarmas else None}


def asegurar_simulaciones(df: pd.DataFrame, temporadas: list[str], bandas: pd.DataFrame) -> None:
    """Deja en cache/ las simulaciones de cada temporada y comprueba que reproducen las
    bandas guardadas. Si falta alguna, la vuelve a simular con la misma semilla."""
    B.CACHE.mkdir(exist_ok=True)
    for t in temporadas:
        if not B.ruta_cache(t).exists():
            equipos, acum = B.simular_temporada(df, t)
            np.savez_compressed(B.ruta_cache(t), equipos=np.array(equipos), acum=acum)
        z = np.load(B.ruta_cache(t), allow_pickle=False)
        nueva = B.tabla_de_bandas(t, list(z["equipos"]), z["acum"])
        vieja = bandas[bandas.temporada == t].reset_index(drop=True)
        for col in ("inferior", "superior", "inferior_alt", "superior_alt"):
            if not np.array_equal(nueva[col].to_numpy(), vieja[col].to_numpy()):
                raise RuntimeError(f"las simulaciones de {t} no reproducen las bandas guardadas")


def calibracion(lecturas: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    l = lecturas.assign(dentro=~(lecturas.debajo | lecturas.encima),
                        dentro_alt=~(lecturas.debajo_alt | lecturas.encima_alt))
    por_jornada = l.groupby("jornada").agg(
        lecturas=("dentro", "size"), dentro=("dentro", "mean"),
        dentro_esperado=("dentro_esperado", "mean"), debajo=("debajo", "mean"),
        debajo_esperado=("debajo_esperado", "mean"), encima=("encima", "mean"),
        dentro_alt=("dentro_alt", "mean"),
        dentro_esperado_alt=("dentro_esperado_alt", "mean")).reset_index()
    # Bootstrap por equipo y temporada: las 38 lecturas de un equipo van juntas.
    g = l.groupby(["temporada", "equipo"]).agg(
        dentro=("dentro", "sum"), esperado=("dentro_esperado", "sum"),
        dentro_alt=("dentro_alt", "sum"), esperado_alt=("dentro_esperado_alt", "sum"))
    rng = np.random.default_rng([B.SEMILLA, 1])
    idx = rng.integers(0, len(g), (N_BOOTSTRAP, len(g)))
    obs = g.dentro.to_numpy()[idx].sum(axis=1) / (len(g) * B.JORNADAS)
    obs_alt = g.dentro_alt.to_numpy()[idx].sum(axis=1) / (len(g) * B.JORNADAS)
    final = l[l.jornada == B.JORNADAS]
    resumen = {
        "lecturas": int(len(l)),
        "dentro_observado": float(l.dentro.mean()), "dentro_observado_ic95": intervalo(obs),
        "dentro_esperado": float(l.dentro_esperado.mean()), "nominal": B.BANDA_PRINCIPAL[1] - B.BANDA_PRINCIPAL[0],
        "debajo_observado": float(l.debajo.mean()), "debajo_esperado": float(l.debajo_esperado.mean()),
        "encima_observado": float(l.encima.mean()),
        "final_dentro_observado": float(final.dentro.mean()),
        "final_dentro_esperado": float(final.dentro_esperado.mean()),
        "final_debajo": int(final.debajo.sum()), "final_encima": int(final.encima.sum()),
        "alternativa_dentro_observado": float(l.dentro_alt.mean()),
        "alternativa_dentro_observado_ic95": intervalo(obs_alt),
        "alternativa_dentro_esperado": float(l.dentro_esperado_alt.mean()),
    }
    return resumen, por_jornada


def comparar(eq: pd.DataFrame) -> dict:
    """Las dos reglas frente a las dos verdades, con intervalos por bootstrap de equipos
    y temporadas."""
    reglas = {"modelo": "alarma_modelo", "ingenua": "alarma_ingenua", "modelo_alt": "alarma_alt"}
    verdades = {"principal": "problema", "sin_modelo": "problema_sin_modelo"}
    salida = {}
    rng = np.random.default_rng([B.SEMILLA, 2])
    idx = rng.integers(0, len(eq), (N_BOOTSTRAP, len(eq)))
    for vn, vc in verdades.items():
        v = eq[vc].to_numpy()
        bloque, muestras = {}, {}
        for rn, rc in reglas.items():
            if rn == "modelo_alt" and vn == "principal":
                v_usada = eq["problema_alt"].to_numpy()   # la alternativa usa su propia banda final
            else:
                v_usada = v
            a = eq[rc].to_numpy()
            d = detector(a, v_usada)
            m = [detector(a[i], v_usada[i]) for i in idx]
            for clave in ("tasa_falsas", "sensibilidad", "f1"):
                d[f"{clave}_ic95"] = intervalo([x[clave] for x in m])
            d["jornada_mediana_de_alarma"] = float(np.median(a[a > 0])) if (a > 0).any() else None
            bloque[rn], muestras[rn] = d, m
        dif = np.array([x["f1"] - y["f1"] for x, y in zip(muestras["modelo"], muestras["ingenua"])])
        bloque["f1_modelo_menos_ingenua"] = bloque["modelo"]["f1"] - bloque["ingenua"]["f1"]
        bloque["f1_modelo_menos_ingenua_ic95"] = intervalo(dif)
        salida[vn] = bloque
    return salida


def veredicto(comp: dict, cal: dict) -> dict:
    m, ing = comp["principal"]["modelo"], comp["principal"]["ingenua"]
    desvio = abs(cal["dentro_observado"] - cal["dentro_esperado"])
    razones = []
    if m["alarmas"] < MIN_ALARMAS:
        razones.append(f"menos de {MIN_ALARMAS} alarmas")
    elif m["tasa_falsas"] > MAX_FALSAS:
        razones.append("la tasa de falsas alarmas pasa del 25 %")
    if desvio > MAX_DESVIO_COBERTURA:
        razones.append("la banda está mal calibrada")
    if not (m["f1"] > ing["f1"]):
        razones.append("no mejora a la regla ingenua")
    return {"descartado": bool(razones), "razones": razones,
            "desvio_de_cobertura": float(desvio)}


def medir(df: pd.DataFrame, temporadas: list[str], bandas: pd.DataFrame, salida: Path,
          commit: str = "por confirmar") -> dict:
    if (salida / "resumen.json").exists():
        sys.exit("La medición ya está hecha. No se repite.")
    asegurar_simulaciones(df, temporadas, bandas)
    partes = [medir_temporada(df, t, bandas) for t in temporadas]
    lecturas = pd.concat([p[0] for p in partes], ignore_index=True)
    eq = pd.concat([p[1] for p in partes], ignore_index=True)
    cal, por_jornada = calibracion(lecturas)
    comp = comparar(eq)
    con = eq[eq.alarma_modelo > 0]
    residuo = eq.puntos_finales - eq.media_final
    por_temporada = eq.groupby("temporada").agg(
        equipos=("equipo", "size"), problemas=("problema", "sum"),
        alarmas_modelo=("alarma_modelo", lambda s: int((s > 0).sum())),
        alarmas_ingenua=("alarma_ingenua", lambda s: int((s > 0).sum()))).reset_index()
    por_temporada["falsas_modelo"] = [
        int(((g.alarma_modelo > 0) & ~g.problema).sum()) for _, g in eq.groupby("temporada")]
    por_temporada["falsas_ingenua"] = [
        int(((g.alarma_ingenua > 0) & ~g.problema).sum()) for _, g in eq.groupby("temporada")]
    resumen = {
        "temporadas": temporadas, "equipos_temporada": int(len(eq)),
        "semilla": B.SEMILLA, "n_simulaciones": B.N_SIMULACIONES,
        "n_replicas": B.N_REPLICAS, "n_bootstrap": N_BOOTSTRAP,
        "hiperparametros": B.hiperparametros(), "commit_del_preregistro": commit,
        "definicion": {"banda": list(B.BANDA_PRINCIPAL), "banda_alternativa": list(B.BANDA_ALTERNATIVA),
                       "k_seguidas": K_SEGUIDAS, "primera_lectura": PRIMERA_LECTURA,
                       "ultima_jornada_de_alarma": ULTIMA_JORNADA_DE_ALARMA,
                       "margen_ingenuo": MARGEN_INGENUO, "caida_sin_modelo": CAIDA_E2},
        "calibracion": cal, "alarmas": comp,
        "despues_de_la_alarma": {
            "alarmas": int(len(con)),
            "con_resto_por_debajo_de_lo_esperado": int((con.resto_real < con.resto_esperado).sum()),
            "resto_real_menos_esperado_medio": float((con.resto_real - con.resto_esperado).mean())
            if len(con) else None},
        "ruido_del_modelo": ruido_del_modelo(temporadas, bandas),
        "residuo_final": {"media": float(residuo.mean()), "desviacion_tipica": float(residuo.std(ddof=1))},
        "ascendidos": {"equipos_temporada": int(eq.ascendido.sum()),
                       "dentro_al_final": float((~eq[eq.ascendido].problema
                                                 & (eq[eq.ascendido].puntos_finales
                                                    <= eq[eq.ascendido].superior_final)).mean())},
    }
    resumen["veredicto"] = veredicto(comp, cal)
    salida.mkdir(parents=True, exist_ok=True)
    lecturas.to_csv(salida / "lecturas.csv", index=False, float_format="%.4f")
    eq.to_csv(salida / "equipos_temporada.csv", index=False, float_format="%.4f")
    por_jornada.to_csv(salida / "calibracion_por_jornada.csv", index=False, float_format="%.4f")
    por_temporada.to_csv(salida / "por_temporada.csv", index=False)
    (salida / "resumen.json").write_text(json.dumps(resumen, indent=2, ensure_ascii=False) + "\n")
    return resumen


if __name__ == "__main__":
    sucio = subprocess.run(["git", "status", "--porcelain", "--", str(AQUI)], capture_output=True,
                           text=True, cwd=B.RAIZ, check=True).stdout.strip()
    if sucio:
        sys.exit("El preregistro, el código y las bandas deben estar guardados con commit.")
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                            cwd=B.RAIZ, check=True).stdout.strip()
    r = medir(B.cargar(), B.TEMPORADAS_DE_PRUEBA, pd.read_csv(B.BANDAS), RESULTADOS, commit)
    print(json.dumps(r["veredicto"], ensure_ascii=False))
