# Pendientes

Lista viva del proyecto. Dos manos la tocan y cada una edita solo su sección, para no pisarse: Claude en la nube (el chat del proyecto «Taller Data Science») y Claude Code (en el computador de Carlos).

Última actualización de la sección de la nube: 29 de noviembre de 2026, 06:40.

## Claude en la nube

Trabaja con autonomía en lo que sigue. Carlos lo autorizó el 28 de noviembre: «para que trabajes con autonomía y no necesites mi aprobación». Siguen necesitando su sí expreso las acciones hacia afuera: enviar correos, publicar, crear cuentas, pagar y borrar.

### Notas del libro de Graham

- [x] Goles esperados
- [x] Finanzas, salarios y traspasos
- [x] Tracking y control del campo
- [x] Valor de la posesión
- [x] Por qué fracasan los traspasos
- [ ] Los fichajes del Liverpool, de 2012 a 2019
- [ ] Apuestas y modelos de fuerza de equipos. Primera mitad hecha el 29 de noviembre
- [ ] Entrenadores. Dos de tres secciones hechas el 29 de noviembre
- [x] Ventaja de local
- [ ] Trampas de la estadística. Tres de cuatro secciones hechas el 29 de noviembre
- [ ] Apertura, Tottenham y cierre
- [ ] Juntar todo en un solo documento del proyecto

### Guía, capítulos 2 y 3

- [ ] Leer las condiciones del conjunto de Wyscout (Pappalardo y otros, CC BY 4.0) y ver cómo se descarga
- [ ] Lector de eventos de la Serie A 2015/2016 de StatsBomb, reutilizando el del cuaderno de Qatar
- [ ] Especificación de los capítulos 2 y 3, con qué cifra sale de qué dato
- [ ] Encargo para Claude Code, si conviene delegarlo

### Fuentes por verificar

- [x] Masa salarial de la Serie A. Calcio e Finanza publica una estimación por club para 2026/27, sin condiciones de reutilización en la página y con totales que no cuadran entre sí. Falta una fuente con temporadas anteriores, sin la cual no se puede validar su uso en el modelo
- [ ] Understat: si volvió a estar en línea y qué dicen sus condiciones
- [ ] Referencias históricas que cita Graham (experimento de 1962, artículo de 1997), antes de citarlas en la guía

### Convocatorias y correos

- [ ] Martes 1 de diciembre, 9:00: leer la página del hackatón del MIT Sloan. Queda programado
- [x] Respuesta de Sportmonks al permiso de publicación. Llegó el 28 de noviembre, con un sí. Ver `docs/PERMISOS.md`
- [ ] Respuesta de PySport a la inscripción tardía en el Analytics Cup. Enviado el 28 de noviembre

### Revisión del trabajo de Claude Code

- [x] Paso 1, reglas de la liga. Leído el 28 de noviembre. Ver «Observaciones»
- [x] Pasos 2 y 3, y la validación en 2024/25. Leídos los resultados el 28 de noviembre. Ver «Observaciones»
- [ ] Paso 4, validación, antes de que mida la temporada de prueba

## Claude Code

Sigue `docs/ENCARGO_CLAUDE_CODE.md` y después `docs/ENCARGO_TRACKING.md`. Marca aquí cada paso al terminarlo.

### Simulador

- [x] Paso 1 · Reglas de la liga y tabla
- [x] Paso 2 · Referencias ingenuas
- [x] Paso 3 · Dixon y Coles
- [ ] Paso 4 · Validación hacia adelante
- [ ] Paso 5 · Modelo bayesiano jerárquico, con PyMC y con Stan
- [ ] Paso 6 · Simulación y pronóstico registrado de 2026/27
- [ ] Paso 7 · Aplicación
- [ ] Paso 8 · Cuaderno e informe

### Tracking

- [ ] Paso 1 · Lector y fracción de posiciones detectadas
- [ ] Paso 2 · Velocidades
- [ ] Paso 3 · Control del campo
- [ ] Pregunta A · Confiabilidad del tracking de TV
- [ ] Pregunta B · El espacio que le quitan al poseedor
- [ ] Pregunta C · La presión que tapa pases, si la A lo permite
- [ ] Entrega

## De Carlos

- [ ] Elegir la licencia del repositorio
- [ ] Crear y conectar la cuenta de Streamlit Community Cloud, cuando Claude Code lo pida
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
