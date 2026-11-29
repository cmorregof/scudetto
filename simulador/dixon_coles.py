"""Modelo de Dixon y Coles (1997) para los goles de cada partido.

Los goles del local y del visitante son Poisson con medias

    log λ = local + ataque[local] + defensa[visitante]
    log μ =         ataque[visitante] + defensa[local]

y la probabilidad conjunta se corrige en los marcadores 0-0, 1-0, 0-1 y 1-1 con el
factor τ de Dixon y Coles, que depende de un parámetro ρ. Cada partido pesa
exp(−ξ · días antes del corte), así que los partidos recientes cuentan más.

**Variante implementada.** El artículo original no está en `bibliografia/`, así que el
modelo sigue la descripción de la especificación y la de Ley, Van de Wiele y Van
Eetvelde (2019, sección 2). Hay tres decisiones propias:

1. La ponderación usa días, y solo entran los partidos de los últimos `ventana` días.
2. La verosimilitud lleva una penalización L2 pequeña sobre ataque y defensa, con
   fuerza `penalizacion`. Sin ella, un equipo recién ascendido que no marca en sus dos
   primeros partidos tendría un ataque de menos infinito. Con eso el ajuste es de máxima
   verosimilitud penalizada.
3. Un equipo que no jugó la temporada anterior y todavía no ha jugado en la actual
   recibe la media de ataque y defensa de los tres últimos de la temporada anterior.

Los partidos de despacho no entran al ajuste.

**Ventaja de local variable** (pedido de Carlos el 29-nov-2026, a partir de las
observaciones de `docs/PENDIENTES.md`). Con `tendencia=True`, la ventaja de local cambia
en línea recta con el tiempo: local + δ · (años desde el corte). Con `sin_publico=True`,
los partidos a puerta cerrada suman a la ventaja un efecto η propio. Se consideran a
puerta cerrada los de 2019/20 desde el 1 de junio de 2020 y todos los de 2020/21. Al
pronosticar, el partido lleva su propia distancia al corte y se supone con público.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import poisson

MAX_GOLES = 10


def sin_publico(df: pd.DataFrame) -> np.ndarray:
    """True en los partidos de la Serie A jugados a puerta cerrada por la pandemia."""
    return (((df["temporada"] == "2019-20") & (df["fecha"] >= pd.Timestamp("2020-06-01")))
            | (df["temporada"] == "2020-21")).to_numpy()


def tau(x, y, lam, mu, rho):
    """Factor de corrección de Dixon y Coles para marcadores bajos."""
    t = np.ones(np.broadcast(x, y, lam, mu).shape)
    t = np.where((x == 0) & (y == 0), 1 - lam * mu * rho, t)
    t = np.where((x == 0) & (y == 1), 1 + lam * rho, t)
    t = np.where((x == 1) & (y == 0), 1 + mu * rho, t)
    t = np.where((x == 1) & (y == 1), 1 - rho, t)
    return t


def matriz_de_marcadores(lam: float, mu: float, rho: float, n: int = MAX_GOLES) -> np.ndarray:
    """P(goles local = i, goles visitante = j) para i, j de 0 a n."""
    g = np.arange(n + 1)
    m = np.outer(poisson.pmf(g, lam), poisson.pmf(g, mu))
    m[:2, :2] *= tau(g[:2, None], g[None, :2], lam, mu, rho)
    return m / m.sum()


def resultado_desde_marcadores(m: np.ndarray) -> np.ndarray:
    return np.array([np.tril(m, -1).sum(), np.trace(m), np.triu(m, 1).sum()])


def menos_log_verosimilitud(theta, h, a, x, y, w, n, penalizacion, z=None):
    """−(log-verosimilitud ponderada − penalización) y su gradiente.

    theta = [ataque (n), defensa (n), local, ρ, β (q)]. El ataque se centra en cero dentro
    de la función, así que el modelo queda identificado sin restricciones. `z` (m × q)
    son covariables que modifican la ventaja de local, con coeficientes β.
    """
    at, de, gam, rho = theta[:n], theta[n:2 * n], theta[2 * n], theta[2 * n + 1]
    beta = theta[2 * n + 2:]
    at = at - at.mean()
    log_lam, log_mu = gam + at[h] + de[a], at[a] + de[h]
    if z is not None and len(beta):
        log_lam = log_lam + z @ beta
    lam, mu = np.exp(log_lam), np.exp(log_mu)
    t = np.clip(tau(x, y, lam, mu, rho), 1e-10, None)
    ll = w * (np.log(t) + x * log_lam - lam + y * log_mu - mu)
    # Derivadas de log τ respecto de log λ, log μ y ρ.
    c00, c01 = (x == 0) & (y == 0), (x == 0) & (y == 1)
    c10, c11 = (x == 1) & (y == 0), (x == 1) & (y == 1)
    dl = np.where(c00, -lam * mu * rho / t, 0) + np.where(c01, lam * rho / t, 0)
    dm = np.where(c00, -lam * mu * rho / t, 0) + np.where(c10, mu * rho / t, 0)
    dr = (np.where(c00, -lam * mu / t, 0) + np.where(c01, lam / t, 0)
          + np.where(c10, mu / t, 0) + np.where(c11, -1 / t, 0))
    g_lam, g_mu = w * (dl + x - lam), w * (dm + y - mu)
    g_at = np.bincount(h, g_lam, n) + np.bincount(a, g_mu, n) - penalizacion * at
    g_de = np.bincount(a, g_lam, n) + np.bincount(h, g_mu, n) - penalizacion * de
    g_at = g_at - g_at.mean()  # derivada a través del centrado del ataque
    pen = 0.5 * penalizacion * (np.sum(at ** 2) + np.sum(de ** 2))
    grad = np.concatenate([g_at, g_de, [g_lam.sum(), np.sum(w * dr)]])
    if z is not None and len(beta):
        grad = np.concatenate([grad, z.T @ g_lam])
    return -(ll.sum() - pen), -grad


def _tres_ultimos(temporada: pd.DataFrame) -> list[str]:
    """Los tres equipos con menos puntos, que son los que descienden."""
    puntos: dict[str, int] = {}
    for r in temporada.itertuples():
        puntos[r.local] = puntos.get(r.local, 0) + (3, 1, 0)[r.resultado]
        puntos[r.visitante] = puntos.get(r.visitante, 0) + (0, 1, 3)[r.resultado]
    return sorted(puntos, key=puntos.get)[:3]


@dataclass
class DixonColes:
    xi: float = 0.0019            # por día; 0.0065 por media semana en Dixon y Coles
    penalizacion: float = 1.0
    ventana: int = 3 * 365
    tendencia: bool = False
    sin_publico: bool = False
    nombre: str = "dixon_coles"
    equipos: list = field(default_factory=list, repr=False)
    ataque: np.ndarray = field(default=None, repr=False)
    defensa: np.ndarray = field(default=None, repr=False)
    local: float = 0.0
    rho: float = 0.0
    beta: np.ndarray = field(default=None, repr=False)   # δ (tendencia) y η (sin público)
    corte: pd.Timestamp = field(default=None, repr=False)
    _temporada: str | None = field(default=None, repr=False)
    _anterior: str | None = field(default=None, repr=False)
    _ultima: dict = field(default_factory=dict, repr=False)

    # ------------------------------------------------------------------ ajuste
    def pesos(self, fechas: pd.Series, corte: pd.Timestamp) -> np.ndarray:
        dias = (corte - fechas).dt.days.to_numpy()
        return np.exp(-self.xi * dias)

    def covariables(self, df: pd.DataFrame) -> np.ndarray | None:
        """Columnas que modifican la ventaja de local: años desde el corte y puerta cerrada."""
        cols = []
        if self.tendencia:
            cols.append(((df["fecha"] - self.corte).dt.days / 365.25).to_numpy())
        if self.sin_publico:
            cols.append(sin_publico(df).astype(float))
        return np.column_stack(cols) if cols else None

    def ajustar(self, historia: pd.DataFrame, corte: pd.Timestamp | None = None,
                pesos_extra: np.ndarray | None = None) -> "DixonColes":
        """Ajusta con los partidos jugados antes de `corte` (por defecto, el día después
        del último partido de la historia). `pesos_extra` multiplica el peso de cada
        partido; el bootstrap del paso 6 lo usa para remuestrear."""
        jugados = historia["jugado"] & ~historia["despacho"]
        datos = historia[jugados]
        self.corte = corte or datos["fecha"].max() + pd.Timedelta(days=1)
        en_ventana = (datos["fecha"] >= self.corte - pd.Timedelta(days=self.ventana)).to_numpy()
        extra = np.ones(len(datos)) if pesos_extra is None else np.asarray(pesos_extra)[jugados.to_numpy()]
        datos, extra = datos[en_ventana], extra[en_ventana]
        self._memoria(historia[jugados])

        self.equipos = sorted(set(datos.local) | set(datos.visitante))
        idx = {e: i for i, e in enumerate(self.equipos)}
        h = datos.local.map(idx).to_numpy()
        a = datos.visitante.map(idx).to_numpy()
        x = datos.gl.astype(int).to_numpy()
        y = datos.gv.astype(int).to_numpy()
        w = self.pesos(datos.fecha, self.corte) * extra
        n = len(self.equipos)

        z = self.covariables(datos)
        q = 0 if z is None else z.shape[1]
        objetivo = lambda theta: menos_log_verosimilitud(theta, h, a, x, y, w, n, self.penalizacion, z)
        theta0 = np.concatenate([np.zeros(2 * n), [0.25, 0.0], np.zeros(q)])
        limites = [(None, None)] * (2 * n + 1) + [(-0.25, 0.25)] + [(None, None)] * q
        res = minimize(objetivo, theta0, jac=True, method="L-BFGS-B", bounds=limites)
        if not res.success:
            raise RuntimeError(f"Dixon y Coles no convergió: {res.message}")
        at = res.x[:n]
        self.ataque, self.defensa = at - at.mean(), res.x[n:2 * n]
        self.local, self.rho = float(res.x[2 * n]), float(res.x[2 * n + 1])
        self.beta = res.x[2 * n + 2:]
        self._fijar_descendidos()
        return self

    # --------------------------------------------------------- ascendidos
    def _memoria(self, jugados: pd.DataFrame) -> None:
        """Recuerda la última temporada de cada equipo y quiénes terminaron últimos."""
        self._ultima = {}
        for t, g in jugados.groupby("temporada", sort=True):
            for e in set(g.local) | set(g.visitante):
                self._ultima[e] = t
        temporadas = sorted(jugados.temporada.unique())
        self._temporada = temporadas[-1]
        self._anterior = temporadas[-2] if len(temporadas) > 1 else None
        # Para predecir la temporada en curso, los descendidos son los de la anterior.
        # Para predecir la siguiente, los tres últimos de la última de la historia.
        self._ultimos_previa = _tres_ultimos(jugados[jugados.temporada == self._anterior])
        self._ultimos_actual = _tres_ultimos(jugados[jugados.temporada == self._temporada])

    def _fijar_descendidos(self) -> None:
        idx = {e: i for i, e in enumerate(self.equipos)}
        def media(equipos):
            i = [idx[e] for e in equipos if e in idx]
            return (float(self.ataque[i].mean()), float(self.defensa[i].mean())) if i else (0.0, 0.0)
        self._descendidos_previa = media(self._ultimos_previa)
        self._descendidos_actual = media(self._ultimos_actual)

    def parametros(self, equipo: str, temporada: str) -> tuple[float, float]:
        """Ataque y defensa que usa el modelo para `equipo` en `temporada`."""
        if temporada == self._temporada:
            if self._ultima.get(equipo) in (self._temporada, self._anterior) and equipo in self.equipos:
                i = self.equipos.index(equipo)
                return float(self.ataque[i]), float(self.defensa[i])
            return self._descendidos_previa
        # Temporada nueva: la que viene después de la última de la historia.
        if self._ultima.get(equipo) == self._temporada and equipo in self.equipos:
            i = self.equipos.index(equipo)
            return float(self.ataque[i]), float(self.defensa[i])
        return self._descendidos_actual

    # ------------------------------------------------------------- predicción
    def medias(self, partidos: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        local = np.full(len(partidos), self.local)
        if self.tendencia:   # al pronosticar, los partidos se suponen con público
            local += self.beta[0] * ((partidos["fecha"] - self.corte).dt.days / 365.25).to_numpy()
        lam, mu = [], []
        for loc, r in zip(local, partidos.itertuples()):
            ah, dh = self.parametros(r.local, r.temporada)
            aa, da = self.parametros(r.visitante, r.temporada)
            lam.append(np.exp(loc + ah + da))
            mu.append(np.exp(aa + dh))
        return np.array(lam), np.array(mu)

    def probabilidades(self, partidos: pd.DataFrame) -> np.ndarray:
        lam, mu = self.medias(partidos)
        return np.array([resultado_desde_marcadores(matriz_de_marcadores(l, m, self.rho))
                         for l, m in zip(lam, mu)])
