# Informe del simulador de la Serie A

Fecha: 29 de noviembre de 2026. Este informe cubre los pasos 1 a 6 del encargo: los modelos, la selección de hiperparámetros en 2024/25, la prueba en 2025/26, la comparación entre PyMC y Stan, la evolución de las probabilidades por jornada, la comprobación retrospectiva y el pronóstico registrado de 2026/27. Cada cifra sale de un archivo de `resultados/`, que se cita al lado.

## Resumen

El simulador estima la probabilidad de título, de Champions y de descenso de cada equipo de la Serie A. Su modelo es el jerárquico de Baio y Blangiardo (2010), en su versión de mezcla y ajustado con Stan, y se compara con Dixon y Coles, dos versiones del Elo y las frecuencias históricas. Los hiperparámetros de todos los modelos se eligieron en 2024/25, y en esa temporada ningún modelo se separó de los demás. La prueba de 2025/26 se midió una sola vez. En ella el jerárquico le gana con claridad a las frecuencias históricas, pero no a Dixon y Coles. Su puntaje de probabilidad ordenada es 0,2031 frente a 0,2003, y el intervalo de esa diferencia queda justo por encima de cero. La comprobación retrospectiva, hecha desde la jornada 13 de once temporadas pasadas, muestra que el simulador mejora a un pronóstico constante en los tres eventos. El pronóstico de 2026/27 quedó registrado antes de correrse. Usa los partidos que trae la fuente, que llegan al 20 de septiembre de 2026, así que no ve los dos meses jugados después. Un corte nuevo, con los partidos jugados hasta el 29 de noviembre, se guarda aparte y no lo reemplaza.

## La tabla y los modelos

**La tabla.** `simulador/tabla.py` ordena la clasificación con las reglas de `docs/REGLAS.md`. Primero van los puntos, ya restadas las sanciones de `simulador/reglas/sanciones.csv`. Entre equipos empatados a puntos decide la classifica avulsa, que mira los partidos entre ellos antes que la diferencia de goles general. Desde 2022/23, un empate en el primer puesto o en el límite del descenso se resuelve con un partido de desempate. La prueba `test_tabla_final_igual_a_la_oficial` comprueba que la tabla calculada coincide, equipo por equipo y columna por columna, con la tabla final de Wikipedia en inglés en las 13 temporadas completas, de 2013/14 a 2025/26 (`pruebas/referencia/tablas_finales_wikipedia.csv`).

**Los modelos.** Todos comparten la misma forma. Se ajustan con los partidos jugados antes de un corte y devuelven, para cada partido, la probabilidad de victoria local, empate y victoria visitante. Los partidos de despacho no entran a ningún ajuste, porque su resultado no salió de la cancha.

- **Frecuencias históricas** (`simulador/referencias.py`). Dan a cada partido la frecuencia histórica de cada resultado. No saben nada de los equipos, así que marcan el piso.
- **Elo** (`simulador/referencias.py`). Un Elo con ventaja de local. Las probabilidades salen de un logit ordenado sobre la diferencia de rating, ajustado por máxima verosimilitud. Tiene tres hiperparámetros: el factor k, la ventaja de local y la regresión, que es la fracción de la distancia a la media que cada equipo pierde al empezar una temporada.
- **Elo con margen de goles.** Es el mismo Elo, con cada cambio de rating multiplicado según la diferencia de goles. La regla es la de los World Football Elo Ratings: 1 si se empata o se gana por un gol, 1,5 si se gana por dos y (11 + d)/8 si se gana por d ≥ 3.
- **Dixon y Coles** (`simulador/dixon_coles.py`). Los goles son Poisson, con la corrección de Dixon y Coles en los marcadores 0-0, 1-0, 0-1 y 1-1. Cada partido pesa exp(−ξ · días antes del corte) y solo entran los de los últimos `ventana` días. Una penalización L2 sobre ataque y defensa evita que un recién ascendido que no marca en sus primeros partidos reciba un ataque de menos infinito. Un equipo sin partidos en la temporada anterior ni en la actual recibe la media de los tres últimos de la temporada anterior.
- **Dixon y Coles con ventaja de local variable.** Carlos lo pidió el 29 de noviembre, a partir de las observaciones sobre la ventaja de local de `docs/PENDIENTES.md`. Hay tres variantes. La primera deja que la ventaja cambie en línea recta con el tiempo. La segunda da un efecto propio a los partidos sin público, que son los de 2019/20 desde el 1 de junio de 2020 y todos los de 2020/21. La tercera junta las dos.
- **Jerárquico** (`simulador/jerarquico.py`, con `simulador/stan/baio_basica.stan` y `simulador/stan/baio_mezcla.stan`). Es el modelo de Baio y Blangiardo (2010), en sus dos versiones. En la básica, ataque y defensa salen de una normal común. En la de mezcla, cada efecto sale de una mezcla de tres t con cuatro grados de libertad, una por grupo de la tabla, lo que corrige el exceso de contracción de la básica. El muestreador NUTS no admite variables discretas, así que la pertenencia a cada grupo se integra: con la previa Dirichlet(1, 1, 1) del artículo, cada grupo queda con peso 1/3.
- **Promedio.** Es la media simple de las probabilidades del Elo, de Dixon y Coles y del jerárquico, cada uno con sus hiperparámetros elegidos. No tiene hiperparámetros propios.

