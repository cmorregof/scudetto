# Pregunta B · El espacio que le quitan al poseedor

29 de noviembre de 2026. Carril 3, rama `carril-3-tracking`. Pendiente de revisión de Carlos.

Datos: SkillCorner Open Data, con licencia MIT y crédito a SkillCorner y a PySport, que lo publicaron juntos. Son 20 partidos de la A-League australiana 2024/25. Nada de lo que sigue habla de la Serie A. Cada cifra sale de un archivo de `resultados/tracking/`, nombrado entre corchetes. La pasada sobre los cuadros es `python -m tracking.espacio medir` y el análisis es `python -m tracking.espacio analizar`.

## La pregunta y la medida

La pregunta es cuánto espacio le quita la defensa al poseedor y si ese espacio se asocia con lo que le pasa después a la posesión. La pregunta A restringió el análisis a lo local. Por eso la medida es el control del campo del equipo con el balón en la zona de avance del poseedor, que es el semicírculo de 20 m delante de él, hacia donde ataca su equipo. El control se calcula con el modelo de Spearman (`tracking/control.py`) y vale entre 0 y 1. Un valor de 0,4 quiere decir que el equipo con el balón controlaría, en promedio, el 40 % de esa zona.

La unidad es la acción defensiva sobre el poseedor (`on_ball_engagement`), con 17.438 acciones medibles de 17.445. Según la especificación de SkillCorner, es una acción de un jugador del equipo sin balón que influye en la acción del poseedor, sea presionándolo o conteniéndolo. La detecta un modelo de aprendizaje automático entrenado con anotaciones de expertos.

Cada resultado se repite en dos muestras. La primera tiene todas las acciones. La segunda solo tiene las acciones en que todos los jugadores con más de 5 % del control de la zona están detectados. Así se ve si el resultado depende de posiciones extrapoladas.

## Las definiciones de SkillCorner que se usan

Las definiciones se leyeron el 29 de noviembre de 2026 en la especificación «Dynamic Events CSV Specifications», fechada el 16 de febrero de 2025. Esa especificación está enlazada desde el README de https://github.com/SkillCorner/opendata, y su enlace directo es https://26560301.fs1.hubspotusercontent-eu1.net/hubfs/26560301/Guides/Dynamic%20Events/20250216%20-%20Dynamic%20Events%20CSV%20Specifications.pdf.

- **Recuperación.** La acción termina con `end_type` igual a `direct_regain` o `indirect_regain`. La especificación da la lista de valores, pero no explica la diferencia entre directa e indirecta, que queda por confirmar. Aquí se cuentan juntas.
- **Hacia atrás.** Es `force_backward`, que vale verdadero si el poseedor tuvo que jugar un pase hacia atrás por la acción defensiva. Para eso el modelo de progresión de SkillCorner debe subir al menos 30 puntos porcentuales la probabilidad de que el poseedor retroceda cerca del fin de su posesión. Además, el defensor debe estar muy cerca o del lado de su arco.
- **Remate en 10 s.** Es `lead_to_shot`, que vale verdadero si hay un remate en los 10 s siguientes al fin de la acción.

Las marcas `stop_possession_danger` y `reduce_possession_danger` no se usan como resultado principal. Son raras, con 226 y 589 casos. Además, su definición exige que el defensor esté cerca del poseedor o del lado de su arco al final de la posesión, y eso las ata por construcción a la misma geometría que mide el control.

## Lo que se encontró

**Las posesiones que reciben una acción defensiva empiezan con menos espacio.** De las 18.651 posesiones individuales con control medible, el 69,2 % tiene al menos una acción defensiva asociada. En el primer cuadro de la posesión, el control medio en la zona de avance es 0,407 cuando hay acción defensiva y 0,518 cuando no la hay. Con controles por zona, carril, fase de juego y marcador, la diferencia es de −0,086, con un intervalo del 95 % de −0,093 a −0,079 [`espacio_resumen.json`, `b1_posesiones_todas`]. Con solo los jugadores relevantes detectados, la diferencia es −0,081, de −0,088 a −0,075 [`b1_posesiones_relevantes_detectados`]. Este resultado no dice si la defensa quitó ese espacio o si eligió presionar donde ya había poco. Además, el 59,3 % de las acciones empieza en el mismo cuadro de la recepción o antes, así que el primer cuadro de la posesión ya incluye buena parte de la presión [`espacio_resumen.json`, `fraccion_acciones_que_empiezan_en_la_recepcion_o_antes`].

**Durante la acción, el poseedor casi no pierde control.** Entre el primer y el último cuadro en que coinciden la acción y la posesión, el control medio pasa de 0,392 a 0,394. El cambio medio es +0,003, con un intervalo de +0,002 a +0,004. Con solo los jugadores relevantes detectados, es +0,001, de +0,000 a +0,003 [`b2_durante_la_accion`]. Por tipo de acción, solo la presión en repliegue (`recovery_press`) baja el control, en −0,004, con un intervalo de −0,007 a −0,001. Es también el tipo de acción que empieza con menos espacio para el poseedor, con un control medio de 0,352. Así que el espacio se pierde antes de la acción, o la acción ocurre donde ya no lo había, y no durante ella.

