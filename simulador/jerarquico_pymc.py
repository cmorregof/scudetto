"""Baio y Blangiardo (2010) con PyMC.

La descripción del modelo y de la variante está en `simulador/jerarquico.py`. Las previas
son las mismas que en `simulador/stan/`: PyMC usa la desviación estándar, así que una
precisión τ pasa como σ = 1/√τ.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from simulador.jerarquico import Datos, Jerarquico, Posterior

SD_PLANA = 100.0
SD_TRUNCADA = 1 / np.sqrt(0.001)


def construir(datos: Datos, version: str):
    import pymc as pm
    import pytensor.tensor as pt

    T = len(datos.equipos)
    with pm.Model() as m:
        intercepto = pm.Normal("intercepto", 0, SD_PLANA)
        local = pm.Normal("local", 0, SD_PLANA)
        if version == "basica":
            tau_att = pm.Gamma("tau_att", 0.01, 0.01)
            tau_def = pm.Gamma("tau_def", 0.01, 0.01)
            ataque = pm.ZeroSumNormal("ataque", sigma=1 / pt.sqrt(tau_att), shape=T)
            defensa = pm.ZeroSumNormal("defensa", sigma=1 / pt.sqrt(tau_def), shape=T)
        else:
            tn = lambda nombre, lo, hi: pm.TruncatedNormal(nombre, 0, SD_TRUNCADA, lower=lo, upper=hi)
            mu_att = pt.stack([tn("mu_att1", -3, 0), pt.constant(0.0), tn("mu_att3", 0, 3)])
            mu_def = pt.stack([tn("mu_def1", 0, 3), pt.constant(0.0), tn("mu_def3", -3, 0)])
            tau_att = pm.Gamma("tau_att", 0.01, 0.01, shape=3)
            tau_def = pm.Gamma("tau_def", 0.01, 0.01, shape=3)
            w = np.full(3, 1 / 3)
            a_raw = pm.Mixture("ataque_sin_centrar", w=w, comp_dists=pm.StudentT.dist(
                nu=4, mu=mu_att, sigma=1 / pt.sqrt(tau_att)), shape=T)
            d_raw = pm.Mixture("defensa_sin_centrar", w=w, comp_dists=pm.StudentT.dist(
                nu=4, mu=mu_def, sigma=1 / pt.sqrt(tau_def)), shape=T)
            ataque = pm.Deterministic("ataque", a_raw - a_raw.mean())
            defensa = pm.Deterministic("defensa", d_raw - d_raw.mean())
        pm.Poisson("y1", pt.exp(intercepto + local + ataque[datos.h] + defensa[datos.a]),
                   observed=datos.y1)
        pm.Poisson("y2", pt.exp(intercepto + ataque[datos.a] + defensa[datos.h]), observed=datos.y2)
    return m


def diagnosticos_pymc(idata, nombres: list[str]) -> dict:
    import arviz as az
    post = idata.posterior.to_dataset()[nombres]
    rhat = az.rhat(post)
    bulk, tail = az.ess(post, method="bulk"), az.ess(post, method="tail")
    maximo = lambda ds: float(max(float(ds[v].max()) for v in nombres))
    minimo = lambda ds: float(min(float(ds[v].min()) for v in nombres))
    return {"rhat_max": maximo(rhat), "ess_bulk_min": minimo(bulk), "ess_tail_min": minimo(tail),
            "divergencias": int(idata.sample_stats["diverging"].sum()),
            "sorteos": int(post.sizes["chain"] * post.sizes["draw"])}


@dataclass
class JerarquicoPyMC(Jerarquico):
    nombre: str = "jerarquico_pymc"
    target_accept: float = 0.9

    def _muestrear(self, datos: Datos) -> Posterior:
        import pymc as pm
        with construir(datos, self.version):
            idata = pm.sample(draws=self.sorteos, tune=self.calentamiento, chains=self.cadenas,
                              cores=self.cadenas, random_seed=self.semilla,
                              target_accept=self.target_accept, progressbar=False,
                              compute_convergence_checks=False)
        nombres = ["intercepto", "local", "ataque", "defensa"]
        p = idata.posterior.to_dataset().stack(s=("chain", "draw"))
        plano = lambda v: p[v].transpose("s", ...).to_numpy()
        return Posterior(plano("ataque"), plano("defensa"), plano("local"), plano("intercepto"),
                         diagnosticos_pymc(idata, nombres))
