# Rasgos y plan de análisis del sondeo 1

Escrito el 29 de noviembre de 2026, antes de calcular ninguna distancia. Antes de escribirlo solo se miró la cobertura de tipos de evento por temporada, para saber si los tipos existen en todos los años. Existen en todos.

## Muestra

- Partidos del Barcelona en la liga española masculina, 2004/05 a 2020/21, de StatsBomb Open Data.
- Jugadores del Barcelona con al menos 900 minutos en la temporada, en los partidos disponibles.
- Se excluyen los porteros: su posición principal en la temporada es «Goalkeeper». Los rasgos de abajo no describen su juego.

## Rasgos (20)

Frecuencias por 90 minutos. Cuentan intentos, nunca aciertos.

1. `pases_cortos`: pases en juego de menos de 15 yardas.
2. `pases_medios`: pases en juego de 15 a 30 yardas.
3. `pases_largos`: pases en juego de más de 30 yardas.
4. `centros`: pases en juego marcados como centro.
5. `regates`: eventos de regate, completos o no.
6. `remates`: remates, sin penaltis.
7. `conducciones`: conducciones de 5 yardas o más.
8. `presiones`: eventos de presión.
9. `intercepciones`: eventos de intercepción, con cualquier desenlace.
10. `despejes`: eventos de despeje.
11. `duelos_aereos`: duelos aéreos perdidos más acciones marcadas con duelo aéreo ganado. Es el total disputado.
12. `entradas`: duelos de tipo entrada, con cualquier desenlace.
13. `recuperaciones`: eventos de recuperación de balón.

Proporciones.

14. `prop_pases_adelante`: parte de los pases en juego con ángulo a menos de 45° del eje hacia la portería rival.
15. `prop_pases_atras`: parte de los pases en juego con ángulo a más de 135° de ese eje.
16. `prop_pases_altos`: parte de los pases en juego de altura «High Pass».
17. `prop_tercio_defensivo`: parte de los toques con x < 40.
18. `prop_tercio_final`: parte de los toques con x ≥ 80.
19. `prop_banda_izquierda`: parte de los toques con y < 80/3.
20. `prop_carril_central`: parte de los toques con 80/3 ≤ y < 160/3.

«Pase en juego» excluye saques de esquina, tiros libres, saques de banda, saques de centro y saques de puerta. «Toque» es un pase en juego, un regate, un remate o una recepción de balón, con la posición donde ocurre.

Fuera a propósito: goles, xG, asistencias, porcentaje de acierto de pases, regates completados, duelos ganados como proporción.

## Transformación y distancia

- Las 13 frecuencias pasan por raíz cuadrada, que estabiliza la varianza de conteos. Las proporciones quedan como están.
- Cada rasgo se estandariza con la media y la desviación de todos los jugador-temporada de la muestra, con temporada completa. Las mitades usan esa misma media y desviación.
- Distancia entre dos vectores: raíz de la media de las diferencias al cuadrado entre los 20 rasgos estandarizados. Es la distancia euclídea dividida por √20.

## Mitades

Los partidos de un jugador en una temporada se ordenan por fecha, contando solo aquellos en los que jugó. Mitad A: posiciones pares (0, 2, 4…). Mitad B: impares.

## Tres distribuciones

- (a) mismo jugador, temporadas consecutivas, temporada completa.
- (a-mitades) mismo jugador, temporadas consecutivas, mitad contra mitad: media de las cuatro combinaciones. Tiene el mismo tamaño de muestra que (b), y es la comparación justa.
- (b) mismo jugador, misma temporada, mitad A contra mitad B.
- (c) jugadores distintos, misma temporada, temporada completa.

## Modelo

Para el jugador i, la temporada t y el rasgo k:

- observación: y = x + e, con Var(e) = σ²_e (ruido de una temporada completa);
- estado: x(t+1) = x(t) + δ_k + η, con Var(η) = σ²_η (cambio real) y δ_k una deriva común.

Estimación por momentos, con mitades h:

- dentro de la temporada: E[(h_A − h_B)²] = 2σ²_h, con σ²_h el ruido de una mitad;
- entre temporadas: E[(h(t+1) − h(t) − δ)²] = σ²_η + 2σ²_h;
- σ²_η = media de lo segundo menos media de lo primero, usando las mismas temporadas en ambos lados;
- σ²_e = σ²_h / 2.

Todo se suma sobre los 20 rasgos. La cifra central es **R = σ²_η / σ²_e**. Bajo «solo ruido», R = 0. También se informa la fracción del cambio observado entre temporadas completas que es real: σ²_η / (σ²_η + 2σ²_e).

Intervalo: bootstrap sobre jugadores (2000 remuestreos, semilla fija), percentiles 2,5 y 97,5. δ se reestima en cada remuestreo.

## Criterio de descarte

El de `sondeos/README.md`, sin cambios: el sondeo se descarta si el intervalo de R incluye 0.

## Análisis secundarios, declarados de antemano

- Sensibilidad 1: centrar cada rasgo por temporada antes de comparar. Quita lo que se mueve en todo el equipo a la vez.
- Sensibilidad 2: solo pares de temporadas en las que el jugador mantiene su grupo de posición principal.
- Cambio de posición: comparar (a-mitades) entre pares con y sin cambio de grupo de posición principal. Grupos: central, lateral, mediocentro defensivo, interior, mediapunta, extremo, delantero centro. El grupo principal es el de más minutos.
