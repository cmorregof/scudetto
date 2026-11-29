# Informe de la pieza de tracking

29 de noviembre de 2026. Pendiente de lectura de Carlos.

**Datos y crédito.** Todo sale de SkillCorner Open Data (`SkillCorner/opendata`, licencia MIT), que SkillCorner publicó con PySport para el Analytics Cup. Son 20 partidos de la A-League australiana 2024/25, con tracking a 10 cuadros por segundo sacado de la transmisión de TV y con los eventos dinámicos de SkillCorner. El control del campo sigue el método de Spearman (2018) y la estructura de LaurieOnTracking, de Friends of Tracking (MIT). Nada de este informe habla de la Serie A.

**Cómo leerlo.** Hay tres partes, una por pregunta. Cada cifra sale de un archivo de `resultados/tracking/`, y cada parte tiene un cuaderno que la reproduce en `cuadernos/`. Los informes largos de cada pregunta están en `docs/TRACKING_A_CONFIABILIDAD.md`, `docs/TRACKING_B_ESPACIO.md` y `docs/TRACKING_C_PRESION.md`. Los intervalos son del 95 % y salen de remuestrear los 20 partidos, porque las acciones de un mismo partido no son independientes.

**Tres reglas que valen para las tres partes.** Una asociación no es un efecto causal, porque los defensores eligen cuándo presionar. No hay ninguna clasificación de jugadores, porque 20 partidos no dan muestra para eso. Cada resultado dice qué parte depende de posiciones extrapoladas y se repite solo con jugadores detectados.

## Parte A · Qué tan confiable es el tracking de TV para analizar la defensa

Cuaderno: `cuadernos/02_tracking_a_confiabilidad.ipynb`.

**El problema.** El tracking de TV solo ve lo que enfoca la cámara. SkillCorner marca cada posición como detectada, si vio al jugador, o extrapolada, si la estimó. Antes de medir algo sobre la defensa hay que saber cuánto de lo medido es estimación.

**Cuánto se ve.** En los 878.863 cuadros en juego, el 56,8 % de las posiciones está detectado, con un rango por partido de 49,1 % a 65,8 % [`deteccion_resumen.json`]. Ningún cuadro muestra a los 22 jugadores, y el 15,0 % de los cuadros no muestra a ninguno.

**Dónde se ve.** La detección depende sobre todo de la distancia al balón. Con el balón detectado, a menos de 10 m de él se detecta entre el 96,9 % y el 98,0 % de las posiciones, y a más de 50 m solo el 9,8 %. Con el balón extrapolado no pasa de 27 % a ninguna distancia. Los porteros son los peores, con 17,6 %, y la defensa en bloque alto también cae, con 46,3 %.

![Detección según la distancia al balón](../resultados/tracking/figuras/deteccion_por_distancia_al_balon.png)

**Qué medidas resisten.** La distancia entre el poseedor y su defensor resiste, porque los dos están detectados en el 93,55 % de las acciones defensivas. La altura de la última línea y la compacidad no resisten. El último defensor está detectado en el 52,9 % de las acciones, y los diez defensores de campo se ven a la vez en el 15,7 % de una muestra de cuadros [`confiabilidad_resumen.json`].

**El control del campo alrededor del poseedor.** La zona de avance es el semicírculo de 20 m delante del poseedor. En el cuadro de inicio de cada acción defensiva, los jugadores extrapolados aportan una mediana de 1,9 % del control de esa zona. La distribución tiene cola, porque en el 10 % de las acciones aportan más del 37,3 %. Todos los jugadores con más de 5 % del control están detectados en el 62,4 % de las acciones. Si a cada posición extrapolada se le suma un error supuesto de 5 m, el control medio cambia en menos de 0,062 en el 90 % de las acciones, frente a una desviación estándar de 0,119 entre acciones.

![Control de la zona aportado por jugadores extrapolados](../resultados/tracking/figuras/confiabilidad_acciones_defensivas.png)

