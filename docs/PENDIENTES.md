# Pendientes

Lista viva del proyecto. Dos manos la tocan y cada una edita solo su sección, para no pisarse: Claude en la nube (el chat del proyecto «Taller Data Science») y Claude Code (en el computador de Carlos).

Última actualización de la sección de la nube: 29 de noviembre de 2026, 15:36.

## Claude en la nube

Trabaja con autonomía en lo que sigue. Carlos lo autorizó el 28 de noviembre: «para que trabajes con autonomía y no necesites mi aprobación». Siguen necesitando su sí expreso las acciones hacia afuera: enviar correos, publicar, crear cuentas, pagar y borrar.

### Notas del libro de Graham

- [x] Goles esperados
- [x] Finanzas, salarios y traspasos
- [x] Tracking y control del campo
- [x] Valor de la posesión
- [x] Por qué fracasan los traspasos
- [x] Los fichajes del Liverpool, de 2012 a 2019
- [x] Apuestas y modelos de fuerza de equipos
- [x] Entrenadores
- [x] Ventaja de local
- [x] Trampas de la estadística
- [x] Apertura, Tottenham y cierre
- [x] Juntar todo en un solo documento del proyecto. Es `claude/notas-graham-completas.md`, ordenado por pieza del proyecto. Deja abiertas tres decisiones para la regla de recomendación: mínimo de minutos, tratamiento de la edad y candidatos de otras ligas

### Guía, capítulos 2 y 3

- [ ] Leer las condiciones del conjunto de Wyscout (Pappalardo y otros, CC BY 4.0) y ver cómo se descarga
- [ ] Lector de eventos de la Serie A 2015/2016 de StatsBomb, reutilizando el del cuaderno de Qatar
- [ ] Especificación de los capítulos 2 y 3, con qué cifra sale de qué dato
- [ ] Encargo para Claude Code, si conviene delegarlo

### Puntos sobre lo esperado (pedido por Carlos el 29 de noviembre, por llamada)

Pieza del capítulo 4 y post. Sale de las notas de Graham sobre entrenadores.

- [ ] Especificación. Para cada equipo y temporada de la Serie A, puntos esperados y puntos obtenidos. El esperado de un partido es 3 por la probabilidad de ganar más 1 por la de empatar, y el de la temporada es la suma. Hay que fijar de antemano cuál esperado se usa: el de pretemporada, con la fuerza congelada antes de la jornada 1, o el de partido a partido, con la fuerza actualizada antes de cada jornada. Dan respuestas distintas y hay que reportar las dos
- [ ] Percentil de cada temporada, simulando la temporada con las probabilidades de cada partido
- [ ] Desviación típica de los puntos alrededor de lo esperado en la Serie A. Graham da unos 7,5 para la liga inglesa
- [ ] Las temporadas más alejadas de lo esperado y qué pasó al año siguiente
- [ ] Salvedad que debe ir escrita: el esperado es el del modelo, que solo ve marcadores. Para tener también el del mercado hacen falta cuotas, y queda por confirmar una fuente con condiciones claras
- [ ] Encargo para Claude Code, cuando la especificación esté fija

### Protocolo de recomendación de jugadores (pedido por Carlos el 29 de noviembre, por llamada)

Carlos pidió incorporar a la estrategia el proceso de fichajes que describe Graham, mejorado. El primer borrador está en el proyecto, en `claude/protocolo-de-recomendacion.md`, con nueve pasos.

- [x] Borrador 1
- [x] Cuatro decisiones de Carlos, tomadas el 29 de noviembre por llamada. Mínimo de 2.500 minutos, con lista aparte de 1.500 a 2.500. Tres franjas de edad y ninguna excluida: de 21 a 25, de 26 a 29 y de 30 en adelante, esta última con la última temporada y horizonte corto. Solo Serie A por ahora. El método se demuestra sobre 2015/16. Están en el borrador 2
- [ ] Fuente de eventos recientes con condiciones claras, para una recomendación actual
- [x] Modelo de fuerza entre ligas, búsqueda de fuentes. Hecha el 29 de noviembre. openfootball tiene repositorios hermanos con la misma licencia y formato. El punto débil son las copas europeas: la Europa League solo está desde 2020/21. La lista de pendientes para Claude Code está en `docs/ENCARGO_FUERZA_ENTRE_LIGAS.md`, en espera de que Carlos diga cuándo se entrega
- [ ] Llave de Sportmonks. El `.env` de `proyectos/futbol/` en la carpeta del taller no contiene una llave: tiene el texto de un comando pegado. Sportmonks respondió 401. Falta comprobar el `.env` de `scudetto` y, si tampoco sirve, que Carlos copie la llave de nuevo. Después, una consulta para ver qué ligas y temporadas cubre el plan
- [ ] Especificación, con qué cifra sale de qué dato
- [ ] Prueba del método sobre la Serie A 2015/16, con datos hasta el invierno y revisión contra lo que pasó después

### Entrenador del Milan (pedido por Carlos el 29 de noviembre, por llamada)

