"""Baio y Blangiardo (2010) con Stan, a través de cmdstanpy.

La descripción del modelo y de la variante está en `simulador/jerarquico.py`. Los
archivos `.stan` están en `simulador/stan/`. Cada ajuste escribe las cadenas en una
carpeta temporal que se borra al terminar, para no llenar el disco.
"""
from __future__ import annotations

import logging
import tempfile
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from simulador.jerarquico import Datos, Jerarquico, Posterior

CARPETA = Path(__file__).resolve().parent / "stan"
logging.getLogger("cmdstanpy").setLevel(logging.WARNING)


@lru_cache(maxsize=None)
def modelo(version: str):
    from cmdstanpy import CmdStanModel
    logging.getLogger("cmdstanpy").setLevel(logging.WARNING)
    return CmdStanModel(stan_file=str(CARPETA / f"baio_{version}.stan"))


def diagnosticos_stan(fit, nombres: list[str]) -> dict:
    s = fit.summary(sig_figs=6)
    filas = s.loc[[i for i in s.index if any(i == n or i.startswith(n + "[") for n in nombres)]]
    divergencias = int(np.sum(fit.method_variables()["divergent__"]))
    return {"rhat_max": float(filas["R_hat"].max()), "ess_bulk_min": float(filas["ESS_bulk"].min()),
            "ess_tail_min": float(filas["ESS_tail"].min()), "divergencias": divergencias,
            "sorteos": int(fit.draws().shape[0] * fit.draws().shape[1])}


@dataclass
class JerarquicoStan(Jerarquico):
    nombre: str = "jerarquico_stan"
    adapt_delta: float = 0.9

    def _muestrear(self, datos: Datos) -> Posterior:
        entrada = {"N": len(datos.h), "T": len(datos.equipos), "h": datos.h + 1, "a": datos.a + 1,
                   "y1": datos.y1, "y2": datos.y2}
        with tempfile.TemporaryDirectory(prefix="stan_") as tmp:
            fit = modelo(self.version).sample(
                data=entrada, chains=self.cadenas, parallel_chains=self.cadenas,
                iter_warmup=self.calentamiento, iter_sampling=self.sorteos, seed=self.semilla,
                adapt_delta=self.adapt_delta, output_dir=tmp, show_progress=False,
                show_console=False)
            d = fit.stan_variables()
            diag = diagnosticos_stan(fit, ["intercepto", "local", "ataque", "defensa"])
        return Posterior(d["ataque"], d["defensa"], d["local"], d["intercepto"], diag)
