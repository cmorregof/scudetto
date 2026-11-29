# Registro previo del sondeo 2 · fichajes

Escrito el 29 de noviembre de 2026, antes de calcular el resultado de ninguna llegada de 2019 en adelante. En este commit, `resultados/llegadas.csv` trae vacío el resultado de esas cohortes.

## Datos

- **Fuente.** Wikipedia en inglés, CC BY-SA 4.0, leída por su API. Fechas de nacimiento de Wikidata, CC0.
- **Unidad.** Una fila de «List of Italian football transfers summer AAAA» cuyo destino es un club de la Serie A de la temporada que empieza ese verano. Entran compras, llegadas libres y cesiones. Solo el mercado de verano.
- **Fuera.** Regresos de cesión, filas repetidas y jugadores que ya estaban en el club. Lo último se decide por la nota de la fuente o porque el jugador figura en la tabla del club de la temporada anterior.
- **Resultado.** Titularidades de liga con ese club en la temporada de llegada y en la siguiente, de la tabla de presencias de la página de temporada del club. Funcionó si suman al menos la mitad de los partidos de liga del club en esas dos temporadas. Quien no figura en una tabla cuenta cero.
- **Tabla completa.** Una tabla se usa si sus titularidades suman once por partido, con holgura de once. Una llegada entra solo si el club tiene tabla completa en las dos temporadas.
- **Edad.** Años cumplidos al 1 de julio. Franjas: hasta 20, 21 a 23, 24 a 26, 27 a 29, 30 o más, sin dato.
- **Origen.** Serie A, otra liga grande (Premier League, La Liga, Bundesliga, Ligue 1), Italia en otras categorías, extranjero en otras ligas, sin club. Se mira la liga del club de origen en la temporada anterior. La fuente no trae ascensos de la cantera.

## Partición

- **Ajuste.** Cohortes de 2014 a 2018. Son 797 llegadas.
- **Reserva principal.** Cohorte de 2019. Es la más reciente con tabla completa en las dos temporadas para al menos 15 de 20 clubes.
- **Reserva secundaria.** Cohortes de 2020 a 2024, juntas. Incluye la más reciente con dos temporadas de seguimiento, la de 2024, pero la fuente solo cubre de 6 a 11 clubes por año. Se informa aparte y no decide.

## Modelo

`modelo.py`, tal como está en este commit.

    logit P(funcionó) = a + edad[franja] + origen[clase] + c · cesión + club[comprador]

- a ~ Normal(0, 2). c ~ Normal(0, 1,5).
- Efectos de edad, de origen y de club: Normal(0, s) con s ~ MediaNormal(1), cada grupo con su s.
- NUTS con numpyro. 4 cadenas, 1000 de calentamiento y 1000 muestras. Semilla 20261129.
- Un club que no está en el ajuste recibe un efecto sacado de Normal(0, s_club).

## Medición

- Una sola vez, con `python sondeos/fichajes/modelo.py --medir`. El programa se niega a medir dos veces.
- Predicción: media predictiva posterior por llegada.
- Referencia: la tasa base del ajuste, la misma para todas las llegadas.
- Regla de puntuación: Brier. La log se informa al lado.
- Intervalo: bootstrap de la diferencia modelo menos tasa base, 10 000 remuestreos. Se remuestrean clubes enteros. El remuestreo por filas se informa al lado.

## Criterio de descarte

El de `sondeos/README.md`, sin cambios. Se concreta así: el modelo mejora a la tasa base si el intervalo del 95 % de la diferencia de Brier en la reserva principal queda entero por debajo de cero. Si no, el sondeo se informa como nulo.

## Desviaciones de la especificación, declaradas antes de medir

1. La reserva principal es 2019 y no 2024. Motivo: la cobertura de la fuente cae a la mitad de los clubes desde 2021/22. La cohorte de 2024 se mide igual, dentro de la reserva secundaria.
2. El modelo añade un indicador de cesión. Se conoce al firmar y cambia lo que la vara puede medir.
3. La edad entra por franjas, con una franja para quien no tiene fecha de nacimiento en Wikidata.
4. No hay categoría de cantera. La lista de traspasos no la trae.