- [x] Búsqueda de la línea de tiempo y de los datos disponibles. Diez tramos en tres ligas. La especificación y los pendientes están en `docs/ENCARGO_ENTRENADOR.md`. **Carlos dio el visto bueno el 29 de noviembre por llamada: Claude Code puede tomarlo**, después de la parte común con el encargo entre ligas
- [ ] Verificar las fechas de los tramos antes de calcular
- [ ] Comparte lector y tabla de alias con el encargo entre ligas. Conviene hacer esa parte común primero

### Corte nuevo del pronóstico de 2026/27 (pedido por Carlos el 29 de noviembre, por llamada)

Carlos pidió poner el pronóstico al día con marcadores leídos de Wikipedia, para citarlo en la carta al Milan.

- [x] Marcadores de las jornadas 1 a 13, con 126 partidos, en `fuentes/serie_a_2026-27_wikipedia.csv`. Fuente, revisión, licencia y comprobaciones en `fuentes/README.md`. Coincide con los 50 partidos de openfootball y con la tabla de posiciones de la página en 18 de 20 equipos
- [ ] Falta Roma contra Monza de la jornada 13, que la tabla ya cuenta y el calendario no mostraba. Y los tres partidos de esa jornada que no se habían jugado
- [ ] **Para Claude Code.** Leer ese archivo como fuente adicional de 2026/27, sin tocar el pronóstico registrado (`6562028`, corte del 20 de septiembre). Correr un corte nuevo con su propio commit de registro previo, guardarlo aparte en `resultados/` y mostrarlo en la aplicación como «corte del 29 de noviembre», junto al registrado. Decir en pantalla que la fuente es Wikipedia y que la jornada 13 está incompleta
- [ ] Revisar el corte nuevo antes de citarlo en la carta
- [x] Encargo para una sesión remota de Claude Code, en `docs/ENCARGO_SESION_REMOTA.md`. Ordena tres tareas: el corte nuevo, la parte común de lector y nombres, y el estudio del entrenador

### Fuentes por verificar

- [x] Masa salarial de la Serie A. Calcio e Finanza publica una estimación por club para 2026/27, sin condiciones de reutilización en la página y con totales que no cuadran entre sí. Falta una fuente con temporadas anteriores, sin la cual no se puede validar su uso en el modelo
- [ ] Understat: si volvió a estar en línea y qué dicen sus condiciones. Seguía fuera de línea el 29 de noviembre a las 13:45: la página de la Serie A solo muestra un aviso de que volverá pronto
- [ ] Referencias históricas que cita Graham (experimento de 1962, artículo de 1997), antes de citarlas en la guía. Las fichas completas, tal como las da el libro, están en el bloque de apertura, Tottenham y cierre de las notas. Falta verificarlas contra la fuente

### Convocatorias y correos

- [ ] Martes 1 de diciembre, 9:00: leer la página del hackatón del MIT Sloan. Queda programado
- [x] Respuesta de Sportmonks al permiso de publicación. Llegó el 28 de noviembre, con un sí. Ver `docs/PERMISOS.md`
- [ ] Respuesta de PySport a la inscripción tardía en el Analytics Cup. Enviado el 28 de noviembre

### Revisión del trabajo de Claude Code

- [x] Paso 1, reglas de la liga. Leído el 28 de noviembre. Ver «Observaciones»
- [x] Pasos 2 y 3, y la validación en 2024/25. Leídos los resultados el 28 de noviembre. Ver «Observaciones»
- [x] Paso 4, validación. La prueba ya se midió, una vez, con el sí de Carlos
- [x] Entrega del 29 de noviembre, simulador y vitrina. Revisada a las 09:59 sobre `main`. Ver «Revisión del 29 de noviembre», abajo
- [ ] Vistas de la aplicación desplegada, miradas como imagen
- [ ] Tracking: documentos de las preguntas A y B, y sus figuras
- [ ] Cuaderno del capítulo 1

**Revisión del 29 de noviembre.**

- Pruebas en un clon limpio, con Python 3.13 y pandas 3.0.5, que no son las versiones fijadas: 140 pasan y 5 se saltan. Tres se saltan por falta de CmdStan y dos por falta de los datos de SkillCorner. Las pruebas de Stan no quedaron comprobadas desde la nube.
- Cifras. La tabla de la prueba y las comparaciones pareadas de `docs/INFORME_SIMULADOR.md` coinciden con `resultados/prueba/metricas.csv` y `comparacion.csv`. Las del pronóstico de 2026/27 coinciden con `resultados/probabilidades.csv`, las de la evolución de 2025/26 con `resultados/evolucion.csv` y la cobertura del intervalo con `resultados/simulacion/cobertura_puntos_retrospectiva.csv`. Se cotejaron unas treinta cifras y no hubo diferencias.
- Figura del README, vista como imagen. Usa la paleta acordada y dice lo mismo que el texto.
- El README en inglés cuenta el resultado sin adornarlo: empate por intervalos y Dixon y Coles algo mejor en la comparación pareada.
- **Para Carlos.** El pronóstico de 2026/27 ve 50 partidos, hasta el 20 de septiembre, y hoy es 29 de noviembre. La aplicación lo dice. Aun así, para un club el número que se ve es el de un pronóstico de cinco jornadas. Antes de enviar el enlace conviene decidir si se añade un corte nuevo con datos al día, sin tocar el registrado. La fuente abierta no se actualiza desde el 21 de septiembre, así que el corte nuevo pediría los datos de Sportmonks.

