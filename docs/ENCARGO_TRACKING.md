# Encargo para Claude Code · La pieza de tracking

Fecha: 2026-11-28 · De: Carlos Manuel Orrego Franco · Para: Claude Code, en el clon local de `cmorregof/scudetto`

**Este encargo va en cola. Empieza cuando termine `docs/ENCARGO_CLAUDE_CODE.md`.**

## Para qué sirve

Las ofertas de empleo de clubes y proveedores de datos piden experiencia con datos de tracking más que cualquier otra cosa. Esta pieza la demuestra. Tiene forma de entrega de concurso, para que sirva en la próxima edición del Analytics Cup y como muestra de trabajo.

## Lee primero

1. `docs/PROPUESTA_TRACKING.md`: inventario de los datos, la pregunta y lo que no se podrá afirmar.
2. `docs/DISENO.md`, sección de la pieza 2.
3. El README de `SkillCorner/opendata` y el glosario de sus eventos dinámicos. Las marcas como `stop_possession_danger` o `reduce_possession_danger` son definiciones de SkillCorner. Hay que leerlas antes de interpretarlas.
4. La sección «Decisión», al final de `docs/PROPUESTA_TRACKING.md`. Carlos eligió tres preguntas, en orden: A, la confiabilidad del tracking de TV; B, el espacio que le quitan al poseedor; C, la presión que tapa pases. La C solo se hace si la A muestra que hay receptores detectados suficientes.

## Lo que ya está hecho

- Los datos están en `datos/skillcorner_opendata/`, bajados el 28 de noviembre de 2026 y verificados con `herramientas/skillcorner_tracking.sha256`. Son 20 partidos de la A-League australiana 2024/25. La carpeta `datos/` no se sube.
- `herramientas/bajar_tracking.sh` los vuelve a bajar y verifica las huellas.
- Inventario de eventos: 18.710 posesiones individuales, 17.445 acciones defensivas sobre el poseedor, 526 remates y 64 goles.

## Un hecho que condiciona todo

El tracking sale de la transmisión de TV. Una muestra de un cuadro de cada cien dio que, en promedio, el 56,6 % de las posiciones de jugadores están detectadas y el resto están extrapoladas. Por partido va de 49,5 % a 66,9 %.

Casi la mitad de las posiciones son estimaciones del proveedor. Ningún resultado puede presentarse sin decir de qué fracción de posiciones extrapoladas depende.

## Pasos

Un paso a la vez. Cada paso termina con pruebas que pasan, un commit y un aviso a Carlos.

1. **Lector.** `tracking/datos.py`, con pruebas. Carga un partido, une tracking y eventos por cuadro, y reporta por cuadro cuántos jugadores están detectados. Confirma la cifra de 56,6 % con todos los cuadros, y mírala por zona de la cancha y por cercanía al balón. Es probable que cerca del balón la detección sea mucho mayor. Ese número decide qué análisis son viables.
2. **Velocidades.** Derivadas de posición con suavizado. Reporta cuántas velocidades salen físicamente imposibles y qué se hizo con ellas.
3. **Control del campo.** `tracking/control.py`, a partir del método de Spearman y del código de LaurieOnTracking, con licencia MIT y con el crédito correspondiente. Pruebas con casos de respuesta conocida: dos jugadores quietos y simétricos, un jugador más rápido, un jugador que ya corre hacia el punto.
4. **Pregunta A.** El mapa de confiabilidad. Termina con una lista escrita de qué situaciones son analizables. Para y avisa.
5. **Pregunta B.** Une cada acción defensiva con el control del campo en su cuadro. Intervalos por bootstrap sobre partidos, porque las acciones de un mismo partido no son independientes. Controles por zona, fase de juego y marcador. Todo se repite usando solo cuadros con los jugadores relevantes detectados.
6. **Pregunta C.** Solo si la A lo permite. Si no, escribe por qué no es respondible con estos datos.
7. **Entrega.** Un cuaderno reproducible por pregunta, `docs/INFORME_TRACKING.md` con tres partes, cada una de menos de 1.000 palabras y con dos figuras como máximo, y el guion de un video de tres minutos sobre la B. El video lo graba Carlos.

## Reglas

1. Solo los datos de SkillCorner de esta carpeta. Ningún dato externo.
2. Asociación no es causalidad. Los defensores presionan más cuando la jugada ya les favorece. El informe lo dice.
3. Ninguna clasificación de jugadores individuales. Con 20 partidos no hay muestra. El análisis es de equipos y de tipos de acción.
4. Nada de lo que salga habla de la Serie A. Es la liga australiana.
5. Si el efecto buscado no aparece o queda dentro del ruido, se reporta así.
6. Código reproducible sin programas propietarios. Semillas y versiones fijas.
7. Crédito a SkillCorner y a PySport en el informe y en el README.
8. Paleta: rojo #D7263D, azul #1D4E89, morado #6C4AB6, gris #9AA5B1, fondo #FBFAF7. Sin tonos cafés. Revisa cada gráfica como imagen.
9. Texto en español, con el estilo de Carlos. Una idea por frase y conectores entre hechos. Prohibido: aforismos de cierre, «no es X, sino Y», dos puntos dramáticos, tríadas por reflejo, rayas para incisos, «crucial», «precisamente», «exactamente», «cabe destacar». Tutea a Carlos.
10. No leas ni imprimas `.env`. No subas nada de `datos/`. El disco de Carlos está al 96 %, así que no generes archivos intermedios grandes sin avisar.
11. Commits pequeños con mensaje en español. Push a `main` autorizado. Verifica `origin/main` después de cada push.

## Para y avisa cuando

- Termines el paso 1. La fracción de posiciones detectadas cerca del balón decide qué es viable.
- Termines la pregunta A, antes de empezar la B.
- Vayas a decidir si la C se hace.
- El control del campo no pase las pruebas de casos conocidos.
- El resultado dependa sobre todo de posiciones extrapoladas.
- Vayas a escribir el informe.

## Está hecho cuando

- [ ] Las pruebas pasan desde un clon limpio, después de `herramientas/bajar_tracking.sh`.
- [ ] El informe dice qué fracción de cada resultado depende de posiciones extrapoladas.
- [ ] El análisis se repitió sin posiciones extrapoladas y el informe compara los dos resultados.
- [ ] Carlos leyó el informe y el guion del video.
