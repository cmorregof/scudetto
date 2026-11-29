# Guion del video · El espacio que le quitan al poseedor

29 de noviembre de 2026. Video de tres minutos sobre la pregunta B, con la forma de una entrega del Analytics Cup. Lo graba Carlos. El texto hablado tiene unas 370 palabras, que caben en tres minutos a un ritmo tranquilo. Cada cifra sale de `docs/TRACKING_B_ESPACIO.md` y de `resultados/tracking/`, y no hay ninguna que no esté allí.

Las imágenes son las figuras del repositorio. Lo que dice «por grabar» es una toma de pantalla que hay que hacer, sin datos nuevos.

## 0:00 a 0:20 · La pregunta

**En pantalla.** `resultados/tracking/figuras/control_ejemplo.png`: el control del campo en un cuadro, con el poseedor y su zona de avance.

**Texto.** Cuando un defensor sale a presionar, le quita espacio al que tiene el balón. La pregunta es cuánto espacio le quita, y si ese espacio perdido se nota en lo que pasa después con la jugada. Lo medí con datos de tracking de veinte partidos de la liga australiana, publicados por SkillCorner y PySport.

## 0:20 a 0:50 · Antes de medir, cuánto se ve

**En pantalla.** `resultados/tracking/figuras/deteccion_por_distancia_al_balon.png`.

**Texto.** Este tracking sale de la transmisión de TV, así que solo ve lo que enfoca la cámara. Un poco más de la mitad de las posiciones está detectada, y el resto lo estima el proveedor. Cerca del balón, en cambio, se ve casi todo: a menos de diez metros pasa del noventa y seis por ciento. Por eso la medida tiene que ser local, alrededor del poseedor.

## 0:50 a 1:20 · La medida

**En pantalla.** Por grabar: el mismo cuadro de `control_ejemplo.png`, con el semicírculo de 20 m resaltado.

**Texto.** La medida es el control del campo, el modelo de Spearman, en un semicírculo de veinte metros delante del poseedor. Vale entre cero y uno. Un valor de cero coma cuatro quiere decir que su equipo controlaría el cuarenta por ciento de esa zona. La unidad es cada acción defensiva sobre el poseedor que marca SkillCorner, más de diecisiete mil.

## 1:20 a 2:00 · Lo que se encontró

**En pantalla.** `resultados/tracking/figuras/espacio_tasas_por_quinto.png`.

**Texto.** Primero, las posesiones presionadas ya empiezan con menos espacio, y durante la acción el control casi no cambia. El espacio se pierde antes, o la defensa presiona donde ya no lo había. Segundo, con más espacio al inicio, el poseedor pierde menos el balón y juega menos hacia atrás. Del cuartil con menos espacio al de más espacio, la recuperación baja unos dos puntos sobre una tasa de dieciocho y medio. Tercero, más espacio no trae más remates cuando se tiene en cuenta la zona de la cancha.

## 2:00 a 2:35 · Por qué creerle

**En pantalla.** `resultados/tracking/figuras/espacio_efectos.png`.

**Texto.** Repetí todo solo con las acciones en que todos los jugadores importantes para el cálculo están detectados. Ahí los jugadores estimados aportan apenas el uno por ciento del control, y los efectos son los mismos. Los intervalos salen de remuestrear partidos completos, porque las jugadas de un mismo partido se parecen entre sí.

## 2:35 a 3:00 · Lo que no dice

**En pantalla.** Texto sobre fondo claro, con el enlace al repositorio.

**Texto.** Es una asociación. Los defensores presionan cuando la jugada ya les favorece, así que esto no prueba que quitar espacio cause la pérdida. No clasifica jugadores y no habla de otras ligas. El código y los cuadernos están en el repositorio, y se reproducen con datos abiertos.

## Notas para la grabación

- Los números hablados están redondeados. Las cifras exactas son: posiciones detectadas, 56,8 %; detección a menos de 10 m del balón detectado, de 96,9 % a 98,0 %; acciones medibles, 17.438; cambio en la recuperación, −2,3 puntos (−3,0 a −1,6) sobre una tasa de 18,5 %; aporte medio de los extrapolados en la muestra de detectados, 1,0 %.
- El crédito a SkillCorner y a PySport va hablado al inicio y escrito al final.
- Falta decidir si el video va en inglés para el concurso. Si va en inglés, la traducción no debe cambiar ninguna cifra ni salvedad.