**Tres diferencias con el artículo de Baio y Blangiardo**, decididas antes de mirar ningún resultado y anotadas en `simulador/jerarquico.py`:

1. Se agrega un intercepto. Sin él, la suma cero obliga a que el visitante promedio marque cerca de un gol por partido.
2. En la mezcla, la verosimilitud usa los efectos centrados. El código WinBUGS del apéndice del artículo los centra, pero usa los sin centrar en la verosimilitud.
3. El artículo ajusta una temporada completa. Aquí el modelo usa los partidos de los últimos `ventana` días antes del corte, y los recién ascendidos reciben, en cada sorteo de la posterior, la media de los tres últimos de la temporada anterior.

## La selección en 2024/25

**El método** (`simulador/validacion.py`). Cada modelo pronostica los 380 partidos de 2024/25 jornada por jornada. El corte de cada jornada es la fecha de su primer partido, y el modelo solo ve lo jugado antes. La historia empieza en 2013/14. Para cada modelo se recorre una rejilla de hiperparámetros y se elige la combinación con menor RPS. Los intervalos salen de 2000 remuestreos de las jornadas, con la semilla 20261128. Las diferencias entre dos modelos se calculan sobre los mismos partidos.

La misma temporada sirve para elegir y para medir, así que las cifras de 2024/25 son optimistas. El sesgo crece con el tamaño de la rejilla, que fue de 120 combinaciones para cada versión del Elo, 144 para Dixon y Coles, 432 para su variante de local y 8 para el jerárquico (`resultados/validacion/rejilla.csv`). Por eso la cifra que vale para comparar es la de la prueba de 2025/26.

**La ampliación de las rejillas.** La primera rejilla se fijó antes de mirar la validación (commit `9da728b`). Con ella, los dos modelos quedaron en un borde. El Elo eligió el menor k, que era 10, y la menor regresión, que era 0,1. Dixon y Coles eligió ξ = 0 y la mayor penalización, que era 5. El 28 de noviembre Carlos decidió ampliar las rejillas una sola vez, en los bordes. Como ξ no puede bajar de cero, a Dixon y Coles se le agregó también la ventana, que antes valía 1095 días y pasó a variar de 730 a 1825. Esta ampliación se hizo después de ver la validación, y la selección quedó menos limpia de lo previsto. La rejilla final está en `simulador/validacion.py`, con la primera anotada en un comentario.

La ampliación ganó poco. En `resultados/validacion/rejilla.csv`, el mejor Elo con los valores de la primera rejilla tiene un RPS de 0,1896, y el mejor de la ampliada, 0,1888. En Dixon y Coles, el mejor con la ventana de 1095 días y los valores de ξ y penalización de la primera rejilla tiene 0,1898, y el mejor de la ampliada, 0,1896. Aun así, dos elecciones siguen en un borde. El Elo, con y sin margen, eligió k = 4, que es el menor valor de la rejilla ampliada. Dixon y Coles eligió una ventana de 1825 días, que es la mayor. Como se acordó, las rejillas no se volvieron a ampliar.

**El jerárquico en la rejilla.** Su rejilla se fijó antes de correrlo: las dos versiones con ventanas de 365, 730, 1095 y 1460 días.

| Ventana | Básica | Mezcla |
|---|---|---|
| 365 días | 0,1971 | 0,1960 |
| 730 días | 0,1927 | 0,1922 |
| 1095 días | 0,1907 | 0,1901 |
| 1460 días | 0,1909 | 0,1905 |

La mezcla gana en las cuatro ventanas, por entre 0,0004 y 0,0011 de RPS, y la ventana de 1095 días es la mejor en las dos versiones. Se eligió la mezcla con 1095 días. El ajuste de la mezcla tardó unas siete veces más que el de la básica: 279 segundos frente a 40 para las 38 jornadas con esa ventana (`resultados/validacion/rejilla.csv`, columna `segundos`).

