# Pregunta C · La presión que tapa pases

29 de noviembre de 2026. Sesión de cierre. Pendiente de revisión de Carlos.

Datos: SkillCorner Open Data, con licencia MIT y crédito a SkillCorner y a PySport, que lo publicaron juntos. Son 20 partidos de la A-League australiana 2024/25. Nada de lo que sigue habla de la Serie A. Cada cifra sale de un archivo de `resultados/tracking/`, nombrado entre corchetes. La pasada sobre los cuadros es `python -m tracking.presion medir` y el análisis es `python -m tracking.presion analizar`. El cuaderno `cuadernos/04_tracking_c_presion.ipynb` lo reproduce.

## Respuesta corta

La pregunta es respondible solo en parte. Con el control del campo se puede medir si los compañeros cercanos al poseedor están libres o marcados, y eso se midió. No se puede medir si la presión les cierra la línea de pase, porque el modelo de control no mira las líneas, como se explica abajo.

En lo que sí se puede medir, la presión cercana casi no tapa opciones. Cuando el defensor más cercano está a 2,3 m del poseedor en vez de a 6,0 m, la fracción de compañeros cercanos que están libres baja 1,3 puntos sobre una media de 57,7 %. En cambio, el poseedor presionado tiene más compañeros cerca y, por eso, más opciones libres en número. Durante la acción, el número de opciones no baja. Todo es asociación y no efecto causal.

## La medida

**Opción de pase.** Una opción es un compañero de campo del poseedor, sin contar al portero, a menos de 20 m de él. La pregunta A mostró que a esa distancia el receptor está detectado en el 89,2 % de los casos, y que más lejos la detección cae rápido. La medida principal cuenta solo compañeros detectados. Así lo decidió la coordinación del 29 de noviembre, anotado en `docs/PENDIENTES.md`.

**Opción abierta.** Una opción está abierta si el equipo con el balón controla el punto donde está el compañero con 0,7 o más, según el modelo de Spearman de `tracking/control.py`. El modelo cuenta el vuelo del balón desde su posición. El poseedor no entra al cálculo, porque no puede recibir su propio pase.

**Por qué 0,7.** El compañero ya está en su punto. Por eso, con los dos quietos, el modelo le da 0,5 solo si un defensor está encima de él, 0,59 con el defensor a 1 m, 0,69 a 2 m y 0,92 a 5 m. Con un umbral de 0,5 casi ninguna opción quedaría cerrada. Con 0,7, un compañero quieto queda cerrado si tiene un defensor a unos 2 m. El umbral se fijó con ese caso de respuesta conocida antes de medir, y las pruebas de `pruebas/test_tracking_presion.py` lo comprueban. Los umbrales de 0,5 y 0,9, y el control medio en los puntos de los compañeros, que no usa umbral, quedan como sensibilidad.

**Presión.** La unidad es la acción defensiva sobre el poseedor (`on_ball_engagement`), igual que en la B, con 17.441 acciones medibles de 17.445. La intensidad de la presión es la distancia del defensor de campo más cercano al poseedor. Ese defensor está detectado en el 98,1 % de las acciones [`presion_resumen.json`, `c3_muestra_todas`].

**Comprobación con SkillCorner.** Las `passing_option` de SkillCorner salen de un modelo del proveedor (`passing_option_score` mayor que 0,6). Medirlas mediría en parte ese modelo, así que se usan solo como sensibilidad: se cuentan las de la misma posesión a menos de 20 m que están activas en cada cuadro.

## Lo que se encontró

Los intervalos son del 95 %, por bootstrap con 1.000 remuestreos de los 20 partidos, con la semilla 20261129. Los controles son la zona, el carril, la fase del equipo sin balón y el marcador, y en las acciones también el tipo de acción de SkillCorner.

