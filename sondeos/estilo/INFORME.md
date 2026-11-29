# Sondeo 1 · ¿Cambia el estilo de un jugador con los años?

**Veredicto: sobrevive.** El intervalo de la razón no incluye el valor de «solo ruido».

## Datos y condiciones

StatsBomb Open Data, commit `4b73468`. Son 524 partidos del Barcelona en la liga española, de 2004/05 a 2020/21. De 2015/16 se usaron solo los 38 del Barcelona.

El README pide citar a StatsBomb como fuente y usar su logo al publicar. El `LICENSE.pdf` se leyó completo y es más estricto que lo anotado en `sondeos/README.md`:

- prohíbe redistribuir los datos (1.2.1);
- prohíbe explotar comercialmente los datos **o cualquier análisis derivado** (1.2.2);
- prohíbe publicar material dañino para una persona u organización (1.2.4);
- exige el logo en toda publicación (1.4);
- pide registrarse en su web antes de usar el servicio.

Las figuras citan la fuente pero no llevan el logo: el paquete de medios está fuera de la red del entorno. Queda pendiente. Si mostrar esto a un club cuenta como uso comercial: por confirmar con StatsBomb.

## Muestra

- 223 jugador-temporada con al menos 900 minutos, de 66 jugadores, sin porteros. Temporadas 2005/06 a 2020/21. La de 2004/05 solo trae 7 partidos y no aporta a nadie.
- 153 pares de temporadas consecutivas, de 40 jugadores.
- 20 rasgos fijados en `RASGOS.md` antes de calcular distancias (commit `ee79d94`). Ninguno mide acierto ni resultado.

## Cifras

Distancia: diferencia cuadrática media entre rasgos estandarizados. Medianas, todas entre medias temporadas para igualar el ruido:

| Comparación | Mediana | n |
|---|---|---|
| (b) mismo jugador, misma temporada | 0,45 | 306 |
| (a) mismo jugador, temporadas consecutivas | 0,55 | 153 |
| (c) jugadores distintos, misma posición | 0,95 | 199 |
| (c) jugadores distintos, todos | 1,38 | 1475 |

En el 80 % de los pares, (a) supera a (b) del mismo jugador. Exceso medio: 0,088, IC 95 % [0,070; 0,104].

**Cifra central.** R = varianza de cambio real entre temporadas / varianza de ruido de una temporada completa = **1,51, IC 95 % [1,13; 1,92]**. Solo ruido es R = 0. Bootstrap sobre jugadores, 2000 remuestreos. El 43 % [36 %; 49 %] del cambio observado entre dos temporadas completas es cambio real. El resto es ruido.

Sensibilidades declaradas de antemano:

- Centrando cada rasgo por temporada: R = 1,05 [0,71; 1,39].
- Sin cambio de posición principal (139 pares): R = 1,41 [1,01; 1,82].
- Con cambio de posición principal (14 pares, 7 jugadores): R = 2,74 [1,43; 3,96]. La distancia media no se distingue: diferencia 0,000 [−0,087; 0,151]. Con 14 pares no se puede afirmar que el cambio sea mayor.

Comprobaciones añadidas después de ver el resultado:

- Placebo con partidos alternos de una misma temporada: R = 0,00 [−0,14; 0,13]. El estimador no inventa cambio.
- La varianza de cambio real crece con la separación: 1,82, 3,30, 4,18 y 4,67 a una, dos, tres y cuatro temporadas. Crece menos que la recta de una caminata aleatoria pura.

Por rasgo, el cambio real pesa más en la zona lateral del campo (R de 7,6 y 6,9) y en los pases cortos (5,3). Pesa menos en recuperaciones (0,36) e intercepciones (0,48).

## Límites

- Un solo club. Entrenador, compañeros y rol asignado se confunden con el jugador. El dato no dice nada sobre entrenadores.
- Los rasgos de más peso son de zona. Eso se parece más a un cambio de rol que a un cambio de estilo.
- Los grupos de posición no distinguen izquierda de derecha.
- Las temporadas antiguas traen pocos partidos, elegidos por StatsBomb.
- El intervalo percentil cubrió entre 90 % y 93 % en simulación, algo menos que el nominal.
- Entran los jugadores que siguieron en el club: es una muestra de supervivientes.

## Desviaciones

- Se excluyen porteros (decidido antes de los resultados).
- Las frecuencias pasan por raíz cuadrada.
- Corrección de muestra pequeña por estimar la deriva, añadida tras la primera corrida. Movió R de 1,49 a 1,51.
- Placebo y desfases no estaban en el plan.

## Para ser proyecto

Varios clubes y ligas, para separar jugador de contexto con jugadores que cambian de equipo. Modelo jerárquico bayesiano por rasgo, con deriva por edad y ruido según minutos. Permiso de StatsBomb o datos con licencia que admita mostrarlo a un club.