**Diagnósticos del jerárquico en la validación** (`resultados/validacion/diagnosticos_mcmc.csv`). Cada jornada se ajustó con 4 cadenas de 500 sorteos y `adapt_delta` de 0,9. En los 38 ajustes, el R-hat máximo fue de 1,006 a 1,022. El tamaño efectivo mínimo fue de 176 sorteos en el centro y de 40 en las colas. Hubo divergencias en dos ajustes: 2 en la jornada 13 y 125 en la jornada 20. Los otros 36 no tuvieron ninguna. Subir `adapt_delta` habría cambiado el muestreador después de ver la validación, y Carlos decidió medir la prueba sin ese cambio.

**Los resultados.** La tabla de la prueba trae el RPS de cada modelo en 2024/25. Las diferencias sobre los mismos partidos están en `resultados/validacion/comparacion.csv`.

| Diferencia de RPS en 2024/25 | Valor | Intervalo |
|---|---|---|
| Promedio − Elo | −0,0005 | −0,0035 a 0,0026 |
| Elo con margen − Elo | −0,0003 | −0,0011 a 0,0004 |
| Dixon y Coles − Elo | 0,0008 | −0,0036 a 0,0053 |
| Jerárquico − Elo | 0,0012 | −0,0041 a 0,0065 |
| Jerárquico − Dixon y Coles | 0,0005 | −0,0023 a 0,0031 |
| Promedio − Dixon y Coles | −0,0012 | −0,0029 a 0,0004 |
| Dixon y Coles con local variable − Dixon y Coles | −0,0001 | −0,0005 a 0,0002 |

Todos los modelos le ganan a las frecuencias históricas por entre 0,0388 y 0,0405, con intervalos lejos del cero. Entre los otros seis, ningún intervalo excluye el cero. Las dos versiones del Elo fueron los mejores modelos individuales en 2024/25 y los dos peores de los seis en la prueba. Eso cuadra con el optimismo de la selección, pero dos temporadas no alcanzan para separarlo de la variación entre temporadas.

Las dos variantes pedidas el 29 de noviembre no mejoran a su modelo base. El margen de goles le quita 0,0003 de RPS al Elo, con un intervalo que cruza el cero. De las tres variantes de la ventaja de local, la mejor es la del efecto sin público, y las tres quedan a unas 0,0001 entre sí (`resultados/validacion/rejilla.csv`).

**Calibración** (`resultados/validacion/calibracion.csv`). La curva junta los tres resultados de cada partido en tramos de 0,1. Para el jerárquico, en los seis tramos con al menos 50 casos, la mayor distancia entre lo pronosticado y lo observado es de 0,10, en el tramo de 0,5 a 0,6: pronosticó 0,544 en promedio y el resultado ocurrió en 0,646 de los 99 casos. En la prueba, con los mismos tramos, la mayor distancia baja a 0,036 (`resultados/prueba/calibracion.csv`).

**La corrección de las fechas.** El 29 de noviembre se corrigió el lector (`fb6a536`). Los 124 partidos de 2019/20 jugados entre junio y agosto de 2020 quedaban fechados en 2019. El error tocaba el orden de los partidos, la ponderación de Dixon y Coles, la ventana del jerárquico y el Elo, así que la validación se repitió entera. Entre la rejilla anterior (`c84c9e4`) y la repetida (`7abd1f0`), el RPS de cada combinación cambió menos de 0,00002 en el Elo y como mucho 0,00034 en Dixon y Coles. En el jerárquico y en la comparación entre PyMC y Stan no cambió nada. Los hiperparámetros elegidos fueron los mismos. La prueba no se había medido, así que el error no la tocó.

**Hiperparámetros fijados** (`resultados/validacion/hiperparametros.json`, commit `6b90c61`).

| Modelo | Hiperparámetros |
|---|---|
| Elo | k = 4, ventaja 0, regresión 0,1 |
| Elo con margen | k = 4, ventaja 0, regresión 0,05 |
| Dixon y Coles | ξ = 0,001, penalización 5, ventana 1825 días |
| Dixon y Coles con local variable | los de Dixon y Coles, con efecto sin público |
| Jerárquico | mezcla, ventana 1095 días |

La validación se reproduce con `python -m simulador.validacion seleccion`, y la comparación entre PyMC y Stan con `python -m simulador.comparar_herramientas`. La orden `python -m simulador.validacion prueba` se niega a correr si `resultados/prueba/` ya existe o si `hiperparametros.json` tiene cambios sin commit.