## Claude Code

Sigue `docs/ENCARGO_CLAUDE_CODE.md` y después `docs/ENCARGO_TRACKING.md`. Marca aquí cada paso al terminarlo.

### Simulador

- [x] Paso 1 · Reglas de la liga y tabla
- [x] Paso 2 · Referencias ingenuas
- [x] Paso 3 · Dixon y Coles
- [x] Paso 4 · Validación hacia adelante
- [x] Paso 5 · Modelo bayesiano jerárquico, con PyMC y con Stan
- [x] Paso 6 · Simulación y pronóstico registrado de 2026/27
- [ ] Paso 7 · Aplicación. Desplegada y con tres páginas. Falta que Carlos vea las vistas y apruebe el texto
- [x] Paso 8 · Cuaderno e informe. El informe está en `docs/INFORME_SIMULADOR.md` y el cuaderno del capítulo 1 en `cuadernos/01_cuantos_puntos_hacen_falta.ipynb` (`3223cf5`)

### Tracking

- [x] Paso 1 · Lector y fracción de posiciones detectadas
- [x] Paso 2 · Velocidades
- [x] Paso 3 · Control del campo
- [x] Pregunta A · Confiabilidad del tracking de TV. Ver `docs/TRACKING_A_CONFIABILIDAD.md`
- [x] Pregunta B · El espacio que le quitan al poseedor. Ver `docs/TRACKING_B_ESPACIO.md`
- [x] Pregunta C · La presión que tapa pases. Ver `docs/TRACKING_C_PRESION.md`. Respondible en parte: mide la marca sobre los compañeros cercanos, no las líneas de pase
- [x] Entrega · Cuadernos `cuadernos/02` a `04`, `docs/INFORME_TRACKING.md` y `docs/GUION_VIDEO_TRACKING.md`. Falta que Carlos lea el informe y el guion, y que grabe el video

### Coordinación del 29 de noviembre

Carlos dio el visto bueno para medir 2025/26 y viajó. Una sesión coordinadora reparte el trabajo en tres carriles, cada uno en su rama y su worktree, y fusiona a `main` solo lo que pasa todas las pruebas.

- [x] Paso 0. `app/Inicio.py` y `requirements.txt` en `main`, commit `5b4299c`. La aplicación lee `resultados/validacion/metricas.csv` y se probó en local.
- [x] Carril 1, simulador. En `main` con la fusión `94cfdd9`. Trae la tabla final real de 2025/26, la evolución por jornada de 2025/26 y 2026/27, la comprobación retrospectiva desde la jornada 13 de once temporadas y el pronóstico registrado de 2026/27. El preregistro es `6562028` y el corte es el 20 de septiembre de 2026, con 50 partidos. El informe está en `docs/INFORME_SIMULADOR.md`.
- [x] Carril 2, vitrina. README en inglés con figura (`e6cff52`) y tres páginas: comparación de modelos, carrera por el título y pronóstico de 2026/27 (`c7a75fa`). Quedan ajustes menores con los datos reales, en curso.
- [x] Carril 4, diseño, abierto a pedido de Carlos. Sistema visual, portada y estilo de las tres páginas (`3c81737` y `884a13c`).
- [x] Carril 3, tracking, hasta la pregunta B. La A entró en la fusión `543257c` y la B en la que sigue a `3be01d9`. En la B, con más espacio delante, el poseedor pierde menos el balón y juega menos hacia atrás, y no remata más. El resultado no cambia al quedarse solo con las acciones de jugadores relevantes detectados. Es asociación y no efecto causal.
- [x] Arreglo en producción. Streamlit Cloud dejaba en memoria la versión vieja de `app/comun.py` después de cada actualización, y la página del pronóstico fallaba. Desde `9b3e53a` la aplicación vuelve a cargar sus módulos si cambiaron en disco, así que no hace falta reiniciarla.

**Lo que falta.**

- Que Carlos lea `docs/INFORME_SIMULADOR.md` y los textos de la aplicación.
- ~~El cuaderno del capítulo 1.~~ Hecho en `3223cf5`.
- ~~La pregunta C del tracking y la entrega.~~ Hechas en el cierre, ver abajo.
- Decisión para la C, tomada sin Carlos. Las «opciones de pase» de SkillCorner salen de un modelo del proveedor (`passing_option_score` mayor que 0,6), así que medirlas mediría en parte ese modelo. La C se hará con opciones definidas por nuestro control del campo sobre compañeros detectados a menos de 20 m del poseedor, y las de SkillCorner quedan como comprobación de sensibilidad.
- El carril 3 leyó en la web el README de SkillCorner/opendata, la especificación de eventos dinámicos que ese README enlaza (un PDF fuera de GitHub, del 16 de febrero de 2025) y la licencia de LaurieOnTracking. Solo leyó documentación y no descargó datos. Quedan por confirmar la diferencia entre `direct_regain` e `indirect_regain` y el sentido de la zona de las acciones defensivas.
- `resultados/prueba/meta.json` no trae `commit_del_codigo`. El código que corrió la prueba es `cd160ff`, y el archivo no se tocó.

