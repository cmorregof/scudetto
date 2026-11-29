# Pregunta A · Qué tan confiable es el tracking de TV para analizar la defensa

29 de noviembre de 2026. Carril 3, rama `carril-3-tracking`. Pendiente de revisión de Carlos.

Datos: SkillCorner Open Data, con licencia MIT y crédito a SkillCorner. Son 20 partidos de la A-League australiana 2024/25, con tracking a 10 cuadros por segundo sacado de la transmisión de TV. Nada de lo que sigue habla de la Serie A.

Cada cifra sale de un archivo de `resultados/tracking/`, que se nombra entre corchetes. Los archivos se rehacen con `tracking/deteccion.py`, `tracking/velocidades.py` y `tracking/confiabilidad.py`, y las figuras con `tracking/figuras.py`.

## Qué se midió

Una posición es la de un jugador en un cuadro. SkillCorner la marca como detectada si vio al jugador en la imagen y como extrapolada si no lo vio. Solo cuentan los cuadros en juego, que son los que tienen periodo y posiciones de jugadores. En esos cuadros siempre hay 22 posiciones.

El análisis tiene cinco partes. La primera mide la detección por zona, por distancia al balón, por rol y por fase. La segunda mira cuánto tiempo lleva sin verse cada jugador extrapolado. La tercera repite tres medidas defensivas habituales con todas las posiciones y solo con las detectadas. La cuarta mide cuánto del control del campo alrededor del poseedor descansa en posiciones extrapoladas, en el cuadro de inicio de cada acción defensiva. La quinta cuenta las opciones de pase con el receptor detectado, que es lo que decide la pregunta C.

## La cifra de 56,6 %, con todos los cuadros

Con los 878.863 cuadros en juego de los 20 partidos, el 56,8 % de las 19.334.986 posiciones está detectado. La media de los partidos es 56,7 %, con un rango de 49,1 % a 65,8 % [`deteccion_resumen.json`]. La muestra de un cuadro de cada cien da 56,5 %, de 49,4 % a 66,1 %. La cifra del encargo queda confirmada en lo esencial. El rango por partido se corrige a 49,1 % a 65,8 %.

Los cuadros sin ningún jugador detectado pesan mucho. Son el 15,0 % de los cuadros en juego, y en ellos todas las posiciones son extrapoladas. En los cuadros con al menos un jugador detectado, la fracción sube a 66,8 %. Ningún cuadro muestra a los 22 jugadores. El máximo es 21, y solo el 0,6 % de los cuadros llega a esa cifra [`deteccion_resumen.json`]. Además hay 303.381 cuadros con periodo y sin ninguna posición, que no entran en las cuentas.

## Dónde se ve y dónde no

**Cerca del balón la detección es casi completa, siempre que el balón esté detectado.** El balón está detectado en el 80,2 % de los cuadros en juego. En esos cuadros, a menos de 10 m del balón se detecta entre el 96,9 % y el 98,0 % de las posiciones, y de 10 a 15 m, el 93,4 %. Después cae rápido: 72,5 % de 20 a 25 m, 45,7 % de 30 a 40 m y 9,8 % a más de 50 m. Cuando el balón está extrapolado, ni siquiera los jugadores cercanos están detectados, porque la detección no pasa de 27 % a ninguna distancia [`deteccion_resumen.json`, `figuras/deteccion_por_distancia_al_balon.png`].

El orden de cercanía cuenta lo mismo de otra forma. El jugador más cercano al balón está detectado en el 82,6 % de las posiciones, el undécimo en el 62,3 % y el más lejano en el 4,6 %.

**Por rol, los porteros son los peores.** Solo el 17,6 % de sus posiciones está detectado. Les siguen los centrales, con 49,5 %. Los mediocampistas son los mejores, con 70,5 %. El mapa por zona absoluta muestra la franja central de la cancha más clara por la misma razón, porque ahí pasan los porteros la mayor parte del tiempo [`figuras/deteccion_por_zona.png`]. Otras causas de ese patrón por zona quedan por confirmar.

**Por fase, la defensa en bloque alto es la menos visible.** Cuando el equipo defiende en bloque alto, el 46,3 % de sus posiciones está detectado. En bloque medio es el 64,5 %, en bloque bajo el 79,3 % y en balón parado el 82,7 %. Los cuadros sin fase asignada y sin posesión, que incluyen las interrupciones, rondan el 39 % [`deteccion_resumen.json`].

## Qué son las posiciones extrapoladas

