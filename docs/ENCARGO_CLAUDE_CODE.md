# Encargo para Claude Code · El simulador de la Serie A, completo

Fecha: 2026-11-28 · De: Carlos Manuel Orrego Franco · Para: Claude Code, en el clon local de `cmorregof/scudetto`

## Para qué sirve

El simulador estima la probabilidad de que cada equipo gane el Scudetto, entre a la Champions o descienda, con su incertidumbre. Es la primera de las tres piezas de «La anatomía de un Scudetto» y produce el primer capítulo de la guía. Este encargo cubre todo lo que falta: modelos, validación, simulación, aplicación y despliegue.

Carlos quiere mostrar este trabajo a departamentos de datos de clubes. Las ofertas de empleo que se revisaron piden tres cosas que esta pieza debe demostrar: validación honesta, incertidumbre cuantificada y bien explicada, y una herramienta que use alguien no técnico.

## Lo que ya está hecho

- `simulador/datos.py` lee `openfootball/italy` y unifica los nombres de los clubes. `pruebas/test_datos.py` tiene seis pruebas que pasan.
- `herramientas/bajar_datos.sh` baja la fuente en una versión fija.
- Hay trece temporadas completas, de 2013/14 a 2025/26, con 380 partidos cada una. La temporada 2026/27 trae 50 partidos jugados.
- Dos partidos tienen resultado de despacho y van marcados con `despacho=True`.

## Lee primero

1. `README.md`, `docs/DISENO.md` y `docs/ESPECIFICACION_SIMULADOR.md`. La especificación manda. Si este encargo y la especificación se contradicen, detente y pregunta.
2. `simulador/datos.py` y `pruebas/test_datos.py`.
3. En `bibliografia/`, si Carlos ya movió allí los textos: `02_baio_2010_bayesian-hierarchical.pdf` y `03_ley_2019_ranking-poisson.pdf`. Dixon y Coles (1997) no está descargado. Impleméntalo desde la descripción de la especificación y de Ley y otros, y di qué variante quedó.

## Pasos

Un paso a la vez. Cada paso termina con pruebas que pasan, un commit y un aviso a Carlos.

### Paso 1 · Reglas de la liga

Verifica con fuente oficial, y anota la fuente en `docs/REGLAS.md`:

- Las reglas de desempate vigentes de la Serie A, incluida la regla del partido de desempate por el título o el descenso si aplica.
- Cuántos puestos dan Champions y cuántos descienden en 2026/27.
- Las sanciones de puntos de las trece temporadas, que no están en los datos.

Lo que no puedas confirmar se escribe «por confirmar». Con eso, implementa `simulador/tabla.py` y pruébalo contra la tabla final oficial de al menos tres temporadas.

### Paso 2 · Referencias ingenuas

`simulador/referencias.py`: frecuencias históricas de victoria local, empate y victoria visitante, y un Elo simple con ventaja de local. Sin ellas no se sabe si los modelos aportan algo.

### Paso 3 · Dixon y Coles

`simulador/dixon_coles.py`: Poisson con ataque y defensa por equipo, ventaja de local, corrección de marcadores bajos y ponderación temporal. Máxima verosimilitud. Los partidos de despacho se excluyen del ajuste de goles.

### Paso 4 · Validación hacia adelante

`simulador/validacion.py`:

- Selección con 2013/14 a 2023/24, validación en 2024/25, prueba en 2025/26.
- En cada jornada el modelo ve solo el pasado.
- Métricas: puntaje de probabilidad ordenada (RPS), log-verosimilitud del resultado y curva de calibración.
- Diferencia frente a las referencias, con intervalo por bootstrap sobre jornadas.

**La temporada 2025/26 se mide una sola vez**, cuando los hiperparámetros estén fijos y guardados con commit. Escribe ese commit antes de correr la prueba y cita su identificador en el informe. Si después cambias algo, no repitas la prueba. Dilo.

### Paso 5 · Modelo bayesiano jerárquico

`simulador/jerarquico_pymc.py` y `simulador/jerarquico_stan.py`, con el modelo de Baio y Blangiardo (2010), incluida la versión de mezcla que corrige el exceso de contracción. Carlos pidió las dos herramientas. Reporta:

- Diagnósticos de cada una: R-hat, tamaño efectivo de muestra y divergencias.
- Si las dos dan distribuciones posteriores compatibles, con una comparación de medias y de intervalos de los efectos de ataque y defensa.
- Cuál se usa para la simulación y por qué.

Entra a la misma validación del paso 4, sin tocar la prueba antes de fijar todo.

### Paso 6 · Simulación

`simulador/simular.py`: toma muestras de los parámetros, simula los partidos pendientes y arma la tabla con `tabla.py`. Cada simulación usa una muestra distinta de la distribución posterior. Para Dixon y Coles usa bootstrap.