**Lo que necesita a Carlos.**

- Leer el resultado de la prueba antes de citarlo. En 2025/26 el jerárquico queda empatado con los demás según sus intervalos, pero en la comparación pareada Dixon y Coles le gana por poco: +0,0029 de RPS, con intervalo de 0,00001 a 0,0056. El README y la aplicación lo dicen así.
- Conseguir el glosario de eventos dinámicos de SkillCorner si la lectura pública de GitHub no alcanza. Sin él, varias marcas quedan por confirmar.

**Decisiones tomadas sin Carlos.**

1. El jerárquico se ajusta con Stan en la medición y en la simulación. Así entró a la validación de 2024/25, y PyMC ya dio posteriores compatibles con un umbral de 0,1 desviaciones estándar (`resultados/jerarquico/comparacion_meta_8000.json`). PyMC no se vuelve a correr.
2. El jerárquico es el modelo principal porque Carlos lo pidió. En la validación de 2024/25 no le gana a los demás: su RPS es 0,1901 y el intervalo de cada modelo abarca a los otros. Eso se reporta tal cual.
3. La prueba de 2025/26 ya está medida y no se repite. La midió una sola vez la sesión «Encargo Claude Code», con el sí de Carlos en su chat, a las 07:36 y antes de que llegara esta coordinación. Los resultados están en `resultados/prueba/` (commit `5d444de`), y su `meta.json` registra el commit previo `cd160ff`, cuyo único cambio sobre `6b90c61` son notas de este archivo. Por eso el preregistro previsto aquí no se hizo para la prueba. El carril 1 solo saca de 2025/26 la tabla final real y la evolución por jornada, que es una simulación nueva hecha después de la medición y así se declara. El pronóstico de 2026/27 sí lleva su commit de preregistro antes de correrse.
4. La evolución de las probabilidades por jornada de 2025/26 se calculó con ajustes nuevos del jerárquico, uno por corte, después de medir la prueba. No cambia ninguna métrica de la prueba, y el commit `3f6d17b` y la aplicación lo dicen.
5. Contrato nuevo en `resultados/`, además del de `docs/ENCARGO_CLAUDE_CODE.md`: `evolucion.csv` (probabilidades por jornada y equipo), `prueba/posicion_final.csv`, y una columna `evento` en `calibracion.csv`.
6. La aplicación vive en `app/Inicio.py`, y `requirements.txt` va en la raíz. Así lo pidió Carlos hoy, aunque el encargo decía `app/app.py` y `app/requirements.txt`. Las páginas están en `app/paginas/` y no en `app/pages/`, porque esa carpeta hacía que Streamlit mostrara «Page not found» al abrir un enlace directo.
7. Corridas pesadas. Un candado de directorio en la carpeta temporal de la sesión deja correr una sola a la vez entre Stan y tracking. El simulador tiene prioridad y el tracking suelta el candado cada 20 minutos como mucho.
8. Datos. La copia de `openfootball/italy` en el commit `48954d1` estaba solo en otro worktree. Se copió a `datos/` del clon principal, que pesa 2,8 MB, y los worktrees la enlazan. No se descargó nada.
9. Las pruebas de Stan se saltan si Python corre sin activar el entorno, porque cmdstanpy no encuentra CmdStan. Con `conda run -n scudetto python -m pytest -q pruebas` pasan todas. En `main`, después de los tres carriles, son 132 con los datos enlazados.

### Cierre del 29 de noviembre

Una sesión de cierre revisó todo lo que estaba en `main` (desde `ea2aae0`) y terminó lo que faltaba, sin preguntar a Carlos. Cada decisión queda anotada aquí.

**Bloque 1 · Revisión de lo que estaba en `main`.**

