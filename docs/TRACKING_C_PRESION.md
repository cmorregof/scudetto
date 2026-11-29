# Pregunta C · La presión que tapa pases

29 de noviembre de 2026. Sesión «Encargo Claude Code». Pendiente de revisión de Carlos.

## Plan fijado antes de medir

Esta sección se escribió y se subió con commit antes de calcular ninguna cifra de la C. Si después cambia algo, se dice en la sección de resultados y no se borra lo de aquí.

**Por qué se hace.** La pregunta A mostró que la C es viable solo para las opciones de pase a menos de 20 m del poseedor, donde el 89,2 % de los receptores de SkillCorner está detectado. No es respondible para la red completa de opciones de una posesión (`docs/TRACKING_A_CONFIABILIDAD.md`). Carlos pidió hacerla el 29 de noviembre.

**La unidad y los dos cuadros.** La unidad es la acción defensiva sobre el poseedor (`on_ball_engagement`), igual que en la B. El cuadro de antes es el primero en que la acción y la posesión coinciden, y el de después es el último. Son los mismos cuadros de inicio y fin de la B (`tracking/espacio.py`).

**Las opciones de pase.** En cada uno de los dos cuadros, una opción es un compañero del poseedor que cumple dos condiciones. Debe estar a menos de 20 m del poseedor, y debe estar detectado en ese cuadro. La decisión de usar opciones propias y no las de SkillCorner es de la coordinación, porque las de SkillCorner salen de un modelo del proveedor.

**Cuándo una opción está abierta.** Se calcula el control del campo del equipo con el balón en el punto donde está el compañero, con el modelo de Spearman de `tracking/control.py`. El balón sale desde la posición del poseedor. La opción está abierta si ese control es de 0,5 o más. Hay dos medidas por cuadro:

1. El número de opciones abiertas. Es la medida principal.
2. La suma del control en los puntos de todas las opciones, que no depende del umbral de 0,5.

Una presión le cierra opciones al poseedor si el número de opciones abiertas baja del cuadro de antes al de después. El control en el punto del receptor no mira la línea de pase, así que un defensor parado en la línea entre los dos no cuenta como cierre si no llega antes al punto. Esa es una limitación conocida de la medida.

**Los análisis.**

- **C1. Durante la acción.** El cambio medio en el número de opciones abiertas y en la suma del control, del cuadro de antes al de después, con su intervalo. También por tipo de acción de SkillCorner.
- **C2. Frente a las posesiones sin acción defensiva.** Las opciones cambian solas mientras el poseedor conduce. Por eso se compara el cambio entre el primer y el último cuadro de las posesiones con acción y sin ella, con controles por la duración de la posesión, la zona, el carril, la fase de juego del equipo sin balón y el marcador. Es la cifra que más se acerca a lo que la presión le quita al poseedor, y sigue siendo una asociación.
- **C3. Al empezar la posesión.** El número de opciones abiertas en el primer cuadro de las posesiones con acción y sin ella, con los mismos controles.

**Intervalos.** Del 95 %, por bootstrap con 1.000 remuestreos de los 20 partidos, con la semilla 20261129. La unidad del remuestreo es el partido, como en la B.

**Cuánto depende de posiciones extrapoladas.** Las opciones ya exigen al compañero detectado, pero los defensores que disputan el punto pueden estar extrapolados. En cada cuadro se guarda la fracción del control en los puntos de las opciones que aportan jugadores extrapolados. C1, C2 y C3 se repiten con las acciones o posesiones en que esa fracción es menor de 5 % en los dos cuadros.

**Comprobación con las opciones de SkillCorner.** Las opciones de pase de SkillCorner (`passing_option`) tienen cuadro de inicio y de fin. Para cada acción se cuentan las opciones de SkillCorner de la misma posesión vigentes en el cuadro de antes y en el de después, y se repite C1 con esa cuenta. Si las dos medidas dan signos distintos, se reporta así.

**Lo que no se hace.** No se clasifican jugadores ni equipos. No se asocian las opciones cerradas con la recuperación u otros resultados de la posesión, porque la pregunta es cuántas opciones se cierran. Nada de esto habla de la Serie A.
