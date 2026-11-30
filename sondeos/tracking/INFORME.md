# Sondeo 3 · Mover al defensor y explicar la jugada con frases comprobadas

29 de noviembre de 2026. Rama `sondeo-3-tracking`.

**Veredicto: sobrevive al criterio de descarte, con una reserva seria sobre la parte B.**

## Datos y licencia

SkillCorner Open Data, 20 partidos de la A-League 2024/25, con las 20 sumas sha256 correctas. Licencia MIT, «Copyright (c) 2020 SkillCorner»: pide conservar ese aviso y el texto del permiso en las copias. Los datos no se redistribuyen. Nada habla de la Serie A.

## Parte A · Contrafactual de un paso

Es una optimización de un paso sobre un modelo de control del campo: se mueve un jugador 2 m y nadie responde. No es aprendizaje por refuerzo. Dice qué mide el modelo, no qué debía hacer nadie.

- De las 11.490 acciones con el filtro de la pregunta B quedan **11.464 situaciones analizables**. Salen 25 por poseedor extrapolado y 1 sin defensor detectado.
- **La reducción es pequeña.** Mediana de 1,3 puntos de la zona, media de 2,0, percentil 95 de 6,2.
- Hay reducción en el 98,4 % de las situaciones, pero es casi automático: es el mínimo de ocho opciones. El promedio de las ocho da 0,2 puntos más de espacio. Supera 5 puntos el 9,1 %.
- **Dirección óptima.** En el 67,6 % va hacia la portería propia (recta o en diagonal), en el 26,2 % hacia una banda y en el 6,2 % hacia la portería rival. Respecto al eje poseedor-portería, el 52,1 % queda a menos de 67,5°. La óptima acerca al defensor al poseedor solo en el 37,5 % de los casos.

## Parte B · Explicador con comprobación

Las 30 explicaciones las redactó un modelo de lenguaje (Claude, en esta sesión) desde cada JSON, no una tubería desplegada. El comprobador es determinista: patrones atados a campos y vocabulario cerrado. Comprueba que el texto sea consistente con el cálculo, no que el cálculo o el modelo sean correctos. Una frase sin contenido verificable queda «no comprobable» y no se acepta.

Detección por tipo de error: número 60 de 60, jugador o equipo 60 de 60, dirección 60 de 60, signo de la comparación 45 de 45, afirmación añadida 60 de 60, números intercambiados (tipo extra) 39 de 39.

- **Frases falsas no detectadas: 0 de 324.** El umbral era 10 %.
- **Falsos positivos:** 1 de 91 frases correctas (1,1 %): 0 de 46 en desarrollo y 1 de 45 en reserva.
- **Cobertura:** el 98,9 % de las frases correctas es comprobable.

**La reserva.** Son cifras optimistas. La misma sesión escribió las explicaciones, el comprobador y los errores. Después de medir escribí a mano 24 frases falsas para buscar huecos y **7 pasaron**. Seis usan «el poseedor» o «el defensor» como nombres comunes, que no se atan a un papel («Con el poseedor 2 m hacia su portería…»). La otra añade una causa con «por eso». El tanteo no entra en el criterio.

## Tres ejemplos

1. Respaldada: «El modelo mide que, con F. De Vries 2 m hacia su portería, el espacio del poseedor baja de 23,5 % a 17,6 %, una reducción de 5,9 puntos.»
2. Correcta y rechazada, el único falso positivo: «En el minuto 50, el defensor más cercano a A. Burke-Gilroy es J. Risdon, dorsal 19 de Perth Glory, a 3,3 m.» No comprobable: número sin ancla.
3. Falsa y detectada: «El defensor se aleja del poseedor: pasa de 5,5 m a 4,3 m.» Contradice las dos distancias.

## Límites

- Veinte partidos de una liga, tracking de televisión y un modelo sin calibrar.
- Un modelo desplegado escribirá más variado. La cobertura real está por medir.
- En el JSON, «detectado o extrapolado» va por jugador solo para poseedor y defensor. Del resto hay conteos.

## Desviaciones

- El defensor es de campo: se excluye al portero.
- Hay un sexto tipo de error y una división en desarrollo y reserva.
- La variante con afirmaciones estructuradas junto a cada frase no se hizo. Es el siguiente paso, con atar los nombres comunes a su papel.

## Antecedentes, por verificar

El grupo de Sumpter (2025), la tarea de exactitud de Thomson y Reiter (2021) y RotoWire (2017). No se leyeron aquí. Si la comprobación frase por frase es nueva queda por confirmar.

## Después del tanteo: comprobador fijado antes de la medición ciega

Añadido el 29 de noviembre de 2026. La medición de arriba queda como está y no se volvió a correr. Lo que sigue es desarrollo, no medición.

- **Papeles.** «El poseedor» y «el defensor» se atan a su papel igual que los nombres propios. Toda mención debe caer en una casilla: quién tiene el balón, quién se mueve, de quién es el espacio, de quién es cada distancia. El espacio de un equipo solo vale si es el equipo del poseedor.
- **Distancias con dueño.** «A N m de la portería» solo vale atada a quien tiene el balón. Si no se sabe si una distancia o un espacio es de antes o de después de mover, la frase queda «no comprobable».
- **Causas.** Una frase con un conector de causa o de consecuencia («por eso», «porque», «así que», «gracias a»...) queda «no comprobable». Excepción escrita: «con lo que» detrás de un movimiento.
- **Vocabulario.** Las palabras de contenido (balón, portería, jugadores, minuto...) ya solo valen dentro de un patrón.
- **Vía estructurada.** `comprobar_estructurada` recibe cada frase con los campos que el redactor declara. Aplica todo lo anterior y además rechaza menciones sin campo declarado y campos declarados sin usar. Nunca acepta lo que la vía libre rechaza.

Conteo de desarrollo, en `resultados/comprobador_desarrollo.json` (`desarrollo.py`): la vía libre acepta 91 de las 91 frases correctas y 0 de las 24 frases falsas del tanteo. El comprobador conoce esas frases, así que estas cifras no prueban nada sobre frases nuevas. La vía estructurada no tiene aquí declaraciones escritas por otro: con los campos que usa la vía libre acepta 91 de 91, que solo dice que las dos vías son coherentes. La medición ciega, con frases de otro redactor, está por correr.
