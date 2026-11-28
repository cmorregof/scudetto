"""Parte común del modelo jerárquico de Baio y Blangiardo (2010).

Los goles del local y del visitante son Poisson independientes, con

    log θ1 = intercepto + local + ataque[local] + defensa[visitante]
    log θ2 = intercepto +         ataque[visitante] + defensa[local]

Ataque y defensa suman cero. El artículo tiene dos versiones:

* **Básica.** Ataque y defensa salen de una normal común, con precisión Gamma(0,01; 0,01).
  Las medias μ_att y μ_def del artículo desaparecen con el centrado de suma cero, porque
  no cambian la verosimilitud. Por eso aquí la previa es una normal de suma cero.
* **Mezcla.** Cada efecto sale de una mezcla de tres t no centradas con ν = 4, una por
  grupo (abajo, medio y arriba de la tabla). Las medias de los grupos extremos son
  normales truncadas en [−3, 0] o [0, 3]; la del grupo medio vale 0. Las precisiones son
  Gamma(0,01; 0,01). El artículo da a cada equipo pesos de mezcla con previa
  Dirichlet(1, 1, 1). Al integrar esos pesos, la mezcla queda con pesos de 1/3 para cada
  grupo, que es lo que se ajusta aquí, porque el muestreador NUTS no admite variables
  discretas. La probabilidad de que un equipo esté en cada grupo se recupera después.

**Variante implementada.** Hay tres diferencias con el texto del artículo, y las tres se
decidieron antes de mirar ningún resultado:

1. Se agrega un **intercepto** con previa Normal(0, 100). Sin él, la suma cero obliga a
   que el visitante promedio marque cerca de un gol por partido, y en la Serie A marca
   más. El artículo no lo tiene.
2. En la mezcla, la verosimilitud usa los efectos **centrados**. El código WinBUGS del
   apéndice centra los efectos pero usa los sin centrar en la verosimilitud.
3. El artículo ajusta una temporada completa a posteriori. Aquí, como en Dixon y Coles,
   el modelo usa los partidos de los últimos `ventana` días antes del corte, y un equipo
   sin partidos en la temporada anterior ni en la actual recibe, en cada sorteo de la
   posterior, la media de ataque y de defensa de los tres últimos de la temporada
   anterior.

Los partidos de despacho no entran al ajuste. Las probabilidades de cada partido son la
media, sobre los sorteos de la posterior, de las probabilidades de victoria local, empate
y victoria visitante.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.stats import poisson

from simulador.dixon_coles import _tres_ultimos

MAX_GOLES = 10
SEMILLA = 20261128
VERSIONES = ("basica", "mezcla")


@dataclass
class Datos:
    """Partidos de la ventana, listos para PyMC o Stan (índices desde 0)."""
    equipos: list
    h: np.ndarray
    a: np.ndarray
    y1: np.ndarray
    y2: np.ndarray


@dataclass
class Posterior:
    """Sorteos de la posterior: ataque y defensa (S × T), local e intercepto (S)."""
    ataque: np.ndarray
    defensa: np.ndarray
    local: np.ndarray
    intercepto: np.ndarray
    diagnosticos: dict = field(default_factory=dict)


def probabilidades_poisson(log_lam: np.ndarray, log_mu: np.ndarray) -> np.ndarray:
    """P(victoria local, empate, victoria visitante) con Poisson independientes.

    `log_lam` y `log_mu` tienen forma (S, P): S sorteos y P partidos. Devuelve la media
    sobre los sorteos, con forma (P, 3)."""
    g = np.arange(MAX_GOLES + 1)
    pl = poisson.pmf(g[None, None, :], np.exp(log_lam)[..., None])   # S, P, G
    pv = poisson.pmf(g[None, None, :], np.exp(log_mu)[..., None])
    m = pl[..., :, None] * pv[..., None, :]                           # S, P, G, G
    m /= m.sum(axis=(-1, -2), keepdims=True)
    gana = np.tril(np.ones((len(g), len(g))), -1)
    p = np.stack([(m * gana).sum((-1, -2)), np.trace(m, axis1=-2, axis2=-1),
                  (m * gana.T).sum((-1, -2))], axis=-1)              # S, P, 3
    return p.mean(axis=0)


@dataclass
class Jerarquico:
    """Interfaz común de ajuste y pronóstico. Las subclases implementan `_muestrear`."""
    version: str = "basica"
    ventana: int = 2 * 365
    cadenas: int = 4
    calentamiento: int = 500
    sorteos: int = 500
    semilla: int = SEMILLA
    nombre: str = "jerarquico"
    posterior: Posterior = field(default=None, repr=False)
    equipos: list = field(default_factory=list, repr=False)
    corte: pd.Timestamp = field(default=None, repr=False)
    _temporada: str | None = field(default=None, repr=False)
    _anterior: str | None = field(default=None, repr=False)
    _ultima: dict = field(default_factory=dict, repr=False)

    def __post_init__(self):
        if self.version not in VERSIONES:
            raise ValueError(f"versión desconocida: {self.version}")

    def _muestrear(self, datos: Datos) -> Posterior:   # pragma: no cover
        raise NotImplementedError

    # ------------------------------------------------------------------ ajuste
    def datos(self, historia: pd.DataFrame, corte: pd.Timestamp | None = None) -> Datos:
        jugados = historia["jugado"] & ~historia["despacho"]
        d = historia[jugados]
        self.corte = corte or d["fecha"].max() + pd.Timedelta(days=1)
        d = d[(d["fecha"] < self.corte) & (d["fecha"] >= self.corte - pd.Timedelta(days=self.ventana))]
        self._memoria(historia[jugados & (historia["fecha"] < self.corte)])
        self.equipos = sorted(set(d.local) | set(d.visitante))
        idx = {e: i for i, e in enumerate(self.equipos)}
        return Datos(self.equipos, d.local.map(idx).to_numpy(), d.visitante.map(idx).to_numpy(),
                     d.gl.astype(int).to_numpy(), d.gv.astype(int).to_numpy())

    def ajustar(self, historia: pd.DataFrame, corte: pd.Timestamp | None = None) -> "Jerarquico":
        self.posterior = self._muestrear(self.datos(historia, corte))
        self._fijar_descendidos()
        return self

    # --------------------------------------------------------- ascendidos
    def _memoria(self, jugados: pd.DataFrame) -> None:
        self._ultima = {}
        for t, g in jugados.groupby("temporada", sort=True):
            for e in set(g.local) | set(g.visitante):
                self._ultima[e] = t
        temporadas = sorted(jugados.temporada.unique())
        self._temporada = temporadas[-1]
        self._anterior = temporadas[-2] if len(temporadas) > 1 else None
        self._ultimos_previa = _tres_ultimos(jugados[jugados.temporada == self._anterior])
        self._ultimos_actual = _tres_ultimos(jugados[jugados.temporada == self._temporada])

    def _fijar_descendidos(self) -> None:
        idx = {e: i for i, e in enumerate(self.equipos)}
        post = self.posterior

        def media(equipos):
            i = [idx[e] for e in equipos if e in idx]
            if not i:
                return np.zeros(len(post.local)), np.zeros(len(post.local))
            return post.ataque[:, i].mean(1), post.defensa[:, i].mean(1)
        self._descendidos_previa = media(self._ultimos_previa)
        self._descendidos_actual = media(self._ultimos_actual)

    def parametros(self, equipo: str, temporada: str) -> tuple[np.ndarray, np.ndarray]:
        """Sorteos de ataque y defensa que usa el modelo para `equipo` en `temporada`."""
        conocido = equipo in self.equipos
        if temporada == self._temporada:
            if conocido and self._ultima.get(equipo) in (self._temporada, self._anterior):
                i = self.equipos.index(equipo)
                return self.posterior.ataque[:, i], self.posterior.defensa[:, i]
            return self._descendidos_previa
        if conocido and self._ultima.get(equipo) == self._temporada:
            i = self.equipos.index(equipo)
            return self.posterior.ataque[:, i], self.posterior.defensa[:, i]
        return self._descendidos_actual

    # ------------------------------------------------------------- predicción
    def log_medias(self, partidos: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        """log θ1 y log θ2 de cada partido en cada sorteo, con forma (S, P)."""
        post = self.posterior
        ll, lm = [], []
        for r in partidos.itertuples():
            ah, dh = self.parametros(r.local, r.temporada)
            aa, da = self.parametros(r.visitante, r.temporada)
            ll.append(post.intercepto + post.local + ah + da)
            lm.append(post.intercepto + aa + dh)
        return np.array(ll).T, np.array(lm).T

    def probabilidades(self, partidos: pd.DataFrame) -> np.ndarray:
        return probabilidades_poisson(*self.log_medias(partidos))