- La suite pasa en un clon limpio de la rama, con los datos enlazados: 141 pruebas en 108 s.
- La aplicación en vivo carga sus cuatro páginas a 1280 px y a 390 px, sin errores y sin desplazamiento horizontal. Toda cifra en pantalla se arma con archivos de `resultados/`.
- Un texto de la aplicación decía que la configuración de la prueba se fijó «en el commit `cd160ff`». Los hiperparámetros se fijaron en `6b90c61`, y `cd160ff` es el commit previo a la corrida, que los contiene. La página dice ahora que el código y la configuración son los de `cd160ff`, registrado antes de la corrida.
- El README decía que las páginas estaban en `app/pages/`. Están en `app/paginas/`.
- Cifras de los informes corregidas en el texto, sin tocar ningún archivo de resultados:
  - `INFORME_SIMULADOR.md`. El R-hat máximo de la retrospectiva es 1,0023 y no 1,0024. Las tres variantes de local quedan «a unas 0,0001» entre sí, porque la distancia es 0,000101. La mejora del Brier es mayor en la Champions y menor en el descenso solo en proporción, así que se agregó «en proporción». Las medias de la versión básica se separaban «hasta» 0,05 desviaciones estándar, que es el máximo y no lo típico. Los 279 y 40 segundos ahora citan `resultados/validacion/rejilla.csv`.
  - `TRACKING_A_CONFIABILIDAD.md`. La fracción con todos los jugadores de más de 5 % detectados es 62,4 % (10.885 de 17.430) y no 62,5 %, en los dos lugares donde aparece. El salto al reaparecer «no pasa de» 0,5 m en el 90 % de los casos, porque en el tramo más corto el percentil 90 es 0,5 m. El área y el largo del bloque con solo detectadas son los de las acciones defensivas y no los de la muestra de cuadros, y el texto ahora lo dice. La sensibilidad con 5 m en acciones de «jugadores relevantes detectados» usa el umbral de 1 %, y el texto ahora lo dice.
- Estilo. El resumen de `INFORME_SIMULADOR.md` tenía siete cifras y ahora tiene menos. Las demás siguen en el cuerpo. Se partió una frase con punto y coma y se quitó un cierre de párrafo sin contenido. En el README se partió una frase larga. Ninguna cifra, salvedad ni nivel de evidencia cambió.

**Preguntas para Carlos del bloque 1.**

- `INFORME_SIMULADOR.md` dice que `tabla.py` arma una tabla «en unos 0,3 milisegundos». Esa cifra no está en ningún archivo. Queda como está hasta que digas si se mide y se guarda, o si se quita.
- Las preguntas A y B cuentan distinto las acciones medibles: 17.430 en la A y 17.438 en la B. Cada cifra cuadra con su archivo. El origen de la diferencia está por confirmar, y no se tocó.
- Los conteos 226 y 589 de la B y la cifra de 56,6 % del encargo no tienen clave propia en `resultados/tracking/`. Los dos primeros salen de contar `espacio_acciones.csv`.

**Bloque 2 · Cuaderno del capítulo 1.**

- Mientras esta sesión lo escribía, la sesión «Encargo Claude Code» subió a `main` su propio cuaderno del capítulo 1 (`3223cf5`, 09:36), con `cuadernos/capitulo1.py`, `resultados/capitulo1/` y cuatro pruebas. Decisión: queda el suyo, porque ya estaba en `main` y cubre lo pedido. Mide cada umbral de dos maneras, lo que hizo quien lo logró y lo que habría bastado, y agrega la curva de suficiencia y los puntos por puesto. La versión de esta sesión no se subió.
- Revisión. `jupyter nbconvert --execute` lo reproduce: todos los archivos de `resultados/capitulo1/` y las tres figuras salen idénticos byte a byte, y solo cambian las marcas de tiempo del cuaderno. Las figuras usan la paleta. Pesa 205 kB.
- Estilo. Se cambió una frase con dos puntos dramáticos en el primer bloque de texto, sin volver a ejecutar el cuaderno.
- Idea para Carlos, no hecha. El capítulo mide cuánto varían los umbrales. No mide cuánto se repiten los puntos de un mismo equipo de un año al siguiente, que también responde a «cuánto varían de un año a otro». Si lo quieres, es una sección corta sobre las mismas tablas.

**Bloque 3 · Pregunta C del tracking.**

- Hecha con la definición fijada por la coordinación: opciones de pase con nuestro control del campo sobre compañeros de campo detectados a menos de 20 m del poseedor, y las `passing_option` de SkillCorner como sensibilidad. Código en `tracking/presion.py`, resultados en `resultados/tracking/presion_*`, informe en `docs/TRACKING_C_PRESION.md` y 13 pruebas en `pruebas/test_tracking_presion.py`.
- Decisión: una opción está abierta con un control de 0,7 o más, y no de 0,5. Con los dos quietos, el modelo da 0,5 solo si el defensor está encima del compañero, así que con 0,5 casi ninguna opción quedaría cerrada. El umbral se fijó con ese caso de respuesta conocida antes de medir. Los umbrales de 0,5 y 0,9 y el control medio quedan como sensibilidad.
- Decisión: el poseedor no cuenta para controlar el punto de un compañero, porque no puede recibir su propio pase. La primera pasada lo contaba. Se corrigió antes de correr ningún modelo, aunque después de ver las medias descriptivas de esa pasada, y la pasada se repitió entera.
- Decisión: los porteros no cuentan como opción, porque están detectados en el 17,6 % de sus posiciones.
- Análisis añadido. La comparación del cambio de opciones en posesiones con y sin acción defensiva, controlada por duración, viene del plan que la sesión «Encargo Claude Code» subió y retiró (`3ee03aa` y `307319d`). Se agregó después de fijar las demás, y el informe lo dice.
- Resultado. La presión cercana no se asocia con menos opciones cercanas. Se asocia con más compañeros cerca y con una fracción libre apenas menor, 1,3 puntos sobre 57,7 %. En la comparación con posesiones sin acción, nuestra medida no ve diferencia y la de SkillCorner ve una pérdida pequeña, −0,05 opciones. Los resultados no cambian con solo jugadores relevantes detectados.
- Lo que no se puede medir. Las líneas de pase cerradas, porque el modelo de Spearman mide el control en un punto y, con sus parámetros, nadie llega a un punto antes de 0,7 s, cuando el balón ya recorrió 10,5 m.
- La pasada sobre los cuadros tarda unos 3 minutos y el análisis unos 2. El análisis usa un remuestreo con las filas agrupadas una sola vez, que sortea los mismos partidos que el de la B. Una prueba lo comprueba.

