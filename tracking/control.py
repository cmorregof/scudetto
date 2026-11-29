"""Control del campo (pitch control) según el modelo de Spearman (2018).

Método: W. Spearman, «Beyond Expected Goals», MIT Sloan Sports Analytics Conference,
2018. Para cada punto de la cancha da la probabilidad de que cada equipo controle el
balón si el balón fuera hacia ese punto.

Crédito. La estructura del cálculo, los parámetros por omisión y los atajos siguen a
LaurieOnTracking, de Friends of Tracking, archivo `Metrica_PitchControl.py`. Su README
lo presenta como el código de Laurie, y su LICENSE es MIT con la nota
«Copyright (c) 2021 Friends-of-Tracking-Data-FoTD» (leída el 29-nov-2026 en
https://github.com/Friends-of-Tracking-Data-FoTD/LaurieOnTracking/blob/master/LICENSE).

    https://github.com/Friends-of-Tracking-Data-FoTD/LaurieOnTracking

El código de LaurieOnTracking no estaba en este computador y no se descargó. Esta
versión se escribió a partir de la descripción del método en Spearman (2018) y de la
estructura conocida de ese archivo, y se vectorizó sobre los puntos de una rejilla.
No copia líneas de ese archivo. Si en el futuro se copia alguna, hay que agregar aquí
la nota de copyright y el texto del permiso MIT, como pide la licencia.
`control_en_punto` repite el cálculo punto por punto, con el mismo bucle que usa
LaurieOnTracking, y las pruebas comprueban que las dos versiones coinciden.

El modelo, en cuatro pasos.

1. Tiempo de llegada de cada jugador al punto r. El jugador sigue con su velocidad
   actual durante el tiempo de reacción y después corre en línea recta a velocidad
   máxima:  tau = t_reac + |r - (x + v t_reac)| / v_max.
2. Tiempo de vuelo del balón, a velocidad media constante: |r - balón| / v_balón.
3. Probabilidad de que el jugador haya llegado en el instante T, una logística
   centrada en tau con dispersión sigma:  1 / (1 + exp(-pi / (sqrt(3) sigma) (T - tau))).
4. Desde que llega el balón, cada jugador gana control a una tasa lambda por segundo,
   ponderada por la probabilidad de haber llegado y por lo que falta por controlar:
       dP_i/dT = (1 - P_ataque - P_defensa) * prob_llegada_i(T) * lambda_i.
   Se integra con paso dt hasta que el control total pasa de 1 - tol o hasta 10 s.

Simplificación respecto a LaurieOnTracking: no se excluyen atacantes en fuera de juego.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Parametros:
    """Parámetros por omisión de LaurieOnTracking (`default_model_params`)."""
    max_player_speed: float = 5.0      # m/s
    reaction_time: float = 0.7         # s
    tti_sigma: float = 0.45            # s, dispersión del tiempo de llegada
    kappa_def: float = 1.0             # ventaja de la defensa en la tasa de control
    lambda_att: float = 4.3            # 1/s
    lambda_gk_factor: float = 3.0      # el portero que defiende controla 3 veces más rápido
    average_ball_speed: float = 15.0   # m/s
    int_dt: float = 0.04               # s
    max_int_time: float = 10.0         # s
    model_converge_tol: float = 0.01

    @property
    def lambda_def(self) -> float:
        return self.lambda_att * self.kappa_def

    @property
    def lambda_gk(self) -> float:
        return self.lambda_def * self.lambda_gk_factor

    def tiempo_para_controlar(self, lam: float) -> float:
        """Margen de tiempo tras el cual el rival ya no alcanza a disputar el balón."""
        return 3 * np.log(10) * (np.sqrt(3) * self.tti_sigma / np.pi + 1 / lam)


POR_OMISION = Parametros()


def tiempo_de_llegada(pos: np.ndarray, vel: np.ndarray, puntos: np.ndarray,
                      prm: Parametros = POR_OMISION, vmax: np.ndarray | None = None) -> np.ndarray:
    """(puntos, jugadores): tiempo esperado de llegada de cada jugador a cada punto.

    Una velocidad faltante (NaN) se toma como cero: el jugador está quieto.
    """
    pos = np.asarray(pos, dtype=float)
    vel = np.nan_to_num(np.asarray(vel, dtype=float))
    vmax = np.full(len(pos), prm.max_player_speed) if vmax is None else np.asarray(vmax, float)
    reaccion = pos + vel * prm.reaction_time                       # (N, 2)
    d = np.linalg.norm(np.asarray(puntos, float)[:, None, :] - reaccion[None], axis=2)
    return prm.reaction_time + d / vmax[None, :]


def _prob_llegada(T: np.ndarray, tau: np.ndarray, sigma: float) -> np.ndarray:
    return 1 / (1 + np.exp(-np.pi / np.sqrt(3) / sigma * (T - tau)))


def control_del_campo(puntos, balon, pos_att, vel_att, pos_def, vel_def,
                      prm: Parametros = POR_OMISION, portero_def=None,
                      vmax_att=None, vmax_def=None, por_jugador: bool = False):
    """Control del campo del equipo atacante y del defensor en cada punto.

    puntos (M, 2); balon (2,) o None si no hay posición del balón (vuelo instantáneo);
    pos_* y vel_* (N, 2); portero_def (N_def,) bool marca al portero que defiende.
    Devuelve (ppcf_att, ppcf_def), cada uno (M,). Con `por_jugador`, devuelve además el
    control de cada jugador, (M, N_att) y (M, N_def). En los puntos que un equipo gana
    por el atajo del modelo, todo el control va al jugador de ese equipo que llega primero.
    """
    puntos = np.atleast_2d(np.asarray(puntos, dtype=float))
    M = len(puntos)
    tau_a = tiempo_de_llegada(pos_att, vel_att, puntos, prm, vmax_att)   # (M, Na)
    tau_d = tiempo_de_llegada(pos_def, vel_def, puntos, prm, vmax_def)   # (M, Nd)
    if balon is None or np.any(~np.isfinite(balon)):
        vuelo = np.zeros(M)
    else:
        vuelo = np.linalg.norm(puntos - np.asarray(balon, float)[None], axis=1) / prm.average_ball_speed

    lam_a = np.full(tau_a.shape[1], prm.lambda_att)
    lam_d = np.full(tau_d.shape[1], prm.lambda_def)
    if portero_def is not None:
        lam_d[np.asarray(portero_def, bool)] = prm.lambda_gk
    t_ctrl_att = prm.tiempo_para_controlar(prm.lambda_att)
    t_ctrl_def = prm.tiempo_para_controlar(prm.lambda_def)

    min_a, min_d = tau_a.min(1), tau_d.min(1)
    gana_def = min_a - np.maximum(vuelo, min_d) >= t_ctrl_def
    gana_att = ~gana_def & (min_d - np.maximum(vuelo, min_a) >= t_ctrl_att)
    ppcf_a = np.where(gana_att, 1.0, 0.0)
    ppcf_d = np.where(gana_def, 1.0, 0.0)
    resto = ~(gana_att | gana_def)
    jug_a = np.zeros_like(tau_a)
    jug_d = np.zeros_like(tau_d)
    jug_a[np.flatnonzero(gana_att), tau_a[gana_att].argmin(1)] = 1.0
    jug_d[np.flatnonzero(gana_def), tau_d[gana_def].argmin(1)] = 1.0
    if not resto.any():
        return (ppcf_a, ppcf_d, jug_a, jug_d) if por_jugador else (ppcf_a, ppcf_d)

    # Solo disputan el balón los jugadores que llegan a tiempo frente al mejor de su equipo.
    ta, td, v = tau_a[resto], tau_d[resto], vuelo[resto]
    activo_a = (ta - ta.min(1, keepdims=True)) < t_ctrl_att
    activo_d = (td - td.min(1, keepdims=True)) < t_ctrl_def
    pa = np.zeros_like(ta)
    pd_ = np.zeros_like(td)
    tot_a = np.zeros(len(v))
    tot_d = np.zeros(len(v))
    sigue = np.ones(len(v), dtype=bool)
    n_pasos = len(np.arange(-prm.int_dt, prm.max_int_time, prm.int_dt))
    for i in range(1, n_pasos):
        if not sigue.any():
            break
        T = (v + (i - 1) * prm.int_dt)[:, None]
        libre = (1 - tot_a - tot_d)[:, None]
        da = libre * _prob_llegada(T, ta, prm.tti_sigma) * lam_a[None] * activo_a
        dd = libre * _prob_llegada(T, td, prm.tti_sigma) * lam_d[None] * activo_d
        pa = np.where(sigue[:, None], pa + da * prm.int_dt, pa)
        pd_ = np.where(sigue[:, None], pd_ + dd * prm.int_dt, pd_)
        tot_a, tot_d = pa.sum(1), pd_.sum(1)
        sigue = sigue & (1 - tot_a - tot_d > prm.model_converge_tol)
    ppcf_a[resto], ppcf_d[resto] = tot_a, tot_d
    if por_jugador:
        jug_a[resto], jug_d[resto] = pa, pd_
        return ppcf_a, ppcf_d, jug_a, jug_d
    return ppcf_a, ppcf_d


def control_en_punto(punto, balon, pos_att, vel_att, pos_def, vel_def,
                     prm: Parametros = POR_OMISION, portero_def=None,
                     vmax_att=None, vmax_def=None) -> tuple[float, float]:
    """El mismo cálculo para un punto, con el bucle por jugador de LaurieOnTracking.

    Sirve de referencia en las pruebas de la versión vectorizada.
    """
    punto = np.asarray(punto, float)
    na, nd = len(pos_att), len(pos_def)
    vmax_att = np.full(na, prm.max_player_speed) if vmax_att is None else vmax_att
    vmax_def = np.full(nd, prm.max_player_speed) if vmax_def is None else vmax_def
    portero_def = np.zeros(nd, bool) if portero_def is None else np.asarray(portero_def, bool)

    def tau(x, v, vm):
        v = np.nan_to_num(np.asarray(v, float))
        r = np.asarray(x, float) + v * prm.reaction_time
        return prm.reaction_time + np.linalg.norm(punto - r) / vm

    vuelo = 0.0 if balon is None else float(np.linalg.norm(punto - np.asarray(balon)) / prm.average_ball_speed)
    ta = [tau(pos_att[k], vel_att[k], vmax_att[k]) for k in range(na)]
    td = [tau(pos_def[k], vel_def[k], vmax_def[k]) for k in range(nd)]
    t_ctrl_att = prm.tiempo_para_controlar(prm.lambda_att)
    t_ctrl_def = prm.tiempo_para_controlar(prm.lambda_def)
    min_a, min_d = min(ta), min(td)
    if min_a - max(vuelo, min_d) >= t_ctrl_def:
        return 0.0, 1.0
    if min_d - max(vuelo, min_a) >= t_ctrl_att:
        return 1.0, 0.0
    att = [(t, prm.lambda_att) for t in ta if t - min_a < t_ctrl_att]
    dfn = [(t, prm.lambda_gk if portero_def[k] else prm.lambda_def)
           for k, t in enumerate(td) if t - min_d < t_ctrl_def]
    dT = np.arange(vuelo - prm.int_dt, vuelo + prm.max_int_time, prm.int_dt)
    PA, PD = np.zeros(len(dT)), np.zeros(len(dT))
    pa, pd_ = [0.0] * len(att), [0.0] * len(dfn)
    ptot, i = 0.0, 1
    while 1 - ptot > prm.model_converge_tol and i < len(dT):
        T = dT[i]
        for k, (t, lam) in enumerate(att):
            d = (1 - PA[i - 1] - PD[i - 1]) * _prob_llegada(T, t, prm.tti_sigma) * lam
            pa[k] += d * prm.int_dt
            PA[i] += pa[k]
        for k, (t, lam) in enumerate(dfn):
            d = (1 - PA[i - 1] - PD[i - 1]) * _prob_llegada(T, t, prm.tti_sigma) * lam
            pd_[k] += d * prm.int_dt
            PD[i] += pd_[k]
        ptot = PA[i] + PD[i]
        i += 1
    return float(PA[i - 1]), float(PD[i - 1])


def rejilla(largo: float = 105.0, ancho: float = 68.0, n_x: int = 50):
    """Centros de una rejilla regular sobre la cancha. Devuelve (puntos (M, 2), forma)."""
    n_y = int(round(n_x * ancho / largo))
    dx, dy = largo / n_x, ancho / n_y
    xs = -largo / 2 + dx / 2 + dx * np.arange(n_x)
    ys = -ancho / 2 + dy / 2 + dy * np.arange(n_y)
    X, Y = np.meshgrid(xs, ys)
    return np.column_stack([X.ravel(), Y.ravel()]), (n_y, n_x)
