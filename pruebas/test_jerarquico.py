"""Pruebas del modelo jerárquico de Baio y Blangiardo, con Stan y con PyMC."""
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from simulador.jerarquico import Posterior, probabilidades_poisson
from pruebas.test_dixon_coles import _liga_simulada

RAIZ = Path(__file__).resolve().parent.parent / "datos" / "openfootball_italy"


def _hay_cmdstan():
    try:
        import cmdstanpy
        cmdstanpy.cmdstan_path()
        return True
    except Exception:
        return False


con_stan = pytest.mark.skipif(not _hay_cmdstan(), reason="falta CmdStan")


def test_probabilidades_poisson_suman_uno_y_son_simetricas():
    log_lam = np.log(np.array([[1.3, 2.0], [1.5, 2.2]]))
    p = probabilidades_poisson(log_lam, log_lam)
    assert np.allclose(p.sum(1), 1)
    assert np.allclose(p[:, 0], p[:, 2])        # medias iguales: gana cada uno lo mismo
    q = probabilidades_poisson(np.log([[2.0]]), np.log([[0.8]]))
    assert q[0, 0] > q[0, 2]


def _ajuste(clase, version, df):
    return clase(version=version, ventana=10_000, sorteos=400, calentamiento=400).ajustar(df)


@con_stan
@pytest.mark.parametrize("version", ["basica", "mezcla"])
def test_stan_recupera_parametros_de_una_liga_simulada(version):
    from simulador.jerarquico_stan import JerarquicoStan
    df, ataque, defensa = _liga_simulada()
    m = _ajuste(JerarquicoStan, version, df)
    assert np.corrcoef(m.posterior.ataque.mean(0), ataque)[0, 1] > 0.9
    assert np.corrcoef(m.posterior.defensa.mean(0), defensa)[0, 1] > 0.9
    assert m.posterior.diagnosticos["rhat_max"] < 1.05
    if version == "basica":
        assert m.posterior.diagnosticos["divergencias"] == 0
    # La mezcla, con solo 8 equipos y precisiones Gamma(0,01; 0,01), deja grupos casi
    # vacíos y da algunas divergencias. Con los 20 equipos de la Serie A no las da; eso
    # se revisa en resultados/jerarquico/.


@con_stan
def test_pymc_y_stan_dan_la_misma_posterior_basica():
    from simulador.jerarquico_pymc import JerarquicoPyMC
    from simulador.jerarquico_stan import JerarquicoStan
    df, _, _ = _liga_simulada()
    a, b = _ajuste(JerarquicoPyMC, "basica", df), _ajuste(JerarquicoStan, "basica", df)
    sd = a.posterior.ataque.std(0)
    assert np.all(np.abs(a.posterior.ataque.mean(0) - b.posterior.ataque.mean(0)) < 0.2 * sd)
    assert np.all(np.abs(a.posterior.defensa.mean(0) - b.posterior.defensa.mean(0)) < 0.2 * sd)


@pytest.fixture(scope="module")
def df():
    if not RAIZ.exists():
        pytest.skip("faltan los datos")
    from simulador.datos import como_dataframe, leer_todo
    return como_dataframe(leer_todo(RAIZ))


def test_ascendido_recibe_los_sorteos_de_los_descendidos(df):
    from simulador.jerarquico import Jerarquico

    class Falso(Jerarquico):
        def _muestrear(self, datos):
            rng = np.random.default_rng(0)
            S, T = 50, len(datos.equipos)
            return Posterior(rng.normal(size=(S, T)), rng.normal(size=(S, T)),
                             np.full(S, 0.2), np.zeros(S))

    corte = pd.Timestamp("2024-08-17")
    m = Falso().ajustar(df[df.fecha < corte], corte=corte)
    # Antes de la jornada 1, 2024/25 es la temporada siguiente a la historia: Como 1907,
    # que ascendió, recibe los sorteos de los tres últimos de 2023/24.
    at, de = m.parametros("Como 1907", "2024-25")
    assert np.allclose(at, m._descendidos_actual[0]) and np.allclose(de, m._descendidos_actual[1])
    i = m.equipos.index("FC Internazionale Milano")
    assert np.allclose(m.parametros("FC Internazionale Milano", "2024-25")[0], m.posterior.ataque[:, i])
    p = m.probabilidades(df[(df.temporada == "2024-25") & (df.jornada == 1)])
    assert np.allclose(p.sum(1), 1)