**C1. Al empezar la posesión, el presionado tiene más compañeros cerca y un poco menos libres.** Sin controles, las posesiones con acción defensiva tienen 1,98 opciones abiertas y las que no la tienen, 2,03. Con controles, las presionadas tienen 0,18 opciones abiertas más (0,14 a 0,23), porque tienen 0,35 compañeros detectados más cerca (0,29 a 0,40). El control medio en esos compañeros es 0,021 menor (−0,025 a −0,017) [`c1_posesiones_todas`]. Las opciones de SkillCorner van en el mismo sentido que el número de compañeros, con 0,42 más (0,39 a 0,46).

**C2. Durante la acción, las opciones no bajan.** Entre el primer y el último cuadro en que coinciden la acción y la posesión, el defensor más cercano pasa de 4,33 m a 2,77 m del poseedor. En ese tiempo las opciones abiertas suben de 2,11 a 2,20, un cambio de +0,09 (+0,07 a +0,11). Los compañeros cercanos suben lo mismo, +0,09 (+0,07 a +0,11). Con 0,5 y con 0,9 el cambio también es positivo, de +0,07 y +0,11 [`c2_durante_la_accion_todas`]. Por tipo de acción, la presión en repliegue (`recovery_press`) da −0,006 (−0,042 a +0,028) y la contrapresión +0,03 (−0,03 a +0,10). Los otros tres tipos suben entre +0,09 y +0,15 [`c2_por_subtipo`].

**C2b, análisis añadido. Frente a las posesiones sin acción defensiva, no hay diferencia con nuestra medida.** Las opciones cambian solas mientras el poseedor conduce. Por eso se comparó el cambio del primer al último cuadro de cada posesión, con y sin acción, con controles por duración, zona, carril, fase y marcador. La diferencia es +0,03 opciones (−0,001 a +0,06) [`c2b_posesiones_todas`]. Este análisis se agregó después de fijar C1, C2 y C3. La idea viene de un plan de la sesión «Encargo Claude Code» (commit `3ee03aa`, retirado en `307319d`), que no llegó a medirse. Con las opciones de SkillCorner la diferencia es −0,05 (−0,07 a −0,03), así que la medida del proveedor sí ve una pérdida pequeña. Las dos medidas dan signos distintos, y se reporta así.

**C3. Con presión más cercana, más compañeros cerca y una fracción libre un poco menor.** El cuartil bajo de distancia es 2,32 m y el alto, 6,04 m [`c3_cuartiles_distancia_m`]. Pasar del uno al otro, con controles, se asocia con estos cambios [`presion_efectos.csv`, `figuras/presion_efectos.png`].

| Medida, al inicio de la acción | Media | Defensor a 6,0 m en vez de a 2,3 m, todas | Jugadores relevantes detectados |
|---|---|---|---|
| Opciones abiertas (0,7) | 2,11 | −0,48 (−0,52 a −0,43) | −0,55 (−0,59 a −0,49) |
| Compañeros detectados a menos de 20 m | 3,60 | −0,86 (−0,92 a −0,79) | −0,96 (−1,03 a −0,88) |
| Fracción de compañeros cercanos abiertos | 0,577 | +0,013 (+0,005 a +0,020) | +0,017 (+0,011 a +0,024) |
| Control medio en los compañeros cercanos | 0,727 | +0,011 (+0,006 a +0,015) | +0,013 (+0,008 a +0,017) |
| Opciones de SkillCorner | 1,42 | −0,27 (−0,30 a −0,23) | −0,30 (−0,33 a −0,26) |

Con los umbrales de 0,5 y 0,9, el cambio en opciones abiertas es −0,73 (−0,78 a −0,67) y −0,15 (−0,17 a −0,12). Por quintos de distancia y sin controles, las opciones abiertas van de 2,41 con el defensor a 1,3 m a 1,55 con el defensor a 8,2 m. La fracción de compañeros abiertos se queda entre 56,2 % y 56,7 % en los cuatro primeros quintos y sube a 62,5 % en el quinto más lejano [`presion_por_quinto.csv`, `figuras/presion_por_quinto.png`].