**Las pruebas.** `.github/workflows/pruebas.yml` corre la suite en GitHub Actions con cada push. Instala el entorno de `entorno.yml` y baja los datos con `herramientas/bajar_datos.sh`, así que las pruebas con datos reales también corren allí.

## La prueba en 2025/26

La temporada 2025/26 se midió una sola vez, con `python -m simulador.validacion prueba`, el 29 de noviembre de 2026 a las 07:36. La corrió la sesión «Encargo Claude Code» con el sí de Carlos. Los resultados están en `resultados/prueba/` y entraron en el commit `5d444de`. Su `meta.json` registra como commit previo `cd160ff`. Los hiperparámetros se habían fijado en `6b90c61`, y el único cambio de `cd160ff` sobre `6b90c61` son notas en `docs/PENDIENTES.md`. Ninguna cifra de esta sección cambió después de esa corrida.

Cada modelo se ajustó jornada por jornada con lo jugado antes, igual que en la validación de 2024/25. La tabla da el puntaje de probabilidad ordenada (RPS, menor es mejor) de los 380 partidos, con el intervalo del 95 % por bootstrap sobre jornadas (`resultados/prueba/metricas.csv`).

| Modelo | RPS 2025/26 | Intervalo | RPS 2024/25 |
|---|---|---|---|
| Dixon y Coles con local variable | 0,2002 | 0,1910 a 0,2101 | 0,1895 |
| Dixon y Coles | 0,2003 | 0,1912 a 0,2101 | 0,1896 |
| Promedio de Elo, Dixon y Coles y jerárquico | 0,2018 | 0,1925 a 0,2118 | 0,1884 |
| Jerárquico (mezcla, Stan) | 0,2031 | 0,1945 a 0,2123 | 0,1901 |
| Elo con margen de goles | 0,2062 | 0,1949 a 0,2182 | 0,1885 |
| Elo | 0,2064 | 0,1950 a 0,2183 | 0,1888 |
| Frecuencias históricas | 0,2340 | 0,2269 a 0,2411 | 0,2288 |

La columna de 2024/25 viene de `resultados/validacion/metricas.csv`. Todos los modelos empeoran de una temporada a la otra, así que 2025/26 fue más difícil de pronosticar para todos.

Las diferencias entre modelos salen de `resultados/prueba/comparacion.csv`. Los intervalos son más útiles que los de la tabla anterior, porque comparan los dos modelos en los mismos partidos.

- Todos le ganan a las frecuencias históricas. El jerárquico baja el RPS en 0,0309, con intervalo de −0,0405 a −0,0206.
- **El jerárquico no le gana a Dixon y Coles.** Su RPS es 0,0029 mayor, con intervalo de 0,00001 a 0,0056. El intervalo apenas deja fuera el cero. La log-verosimilitud dice lo mismo: el jerárquico queda 0,0101 por debajo, con intervalo de −0,0187 a −0,0012.
- Frente al Elo el jerárquico baja el RPS en 0,0033, pero el intervalo va de −0,0099 a 0,0031 y cruza el cero.
- Dixon y Coles le gana al Elo por 0,0061, con intervalo de −0,0120 a −0,0004. En 2024/25 estaban empatados.
- La ventaja de local variable no cambia a Dixon y Coles: la diferencia es −0,00007, con intervalo de −0,00023 a 0,00009.

Así que el modelo principal, elegido porque Carlos lo pidió y no por su puntaje, queda cuarto de siete en la prueba, detrás de las dos versiones de Dixon y Coles y del promedio. No se ajustó nada para mejorarlo. El jerárquico se mantiene para la simulación porque su posterior lleva la incertidumbre de los parámetros a cada tabla simulada, que es lo que la especificación pide, y porque su desventaja frente a Dixon y Coles es de tres milésimas de RPS.

**Diagnósticos del muestreo en la prueba** (`resultados/prueba/diagnosticos_mcmc.csv`). Ninguno de los 38 ajustes tuvo divergencias. El R-hat máximo fue 1,041 y el tamaño efectivo mínimo fue 63 sorteos. Son valores flojos para la versión de mezcla, que tiene posteriores con varios modos por la asignación de grupos. En la validación de 2024/25 un ajuste llegó a 125 divergencias (`resultados/validacion/diagnosticos_mcmc.csv`). Son señales de que las cadenas de la mezcla no siempre recorren bien la posterior, y quedan anotadas como debilidad.

**Lo que falta del contrato en `resultados/prueba/meta.json`.** El contrato pedía `commit_del_codigo`, y el archivo de la corrida solo trae `temporada`, `commit_previo` y `hiperparametros`. El código que corrió es el de `cd160ff`, que es el mismo commit previo. No se tocó el archivo para no alterar la medición.