**El error de las extrapoladas no se puede medir.** Al reaparecer, el jugador salta como mucho 0,5 m en el 90 % de los casos, igual que entre dos cuadros detectados. El proveedor empalma la extrapolación con la detección, así que ese salto no informa del error. Por eso las pruebas de sensibilidad usan errores supuestos.

**Conclusión de A.** Se puede medir lo local alrededor del poseedor, con el balón detectado y a menos de unos 15 m. No se pueden medir la altura de la línea, la compacidad ni lo que pasa lejos del balón. Las opciones de pase solo son analizables a menos de 20 m del poseedor, donde el receptor está detectado en el 89,2 % de los casos. Eso decidió el alcance de B y de C.

## Parte B · El espacio que le quitan al poseedor

Cuaderno: `cuadernos/03_tracking_b_espacio.ipynb`.

**La pregunta.** Cuánto espacio le quita la defensa al poseedor, y si ese espacio se asocia con lo que le pasa después a la posesión. La medida es el control del campo del equipo con el balón en su zona de avance, entre 0 y 1. La unidad es la acción defensiva sobre el poseedor de SkillCorner, con 17.438 acciones medibles.

**Las posesiones presionadas empiezan con menos espacio.** En el primer cuadro de la posesión, el control medio es 0,407 con acción defensiva y 0,518 sin ella. Con controles por zona, carril, fase y marcador, la diferencia es −0,086 (−0,093 a −0,079) [`espacio_resumen.json`]. Durante la acción, en cambio, el control casi no se mueve: pasa de 0,392 a 0,394. El espacio se pierde antes de la acción, o la acción ocurre donde ya no lo había.

**Más espacio al inicio, menos recuperaciones y menos juego hacia atrás.** Pasar del cuartil bajo de control (0,313) al alto (0,470), con controles por zona, carril, fase, marcador y tipo de acción, se asocia con estos cambios [`espacio_efectos.csv`].

| Resultado | Tasa | Todas las acciones | Jugadores relevantes detectados |
|---|---|---|---|
| Recupera el equipo que defiende | 18,5 % | −2,3 puntos (−3,0 a −1,6) | −2,5 puntos (−3,6 a −1,1) |
| El poseedor juega hacia atrás | 5,9 % | −1,8 puntos (−2,4 a −1,3) | −2,4 puntos (−3,1 a −1,8) |
| Remate en los 10 s siguientes | 10,2 % | +0,3 puntos (−0,5 a +1,0) | +0,4 puntos (−0,6 a +1,5) |

![Efectos con y sin posiciones extrapoladas](../resultados/tracking/figuras/espacio_efectos.png)

Los efectos son pequeños frente a las tasas. El remate muestra por qué hacen falta los controles. Sin ellos, el remate baja de 13,0 % en el quinto con menos espacio a 7,2 % en el de más espacio. Con solo la zona y el carril, el cambio pasa a +0,2 puntos, porque cerca del arco rival hay poco espacio y muchos remates.

**Cuánto depende de posiciones extrapoladas.** En todas las acciones, los jugadores extrapolados aportan en promedio el 9,1 % del control de la zona, con una mediana de 1,2 %. En la muestra de jugadores relevantes detectados, que tiene 11.490 acciones, aportan el 1,0 %, con una mediana de 0,05 %. Las dos muestras dan los mismos signos y efectos parecidos, con intervalos que se solapan. El resultado de B no depende de las posiciones extrapoladas.

**Lo que B no permite afirmar.** Es una asociación. El poseedor con poco espacio puede ser el que eligió recibir en una zona cerrada. Además, el control del campo y las marcas de SkillCorner salen del mismo tracking, así que parte de la asociación puede venir de esa construcción compartida.

## Parte C · La presión que tapa pases

Cuaderno: `cuadernos/04_tracking_c_presion.ipynb`.

