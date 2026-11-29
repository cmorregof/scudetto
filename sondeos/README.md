# Sondeos

Escrito el 29 de noviembre de 2026, antes de correr nada. Carlos pidió probar tres ideas en paralelo para ver si al menos una da algo pequeño y nuevo que mostrarle a un club. Cada sondeo tiene tamaño fijo y un criterio de descarte escrito de antemano. El que sobreviva se vuelve proyecto. Un resultado nulo se publica como nulo.

Reglas comunes: solo datos reales y con licencia leída. Cada cifra sale de código y queda en un archivo. Lo no confirmado se escribe «por confirmar». Ninguna afirmación sobre personas que no salga del dato. Cada sondeo trabaja en su carpeta y en su rama, y no toca `main`.

## Sondeo 1 · ¿Cambia el estilo de un jugador con los años?

- **Datos.** StatsBomb Open Data, partidos del Barcelona en la liga española de 2004/05 a 2020/21. Uso libre para investigación con atribución a StatsBomb.
- **Hipótesis nula, tomada de Graham.** El estilo de un jugador no cambia de una temporada a otra más allá del ruido.
- **Medida.** Un vector de estilo por jugador y temporada, hecho de frecuencias por 90 minutos de tipos de acción y de zonas, sin ninguna medida de calidad. Mínimo de 900 minutos por jugador y temporada.
- **Comparación.** El cambio entre temporadas consecutivas del mismo jugador frente a dos referencias: el ruido dentro de una temporada, medido partiendo sus partidos en dos mitades, y la distancia entre jugadores distintos.
- **Modelo.** Una caminata aleatoria con deriva en el espacio de estilo, con ruido de observación. Se informa la razón entre la varianza de cambio real y la de ruido, con su intervalo.
- **Se descarta si** el intervalo de esa razón incluye el valor que corresponde a «solo ruido». En ese caso se informa como nulo.
- **Límite conocido.** Un solo club. Los cambios de entrenador y de plantilla se confunden con el cambio del jugador, y hay que decirlo.

## Sondeo 2 · Probabilidad de que un fichaje funcione

- **Vara, tomada de Graham.** Un fichaje funciona si el jugador es titular en al menos la mitad de los partidos de liga de su club en las dos temporadas siguientes.
- **Primer paso, que decide todo.** Encontrar una fuente con licencia clara que dé traspasos de la Serie A y titularidades por jugador en al menos tres temporadas. Transfermarkt, FBref, WhoScored, Sofascore y Flashscore no se usan.
- **Modelo, si hay datos.** Regresión logística jerárquica bayesiana, con la edad y el origen del jugador. La probabilidad sale de la posterior, con su intervalo. Simular desde el modelo expresa incertidumbre y no añade datos.
- **Comprobación.** Ajustar con las temporadas antiguas y medir en la más reciente, una sola vez, contra la tasa base.
- **Se descarta si** no hay fuente con licencia clara para tres temporadas, o si el modelo no mejora a la tasa base en la temporada reservada.

## Sondeo 3 · Mover al defensor y explicar la jugada con frases comprobadas

- **Datos.** El tracking abierto de SkillCorner que el proyecto ya usa, con el control del campo de `tracking/control.py`.
- **Parte A, contrafactual de un paso.** En las situaciones de la pregunta B, mover al defensor más cercano al poseedor dos metros en ocho direcciones y recalcular el espacio del poseedor. Solo con jugadores detectados. No es aprendizaje por refuerzo y no se llama así.
- **Parte B, explicador con comprobación.** Para una muestra de situaciones se escribe una explicación corta en lenguaje natural a partir del resultado calculado. Un programa determinista comprueba cada frase contra el dato: números, jugadores y direcciones. La contribución es el comprobador.
- **Prueba del comprobador.** Se le inyectan frases falsas a propósito y se mide cuántas detecta.
- **Se descarta si** los datos de tracking no se pueden bajar con su licencia, si menos de 50 situaciones quedan analizables, o si el comprobador deja pasar más de una de cada diez frases falsas inyectadas.
- **Límite conocido.** Son pocos partidos y de transmisión de televisión. Ya existe trabajo que convierte datos de fútbol en texto con modelos de lenguaje. Lo que queda por ver es si la comprobación frase por frase es nueva.