**Más espacio al inicio se asocia con menos recuperaciones y menos juego hacia atrás, y no con más remates.** El cuartil bajo de control al inicio de la acción es 0,313 y el alto es 0,470. Pasar del uno al otro, con controles por zona, carril, fase, marcador y tipo de acción, se asocia con estos cambios en la probabilidad [`espacio_efectos.csv`, `figuras/espacio_efectos.png`].

| Resultado | Tasa | Cambio, todas las acciones | Cambio, jugadores relevantes detectados |
|---|---|---|---|
| Recupera el equipo que defiende | 18,5 % | −2,3 puntos (−3,0 a −1,6) | −2,5 puntos (−3,6 a −1,1) |
| El poseedor juega hacia atrás | 5,9 % | −1,8 puntos (−2,4 a −1,3) | −2,4 puntos (−3,1 a −1,8) |
| Remate en los 10 s siguientes | 10,2 % | +0,3 puntos (−0,5 a +1,0) | +0,4 puntos (−0,6 a +1,5) |

Los intervalos son del 95 %, por bootstrap con 1.000 remuestreos de los 20 partidos. La unidad del remuestreo es el partido, porque las acciones de un mismo partido no son independientes.

Los efectos son pequeños frente a las tasas. Una recuperación de 18,5 % baja unos dos puntos y medio entre el cuartil bajo y el alto. Por quintos de control y sin controles, la recuperación va de 21,7 % en el quinto con menos espacio a 16,0 % en el de más espacio, y el juego hacia atrás va de 7,9 % en el segundo quinto a 3,1 % en el quinto [`espacio_tasas_por_quinto.csv`, `figuras/espacio_tasas_por_quinto.png`].

El remate muestra por qué hacen falta los controles. Sin ellos, el remate baja de 13,0 % a 7,2 % del quinto con menos espacio al de más espacio, y el modelo sin controles da −3,1 puntos. Con solo la zona y el carril, el cambio pasa a +0,2 puntos [`espacio_resumen.json`, claves `remate_10s_efecto_*`]. La diferencia cruda viene de la zona. En el tercio defensivo del equipo que defiende, el poseedor tiene menos espacio (control medio de 0,353 frente a 0,464 en el tercio de ataque) y los remates son mucho más frecuentes (24,0 % frente a 0,9 %).

## Cuánto depende de posiciones extrapoladas

En el cuadro de inicio de las acciones, los jugadores extrapolados aportan en promedio el 9,1 % del control de la zona, con una mediana de 1,2 % [`b3_muestra_todas`]. En la muestra de jugadores relevantes detectados, que tiene 11.490 acciones, aportan el 1,0 % en promedio, con una mediana de 0,05 % [`b3_muestra_relevantes_detectados`]. Las dos muestras dan los mismos signos y efectos parecidos, con intervalos que se solapan. Con estos datos, los resultados de la B no cambian al quitar las acciones con jugadores relevantes extrapolados.

## Lo que esto no permite afirmar

- **Causalidad.** Es una asociación. Los defensores presionan más cuando la jugada ya les favorece, y el poseedor con poco espacio puede ser el que eligió recibir en una zona cerrada. Ningún resultado dice que quitar espacio cause la recuperación.
- **Independencia entre medida y resultado.** El control del campo y las marcas de SkillCorner salen del mismo tracking. Por ejemplo, `force_backward` exige que el defensor esté muy cerca o del lado de su arco, que es parte de lo que el control mide. Parte de la asociación puede venir de esa construcción compartida.
- **El modelo de control.** Usa los parámetros por omisión de LaurieOnTracking, que no se calibraron para esta liga. Un cambio en la velocidad máxima o en el tiempo de reacción mueve el nivel del control. El efecto de ese cambio sobre las comparaciones está por confirmar.
- **Jugadores.** No hay ninguna clasificación de jugadores. Con 20 partidos no hay muestra para eso.
- **Otras ligas.** Es la liga australiana. Nada de aquí habla de la Serie A.

## Decisiones de método

- La zona de avance es un semicírculo de 20 m, el mismo de la pregunta A.
- La zona y el carril de cada acción defensiva son los de SkillCorner. Para estas acciones, el tercio defensivo es el del arco del equipo que defiende. La especificación no lo dice para este tipo de evento. Se deduce de que ahí se concentran los remates.
- El cuadro de inicio es el primero en que la acción y la posesión coinciden: el mayor entre `frame_start` de la acción y `frame_start` de la posesión. El de fin es el menor entre los dos `frame_end`.
- Las fases de SkillCorner del equipo sin balón se agrupan en bloque bajo, medio y alto, caótica y otras, para que el modelo sea estable.
- Los modelos son una regresión logística para cada resultado y mínimos cuadrados para la comparación de posesiones. El efecto se resume como la diferencia media de probabilidad predicha entre el cuartil bajo y el alto de control, promediada sobre las acciones observadas.
- La semilla es 20261129.

## Por confirmar

- La diferencia entre recuperación directa e indirecta, y entre interrupción directa e indirecta.
- El sentido de la zona de SkillCorner en las acciones defensivas, que aquí se dedujo de los datos.
- La sensibilidad de los resultados a los parámetros del modelo de control.
