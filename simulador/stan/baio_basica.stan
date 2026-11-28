// Baio y Blangiardo (2010), versión básica, con intercepto (ver simulador/jerarquico.py).
data {
  int<lower=1> N;
  int<lower=2> T;
  array[N] int<lower=1, upper=T> h;
  array[N] int<lower=1, upper=T> a;
  array[N] int<lower=0> y1;
  array[N] int<lower=0> y2;
}
parameters {
  real intercepto;
  real local;
  real<lower=0> tau_att;
  real<lower=0> tau_def;
  sum_to_zero_vector[T] ataque;
  sum_to_zero_vector[T] defensa;
}
model {
  intercepto ~ normal(0, 100);
  local ~ normal(0, 100);
  tau_att ~ gamma(0.01, 0.01);
  tau_def ~ gamma(0.01, 0.01);
  // Normal de suma cero con T − 1 grados de libertad: es la densidad de T normales
  // independientes centradas, como en el artículo. Escribir `ataque ~ normal(0, σ)`
  // daría σ^−T en vez de σ^−(T−1), y la previa de τ cambiaría.
  target += 0.5 * (T - 1) * log(tau_att) - 0.5 * tau_att * dot_self(ataque);
  target += 0.5 * (T - 1) * log(tau_def) - 0.5 * tau_def * dot_self(defensa);
  y1 ~ poisson_log(intercepto + local + ataque[h] + defensa[a]);
  y2 ~ poisson_log(intercepto + ataque[a] + defensa[h]);
}