**La pregunta.** Cuántas opciones de pase le cierra la presión al poseedor. La parte A dejó la medida en lo cercano: una opción es un compañero de campo detectado a menos de 20 m del poseedor. Está abierta si su equipo controla su punto con 0,7 o más, según el mismo modelo de control del campo. El umbral de 0,7 se fijó antes de medir, con un caso de respuesta conocida. Con los dos quietos, un compañero queda cerrado con un defensor a unos 2 m, mientras que con 0,5 solo quedaría cerrado con el defensor encima. La presión se mide con la distancia del defensor de campo más cercano al poseedor, en 17.441 acciones defensivas. Las opciones de pase de SkillCorner, que salen de un modelo del proveedor, quedan como comprobación.

**Respondible en parte.** Tapar un pase suele ser cerrar la línea entre el poseedor y el compañero. El modelo de Spearman mide el control en un punto y no en una trayectoria, y con sus parámetros ningún jugador llega a un punto antes de 0,7 s, cuando el balón ya recorrió 10,5 m. Por eso la C mide la marca sobre los compañeros, no las líneas cerradas.

**Con presión cercana, más compañeros cerca y una fracción libre apenas menor.** Pasar de un defensor a 2,3 m del poseedor (cuartil bajo) a uno a 6,0 m (cuartil alto), con controles por zona, carril, fase, marcador y tipo de acción, se asocia con estos cambios [`presion_efectos.csv`].

| Medida, al inicio de la acción | Media | Todas las acciones | Jugadores relevantes detectados |
|---|---|---|---|
| Opciones abiertas | 2,11 | −0,48 (−0,52 a −0,43) | −0,55 (−0,59 a −0,49) |
| Compañeros detectados a menos de 20 m | 3,60 | −0,86 (−0,92 a −0,79) | −0,96 (−1,03 a −0,88) |
| Fracción de compañeros abiertos | 0,577 | +0,013 (+0,005 a +0,020) | +0,017 (+0,011 a +0,024) |
| Opciones de SkillCorner | 1,42 | −0,27 (−0,30 a −0,23) | −0,30 (−0,33 a −0,26) |

![Efectos de la cercanía del defensor, con y sin posiciones extrapoladas](../resultados/tracking/figuras/presion_efectos.png)

El poseedor presionado de cerca tiene más compañeros alrededor y, en número, más opciones libres. A cada compañero la presión cercana le quita poco, porque la fracción de compañeros libres es 1,3 puntos menor sobre una media de 57,7 %. Las opciones de SkillCorner van en el mismo sentido que el número de compañeros.

![Opciones abiertas y fracción de compañeros abiertos por quinto de distancia del defensor](../resultados/tracking/figuras/presion_por_quinto.png)

**Durante la acción las opciones no bajan.** Mientras el defensor más cercano pasa de 4,33 m a 2,77 m del poseedor, las opciones abiertas suben de 2,11 a 2,20 (+0,09, de +0,07 a +0,11) [`presion_resumen.json`]. Las opciones cambian solas mientras el poseedor conduce, así que se agregó una comparación con las posesiones sin acción defensiva, controlada por duración. La diferencia es +0,03 opciones (−0,001 a +0,06). Con las opciones de SkillCorner es −0,05 (−0,07 a −0,03), así que la medida del proveedor ve una pérdida pequeña y la nuestra no. Esa comparación se agregó después de fijar las demás, a partir de un plan de otra sesión que no llegó a medirse.

**Cuánto depende de posiciones extrapoladas.** En todas las acciones, los jugadores extrapolados aportan en promedio el 10,6 % del control en los puntos de las opciones, con una mediana de 0,2 %. En la muestra de jugadores relevantes detectados, con 10.982 acciones, aportan el 0,4 %. Las dos muestras dan los mismos signos y efectos parecidos, así que el resultado de C no depende de las posiciones extrapoladas.

**Conclusión de C.** Con estos datos, la presión sobre el poseedor no se asocia con menos opciones de pase cercanas. Se asocia con más compañeros cerca y con una marca un poco más estrecha sobre cada uno. Las líneas de pase cerradas, que es lo que más se parece a «tapar», no se pueden medir con este modelo. Es una asociación, sin ninguna clasificación de jugadores y sin nada que hable de la Serie A.
