# Pendientes

Lista viva del proyecto. Dos manos la tocan y cada una edita solo su sección, para no pisarse: Claude en la nube (el chat del proyecto «Taller Data Science») y Claude Code (en el computador de Carlos).

Última actualización de la sección de la nube: 29 de noviembre de 2026, 09:50.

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

### Fuentes por verificar

- [x] Masa salarial de la Serie A. Calcio e Finanza publica una estimación por club para 2026/27, sin condiciones de reutilización en la página y con totales que no cuadran entre sí. Falta una fuente con temporadas anteriores, sin la cual no se puede validar su uso en el modelo
- [ ] Understat: si volvió a estar en línea y qué dicen sus condiciones
- [ ] Referencias históricas que cita Graham (experimento de 1962, artículo de 1997), antes de citarlas en la guía. Las fichas completas, tal como las da el libro, están en el bloque de apertura, Tottenham y cierre de las notas. Falta verificarlas contra la fuente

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
- [x] Paso 4 · Validación hacia adelante
- [x] Paso 5 · Modelo bayesiano jerárquico, con PyMC y con Stan
- [x] Paso 6 · Simulación y pronóstico registrado de 2026/27
- [ ] Paso 7 · Aplicación. Desplegada y con tres páginas. Falta que Carlos vea las vistas y apruebe el texto
- [ ] Paso 8 · Cuaderno e informe. El informe está en `docs/INFORME_SIMULADOR.md`. Falta el cuaderno

### Tracking

- [x] Paso 1 · Lector y fracción de posiciones detectadas
- [x] Paso 2 · Velocidades
- [x] Paso 3 · Control del campo
- [x] Pregunta A · Confiabilidad del tracking de TV. Ver `docs/TRACKING_A_CONFIABILIDAD.md`
- [x] Pregunta B · El espacio que le quitan al poseedor. Ver `docs/TRACKING_B_ESPACIO.md`
- [ ] Pregunta C · La presión que tapa pases, si la A lo permite
- [ ] Entrega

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
- El cuaderno del capítulo 1.
- La pregunta C del tracking y la entrega (un cuaderno por pregunta, `docs/INFORME_TRACKING.md` y el guion del video). Quedan para otra sesión, sin prisa.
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
