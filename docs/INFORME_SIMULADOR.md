# Informe del simulador de la Serie A

Fecha: 29 de noviembre de 2026. Este informe cubre los pasos 4, 5 y 6 del encargo: la prueba en 2025/26, la comparación entre PyMC y Stan, la evolución de las probabilidades por jornada, la comprobación retrospectiva y el pronóstico registrado de 2026/27. Cada cifra sale de un archivo de `resultados/`, que se cita al lado.

## Resumen

El simulador estima la probabilidad de título, de Champions y de descenso de cada equipo con el modelo jerárquico de Baio y Blangiardo (2010), en su versión de mezcla y ajustado con Stan. En la prueba de 2025/26, medida una sola vez, el jerárquico le gana con claridad a las frecuencias históricas, pero no a Dixon y Coles. Su puntaje de probabilidad ordenada es 0,2031 frente a 0,2003, y el intervalo de esa diferencia queda justo por encima de cero. En la comprobación retrospectiva de once temporadas, hecha desde la jornada 13, el simulador mejora a un pronóstico constante en los tres eventos, y el favorito al título fue campeón en 7 de las 11. El pronóstico de 2026/27 quedó registrado antes de correrse, con el commit de preregistro `6562028`. Usa los 50 partidos que trae la fuente, hasta el 20 de septiembre de 2026, así que no ve los dos meses jugados después.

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

La comparación pasó a la tercera corrida, y las dos anteriores enseñaron algo.

1. Con 2000 sorteos por cadena no pasó. La peor diferencia fue de 0,153 desviaciones estándar, en un extremo de intervalo (`comparacion_meta_2000.json`). El error de Monte Carlo de un percentil 2,5 explica diferencias de ese tamaño.
2. Con 8000 sorteos por cadena tampoco pasó, por poco: 0,101 (`comparacion_meta_8000_sin_corregir.json`). Pero las medias de la versión básica seguían separadas unas 0,05 desviaciones estándar, igual que con 2000 sorteos, y eso no es ruido. La causa era un error en el archivo de Stan de la versión básica: la previa sobre el vector de suma cero tenía un factor σ de más. Se corrigió.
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

El simulador mejora a la referencia en los tres eventos. La mejora es mayor en la Champions y menor en el descenso, que es el evento más difícil de anticipar en la jornada 13.

**Aciertos del favorito.** El equipo con mayor probabilidad de título en la jornada 13 fue campeón en 7 de las 11 temporadas. De los 44 equipos que terminaron entre los cuatro primeros, 34 estaban entre los cuatro más probables de su temporada. De los 33 descendidos, 21 estaban entre los tres más probables.

**Curva de calibración.** Con 220 pares por evento y la mayoría de las probabilidades cerca de cero, la mayoría de los tramos tienen menos de diez casos y la curva solo se puede leer en grueso. En los tramos con más casos coincide bien: los 192 equipos con probabilidad de título menor que 0,1 tenían en promedio 0,006, y ninguno fue campeón; los 150 equipos con menos de 0,1 de Champions tenían en promedio 0,007, y el 1,3 % entró. El desvío más claro está en el descenso entre 0,1 y 0,2: el simulador daba en promedio 0,139 y descendió el 4,5 % de esos 22 equipos. En el otro sentido, tres descensos llegaron con probabilidades bajas en la jornada 13: el Sassuolo con 0,049 y el Frosinone con 0,062 en 2023/24, y el Empoli con 0,080 en 2024/25.

**Intervalo de puntos.** Los puntos finales reales cayeron entre los percentiles 5 y 95 de la simulación en 193 de los 220 casos, una fracción de 0,877 (`cobertura_puntos_retrospectiva.csv`). Un intervalo bien calibrado del 90 % daría cerca de 0,9. Los 27 casos de fuera se reparten entre 14 por debajo y 13 por encima, así que el intervalo es apenas estrecho y no está corrido hacia ningún lado.

**Salvedades.**

- El evento «Champions» es terminar entre los cuatro primeros en todas las temporadas. El número real de plazas de la Serie A cambió en el periodo y está por confirmar para cada temporada.
- En 2014/15 la ventana de 1095 días solo encuentra partidos desde 2013/14, porque los datos empiezan ahí.
- Las sanciones se restan solo si ya se conocían en el corte. La del Chievo en 2018/19 sí entra. Las del Parma en 2014/15 y la de la Juventus en 2022/23 se impusieron después de la jornada 13, así que el pronóstico no las ve y la tabla real sí.
- Los 11 ajustes tienen R-hat máximo de 1,0024 o menos. El de 2014/15 tuvo una divergencia y el de 2016/17 tuvo cuatro (`diagnosticos_retrospectiva.csv`).

