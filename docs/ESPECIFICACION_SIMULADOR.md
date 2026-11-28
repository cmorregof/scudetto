# Simulador de la Serie A · Especificación

Aprobada por Carlos el 28 de noviembre de 2026, con las decisiones que aparecen al final.

## Pregunta

Dado lo jugado hasta hoy, qué probabilidad tiene cada equipo de ganar el Scudetto, de entrar a la Champions y de descender, y qué tan ancha es la incertidumbre de esas cifras.

## Datos

**Fuente histórica.** `openfootball/italy` en GitHub, con licencia CC0 1.0. Comprobado el 28 de noviembre de 2026: trae carpetas de la Serie A desde 2013/14 hasta 2026/27, con fecha, local, visitante y marcador de cada partido.

**Dos límites comprobados.**

- La última actualización del repositorio es del 21 de septiembre de 2026. La temporada 2026/27 trae unos 50 partidos con resultado. Faltan dos meses de la temporada en curso.
- El formato del archivo cambia entre temporadas. Un conteo rápido dio entre 346 y 380 partidos por temporada. No se sabe todavía si faltan partidos o si el conteo falló por el formato. El primer paso del código es un lector con pruebas que reporte 380 partidos por temporada o diga cuáles faltan.

**Temporada en curso.** Por decidir. Las opciones son esperar a que openfootball se actualice, completar con Sportmonks si dan permiso, o usar football-data.co.uk, cuyas condiciones están sin leer.

## Modelos

Sea $y_{g1}, y_{g2}$ el número de goles del local y del visitante en el partido $g$.

**Modelo A. Dixon y Coles (1997).** Poisson con ataque y defensa por equipo, ventaja de local, corrección para marcadores bajos y ponderación que da más peso a los partidos recientes. Se ajusta por máxima verosimilitud.

**Modelo B. Baio y Blangiardo (2010).** Jerárquico bayesiano:

$$y_{gj} \mid \theta_{gj} \sim \text{Poisson}(\theta_{gj})$$

$$\log \theta_{g1} = \text{home} + att_{h(g)} + def_{a(g)}, \qquad \log \theta_{g2} = att_{a(g)} + def_{h(g)}$$

Los efectos de ataque y defensa tienen distribuciones previas comunes con restricción de suma cero. El artículo propone además una versión de mezcla para corregir el exceso de contracción hacia la media. Se ajusta con muestreo MCMC.

**Referencias ingenuas.** Un modelo que asigna a cada partido las frecuencias históricas de victoria local, empate y victoria visitante. Un Elo simple. Sin ellas no se sabe si los modelos A y B aportan algo.

## Validación

- **Partición temporal.** Selección con temporadas pasadas y prueba en una temporada completa reservada, medida una sola vez. Propuesta: seleccionar con 2013/14 a 2023/24, validar en 2024/25 y probar en 2025/26.
- **Predicción hacia adelante.** En cada jornada el modelo se ajusta solo con lo ocurrido antes.
- **Métricas.** Puntaje de probabilidad ordenada (RPS) y log-verosimilitud del resultado, que premian probabilidades bien calibradas. Curva de calibración.
- **Comparación.** Diferencia de RPS frente a las referencias, con intervalo por bootstrap sobre jornadas.

## Simulación

Se toman muestras de los parámetros, se simulan los partidos pendientes y se arma la tabla final con las reglas de desempate de la Serie A, que hay que verificar en el reglamento vigente. Con el modelo B, cada simulación usa una muestra distinta de la distribución posterior, así que la incertidumbre de los parámetros llega hasta la probabilidad de título. Con el modelo A hace falta bootstrap para lograr lo mismo.

Se reporta, por equipo, la probabilidad de cada puesto y un intervalo de puntos finales.

**Comprobación retrospectiva.** Se corre el simulador en la jornada 13 de temporadas pasadas y se compara lo pronosticado con lo que ocurrió. Si el modelo dice 70 %, debe acertar cerca de 7 de cada 10 veces.

## Entregables

1. Paquete `simulador/` con lector de datos, modelos, validación y simulación, con pruebas.
2. Cuaderno reproducible con las cifras y las gráficas en la paleta del curso.
3. Aplicación desplegada. Propuesta: Streamlit. Una pantalla con la tabla de probabilidades y una sección de método.
4. Capítulo 1 de la guía, como post.

## Lo que el modelo no ve

Lesiones, fichajes de enero, cambios de entrenador y calendario europeo. La fuerza de cada equipo se supone estable dentro de la temporada, salvo por la ponderación temporal del modelo A. Esas salvedades van escritas en la aplicación.

## Decisiones de Carlos (28 de noviembre de 2026)

1. Fuente. «Usemos Open Football hasta donde tienen todo». El simulador trabaja con lo que la fuente trae. Hoy son 50 partidos de 2026/27.
2. Prueba. La medición final se hace en 2025/26, «pero también en la actual». La temporada en curso no puede ser una prueba cerrada porque no ha terminado. Se trata como pronóstico registrado: se guarda con commit y fecha, y se evalúa cuando se conozcan los resultados.
3. Despliegue. En Streamlit, con un encargo para Claude Code en `docs/ENCARGO_CLAUDE_CODE.md`.
4. Modelo bayesiano. Se ajusta con PyMC y con Stan. Los dos deben dar resultados compatibles, y esa comparación se reporta.

## Lo comprobado con el lector

- De 2013/14 a 2025/26 hay 380 partidos por temporada, 20 equipos y todos los cruces de local y visitante. El conteo de 346 a 380 de la primera revisión fue un error de ese conteo, no de la fuente.
- Los nombres de los clubes cambian entre temporadas. El lector los unifica en 38 clubes.
- Dos partidos tienen resultado de despacho. Cuentan para la tabla y se excluyen del ajuste de goles.
- Las condiciones de football-data.co.uk no se pudieron leer. El sitio dio un error de certificado en el navegador el 28 de noviembre de 2026.

## Por verificar antes de simular

Las reglas de desempate vigentes de la Serie A y las sanciones de puntos de cada temporada, que no están en la fuente.