## PyMC frente a Stan

El encargo pedía ajustar el jerárquico con las dos herramientas y comprobar que dan la misma posterior. La comparación está en `resultados/jerarquico/` y la hace `simulador/comparar_herramientas.py`. Las dos ajustan los mismos partidos, los de los 730 días anteriores al 17 de agosto de 2024, con las mismas previas. El criterio se fijó antes de correr: las posteriores son compatibles si, en cada parámetro, la diferencia de medias y la de cada extremo del intervalo del 95 % son menores que 0,1 desviaciones estándar posteriores.

La comparación pasó a la tercera corrida. Las dos primeras no pasaron, por las razones que siguen.

1. Con 2000 sorteos por cadena no pasó. La peor diferencia fue de 0,153 desviaciones estándar, en un extremo de intervalo (`comparacion_meta_2000.json`). El error de Monte Carlo de un percentil 2,5 explica diferencias de ese tamaño.
2. Con 8000 sorteos por cadena tampoco pasó, por poco: 0,101 (`comparacion_meta_8000_sin_corregir.json`). Pero las medias de la versión básica seguían separadas hasta 0,05 desviaciones estándar, igual que con 2000 sorteos, y eso no es ruido. La causa era un error en el archivo de Stan de la versión básica: la previa sobre el vector de suma cero tenía un factor σ de más. Se corrigió.
3. Con el archivo corregido y 8000 sorteos, la peor diferencia fue 0,072 y las dos posteriores son compatibles (`comparacion_meta_8000.json`). La diferencia máxima de medias fue 0,016 desviaciones estándar en la básica y 0,026 en la mezcla (`comparacion_pymc_stan_8000.csv`).

Los diagnósticos de esa corrida (`diagnosticos_8000.csv`) no muestran divergencias en ninguna herramienta. En la mezcla, Stan dio menos tamaño efectivo que PyMC: 11 394 sorteos en el centro y 3888 en las colas, frente a 24 708 y 20 458.

La simulación usa Stan porque la validación de 2024/25 y la prueba de 2025/26 se hicieron con Stan. Como las dos posteriores son compatibles, cambiar de herramienta no cambiaría las probabilidades más que el error de Monte Carlo. PyMC no se volvió a correr. La comparación se hizo con una ventana de 730 días y la simulación usa la de 1095 que eligió la validación. No se repitió con esa ventana.

## Evolución de las probabilidades en 2025/26

Esta sección usa los datos de la prueba después de medirla. La evolución es una simulación nueva, hecha con el código de `958ccf1` y los hiperparámetros ya fijos, y no cambia ninguna cifra de `resultados/prueba/`. Sirve para mostrar cómo se movieron las probabilidades durante la temporada, no para evaluar el modelo.

El simulador se ajustó antes de cada una de las 38 jornadas con lo jugado hasta ese momento. Desde cada corte simuló 10 000 veces el resto de la temporada, cada vez con un sorteo distinto de la posterior. Las probabilidades están en `resultados/evolucion.csv`, una fila por equipo y corte. La última fila de cada equipo, en la jornada 38, es la tabla final real (`resultados/prueba/posicion_final.csv`).

- Antes de la primera jornada, el Inter tenía 0,551 de probabilidad de título y 0,915 de terminar entre los cuatro primeros. Fue campeón con 87 puntos. Su probabilidad de título bajó a 0,416 antes de la jornada 4 y pasó de 0,9 por primera vez antes de la jornada 25.
- El Como terminó cuarto con 71 puntos. Antes de la primera jornada su probabilidad de Champions era 0,054, y antes de la última era 0,266, porque el Milan, quinto con 70, tenía 0,844.
- De los tres descendidos, el Verona y el Pisa ya tenían más de 0,9 de probabilidad de descenso antes de la jornada 26. La Cremonese tenía 0,102 antes de la jornada 14 y 0,779 antes de la última.

Los 38 ajustes tienen R-hat máximo de 1,021 o menos y dos de ellos tuvieron una divergencia (`resultados/simulacion/diagnosticos_2025-26.csv`). El corte previo a la jornada 7 tuvo el peor tamaño efectivo, con 222 sorteos en el centro y 80 en las colas. Con 10 000 sorteos por ajuste los diagnósticos salen mejores que en la prueba, que usó 2000.

## Comprobación retrospectiva en la jornada 13

La comprobación retrospectiva mide si las probabilidades de temporada están bien calibradas. Para cada temporada de 2014/15 a 2024/25, el simulador se ajustó con lo jugado antes de la jornada 14, simuló 10 000 veces el resto y se comparó con la tabla final oficial. Son 11 temporadas y 220 pares de equipo y temporada. La temporada 2025/26 no entra. Los pares están en `resultados/retrospectiva.csv`, la curva de calibración en `resultados/calibracion.csv` y los resúmenes en `resultados/simulacion/`.