Una lectura posible es que la presión cercana aparece donde el juego está apretado, con más compañeros cerca del poseedor. A cada compañero, la presión cercana le quita poco, con una fracción libre 1,3 puntos menor y un control 0,011 menor. Las opciones de SkillCorner van en el mismo sentido que el número de compañeros. No permiten calcular la fracción, porque no dicen cuántos compañeros había cerca.

## Cuánto depende de posiciones extrapoladas

Las opciones ya exigen al compañero detectado, pero los rivales que disputan su punto pueden estar extrapolados. En el cuadro de inicio de las acciones, los jugadores extrapolados aportan en promedio el 10,6 % del control en los puntos de las opciones, con una mediana de 0,2 % [`c3_muestra_todas`]. La muestra de jugadores relevantes detectados exige que estén detectados todos los compañeros a menos de 20 m y todos los jugadores con más de 5 % del control en esos puntos. Tiene 10.982 acciones, y en ella los extrapolados aportan el 0,4 % en promedio, con una mediana de 0 [`c3_muestra_relevantes_detectados`]. En las posesiones, las cifras son 10,4 % y 0,3 % de media [`c1_posesiones_todas`, `c1_posesiones_relevantes_detectados`].

Las dos muestras dan los mismos signos en C1, C2 y C3, con intervalos que se solapan. En C2b las dos muestras quedan cerca de cero: +0,03 (−0,001 a +0,06) con todas y −0,01 (−0,04 a +0,02) con relevantes detectados [`c2b_posesiones_relevantes_detectados`]. Los resultados de la C no dependen de las posiciones extrapoladas.

## Por qué no se puede medir la línea de pase

Tapar un pase suele ser cerrar la línea entre el poseedor y el compañero, no marcar al compañero. El modelo de Spearman calcula el control en un punto y no en una trayectoria. Además, con sus parámetros por omisión, ningún jugador llega a un punto antes del tiempo de reacción de 0,7 s, y en ese tiempo el balón, a 15 m/s, recorre 10,5 m (`tracking/control.py`). Para un pase corto, el modelo no le da a un defensor en la línea ninguna opción de cortarlo. Medir líneas de pase pediría un modelo de intercepción calibrado, que este proyecto no tiene. Por eso la C responde por la marca sobre los compañeros y no por las líneas cerradas.

## Lo que esto no permite afirmar

- **Causalidad.** Es una asociación. Los defensores eligen cuándo acercarse, y el poseedor elige dónde recibir. Que la presión cercana aparezca con más compañeros cerca no dice que la presión los atraiga.
- **Construcción compartida.** La distancia del defensor y el control en los compañeros salen del mismo cuadro y del mismo modelo.
- **El modelo de control.** Usa los parámetros por omisión de LaurieOnTracking, sin calibrar para esta liga, igual que la B.
- **Jugadores.** No hay ninguna clasificación de jugadores. Con 20 partidos no hay muestra para eso.
- **Otras ligas.** Es la liga australiana. Nada de aquí habla de la Serie A.

## Decisiones de método

- El radio de 20 m, el umbral de 0,7, los umbrales de sensibilidad de 0,5 y 0,9 y el umbral de 5 % para los jugadores relevantes se fijaron antes de medir. El umbral de 0,5 que se probó primero se cambió a 0,7 por el caso de respuesta conocida, también antes de mirar resultados.
- Una primera pasada contaba al poseedor entre los atacantes que controlan el punto del compañero. Se corrigió antes de correr ningún modelo, aunque después de ver las medias descriptivas de esa pasada, y la pasada se repitió entera.
- Los porteros no cuentan como opción. Están detectados en el 17,6 % de sus posiciones, según la pregunta A.
- El cuadro de inicio y el de fin de cada acción son los de la B: el primero y el último en que coinciden la acción y la posesión.
- La duración de la posesión en C2b es la de SkillCorner, del primer al último cuadro.
- Los modelos son mínimos cuadrados. El efecto de C3 es el coeficiente de la distancia por la distancia entre los dos cuartiles.

## Por confirmar

- La sensibilidad de los resultados a los parámetros del modelo de control.
- Un modelo de intercepción de pases que permita medir las líneas cerradas.
