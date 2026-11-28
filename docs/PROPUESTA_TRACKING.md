# Pieza 2 · Tracking · Propuesta

28 de noviembre de 2026. Para aprobación de Carlos. No hay código de análisis todavía, solo un inventario de los datos.

## Los datos, comprobados

Fuente: `SkillCorner/opendata` en GitHub, con licencia MIT. Piden dar crédito a SkillCorner. Versión del 14 de septiembre de 2026.

- 20 partidos de la A-League australiana 2024/25, con tracking a 10 cuadros por segundo obtenido de la transmisión de TV.
- Los 20 partidos traen además eventos dinámicos, con 322 columnas, y fases de juego.
- Agregados físicos, de carreras sin balón y de pases para toda la temporada.
- Pose corporal de dos partidos. En el clon solo se vio una muestra.

**Descarga.** Los 20 archivos de tracking se bajaron al computador de Carlos el 28 de noviembre de 2026, en `datos/skillcorner_opendata/`, y se verificaron contra las huellas del repositorio de origen. Pesan 2 GB. `herramientas/bajar_tracking.sh` repite la descarga.

**Calidad de las posiciones.** Una muestra de un cuadro de cada cien dio que el 56,6 % de las posiciones de jugadores están detectadas y el resto extrapoladas. Por partido va de 49,5 % a 66,9 %. Falta medirlo cerca del balón, donde debería ser mayor.

## Inventario de los eventos de los 20 partidos

| Qué | Cuántos |
|---|---|
| Posesiones individuales | 18.710 |
| Remates | 526 |
| Remates que fueron gol | 64 |
| Acciones defensivas sobre el poseedor | 17.445 |

Las acciones defensivas vienen clasificadas por SkillCorner, con marcas de resultado:

| Subtipo | Acciones | Detiene el peligro | Reduce el peligro | Superado | Obliga a ir atrás |
|---|---|---|---|---|---|
| Presión sobre el poseedor | 4.636 | 0,9 % | 3,9 % | 0,8 % | 7,3 % |
| Presión en repliegue | 4.084 | 3,0 % | 6,1 % | 2,4 % | 2,7 % |
| Presión alta organizada | 3.847 | 0,0 % | 0,2 % | 0,0 % | 9,2 % |
| Otras | 3.251 | 1,7 % | 4,5 % | 0,7 % | 2,6 % |
| Presión tras pérdida | 1.627 | 0,2 % | 0,1 % | 0,1 % | 8,2 % |

Son frecuencias crudas, sin modelo ni intervalo. Las etiquetas y las marcas son de SkillCorner y su definición exacta hay que leerla en su documentación antes de interpretarlas.

De los 526 remates, 301 llegaron contra un bloque bajo y 117 en balón parado. Doce tienen al rematador totalmente extrapolado.

## Lo que el inventario le hace a la pregunta original

La idea inicial era medir cuánto baja un defensor cercano la calidad de un remate. Con 526 remates y 64 goles no alcanza. Un modelo de probabilidad de gol con varias variables de posición necesita miles de remates, y aquí cualquier efecto quedaría dentro del ruido. Hay que decirlo antes de empezar y no después.

Lo que sí abunda son las acciones defensivas y las posesiones. Por eso la pregunta se mueve del remate a lo que pasa antes.

## Pregunta propuesta

**Cuánto espacio le quita una defensa al poseedor, y si quitarle espacio se asocia con que la posesión pierda peligro.**

- La medida es el control del campo, calculado con el tracking, en la zona hacia la que el poseedor puede avanzar.
- El resultado es lo que le pasa a la posesión después: si pierde el balón, si va hacia atrás, si llega a remate.
- La unidad es la acción defensiva, con unas 17.000 observaciones.

Responde al tema que el Analytics Cup propuso para fútbol, el posicionamiento defensivo. Usa el método que Graham describe como base del trabajo del Liverpool. Tiene tamaño de muestra.

## Lo que no se podrá afirmar

- **Causalidad.** Los defensores presionan más cuando la situación ya es favorable. La asociación entre presión y pérdida no prueba que la presión cause la pérdida. Se reporta como asociación, con controles por zona, fase de juego y marcador.
- **Jugadores individuales.** Con 20 partidos no hay muestra para clasificar defensores. El análisis es de equipos y de tipos de acción.
- **Otras ligas.** Es la liga australiana. Nada de aquí habla de la Serie A.
- **Posiciones extrapoladas.** Cuando un jugador está fuera de cámara, su posición es una estimación. Se reporta qué fracción de cada cálculo depende de posiciones extrapoladas y se repite el análisis sin ellas.

## Pasos

1. Bajar el tracking en el computador de Carlos y leer la documentación de las marcas de SkillCorner.
2. Lector de tracking con pruebas, que incluya la fracción de jugadores detectados por cuadro.
3. Control del campo, partiendo del código abierto de LaurieOnTracking, con licencia MIT. Se valida contra casos simples con respuesta conocida.
4. Unir cada acción defensiva con el control del campo en su cuadro.
5. Análisis, con intervalos por bootstrap sobre partidos, porque las acciones de un mismo partido no son independientes.
6. Entrega con forma de concurso: cuaderno reproducible, texto corto y video de tres minutos.

## Decisiones que necesito

1. Si la pregunta propuesta va, o prefieres otra.
2. Si el paso 1 lo hace Claude Code en tu computador cuando termine el simulador.

## Decisión

28 de noviembre de 2026. Carlos, al ver cinco opciones de pregunta: «Podemos hacer 1, 5 y 2».

Se hacen tres preguntas, en este orden. Cada una es una entrega que se sostiene sola.

### A · Qué tan confiable es el tracking de TV para analizar la defensa (opción 5)

Va primero porque decide cuánto se les puede creer a las otras dos.

- Qué fracción de las posiciones está detectada, por zona de la cancha, por distancia al balón, por rol del jugador y por fase de juego.
- Cuánto cambian las medidas defensivas habituales al quitar las posiciones extrapoladas: distancia al poseedor, altura de la última línea, compacidad.
- Qué análisis resisten y cuáles no. El resultado es un mapa de dónde se puede confiar en el dato.

### B · El espacio que le quitan al poseedor (opción 1)

Cuánto control del campo pierde el poseedor en su zona de avance cuando lo presionan, y si eso se asocia con que la posesión pierda peligro. La unidad es la acción defensiva, con unas 17.000 observaciones. Se restringe a las situaciones que la pregunta A marque como confiables.

### C · La presión que tapa pases (opción 2)

Cuántas opciones de pase le cierra una presión al poseedor, comparando las opciones disponibles antes y después. Mide la defensa que no toca el balón.

Es la más frágil de las tres, porque los receptores potenciales suelen estar lejos del balón. **Solo se hace si la pregunta A muestra que hay suficientes receptores detectados.** Si no los hay, se reporta que la pregunta no es respondible con estos datos y se explica por qué. Ese resultado también es una entrega.

### Lo que comparten

El lector, las velocidades y el control del campo se construyen una vez y sirven a las tres. La entrega final es un solo informe con tres partes, y el video de tres minutos cuenta la B, que es la que mejor se ve.