**Puntaje de Brier** (`resumen_retrospectiva.csv`, menor es mejor). La referencia es un pronóstico constante que da a cada equipo 1/20 de título, 4/20 de Champions y 3/20 de descenso.

| Evento | Simulador | Constante |
|---|---|---|
| Título | 0,0196 | 0,0475 |
| Champions | 0,0567 | 0,1600 |
| Descenso | 0,0756 | 0,1275 |

El simulador mejora a la referencia en los tres eventos. En proporción, la mejora es mayor en la Champions y menor en el descenso, que es el evento más difícil de anticipar en la jornada 13.

**Aciertos del favorito.** El equipo con mayor probabilidad de título en la jornada 13 fue campeón en 7 de las 11 temporadas. De los 44 equipos que terminaron entre los cuatro primeros, 34 estaban entre los cuatro más probables de su temporada. De los 33 descendidos, 21 estaban entre los tres más probables.

**Curva de calibración.** Con 220 pares por evento y la mayoría de las probabilidades cerca de cero, la mayoría de los tramos tienen menos de diez casos y la curva solo se puede leer en grueso. En los tramos con más casos coincide bien. Los 192 equipos con probabilidad de título menor que 0,1 tenían en promedio 0,006, y ninguno fue campeón. Los 150 equipos con menos de 0,1 de Champions tenían en promedio 0,007, y el 1,3 % entró. El desvío más claro está en el descenso entre 0,1 y 0,2: el simulador daba en promedio 0,139 y descendió el 4,5 % de esos 22 equipos. En el otro sentido, tres descensos llegaron con probabilidades bajas en la jornada 13: el Sassuolo con 0,049 y el Frosinone con 0,062 en 2023/24, y el Empoli con 0,080 en 2024/25.

**Intervalo de puntos.** Los puntos finales reales cayeron entre los percentiles 5 y 95 de la simulación en 193 de los 220 casos, una fracción de 0,877 (`cobertura_puntos_retrospectiva.csv`). Un intervalo bien calibrado del 90 % daría cerca de 0,9. Los 27 casos de fuera se reparten entre 14 por debajo y 13 por encima, así que el intervalo es apenas estrecho y no está corrido hacia ningún lado.

**Salvedades.**

- El evento «Champions» es terminar entre los cuatro primeros en todas las temporadas. El número real de plazas de la Serie A cambió en el periodo y está por confirmar para cada temporada.
- En 2014/15 la ventana de 1095 días solo encuentra partidos desde 2013/14, porque los datos empiezan ahí.
- Las sanciones se restan solo si ya se conocían en el corte. La del Chievo en 2018/19 sí entra. Las del Parma en 2014/15 y la de la Juventus en 2022/23 se impusieron después de la jornada 13, así que el pronóstico no las ve y la tabla real sí.
- Los 11 ajustes tienen R-hat máximo de 1,0023 o menos. El de 2014/15 tuvo una divergencia y el de 2016/17 tuvo cuatro (`diagnosticos_retrospectiva.csv`).

## Pronóstico registrado de 2026/27

El pronóstico de la temporada en curso se registró una sola vez. El código quedó fijo en el commit de preregistro `65620288e32f3a7924741da736f8dddda7e310ee`, y la corrida y sus resultados entraron en el commit siguiente, `f00a012`. `resultados/meta.json` guarda el commit del código, el de los datos (`48954d1` de openfootball/italy), la semilla, el número de simulaciones y los diagnósticos del ajuste. `python -m simulador.simular pronostico` se niega a correr otra vez si ese archivo ya existe.

**La salvedad principal.** La fuente trae 50 partidos jugados de 2026/27, cinco jornadas completas, hasta el 20 de septiembre de 2026. Hoy es 29 de noviembre, así que faltan en la fuente unos dos meses de partidos. El pronóstico responde a lo que se podía esperar el 20 de septiembre, y así debe leerse. Se evalúa cuando se conozcan los resultados.

El simulador se ajustó con los partidos de los 1095 días anteriores al corte y simuló 10 000 veces los 330 partidos pendientes (`resultados/probabilidades.csv`).