- **Comprobación retrospectiva.** Corre el simulador en la jornada 13 de temporadas pasadas y compara lo pronosticado con lo ocurrido.
- **Pronóstico registrado de 2026/27.** Se guarda en `resultados/` con commit y fecha de corte. No se evalúa hasta que haya resultados nuevos. Solo hay 50 partidos de esta temporada, y eso se dice en la aplicación.

Escribe en `resultados/`:

- `probabilidades.csv`: `equipo`, `p_titulo`, `p_champions`, `p_descenso`, `puntos_p05`, `puntos_p50`, `puntos_p95`, `puntos_actuales`, `partidos_jugados`.
- `puestos.csv`: `equipo`, `puesto`, `probabilidad`.
- `calibracion.csv`: `probabilidad_pronosticada`, `frecuencia_observada`, `n`.
- `meta.json`: `fecha_de_corte`, `modelo`, `n_simulaciones`, `commit_de_datos`, `commit_del_codigo`.

### Paso 7 · Aplicación

`app/app.py` en Streamlit. La aplicación no ajusta modelos, solo lee `resultados/`.

1. Pantalla principal con la tabla de probabilidades, la fecha de corte a la vista y la distribución de puntos finales por equipo.
2. Vista por equipo, con la probabilidad de cada puesto.
3. Sección «Cómo se calcula», con el modelo en dos párrafos, la curva de calibración, la comparación contra las referencias y lo que el modelo no ve: lesiones, fichajes de enero, cambios de entrenador, calendario europeo.
4. Pie con la fuente de los datos (openfootball/italy, CC0 1.0) y el enlace al repositorio.
5. `app/requirements.txt` con versiones fijas y `pruebas/test_app.py`.

### Paso 8 · Cuaderno e informe

`cuadernos/01_cuantos_puntos_hacen_falta.ipynb`, reproducible, con las cifras y gráficas del capítulo 1. `docs/INFORME_SIMULADOR.md` con lo que salió, incluido lo que no funcionó.

## Reglas

1. Solo datos reales. Ninguna cifra escrita a mano. Todo número publicado sale de código y queda en un archivo. Para desarrollar la interfaz puedes usar datos marcados como sintéticos en `resultados/_sintetico/`, que nunca se despliegan.
2. Si un modelo no le gana a las referencias, se reporta así. No se ajusta el experimento hasta que gane.
3. Ninguna descarga de un sitio nuevo sin leer antes sus condiciones de uso y contárselas a Carlos. La única fuente aprobada es openfootball/italy.
4. No leas ni imprimas el archivo `.env`. No subas nada de `datos/` ni de `bibliografia/`.
5. Ninguna afirmación sobre un club o un jugador que no salga del dato. Las probabilidades se presentan como ejercicio estadístico.
6. Paleta: rojo #D7263D, azul #1D4E89, morado #6C4AB6, gris #9AA5B1, fondo #FBFAF7. Sin tonos cafés. Revisa cada gráfica como imagen antes de entregarla.
7. Texto en español, con el estilo de Carlos. Una idea por frase y conectores entre hechos. Los párrafos abren diciendo de qué tratan. Prohibido: aforismos de cierre, «no es X, sino Y», dos puntos dramáticos, tríadas por reflejo, rayas para incisos, «crucial», «precisamente», «exactamente», «cabe destacar». Tutea a Carlos.
8. Semillas fijas y versiones fijas. El proyecto corre de principio a fin desde un clon limpio.
9. Commits pequeños con mensaje en español. Push a `main` autorizado. Verifica `origin/main` después de cada push.

## Para y avisa cuando

- Termines el paso 1 y haya algo «por confirmar» en las reglas.
- Vayas a medir la temporada de prueba. Carlos confirma que todo está fijo.
- PyMC y Stan no coincidan.
- Tengas la pantalla principal de la aplicación en local.
- Vayas a desplegar. La cuenta de Streamlit Community Cloud la crea y la conecta Carlos.
- Un modelo no le gane a las referencias.

## Está hecho cuando

- [ ] `python -m pytest -q pruebas` pasa desde un clon limpio, después de `herramientas/bajar_datos.sh`.
- [ ] `docs/REGLAS.md` tiene cada regla con su fuente.
- [ ] La prueba en 2025/26 se midió una sola vez y el informe cita el commit previo.
- [ ] El pronóstico de 2026/27 quedó registrado con fecha de corte.
- [ ] La comparación entre PyMC y Stan está en el informe.
- [ ] Carlos vio las tres vistas de la aplicación y aprobó el texto.
- [ ] La aplicación está desplegada y el enlace quedó en `README.md`.
