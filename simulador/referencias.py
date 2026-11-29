"""Referencias ingenuas para saber si los modelos de goles aportan algo.

Todos los modelos del simulador comparten la misma forma:

    modelo.ajustar(historia, corte)     # partidos jugados antes de la fecha de corte
    modelo.probabilidades(partidos)     # matriz n × 3: gana local, empate, gana visitante

`historia` y `partidos` son tablas de `simulador.datos.como_dataframe`. Los partidos de
despacho no se usan para ajustar, porque su resultado no salió de la cancha.

Dos referencias:

* `Frecuencias`: a cada partido le asigna la frecuencia histórica de victoria local,
  empate y victoria visitante. No sabe nada de los equipos.
* `Elo`: un Elo simple con ventaja de local. Las probabilidades salen de un logit
  ordenado sobre la diferencia de rating, ajustado por máxima verosimilitud con la
  misma historia.

La variante `Elo(margen=True)` multiplica cada cambio de rating según la diferencia de
goles, con la regla de los World Football Elo Ratings (eloratings.net): 1 si se gana por
un gol o se empata, 1,5 si se gana por dos y (11 + d)/8 si se gana por d ≥ 3.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit


def _para_ajustar(historia: pd.DataFrame) -> pd.DataFrame:
    return historia[historia["jugado"] & ~historia["despacho"]]


@dataclass
class Frecuencias:
    nombre: str = "frecuencias"
    p: np.ndarray = field(default_factory=lambda: np.full(3, 1 / 3))

    def ajustar(self, historia: pd.DataFrame, corte=None) -> "Frecuencias":
        r = _para_ajustar(historia)["resultado"].astype(int).to_numpy()
        self.p = np.bincount(r, minlength=3) / len(r)
        return self

    def probabilidades(self, partidos: pd.DataFrame) -> np.ndarray:
        return np.tile(self.p, (len(partidos), 1))


def _logit_ordenado(x: np.ndarray, beta: float, c1: float, c2: float) -> np.ndarray:
    """P(gana local), P(empate), P(gana visitante) dado x = diferencia de rating / 400."""
    z = beta * x
    p_v = expit(c1 - z)
    p_v_o_e = expit(c2 - z)
    return np.column_stack([1 - p_v_o_e, p_v_o_e - p_v, p_v])


def multiplicador_de_margen(d: int) -> float:
    """Multiplicador del cambio de rating según la diferencia de goles d (eloratings.net)."""
    return 1.0 if d <= 1 else 1.5 if d == 2 else (11 + d) / 8


@dataclass
class Elo:
    """Elo con ventaja de local, regresión a la media entre temporadas y ascendidos.

    k: cuánto se mueve el rating por partido.
    ventaja: puntos de rating que se suman al local al calcular el resultado esperado.
    regresion: fracción de la distancia a la media que se pierde al empezar cada temporada.
    margen: si es True, el cambio de rating crece con la diferencia de goles.
    Un equipo que no jugó la temporada anterior entra con el rating medio de los tres
    últimos de esa temporada, que son los que descendieron.
    """
    k: float = 20.0
    ventaja: float = 60.0
    regresion: float = 0.25
    inicial: float = 1500.0
    margen: bool = False
    nombre: str = "elo"
    rating: dict = field(default_factory=dict, repr=False)
    _ultima: dict = field(default_factory=dict, repr=False)      # equipo -> última temporada
    _temporada: str | None = field(default=None, repr=False)
    _anterior: str | None = field(default=None, repr=False)
    _descendidos: float = field(default=1500.0, repr=False)
    _coef: tuple = field(default=(1.0, -1.0, 0.0), repr=False)

    # ---------------------------------------------------------------- dinámica del rating
    def _empezar_temporada(self, temporada: str, equipos: set[str]) -> None:
        if self._temporada is not None:
            media = np.mean([self.rating[e] for e, t in self._ultima.items() if t == self._temporada])
            for e in self.rating:
                self.rating[e] = media + (1 - self.regresion) * (self.rating[e] - media)
        self._anterior, self._temporada = self._temporada, temporada
        self._incorporar(equipos)

    def _incorporar(self, equipos: set[str]) -> None:
        """Da rating a los equipos que no jugaron la temporada anterior."""
        for e in equipos:
            if self._anterior is None:
                self.rating.setdefault(e, self.inicial)
            elif self._ultima.get(e) not in (self._anterior, self._temporada):
                self.rating[e] = self._descendidos

    def _cerrar_temporada(self, temporada: pd.DataFrame) -> None:
        """Guarda el rating medio de los tres últimos por puntos, que descienden."""
        puntos: dict[str, int] = {}
        for r in temporada.itertuples():
            puntos[r.local] = puntos.get(r.local, 0) + (3, 1, 0)[r.resultado]
            puntos[r.visitante] = puntos.get(r.visitante, 0) + (0, 1, 3)[r.resultado]
        ultimos = sorted(puntos, key=puntos.get)[:3]
        self._descendidos = float(np.mean([self.rating[e] for e in ultimos]))

    def _x(self, local: str, visitante: str) -> float:
        return (self.rating[local] + self.ventaja - self.rating[visitante]) / 400

    def ajustar(self, historia: pd.DataFrame, corte=None) -> "Elo":
        self.rating, self._ultima, self._temporada, self._anterior = {}, {}, None, None
        datos = _para_ajustar(historia)
        xs, ys, primera = [], [], datos["temporada"].iloc[0]
        for temporada, grupo in datos.groupby("temporada", sort=True):
            self._empezar_temporada(temporada, set(grupo.local) | set(grupo.visitante))
            for r in grupo.itertuples():
                x = self._x(r.local, r.visitante)
                if temporada != primera:  # la primera temporada sirve de calentamiento
                    xs.append(x)
                    ys.append(r.resultado)
                esperado = 1 / (1 + 10 ** (-x))
                cambio = self.k * ((1.0, 0.5, 0.0)[r.resultado] - esperado)
                if self.margen:
                    cambio *= multiplicador_de_margen(abs(int(r.gl) - int(r.gv)))
                self.rating[r.local] += cambio
                self.rating[r.visitante] -= cambio
                self._ultima[r.local] = self._ultima[r.visitante] = temporada
            self._cerrar_temporada(grupo)
        self._coef = self._ajustar_logit(np.array(xs), np.array(ys, dtype=int))
        return self

    @staticmethod
    def _ajustar_logit(x: np.ndarray, y: np.ndarray) -> tuple:
        def nlv(theta):
            beta, c1, log_d = theta
            p = _logit_ordenado(x, beta, c1, c1 + np.exp(log_d))
            return -np.sum(np.log(np.clip(p[np.arange(len(y)), y], 1e-12, None)))
        res = minimize(nlv, x0=np.array([2.0, -0.8, 0.0]), method="BFGS")
        beta, c1, log_d = res.x
        return float(beta), float(c1), float(c1 + np.exp(log_d))

    def probabilidades(self, partidos: pd.DataFrame) -> np.ndarray:
        guardado = (dict(self.rating), dict(self._ultima), self._temporada, self._anterior)
        salida = []
        for t, grupo in partidos.groupby("temporada", sort=False):
            equipos = set(grupo.local) | set(grupo.visitante)
            if t != self._temporada:  # predicción para una temporada que aún no empieza
                self._empezar_temporada(t, equipos)
            else:  # un ascendido que todavía no ha jugado esta temporada
                self._incorporar(equipos)
            x = np.array([self._x(r.local, r.visitante) for r in grupo.itertuples()])
            salida.append(pd.DataFrame(_logit_ordenado(x, *self._coef), index=grupo.index))
        self.rating, self._ultima, self._temporada, self._anterior = guardado
        return pd.concat(salida).loc[partidos.index].to_numpy()