- El Inter tiene 0,759 de probabilidad de título y 0,981 de terminar entre los cuatro primeros. Lleva 13 puntos, los mismos que la Roma y la Lazio, pero el modelo pesa las tres temporadas de la ventana y no solo las cinco jornadas. Su mediana de puntos finales es 84, con un intervalo del 5 al 95 % de 71 a 95.
- Le sigue la Roma, con 0,098 de título y 0,706 de Champions. Ningún otro equipo pasa de 0,04 de título.
- El Venezia, sin puntos, tiene 0,735 de probabilidad de descenso. Le siguen el Monza con 0,571 y el Lecce con 0,535.

La probabilidad de cada puesto está en `resultados/puestos.csv`, y la de las jornadas 0 a 5 en `resultados/evolucion.csv`. Antes de la primera jornada el Inter tenía 0,740 de título, de modo que las cinco jornadas casi no movieron esa cifra. El ajuste del pronóstico no tuvo divergencias y su R-hat máximo fue 1,0037. El ajuste previo a la jornada 5 tuvo 10 divergencias (`resultados/simulacion/diagnosticos_2026-27.csv`).

`p_champions` es la probabilidad de terminar entre los cuatro primeros. Un quinto puesto de Champions es posible y está por confirmar, según `docs/REGLAS.md`. Los partidos de desempate por el título y la permanencia se simulan siempre, porque el simulador no sabe qué equipos jugarán una final europea.

## Corte nuevo del 29 de noviembre de 2026

El pronóstico registrado ve 50 partidos. Para tener una cifra al día se corrió un corte nuevo, con el mismo modelo y los partidos jugados hasta el 29 de noviembre. El corte nuevo no reemplaza al registrado. Sus archivos van aparte, en `resultados/corte_2026-11-29/`, y los del registrado siguen como en `f00a012`.

**Los datos.** El corte usa 127 partidos de 2026/27. Los 50 primeros son los de openfootball/italy, y salen idénticos a los del pronóstico registrado. Los otros 77 se leyeron del calendario del artículo «Serie A 2026-2027» de Wikipedia en italiano, en la revisión 153602364, con `herramientas/leer_calendario_wikipedia.py`. Las tres comprobaciones de `fuentes/README.md` salieron sin diferencias: los 50 partidos comunes coinciden en marcador, fecha y jornada, los 77 nuevos existen en el calendario con la misma jornada, y la tabla recalculada coincide con la de la página en los 20 equipos.

**Lo que falta de la jornada 13.** Tres partidos no tenían marcador en la fuente: Como contra Juventus, Cagliari contra Milan y Lecce contra Atalanta. El primero se estaba jugando a la hora de la lectura y los otros dos son del 30 de noviembre. El modelo los simula como al resto de los pendientes. El Milan, por tanto, entra con 12 partidos jugados.

**El registro.** El código quedó fijo en el commit `72f3cc7`, antes de correr, y los resultados entraron en `6313f81`. El modelo, los hiperparámetros, el número de sorteos y la semilla son los del pronóstico registrado: versión de mezcla, ventana de 1095 días, Stan, 10 000 simulaciones. Solo cambian los partidos que ve. Fue una sola corrida, y `python -m simulador.simular corte` se niega a repetirla. El ajuste no tuvo divergencias y su R-hat máximo fue 1,0019 (`resultados/corte_2026-11-29/meta.json`).

**Los resultados** (`resultados/corte_2026-11-29/probabilidades.csv`). La tabla compara los dos cortes para los seis primeros del corte nuevo. Los puntos finales son la mediana, con el intervalo del 5 al 95 %.

| Equipo | Cuatro primeros, 20 de septiembre | Cuatro primeros, 29 de noviembre | Título, 29 de noviembre | Puntos finales | Puntos y partidos hoy |
|---|---|---|---|---|---|
| Inter | 0,981 | 0,992 | 0,741 | 86 (76 a 96) | 32 en 13 |
| Roma | 0,706 | 0,884 | 0,154 | 78 (67 a 89) | 33 en 13 |
| Lazio | 0,271 | 0,678 | 0,051 | 73 (62 a 84) | 35 en 13 |
| Milan | 0,460 | 0,597 | 0,033 | 72 (60 a 83) | 27 en 12 |
| Como | 0,305 | 0,426 | 0,015 | 69 (57 a 80) | 26 en 12 |
| Juventus | 0,489 | 0,219 | 0,004 | 65 (54 a 76) | 21 en 12 |

- El Milan pasa de 0,460 a 0,597 de probabilidad de terminar entre los cuatro primeros. Su probabilidad de título casi no cambia, de 0,036 en el corte registrado a 0,033 en el nuevo.
- La Lazio es la que más sube, de 0,271 a 0,678, porque va primera con 35 puntos. La Juventus es la que más baja entre los seis, de 0,489 a 0,219.
- El Inter sigue con 0,741 de título aunque va tercero, a tres puntos de la Lazio. La razón es la misma del pronóstico registrado: el modelo pesa los partidos de los 1095 días anteriores y no solo las trece jornadas.

