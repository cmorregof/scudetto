// Baio y Blangiardo (2010), versión de mezcla, con intercepto y verosimilitud con los
// efectos centrados (ver simulador/jerarquico.py). Grupos: 1 abajo, 2 medio, 3 arriba.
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
  real<lower=-3, upper=0> mu_att1;
  real<lower=0, upper=3> mu_att3;
  real<lower=0, upper=3> mu_def1;
  real<lower=-3, upper=0> mu_def3;
  vector<lower=0>[3] tau_att;
  vector<lower=0>[3] tau_def;
  vector[T] ataque_sin_centrar;
  vector[T] defensa_sin_centrar;
}
transformed parameters {
  vector[T] ataque = ataque_sin_centrar - mean(ataque_sin_centrar);
  vector[T] defensa = defensa_sin_centrar - mean(defensa_sin_centrar);
}
model {
  vector[3] mu_att = [mu_att1, 0, mu_att3]';
  vector[3] mu_def = [mu_def1, 0, mu_def3]';
  intercepto ~ normal(0, 100);
  local ~ normal(0, 100);
  // Normal(0, precisión 0,001) truncada: la truncación la dan los límites declarados.
  mu_att1 ~ normal(0, inv_sqrt(0.001));
  mu_att3 ~ normal(0, inv_sqrt(0.001));
  mu_def1 ~ normal(0, inv_sqrt(0.001));
  mu_def3 ~ normal(0, inv_sqrt(0.001));
  tau_att ~ gamma(0.01, 0.01);
  tau_def ~ gamma(0.01, 0.01);
  for (t in 1:T) {
    vector[3] la;
    vector[3] ld;
    for (k in 1:3) {
      la[k] = log(1.0 / 3) + student_t_lpdf(ataque_sin_centrar[t] | 4, mu_att[k], inv_sqrt(tau_att[k]));
      ld[k] = log(1.0 / 3) + student_t_lpdf(defensa_sin_centrar[t] | 4, mu_def[k], inv_sqrt(tau_def[k]));
    }
    target += log_sum_exp(la) + log_sum_exp(ld);
  }
  y1 ~ poisson_log(intercepto + local + ataque[h] + defensa[a]);
  y2 ~ poisson_log(intercepto + ataque[a] + defensa[h]);
}
