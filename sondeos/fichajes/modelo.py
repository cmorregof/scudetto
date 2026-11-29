"""Regresión logística jerárquica bayesiana para la probabilidad de que una llegada funcione.

    logit P(funcionó) = a + edad[franja] + origen[clase] + c * cesión + club[club comprador]

Las franjas de edad, las clases de origen y los clubes tienen efectos con agrupamiento parcial.
Un club que no está en el ajuste recibe un efecto sacado de la distribución de clubes.

Uso:
    python sondeos/fichajes/modelo.py            # ajusta con 2014 a 2018 y escribe diagnósticos
    python sondeos/fichajes/modelo.py --medir    # además mide una sola vez en las cohortes reservadas
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RES = AQUI / "resultados"
SEMILLA = 20261129
CADENAS, CALENTAMIENTO, MUESTRAS = 4, 1000, 1000
REMUESTREOS = 10000
FRANJAS = ["hasta 20", "21 a 23", "24 a 26", "27 a 29", "30 o más", "sin dato"]
ORIGENES = ["Serie A", "otra liga grande", "Italia, otras categorías", "extranjero, otras ligas", "sin club"]
AJUSTE = list(range(2014, 2019))
RESERVA_PRINCIPAL = [2019]
RESERVA_SECUNDARIA = list(range(2020, 2025))


def leer() -> list[dict]:
    with open(RES / "llegadas.csv", newline="") as f:
        return [r for r in csv.DictReader(f)]


def _matrices(filas: list[dict], clubes: list[str]) -> dict:
    return {
        "edad": np.array([FRANJAS.index(r["franja_edad"]) for r in filas]),
        "origen": np.array([ORIGENES.index(r["origen_clase"]) for r in filas]),
        "cesion": np.array([float(r["cesion"]) for r in filas]),
        "club": np.array([clubes.index(r["club"]) if r["club"] in clubes else -1 for r in filas]),
    }


def modelo(edad, origen, cesion, club, n_clubes, y=None):
    import numpyro
    import numpyro.distributions as dist

    a = numpyro.sample("a", dist.Normal(0.0, 2.0))
    c = numpyro.sample("c", dist.Normal(0.0, 1.5))
    s_edad = numpyro.sample("s_edad", dist.HalfNormal(1.0))
    s_origen = numpyro.sample("s_origen", dist.HalfNormal(1.0))
    s_club = numpyro.sample("s_club", dist.HalfNormal(1.0))
    z_edad = numpyro.sample("z_edad", dist.Normal(0, 1).expand([len(FRANJAS)]))
    z_origen = numpyro.sample("z_origen", dist.Normal(0, 1).expand([len(ORIGENES)]))
    z_club = numpyro.sample("z_club", dist.Normal(0, 1).expand([n_clubes]))
    eta = a + s_edad * z_edad[edad] + s_origen * z_origen[origen] + c * cesion + s_club * z_club[club]
    numpyro.sample("y", dist.Bernoulli(logits=eta), obs=y)


def ajustar(filas: list[dict]):
    import arviz as az
    import jax
    import numpyro
    from numpyro.infer import MCMC, NUTS

    numpyro.set_host_device_count(CADENAS)
    clubes = sorted({r["club"] for r in filas})
    X = _matrices(filas, clubes)
    y = np.array([int(r["funciono"]) for r in filas])
    mcmc = MCMC(NUTS(modelo, target_accept_prob=0.9), num_warmup=CALENTAMIENTO, num_samples=MUESTRAS,
                num_chains=CADENAS, progress_bar=False)
    mcmc.run(jax.random.PRNGKey(SEMILLA), n_clubes=len(clubes), y=y, **X)
    idata = az.from_numpyro(mcmc)
    resumen = az.summary(idata, var_names=["a", "c", "s_edad", "s_origen", "s_club", "z_edad", "z_origen"])
    todo = az.summary(idata)
    diag = {
        "cadenas": CADENAS, "calentamiento": CALENTAMIENTO, "muestras_por_cadena": MUESTRAS,
        "filas_de_ajuste": len(filas), "clubes": len(clubes),
        "rhat_maximo": float(todo["r_hat"].max()), "ess_bulk_minimo": float(todo["ess_bulk"].min()),
        "ess_tail_minimo": float(todo["ess_tail"].min()),
        "divergencias": int(mcmc.get_extra_fields()["diverging"].sum()),
    }
    return mcmc.get_samples(), clubes, resumen, diag


def predecir(muestras: dict, clubes: list[str], filas: list[dict], rng: np.random.Generator) -> np.ndarray:
    """Probabilidad predictiva de cada fila: promedio sobre la posterior. Devuelve también las muestras."""
    X = _matrices(filas, clubes)
    m = {k: np.asarray(v) for k, v in muestras.items()}
    S = len(m["a"])
    z_nuevo = rng.standard_normal(S)          # un club nuevo: efecto sacado de la distribución de clubes
    efecto_club = np.where(X["club"][None, :] >= 0, m["z_club"][:, np.clip(X["club"], 0, None)], z_nuevo[:, None])
    eta = (m["a"][:, None] + m["s_edad"][:, None] * m["z_edad"][:, X["edad"]]
           + m["s_origen"][:, None] * m["z_origen"][:, X["origen"]]
           + m["c"][:, None] * X["cesion"][None, :] + m["s_club"][:, None] * efecto_club)
    return 1 / (1 + np.exp(-eta))


def puntuar(p: np.ndarray, base: float, y: np.ndarray, clubes: np.ndarray, rng: np.random.Generator) -> dict:
    """Brier y log del modelo y de la tasa base, con intervalo por bootstrap de la diferencia."""
    eps = 1e-12
    brier_m, brier_b = (p - y) ** 2, (base - y) ** 2
    log_m = -(y * np.log(p + eps) + (1 - y) * np.log(1 - p + eps))
    log_b = -(y * np.log(base) + (1 - y) * np.log(1 - base))
    d_brier, d_log = brier_m - brier_b, log_m - log_b
    n = len(y)
    idx = rng.integers(0, n, size=(REMUESTREOS, n))
    por_fila = {"brier": d_brier[idx].mean(axis=1), "log": d_log[idx].mean(axis=1)}
    unicos = np.unique(clubes)
    grupos = [np.flatnonzero(clubes == c) for c in unicos]
    por_club = {"brier": [], "log": []}
    for _ in range(REMUESTREOS):
        sel = np.concatenate([grupos[g] for g in rng.integers(0, len(grupos), size=len(grupos))])
        por_club["brier"].append(d_brier[sel].mean())
        por_club["log"].append(d_log[sel].mean())
    ic = lambda v: [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]  # noqa: E731
    return {
        "n": int(n), "clubes": int(len(unicos)), "funcionaron": int(y.sum()), "tasa_observada": float(y.mean()),
        "tasa_base_del_ajuste": float(base),
        "brier_modelo": float(brier_m.mean()), "brier_base": float(brier_b.mean()),
        "log_modelo": float(log_m.mean()), "log_base": float(log_b.mean()),
        "dif_brier": float(d_brier.mean()), "dif_brier_ic95_por_club": ic(por_club["brier"]),
        "dif_brier_ic95_por_fila": ic(por_fila["brier"]),
        "dif_log": float(d_log.mean()), "dif_log_ic95_por_club": ic(por_club["log"]),
        "dif_log_ic95_por_fila": ic(por_fila["log"]),
        "mejora_a_la_tasa_base": bool(np.percentile(por_club["brier"], 97.5) < 0),
    }


def principal(medir: bool) -> None:
    filas = [r for r in leer() if not r["excluida"]]
    ajuste = [r for r in filas if int(r["cohorte"]) in AJUSTE]
    muestras, clubes, resumen, diag = ajustar(ajuste)
    resumen.to_csv(RES / "posterior_resumen.csv")
    (RES / "diagnosticos.json").write_text(json.dumps(diag, indent=1))
    print(diag)
    rng = np.random.default_rng(SEMILLA)
    base = float(np.mean([int(r["funciono"]) for r in ajuste]))

    # Probabilidad por perfil, para un club típico (efecto de club igual a cero), con su intervalo.
    m = {k: np.asarray(v) for k, v in muestras.items()}
    perfiles = []
    for ces in (0, 1):
        for i, fr in enumerate(FRANJAS):
            for j, og in enumerate(ORIGENES):
                eta = m["a"] + m["s_edad"] * m["z_edad"][:, i] + m["s_origen"] * m["z_origen"][:, j] + m["c"] * ces
                pr = 1 / (1 + np.exp(-eta))
                n = sum(1 for r in ajuste if r["franja_edad"] == fr and r["origen_clase"] == og and int(r["cesion"]) == ces)
                perfiles.append({"cesion": ces, "franja_edad": fr, "origen_clase": og, "filas_en_el_ajuste": n,
                                 "prob_media": round(float(pr.mean()), 4), "prob_p05": round(float(np.percentile(pr, 5)), 4),
                                 "prob_p95": round(float(np.percentile(pr, 95)), 4)})
    with open(RES / "probabilidad_por_perfil.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(perfiles[0]))
        w.writeheader()
        w.writerows(perfiles)
    if not medir:
        return
    if (RES / "medicion.json").exists():
        sys.exit("La medición ya se hizo una vez. No se repite.")
    salida = {"tasa_base_del_ajuste": base, "semilla": SEMILLA, "remuestreos": REMUESTREOS}
    predicciones = []
    for nombre, cohortes in (("principal", RESERVA_PRINCIPAL), ("secundaria", RESERVA_SECUNDARIA)):
        prueba = [r for r in filas if int(r["cohorte"]) in cohortes]
        y = np.array([int(r["funciono"]) for r in prueba])
        p = predecir(muestras, clubes, prueba, rng).mean(axis=0)
        salida[nombre] = {"cohortes": cohortes} | puntuar(p, base, y, np.array([r["club"] for r in prueba]), rng)
        predicciones += [{"reserva": nombre, "cohorte": r["cohorte"], "jugador": r["jugador"], "club": r["club"],
                          "prob_modelo": round(float(pi), 4), "funciono": r["funciono"]} for r, pi in zip(prueba, p)]
    (RES / "medicion.json").write_text(json.dumps(salida, indent=1, ensure_ascii=False))
    with open(RES / "predicciones_reserva.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(predicciones[0]))
        w.writeheader()
        w.writerows(predicciones)
    print(json.dumps(salida, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    principal("--medir" in sys.argv)