**Cómo leerlo.** La cifra del Milan depende de dos partidos que el corte no ve. Uno es el suyo contra el Cagliari. El otro es Como contra Juventus, que enfrenta a dos de sus rivales por los cuatro primeros puestos. Cuando la fuente traiga esos marcadores conviene un corte más, también con registro previo. Las demás salvedades son las del simulador: no ve lesiones, fichajes ni cambios de entrenador, y supone que la fuerza de cada equipo no cambia en lo que queda de temporada.

## Cómo se simula

La simulación está en `simulador/simular.py`. Cada simulación toma un sorteo distinto de la posterior, simula con él los goles de los partidos pendientes como dos Poisson independientes y arma la tabla final con `simulador/tabla.py`. El mismo modelo de goles decide los partidos de desempate. El del título es un partido en casa del mejor clasificado según la classifica avulsa, y el de la permanencia es a ida y vuelta, con la vuelta en casa del mejor clasificado. Si empatan, los penales se deciden con probabilidad 1/2. Las sanciones de puntos se restan solo si ya se conocían en la fecha de corte.

La validación había usado 4 cadenas de 500 sorteos. La simulación usa 4 cadenas de 2500, para tener 10 000 sorteos y una simulación por sorteo. Es la misma posterior con más precisión de Monte Carlo. La versión de mezcla y la ventana de 1095 días son las de `resultados/validacion/hiperparametros.json` y no se tocaron. `tabla.py` arma una tabla en unos 0,3 milisegundos, así que no hizo falta optimizarlo.

Las pruebas del simulador están en `pruebas/test_simular.py` y usan una posterior inventada para no correr Stan. Comprueban, por ejemplo, que una temporada terminada da probabilidad 1 a lo que pasó, que con partidos pendientes las probabilidades de título suman 1, las de Champions 4 y las de descenso 3, y que el modelo decide los partidos de desempate.

Las corridas se reproducen con estas órdenes, en este orden:

```
python -m simulador.simular posicion_final 2025-26
python -m simulador.simular evolucion 2025-26
python -m simulador.simular retrospectiva
python -m simulador.simular pronostico
```

## Lo que no funcionó o queda débil

- Los hiperparámetros se eligieron y se midieron en la misma temporada, 2024/25, así que esas cifras son optimistas.
- La rejilla del Elo y la de Dixon y Coles se ampliaron una vez después de ver la validación. Aun así, el Elo quedó en el menor k y Dixon y Coles en la mayor ventana, y no se volvieron a ampliar.
- El margen de goles en el Elo y la ventaja de local variable en Dixon y Coles no mejoran a sus modelos base, ni en 2024/25 ni en la prueba.
- En la validación, un ajuste del jerárquico tuvo 125 divergencias y el peor tamaño efectivo en las colas fue de 40 sorteos.
- El jerárquico, que es el modelo principal, queda detrás de Dixon y Coles en la prueba de 2025/26. La diferencia es pequeña, pero su intervalo no incluye el cero.
- El preregistro previsto para la prueba no se hizo como estaba planeado. La prueba la corrió otra sesión, con el sí de Carlos, antes de que llegara la coordinación. Su commit previo, `cd160ff`, solo agrega notas al de los hiperparámetros, `6b90c61`, así que la medición sigue limpia. Su `meta.json` no trae `commit_del_codigo`.
- La versión de mezcla mezcla mal con 2000 sorteos. En la prueba, los ajustes llegaron a un R-hat de 1,041 y a un tamaño efectivo de 63 sorteos. Con 10 000 sorteos los diagnósticos mejoran, aunque siguen apareciendo divergencias sueltas.
- La comparación entre PyMC y Stan necesitó tres corridas y encontró un error en el archivo de Stan de la versión básica. Se hizo con una ventana de 730 días, no con la de 1095 que usa la simulación.
- En la retrospectiva, el simulador sobrestima el descenso en el tramo de 0,1 a 0,2, y su intervalo de puntos cubre 0,877 de los casos en lugar de cerca de 0,9.
- El número de jornada de `resultados/evolucion.csv` cuenta las jornadas cuyo turno empezó antes del corte. Un partido aplazado queda pendiente en la simulación hasta que se juega, pero su jornada ya cuenta. En 2025/26 pasa con cinco partidos aplazados.
- El encargo pedía también simular con Dixon y Coles por bootstrap. No se hizo, porque la coordinación fijó el jerárquico como modelo de la simulación.