**Bloque 4 · Entrega del tracking.**

- Un cuaderno por pregunta: `cuadernos/02_tracking_a_confiabilidad.ipynb`, `03_tracking_b_espacio.ipynb` y `04_tracking_c_presion.ipynb`. Leen solo `resultados/tracking/`, comprueban cifras contra las tablas por acción y vuelven a dibujar las figuras, que salen idénticas byte a byte. Las pasadas pesadas sobre los cuadros quedan como órdenes escritas en cada cuaderno, porque tardan y leen 2 GB. `pruebas/test_cuadernos_tracking.py` ejecuta los tres sin reescribir figuras.
- `docs/INFORME_TRACKING.md`, con tres partes de 503, 455 y unas 650 palabras y dos figuras como máximo cada una. Cada parte dice cuánto del control aportan posiciones extrapoladas y compara con la muestra de jugadores relevantes detectados.
- `docs/GUION_VIDEO_TRACKING.md`, unas 370 palabras habladas sobre la B, con las figuras que van en pantalla. Una toma está marcada «por grabar».
- Crédito a SkillCorner y a PySport en el informe, en los cuadernos y en una sección nueva del README. El README también dice ahora que el capítulo 1 tiene cuaderno y que el tracking respondió sus tres preguntas.

**Preguntas para Carlos de los bloques 3 y 4.**

- Si el video va en inglés para el Analytics Cup. El guion está en español.
- Si quieres una C completa con líneas de pase. Pediría un modelo de intercepción calibrado, que no existe en el proyecto.
- Leer el informe y el guion antes de mostrarlos.

**Bloque 5 · Cierre.** Las casillas de «Simulador» y «Tracking» quedaron al día: el paso 8 del simulador, la pregunta C y la entrega están hechos. El paso 7 sigue abierto hasta que apruebes los textos de la aplicación. Esta sesión no publicó nada, no envió correos, no creó cuentas y no borró nada fuera del repositorio. No quedó ninguna acción hacia afuera pendiente de su parte.

### Corte nuevo del pronóstico de 2026/27, 29 de noviembre

Tarea 1 de `docs/ENCARGO_SESION_REMOTA.md`. La hizo Claude Code en el Mac de Carlos y no en una máquina remota, porque el pedido llegó a esta sesión. El entorno `scudetto` ya existía y coincide con `entorno.yml`, los datos estaban en el commit fijado y no se descargó nada. Las pruebas pasaron antes de empezar, 162 y ninguna saltada.

- [x] Jornada 13. Se leyó Roma contra Monza, 4-0, de la revisión 153602364 del artículo. Como contra Juventus, Cagliari contra Milan y Lecce contra Atalanta no tenían marcador en el calendario y quedaron fuera. El archivo tiene 127 partidos
- [x] `herramientas/leer_calendario_wikipedia.py` lee una revisión fija por la API y repite las tres comprobaciones. Reprodujo sin diferencias los 126 partidos de la primera lectura. Con 127 partidos la tabla recalculada coincide con la de la página en los 20 equipos. `fuentes/README.md` quedó al día
- [x] El lector acepta una fuente adicional para 2026/27 (`leer_todo(raiz, adicional=True)`). Sin ella todo sale como antes. Una prueba comprueba que los 50 partidos de openfootball salen idénticos
- [x] Registro previo en `72f3cc7` y resultados en `6313f81`, una sola corrida. Mismo modelo, hiperparámetros, sorteos y semilla del registrado. Sin divergencias, R-hat máximo 1,0019
- [x] Resultados en `resultados/corte_2026-11-29/`. El pronóstico registrado y `resultados/prueba/` no se tocaron
- [x] La página del pronóstico muestra los dos cortes lado a lado, cada uno con su fecha. Dice que la fuente del nuevo es Wikipedia y nombra los tres partidos que faltan de la jornada 13. Se revisó en el navegador
- [x] Sección nueva en `docs/INFORME_SIMULADOR.md` y dos líneas en el README

**La cifra del Milan** (`resultados/corte_2026-11-29/probabilidades.csv`). Probabilidad de terminar entre los cuatro primeros: 0,597, frente a 0,460 en el corte registrado. Título: 0,033. Puntos finales: mediana de 72, con intervalo del 5 al 95 % de 60 a 83. Corte del 29 de noviembre de 2026, con 127 partidos de la liga y 12 del Milan.

