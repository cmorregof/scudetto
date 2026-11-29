"""Sondeo 1: distancias de estilo, modelo y veredicto.

Uso: python sondeos/estilo/analizar.py
Lee datos/sondeo_estilo/jugador_partido.csv (lo crea construir.py).
Escribe todo en sondeos/estilo/resultados/.
"""
from __future__ import annotations

import json
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from modelo import bootstrap  # noqa: E402
from rasgos import CONTEOS, RASGOS, vector_estilo  # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
ENTRADA = RAIZ / "datos/sondeo_estilo/jugador_partido.csv"
SALIDA = Path(__file__).parent / "resultados"
MIN_MINUTOS = 900
K = len(RASGOS)


def anio(temporada: str) -> int:
    return int(temporada[:4])


def vector(df: pd.DataFrame) -> list:
    v = vector_estilo(df[CONTEOS].sum().to_dict(), df.minutos.sum())
    return [v[r] for r in RASGOS]


def construir_vectores(jp: pd.DataFrame):
    """Devuelve la tabla jugador-temporada y tres matrices: completa, mitad A, mitad B."""
    filas, comp, ma, mb, cuartos = [], [], [], [], []
    for (pid, temp), g in jp.groupby(["player_id", "temporada"]):
        if g.minutos.sum() < MIN_MINUTOS:
            continue
        grupos: dict = {}
        for s in g.minutos_por_grupo:
            for k, v in json.loads(s).items():
                grupos[k] = grupos.get(k, 0.0) + v
        principal = max(grupos, key=grupos.get)
        if principal == "portero":
            continue
        g = g.sort_values(["fecha", "match_id"]).reset_index(drop=True)
        a, b = g[g.index % 2 == 0], g[g.index % 2 == 1]
        filas.append({
            "player_id": pid, "jugador": g.jugador.iloc[0], "temporada": temp, "anio": anio(temp),
            "partidos": len(g), "minutos": round(g.minutos.sum(), 1),
            "minutos_mitad_A": round(a.minutos.sum(), 1), "minutos_mitad_B": round(b.minutos.sum(), 1),
            "posicion_principal": principal,
            "parte_en_posicion_principal": round(grupos[principal] / sum(grupos.values()), 3),
        })
        comp.append(vector(g)); ma.append(vector(a)); mb.append(vector(b))
        cuartos.append([vector(g[g.index % 4 == q]) for q in range(4)])
    return pd.DataFrame(filas), np.array(comp), np.array(ma), np.array(mb), np.array(cuartos)


def dist(u, v):
    return float(np.sqrt(np.mean((u - v) ** 2)))


def resumen(x) -> dict:
    x = np.asarray(x, float)
    q = np.percentile(x, [10, 25, 50, 75, 90])
    return {"n": int(len(x)), "media": float(x.mean()), "p10": q[0], "p25": q[1],
            "mediana": q[2], "p75": q[3], "p90": q[4]}


