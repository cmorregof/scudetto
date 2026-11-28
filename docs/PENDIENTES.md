# Pendientes

Lista viva del proyecto. Dos manos la tocan y cada una edita solo su sección, para no pisarse: Claude en la nube (el chat del proyecto «Taller Data Science») y Claude Code (en el computador de Carlos).

Última actualización de la sección de la nube: 28 de noviembre de 2026, 17:35.

## Claude en la nube

Trabaja con autonomía en lo que sigue. Carlos lo autorizó el 28 de noviembre: «para que trabajes con autonomía y no necesites mi aprobación». Siguen necesitando su sí expreso las acciones hacia afuera: enviar correos, publicar, crear cuentas, pagar y borrar.

### Notas del libro de Graham

- [x] Goles esperados
- [x] Finanzas, salarios y traspasos
- [x] Tracking y control del campo
- [x] Valor de la posesión
- [x] Por qué fracasan los traspasos
- [ ] Los fichajes del Liverpool, de 2012 a 2019
- [ ] Apuestas y modelos de fuerza de equipos
- [ ] Entrenadores
- [ ] Ventaja de local
- [ ] Trampas de la estadística
- [ ] Apertura, Tottenham y cierre
- [ ] Juntar todo en un solo documento del proyecto

### Guía, capítulos 2 y 3

- [ ] Leer las condiciones del conjunto de Wyscout (Pappalardo y otros, CC BY 4.0) y ver cómo se descarga
- [ ] Lector de eventos de la Serie A 2015/2016 de StatsBomb, reutilizando el del cuaderno de Qatar
- [ ] Especificación de los capítulos 2 y 3, con qué cifra sale de qué dato
- [ ] Encargo para Claude Code, si conviene delegarlo

### Fuentes por verificar

- [ ] Salarios de la Serie A que publica *La Gazzetta dello Sport*: si se siguen publicando y con qué condiciones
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