**Decisiones tomadas sin preguntar.**

- El corte se corrió con lo que traía la fuente a las 15:43 de Colombia, sin esperar el final de Como contra Juventus. El encargo dice que un partido sin marcador queda fuera y se dice.
- La fecha de corte es el 29 de noviembre, que es la del último partido con marcador. Como contra Juventus es de ese día y no entra. `meta.json` lo dice en `criterio_de_corte` y en `partidos_sin_marcador`.
- En `partidos_sin_marcador`, `fecha_prevista` es la del calendario de openfootball, que pone toda la jornada el 29. Las fechas reales de Cagliari contra Milan y Lecce contra Atalanta son del 30, según Wikipedia.
- El archivo guarda la mediana de puntos y los percentiles 5 y 95, igual que el registrado. No guarda la media.
- No se rehízo la evolución por jornada de 2026/27. `resultados/evolucion.csv` sigue con las jornadas 0 a 5 del registrado.
- En la aplicación, el detalle de la página arranca en el pronóstico registrado y el lector cambia al corte nuevo con un selector.

**Para Carlos.**

- Revisar el corte antes de citarlo en la carta. La cifra del Milan no ve su partido contra el Cagliari ni Como contra Juventus, que enfrenta a dos rivales directos por los cuatro primeros puestos.
- Decidir si se corre otro corte cuando termine la jornada 13. Sería `resultados/corte_2026-11-30/`, con su propio registro previo.
- Las tareas 2 y 3 del encargo esperaban esta revisión. Carlos dijo «Sí, sigue» el 1 de diciembre y la tarea 2 está en la sección siguiente.

### Lector de otras ligas y nombres de clubes, 1 de diciembre

Tarea 2 de `docs/ENCARGO_SESION_REMOTA.md`: pendientes 1 a 8 de `docs/ENCARGO_FUERZA_ENTRE_LIGAS.md`, que son la parte común con `docs/ENCARGO_ENTRENADOR.md`. El detalle está en `docs/DATOS_EUROPA.md`. No se ajustó ningún modelo.

- [x] 1. Los ocho repositorios existen y tienen licencia CC0 1.0. Se leyó el `LICENSE.md` de cada uno
- [x] 2. Commits fijos en `herramientas/bajar_datos.sh`. Los ocho que proponía la búsqueda eran el último commit de su repositorio el 1 de diciembre
- [x] 3. Descarga con clon sin blobs y solo los archivos que se leen. Pesa 15 MB. El disco sigue al 96 %, con 19 GB libres
- [x] 4. El lector de la Serie A falla con la prórroga y los penaltis: deja el marcador dentro del nombre del visitante y da el partido por no jugado. Con el sufijo de país lee el partido y deja el país pegado al nombre. El lector nuevo, `simulador/europa.py`, entiende esos casos y tiene una prueba por cada uno. `simulador/datos.py` no cambió
- [x] 5. Los `.conf.txt` de Inglaterra son clasificaciones y se usan como comprobación. El archivo belga de 2026/27, con comentarios en neerlandés, se lee
- [x] 6. `simulador/clubes.py` y `simulador/reglas/clubes.csv`. Hay 1.631 clubes con identificador. La prueba obligatoria pasa
- [x] 7. Cada partido lleva competición y nivel. Son 34 competiciones y nueve niveles
- [x] 8. `resultados/europa/cobertura.csv`, con 476 filas y un estado que separa lo leído, lo que falta en la fuente y lo que no existía
- [ ] 9. Decir qué ligas quedan conectadas y desde cuándo. No era parte de esta tarea. Queda adelantado el conteo de partidos europeos por liga y temporada, en `resultados/europa/conexiones.csv`

**Lo que no era como decía la búsqueda.**

- A Bélgica le faltan 2021/22 y 2022/23. La carpeta `2021-22` del repositorio trae la temporada 2020/21, y así se lee.
- 2025/26 está incompleta en las segundas divisiones de Alemania, España, Francia, Austria e Italia, y en Bélgica. De esa temporada no hay Europa League ni Conference League.
- `openfootball/clubs` junta el CSKA Sofia con el CSKA 1948 Sofia, y Os Belenenses con la sociedad que se separó de él en 2018. Se separaron a mano.

**Decisiones tomadas sin preguntar.**

- El lector nuevo va en un módulo aparte y el de la Serie A queda intacto, para no tocar el código del pronóstico registrado. Una prueba comprueba que los dos dan los mismos partidos de la Serie A.
- El marcador de un partido con prórroga es el de los noventa minutos. La prórroga y los penaltis se guardan aparte.
- Se lee desde 2013/14, que es donde empieza `openfootball/italy`, aunque el modelo arranque en 2020/21.
- Entran la segunda división y la copa de cada país donde la fuente las trae. La tercera división y las ligas regionales no entran.
- Un club que solo aparece en una copa nacional y no está en `clubs` recibe su propio nombre como identificador. Son 556, con una mediana de dos partidos. En ligas y copas europeas eso es un error.
- Cuatro partidos de copa traen la prórroga repetida en el lugar del marcador de los noventa minutos. Ese marcador queda «por confirmar» y los partidos no entran en un modelo.
- `herramientas/bajar_datos.sh` baja ahora todo. Con `italia` baja solo lo que usa el simulador.