def main() -> None:
    SALIDA.mkdir(exist_ok=True)
    jp = pd.read_csv(ENTRADA)
    js, comp, ma, mb, cuartos = construir_vectores(jp)
    assert not np.isnan(comp).any() and not np.isnan(ma).any() and not np.isnan(mb).any()

    mu, sd = comp.mean(axis=0), comp.std(axis=0, ddof=1)
    Z, ZA, ZB = (comp - mu) / sd, (ma - mu) / sd, (mb - mu) / sd
    pd.DataFrame({"rasgo": RASGOS, "media": mu, "desviacion": sd}).to_csv(
        SALIDA / "estandarizacion.csv", index=False, float_format="%.5f")

    # Pares de temporadas consecutivas del mismo jugador.
    pos = {(r.player_id, r.anio): i for i, r in js.iterrows()}
    pares = [(i, pos[(r.player_id, r.anio + 1)]) for i, r in js.iterrows() if (r.player_id, r.anio + 1) in pos]
    i0 = np.array([p[0] for p in pares]); i1 = np.array([p[1] for p in pares])
    js["tiene_par_consecutivo"] = js.index.isin(set(i0) | set(i1))
    js.to_csv(SALIDA / "jugador_temporada.csv", index=False)

    tp = pd.DataFrame({
        "player_id": js.player_id.values[i0], "jugador": js.jugador.values[i0],
        "temporada_t": js.temporada.values[i0], "temporada_t1": js.temporada.values[i1],
        "posicion_t": js.posicion_principal.values[i0], "posicion_t1": js.posicion_principal.values[i1],
    })
    tp["cambia_posicion"] = tp.posicion_t != tp.posicion_t1
    tp["d_a_completa"] = [dist(Z[a], Z[b]) for a, b in pares]
    tp["d_a_mitades"] = [np.mean([dist(u, v) for u in (ZA[b], ZB[b]) for v in (ZA[a], ZB[a])]) for a, b in pares]
    tp["d_b_t"] = [dist(ZA[a], ZB[a]) for a in i0]
    tp["d_b_t1"] = [dist(ZA[b], ZB[b]) for b in i1]
    tp.to_csv(SALIDA / "pares_consecutivos.csv", index=False, float_format="%.4f")

    d_b = np.array([dist(ZA[i], ZB[i]) for i in range(len(js))])
    pd.DataFrame({"player_id": js.player_id, "jugador": js.jugador, "temporada": js.temporada,
                  "d_b": d_b}).to_csv(SALIDA / "distancias_b_mitades.csv", index=False, float_format="%.4f")

    fc = []
    for temp, g in js.groupby("temporada"):
        for a, b in combinations(g.index, 2):
            fc.append({"temporada": temp, "jugador_1": js.jugador[a], "jugador_2": js.jugador[b],
                       "misma_posicion": js.posicion_principal[a] == js.posicion_principal[b],
                       "d_c": dist(Z[a], Z[b]),
                       "d_c_mitades": np.mean([dist(u, v) for u in (ZA[a], ZB[a]) for v in (ZA[b], ZB[b])])})
    tc = pd.DataFrame(fc)
    tc.to_csv(SALIDA / "distancias_c_jugadores_distintos.csv", index=False, float_format="%.4f")

    # Modelo.
    def ajustar(za, zb, mascara=None):
        m = np.ones(len(pares), bool) if mascara is None else np.asarray(mascara)
        return bootstrap(za[i0[m]], zb[i0[m]], za[i1[m]], zb[i1[m]], js.player_id.values[i0[m]])

    # Sensibilidad 1: centrar por temporada con la media de los jugadores de la muestra.
    ZAc, ZBc = ZA.copy(), ZB.copy()
    for temp, g in js.groupby("temporada"):
        m = Z[g.index].mean(axis=0)
        ZAc[g.index] -= m; ZBc[g.index] -= m

    cambia = tp.cambia_posicion.values
    modelos = {
        "principal": ajustar(ZA, ZB),
        "centrado_por_temporada": ajustar(ZAc, ZBc),
        "sin_cambio_de_posicion": ajustar(ZA, ZB, ~cambia),
        "con_cambio_de_posicion": ajustar(ZA, ZB, cambia),
    }

    # Comprobaciones añadidas después de ver el resultado principal (no estaban en RASGOS.md).
    # Placebo: dentro de una temporada, los cuartos 0 y 2 hacen de «temporada t» y los
    # cuartos 1 y 3 de «temporada t+1». No hay cambio real posible entre partidos alternos,
    # así que R debe salir cerca de 0.
    ZQ = (cuartos - mu) / sd
    placebo = bootstrap(ZQ[:, 0], ZQ[:, 2], ZQ[:, 1], ZQ[:, 3], js.player_id.values)
    # Desfases: una caminata aleatoria predice que sigma2_eta crece en proporción al desfase.
    desfases = {}
    for L in (1, 2, 3, 4):
        pl = [(i, pos[(r.player_id, r.anio + L)]) for i, r in js.iterrows() if (r.player_id, r.anio + L) in pos]
        j0 = np.array([p[0] for p in pl]); j1 = np.array([p[1] for p in pl])
        desfases[str(L)] = bootstrap(ZA[j0], ZB[j0], ZA[j1], ZB[j1], js.player_id.values[j0])
    comprobaciones = {"placebo_cuartos_alternos": placebo, "por_desfase_en_temporadas": desfases}

    # Por rasgo, con el modelo principal: qué rasgos cargan el cambio real.
    a0, b0, a1, b1 = ZA[i0], ZB[i0], ZA[i1], ZB[i1]
    delta = ((a1 + b1) / 2 - (a0 + b0) / 2).mean(axis=0)
    entre = np.mean([((u - v - delta) ** 2) for u in (a1, b1) for v in (a0, b0)], axis=0).mean(axis=0)
    dentro = (((a0 - b0) ** 2 + (a1 - b1) ** 2) / 2).mean(axis=0)
    pd.DataFrame({"rasgo": RASGOS, "deriva": delta, "sigma2_eta": entre - dentro, "sigma2_e": dentro / 4,
                  "R": (entre - dentro) / (dentro / 4)}).to_csv(
        SALIDA / "modelo_por_rasgo.csv", index=False, float_format="%.4f")

    # Diferencia de (a-mitades) entre pares con y sin cambio de posición, bootstrap por jugador.
    rng = np.random.default_rng(20261129)
    jug = tp.player_id.values; unicos = np.unique(jug)
    filas_j = {j: np.flatnonzero(jug == j) for j in unicos}
    difs = []
    for _ in range(2000):
        idx = np.concatenate([filas_j[j] for j in rng.choice(unicos, len(unicos))])
        d, c = tp.d_a_mitades.values[idx], cambia[idx]
        if c.any() and (~c).any():
            difs.append(d[c].mean() - d[~c].mean())
    dif_ic = np.percentile(difs, [2.5, 97.5])

    # Comparación pareada con igual tamaño de muestra: (a-mitades) contra (b) del mismo par.
    exceso = tp.d_a_mitades.values - (tp.d_b_t.values + tp.d_b_t1.values) / 2
    ex = []
    for _ in range(2000):
        idx = np.concatenate([filas_j[j] for j in rng.choice(unicos, len(unicos))])
        ex.append(exceso[idx].mean())

    R = modelos["principal"]
    lo, hi = R["R_ic95"]
    res = {
        "muestra": {
            "partidos": int(jp.match_id.nunique()),
            "temporadas_con_partidos": int(jp.temporada.nunique()),
            "min_minutos": MIN_MINUTOS,
            "jugador_temporada": int(len(js)),
            "jugadores": int(js.player_id.nunique()),
            "temporadas_con_muestra": sorted(js.temporada.unique().tolist()),
            "pares_consecutivos": int(len(pares)),
            "jugadores_con_par_consecutivo": int(tp.player_id.nunique()),
            "jugador_temporada_en_algun_par": int(js.tiene_par_consecutivo.sum()),
            "pares_con_cambio_de_posicion": int(cambia.sum()),
            "mediana_minutos": float(js.minutos.median()),
            "n_rasgos": K,
        },
        "distancias": {
            "a_consecutivas_completa": resumen(tp.d_a_completa),
            "a_consecutivas_mitades": resumen(tp.d_a_mitades),
            "b_mitades_misma_temporada": resumen(d_b),
            "b_mitades_solo_temporadas_en_pares": resumen(np.concatenate([tp.d_b_t, tp.d_b_t1])),
            "c_distintos_completa": resumen(tc.d_c),
            "c_distintos_mitades": resumen(tc.d_c_mitades),
            "c_distintos_misma_posicion_completa": resumen(tc.d_c[tc.misma_posicion]),
            "c_distintos_misma_posicion_mitades": resumen(tc.d_c_mitades[tc.misma_posicion]),
            "a_mitades_con_cambio_de_posicion": resumen(tp.d_a_mitades[cambia]),
            "a_mitades_sin_cambio_de_posicion": resumen(tp.d_a_mitades[~cambia]),
            "diferencia_con_menos_sin_cambio": {
                "media": float(tp.d_a_mitades[cambia].mean() - tp.d_a_mitades[~cambia].mean()),
                "ic95": [float(dif_ic[0]), float(dif_ic[1])]},
            "exceso_pareado_a_mitades_menos_b": {
                "media": float(exceso.mean()),
                "ic95": [float(v) for v in np.percentile(ex, [2.5, 97.5])],
                "parte_de_pares_con_exceso_positivo": float((exceso > 0).mean())},
        },
        "modelo": modelos,
        "comprobaciones_no_declaradas_de_antemano": comprobaciones,
        "veredicto": {
            "valor_de_solo_ruido": 0.0,
            "R": R["R"], "R_ic95": [lo, hi],
            "intervalo_incluye_solo_ruido": bool(lo <= 0.0 <= hi),
            "resultado": "se descarta" if lo <= 0.0 <= hi else "sobrevive",
        },
    }
    (SALIDA / "resumen.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n")
    for k, m in {**modelos, "placebo": placebo, **{f"desfase {L}": d for L, d in desfases.items()}}.items():
        print(f"{k:28s} n={m['n_pares']:4d} jug={m['n_jugadores']:3d} s2_eta={m['sigma2_eta']:.3f} "
              f"s2_e={m['sigma2_e']:.3f} R={m['R']:.3f} [{m['R_ic95'][0]:.3f}, {m['R_ic95'][1]:.3f}]")
    print(res["veredicto"])


if __name__ == "__main__":
    main()