Una posición extrapolada medio segundo después de la última detección no vale lo mismo que una extrapolada medio minuto después. Del total de 8.356.279 posiciones extrapoladas, el 10,4 % lleva menos de 1 s sin verse, el 33,7 % entre 1 y 5 s, el 30,6 % entre 5 y 20 s y el 9,2 % más de 20 s. El 16,1 % restante no tiene detección previa en el tramo, porque viene de un corte de la transmisión. A menos de 15 m del balón las rachas son más cortas, porque el 19,8 % de las extrapoladas lleva menos de 1 s sin verse y el 53,1 % entre 1 y 5 s [`confiabilidad_resumen.json`, claves `extrapoladas_agrupadas` y `extrapoladas_a_menos_de_15m_agrupadas`].

El error de esas posiciones no se puede medir con estos datos. La idea era medir el salto entre la última posición extrapolada y la primera detectada cuando el jugador reaparece. Ese salto no pasa de 0,5 m en el 90 % de los casos, con cualquier duración de la racha, igual que el paso normal entre dos cuadros detectados [`confiabilidad_saltos.csv`]. Eso indica que el proveedor empalma la extrapolación con la detección siguiente, así que el salto no informa del error. Por eso las pruebas de sensibilidad de abajo usan errores supuestos de 2 y 5 m, que no salen del dato.

Las posiciones extrapoladas se mueven más despacio. La mediana de la rapidez es de 1,1 a 1,4 m/s en las extrapoladas y de 1,8 a 2,2 m/s en las detectadas, según el partido [`velocidades_partidos.csv`]. Las velocidades imposibles son raras. De 19.334.986 velocidades suavizadas, 538 pasan de 12 m/s y quedan como faltantes [`velocidades_resumen.json`].

## Las medidas defensivas, con y sin posiciones extrapoladas

Las tres medidas se calcularon en el cuadro de inicio de las 17.430 acciones defensivas sobre el poseedor que se pudieron medir, de 17.445. También en una muestra de 31.283 cuadros, uno cada 2 s [`confiabilidad_resumen.json`].

**La distancia al poseedor resiste.** En las acciones defensivas, el poseedor está detectado en el 95,5 % de los casos, con un rango por partido de 93,8 % a 97,2 %. El defensor de la acción lo está en el 95,1 % y el defensor más cercano en el 94,8 %. La distancia del defensor más cercano al poseedor es idéntica con todas las posiciones y solo con las detectadas en el 96,3 % de las acciones.

**La altura de la última línea no resiste.** El defensor de campo más retrasado está detectado en el 52,9 % de las acciones, con un rango de 41,0 % a 65,3 % por partido, y en el 48,5 % de la muestra de cuadros. Si se usan solo detectadas, la medida cambia en casi la mitad de los casos, y en el 10 % de las acciones cambia en más de 16,9 m.

**La compacidad tampoco resiste.** Los diez defensores de campo están detectados a la vez en el 15,7 % de la muestra, y en promedio se ven 7,0 de los 10. En el cuadro de inicio de las acciones defensivas, con solo detectadas, el área de la envolvente convexa del bloque baja de una mediana de 686 m² a 369 m², y el largo del bloque de 29,3 m a 20,0 m. La compacidad calculada con todas las posiciones descansa en jugadores que la cámara no ve, y la calculada con solo las detectadas describe un bloque al que le faltan jugadores.

## El control del campo alrededor del poseedor

La zona de avance es el semicírculo de 20 m de radio delante del poseedor, hacia donde ataca su equipo, recortado a la cancha. En el cuadro de inicio de cada acción defensiva se calculó el control del campo del equipo con el balón en esa zona, con el modelo de Spearman (`tracking/control.py`).

En la acción típica, los jugadores extrapolados aportan poco control en esa zona. La mediana de su aporte es 1,9 % del control total. En el 59,0 % de las acciones aportan menos del 5 % y en el 83,6 % menos del 25 %. La distribución tiene una cola larga, porque en el 10 % de las acciones aportan más del 37,3 %, y hay acciones con todo el control a cargo de jugadores extrapolados [`confiabilidad_resumen.json`, `figuras/confiabilidad_acciones_defensivas.png`].

Que todos los jugadores con aporte relevante estén detectados es menos frecuente. Con un umbral de 5 % del control de la zona, pasa en el 62,4 % de las acciones, de 50,6 % a 78,9 % según el partido. Con un umbral de 1 %, pasa en el 47,0 %. La contrapresión es el subtipo más afectado, con 30,0 %, frente a valores de 43,1 % a 50,5 % en los demás subtipos de SkillCorner.

La medida aguanta un error moderado en las posiciones extrapoladas. Si a cada posición extrapolada se le suma un error al azar de 2 m, el control medio del atacante en la zona cambia en una mediana de 0,004 y en menos de 0,030 en el 90 % de las acciones. Con 5 m, los mismos números son 0,010 y 0,062. Como referencia, la desviación estándar de esa medida entre acciones es 0,119. En las acciones con todos los jugadores de más de 1 % del control detectados, el cambio con 5 m queda por debajo de 0,010 en el 90 % de los casos. Los errores de 2 y 5 m son supuestos, no medidos.