**Para Carlos.**

- Decidir qué hacer con los dos años que faltan de Bélgica. Sin 2021/22 ni 2022/23, sus clubes tienen partidos europeos esas temporadas y ningún partido de casa.
- La tarea 3, el entrenador, puede empezar. Portugal tiene 306 partidos por temporada de 2018/19 a 2025/26 e Inglaterra 380, y hay prueba de ello.

## De Carlos

- [ ] Elegir la licencia del repositorio
- [ ] Crear y conectar la cuenta de Streamlit Community Cloud, cuando Claude Code lo pida
- [x] Desplegar `app/Inicio.py` desde `main`. Hecho el 29 de noviembre en https://scudetto.streamlit.app/, y el enlace ya está en `README.md`
- [ ] Grabar el video de tres minutos de la pieza de tracking
- [ ] Decidir si la Champions se hace como simulación, reutilizando el simulador

## Observaciones

- **Paso 1 de Claude Code.** Trabajo sólido. Cada regla tiene su comunicado de la FIGC, las sanciones tienen fuente y las trece tablas finales coinciden con la referencia. Quedan tres «por confirmar» que no bloquean: la regla de desempate de 2013/14 a 2018/19, el formato exacto de 2022/23 y el quinto puesto de Champions.
- **Un punto para vigilar.** `pruebas/referencia/tablas_finales_wikipedia.csv` tiene licencia CC BY-SA 4.0. Esa licencia exige compartir igual lo derivado. Hay que tenerlo en cuenta al elegir la licencia del repositorio y dejarlo dicho en el README.
- **Validación en 2024/25.** Dixon y Coles y Elo quedan empatados: puntaje de probabilidad ordenada de 0,1894 y 0,1888, y el intervalo de la diferencia cruza el cero. Los dos le ganan con claridad a las frecuencias históricas, que dan 0,2288. Conclusión provisional: el modelo de goles no mejora a un Elo simple para predecir resultados. Su ventaja es que produce marcadores, que la simulación necesita para los desempates.
- **Para el capítulo 5 de la guía.** Las notas de Graham sobre traspasos dan tres condiciones para la regla de recomendación: rendimiento sostenido y no racha, comparación con quien ya juega en el puesto, y que el candidato ya haga lo que el equipo necesita.
- **Error en el lector, corregido el 29 de noviembre.** `simulador/datos.py` fechaba en 2019 los 124 partidos de la temporada 2019/20 que se jugaron entre junio y agosto de 2020, porque el archivo de origen trae esas fechas sin año. El error era de Claude en la nube. Ya está corregido y hay dos pruebas nuevas. **Afecta a todo lo que use fechas**: el orden de la validación hacia adelante, la ponderación temporal de Dixon y Coles, la ventana del jerárquico y el Elo. Claude Code debe volver a correr la validación en 2024/25 y la comparación entre PyMC y Stan. La temporada de prueba no se había medido, así que no se contaminó.
- **Ventaja de local en la Serie A.** La razón entre goles de local y de visitante bajó de cerca de 1,29 en 2013/14 a cerca de 1,11 en 2025/26. Un modelo con una sola ventaja de local para todo el periodo queda mal especificado. Conviene dejar que cambie con el tiempo o estimarla con una ventana reciente.
- **Puerta cerrada.** Los 124 partidos de 2019/20 jugados sin público dan una razón de 1,19, frente a 1,12 en los 256 anteriores. En esta muestra la ventaja de local no cayó sin público, al contrario de lo que Graham reporta para el promedio europeo. Es una muestra pequeña y no se le puso intervalo. La temporada 2020/21 también se jugó casi entera sin público y da 1,14.
- **Validación en 2024/25 con las fechas corregidas** (`resultados/validacion/metricas.csv`, commit `7abd1f0` y siguiente). Puntaje de probabilidad ordenada: promedio de modelos 0,1884; Elo con margen de goles 0,1885; Elo 0,1888; Dixon y Coles con ventaja de local variable 0,1895; Dixon y Coles 0,1896; jerárquico 0,1901; frecuencias históricas 0,2288. El orden es el esperado y las diferencias entre los seis primeros son de milésimas. El intervalo de cada uno abarca a los demás, así que siguen empatados. La corrección de fechas movió las cifras en la cuarta cifra decimal. La ventaja de local variable casi no cambia a Dixon y Coles.
- **Para la regla de recomendación, según el bloque de trampas de la estadística.** Pocas métricas y escritas de antemano. Ninguna medida de «goles decisivos», porque mide al equipo y no se repite. Antes de aceptar una métrica, comprobar que no esté midiendo al equipo en vez de al jugador.