## Pronóstico registrado de 2026/27

El pronóstico de la temporada en curso se registró una sola vez. El código quedó fijo en el commit de preregistro `65620288e32f3a7924741da736f8dddda7e310ee`, y la corrida y sus resultados entraron en el commit siguiente, `f00a012`. `resultados/meta.json` guarda el commit del código, el de los datos (`48954d1` de openfootball/italy), la semilla, el número de simulaciones y los diagnósticos del ajuste. `python -m simulador.simular pronostico` se niega a correr otra vez si ese archivo ya existe.

**La salvedad principal.** La fuente trae 50 partidos jugados de 2026/27, cinco jornadas completas, hasta el 20 de septiembre de 2026. Hoy es 29 de noviembre, así que faltan en la fuente unos dos meses de partidos. El pronóstico responde a lo que se podía esperar el 20 de septiembre, y así debe leerse. Se evalúa cuando se conozcan los resultados.

El simulador se ajustó con los partidos de los 1095 días anteriores al corte y simuló 10 000 veces los 330 partidos pendientes (`resultados/probabilidades.csv`).

- El Inter tiene 0,759 de probabilidad de título y 0,981 de terminar entre los cuatro primeros. Lleva 13 puntos, los mismos que la Roma y la Lazio, pero el modelo pesa las tres temporadas de la ventana y no solo las cinco jornadas. Su mediana de puntos finales es 84, con un intervalo del 5 al 95 % de 71 a 95.
- Le sigue la Roma, con 0,098 de título y 0,706 de Champions. Ningún otro equipo pasa de 0,04 de título.
- El Venezia, sin puntos, tiene 0,735 de probabilidad de descenso. Le siguen el Monza con 0,571 y el Lecce con 0,535.

La probabilidad de cada puesto está en `resultados/puestos.csv`, y la de las jornadas 0 a 5 en `resultados/evolucion.csv`. Antes de la primera jornada el Inter tenía 0,740 de título, de modo que las cinco jornadas casi no movieron esa cifra. El ajuste del pronóstico no tuvo divergencias y su R-hat máximo fue 1,0037. El ajuste previo a la jornada 5 tuvo 10 divergencias (`resultados/simulacion/diagnosticos_2026-27.csv`).

`p_champions` es la probabilidad de terminar entre los cuatro primeros. Un quinto puesto de Champions es posible y está por confirmar, según `docs/REGLAS.md`. Los partidos de desempate por el título y la permanencia se simulan siempre, porque el simulador no sabe qué equipos jugarán una final europea.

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

- El jerárquico, que es el modelo principal, queda detrás de Dixon y Coles en la prueba de 2025/26. La diferencia es pequeña, pero su intervalo no incluye el cero.
- El preregistro previsto para la prueba no se hizo como estaba planeado. La prueba la corrió otra sesión, con el sí de Carlos, antes de que llegara la coordinación. Su commit previo, `cd160ff`, solo agrega notas al de los hiperparámetros, `6b90c61`, así que la medición sigue limpia. Su `meta.json` no trae `commit_del_codigo`.
- La versión de mezcla mezcla mal con 2000 sorteos. En la prueba, los ajustes llegaron a un R-hat de 1,041 y a un tamaño efectivo de 63 sorteos. Con 10 000 sorteos los diagnósticos mejoran, aunque siguen apareciendo divergencias sueltas.
- La comparación entre PyMC y Stan necesitó tres corridas y encontró un error en el archivo de Stan de la versión básica. Se hizo con una ventana de 730 días, no con la de 1095 que usa la simulación.
- En la retrospectiva, el simulador sobrestima el descenso en el tramo de 0,1 a 0,2, y su intervalo de puntos cubre 0,877 de los casos en lugar de cerca de 0,9.
- El número de jornada de `resultados/evolucion.csv` cuenta las jornadas cuyo turno empezó antes del corte. Un partido aplazado queda pendiente en la simulación hasta que se juega, pero su jornada ya cuenta. En 2025/26 pasa con cinco partidos aplazados.
- El encargo pedía también simular con Dixon y Coles por bootstrap. No se hizo, porque la coordinación fijó el jerárquico como modelo de la simulación.