## Las opciones de pase, para la pregunta C

SkillCorner marca 48.275 opciones de pase en los 20 partidos. El receptor está detectado en el cuadro de inicio en el 78,9 % de ellas, y el 15,3 % lleva la marca `fully_extrapolated`. Según la especificación de SkillCorner, esa marca indica que el jugador no se detectó en ningún momento del evento. La detección depende de la distancia al poseedor: 95,9 % a menos de 10 m, 86,3 % de 10 a 20 m, 65,6 % de 20 a 30 m, 46,7 % de 30 a 40 m y 27,1 % a más de 40 m. Las opciones a menos de 20 m son el 66,8 % del total y tienen el receptor detectado en el 89,2 % de los casos. Solo el 58,3 % de las 16.866 posesiones con opciones tiene todas sus opciones detectadas [`confiabilidad_resumen.json`].

## Situaciones analizables

La lista resume qué se puede medir con estos datos y con qué condición. Lo que depende de posiciones extrapoladas se reporta siempre con la fracción que aportan.

**Analizables.**

1. La relación entre el poseedor y su defensor directo en el inicio de la acción defensiva, por ejemplo la distancia entre ellos. Los dos están detectados en el 93,55 % de las acciones.
2. El control del campo en la zona de avance del poseedor, en el inicio de la acción defensiva. Se reporta con la fracción del control que aportan jugadores extrapolados, y se repite con las acciones en que esa fracción es menor de 5 % (59,0 % de las acciones) o con todos los jugadores de más de 5 % del control detectados (62,4 %).
3. Cualquier medida a menos de unos 15 m del balón, en cuadros con el balón detectado. Ahí la detección pasa del 93 %.
4. Las opciones de pase a menos de 20 m del poseedor, con 89,2 % de receptores detectados.

**Analizables con reservas.**

5. Las acciones de contrapresión y las de defensa en bloque alto. La detección del equipo que defiende baja a 46,3 % en bloque alto, y solo el 30,0 % de las contrapresiones tiene a todos sus jugadores relevantes detectados. Los resultados de estos subtipos deben venir con la comparación entre todas las acciones y las de jugadores detectados.
6. Las opciones de pase de 20 a 30 m, con 65,6 % de receptores detectados.

**No analizables con estos datos.**

7. La altura de la última línea y la compacidad del bloque. El último defensor está detectado en la mitad de los casos y los diez defensores de campo a la vez en el 15,7 %. La medida con todas las posiciones descansa en la extrapolación y la medida con solo detectadas mide otra cosa.
8. Todo lo que dependa de los porteros, que están detectados en el 17,6 % de sus posiciones.
9. Lo que pasa lejos del balón, a más de 30 m, donde se detecta menos de la mitad de las posiciones.
10. Las opciones de pase a más de 30 m, y cualquier medida que exija ver todas las opciones de una posesión a la vez, que se cumple en el 58,3 % de las posesiones.
11. Cualquier medida en cuadros con el balón extrapolado, donde la detección no pasa de 27 % a ninguna distancia.

## Lo que esto significa para B y C

La pregunta B es viable si se restringe a lo local, como pedía la decisión de Carlos. La unidad es la acción defensiva y la medida es el control del campo en la zona de avance. Para esa medida, el aporte de posiciones extrapoladas es bajo en la mayoría de las acciones y la sensibilidad a errores supuestos es pequeña frente a la variación entre acciones. B debe repetirse con las acciones de jugadores relevantes detectados, y reportar la fracción extrapolada de cada resultado.

La pregunta C es viable solo para las opciones de pase cortas y medias, a menos de 20 m del poseedor. No es respondible para la red completa de opciones de una posesión.

## Por confirmar

- Las definiciones de SkillCorner se leyeron después, el 29 de noviembre de 2026, con autorización de la coordinación. Están en la especificación «Dynamic Events CSV Specifications» del 16 de febrero de 2025, enlazada desde el README de https://github.com/SkillCorner/opendata. La pregunta B las resume en `docs/TRACKING_B_ESPACIO.md`.
- El error real de las posiciones extrapoladas. El dato no permite medirlo, como se explicó arriba.
- El método de extrapolación del proveedor.
- El umbral de 12 m/s para las velocidades imposibles es el de LaurieOnTracking. Su comparación con velocidades punta publicadas está por confirmar con una fuente.
- El código de LaurieOnTracking no estaba en local y no se descargó. `tracking/control.py` se escribió desde la descripción del método, y pasa las pruebas de casos con respuesta conocida. La nota de copyright de su LICENSE es «Copyright (c) 2021 Friends-of-Tracking-Data-FoTD», leída el 29 de noviembre de 2026.
