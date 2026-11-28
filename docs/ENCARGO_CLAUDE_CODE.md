# Encargo para Claude Code · La aplicación del simulador

Fecha: 2026-11-28 · De: Carlos Manuel Orrego Franco · Para: Claude Code, en el clon local de `cmorregof/scudetto`

## Para qué sirve

El simulador estima la probabilidad de que cada equipo gane el Scudetto, entre a la Champions o descienda. Este encargo construye la aplicación que lo muestra y la despliega en Streamlit. Las ofertas de empleo de clubes y proveedores piden herramientas que use alguien no técnico, y esta es la pieza del portafolio que responde a eso.

## Lee primero

1. `README.md`, `docs/DISENO.md` y `docs/ESPECIFICACION_SIMULADOR.md`.
2. `simulador/datos.py` y `pruebas/test_datos.py`.

## Qué recibes y qué no

Los modelos y la simulación se construyen aparte. La aplicación no ajusta modelos. Lee archivos ya calculados de `resultados/`:

- `resultados/probabilidades.csv`: una fila por equipo, con `equipo`, `p_titulo`, `p_champions`, `p_descenso`, `puntos_p05`, `puntos_p50`, `puntos_p95`, `puntos_actuales`, `partidos_jugados`.
- `resultados/puestos.csv`: una fila por equipo y puesto, con `equipo`, `puesto`, `probabilidad`.
- `resultados/meta.json`: `fecha_de_corte`, `modelo`, `n_simulaciones`, `commit_de_datos`.
- `resultados/calibracion.csv`: `probabilidad_pronosticada`, `frecuencia_observada`, `n`.

Si esos archivos no existen cuando empieces, detente y avisa. No inventes datos de ejemplo que parezcan reales. Para desarrollar la interfaz puedes generar un archivo marcado como sintético en `resultados/_sintetico/`, que nunca se despliega.

## Qué construir

1. `app/app.py`, en Streamlit. Una pantalla principal con la tabla de probabilidades ordenada por probabilidad de título, la fecha de corte a la vista y una gráfica de la distribución de puntos finales por equipo.
2. Una vista por equipo, con la probabilidad de cada puesto.
3. Una sección «Cómo se calcula», con el modelo en dos párrafos, la curva de calibración y lo que el modelo no ve: lesiones, fichajes de enero, cambios de entrenador, calendario europeo y sanciones de puntos.
4. Pie con la fuente de los datos (openfootball/italy, CC0 1.0) y el enlace al repositorio.
5. `app/requirements.txt` con versiones fijas.
6. Pruebas en `pruebas/test_app.py`: las probabilidades de cada columna suman lo que deben, ningún valor sale de 0 a 1, y la aplicación arranca con `streamlit.testing`.

## Reglas

1. Solo datos reales en lo que se despliega. Ninguna cifra escrita a mano en la interfaz. Todo número sale de los archivos de `resultados/`.
2. Paleta: rojo #D7263D, azul #1D4E89, morado #6C4AB6, gris #9AA5B1, fondo #FBFAF7. Sin tonos cafés. Revisa cada gráfica como imagen antes de entregarla.
3. Texto en español, con el estilo de Carlos. Una idea por frase y conectores entre hechos. Prohibido: aforismos de cierre, «no es X, sino Y», dos puntos dramáticos, tríadas por reflejo, rayas para incisos, «crucial», «precisamente», «exactamente», «cabe destacar».
4. Ninguna afirmación sobre un club o un jugador que no salga del dato. Las probabilidades se presentan como ejercicio estadístico.
5. No leas ni imprimas el archivo `.env`. No subas nada de `datos/` ni de `bibliografia/`.
6. Commits pequeños con mensaje en español. Push a `main` autorizado. Verifica `origin/main` después de cada push.

## Para y avisa cuando

- Tengas la pantalla principal funcionando en local, antes de las otras vistas. Carlos la mira primero.
- Vayas a desplegar. La cuenta de Streamlit Community Cloud la crea y la conecta Carlos, y él pulsa el botón de despliegue.
- Algo de `resultados/` no cuadre con la especificación.

## Está hecho cuando

- [ ] `streamlit run app/app.py` abre la aplicación desde un clon limpio, después de `herramientas/bajar_datos.sh` y de generar `resultados/`.
- [ ] Las pruebas pasan.
- [ ] Carlos vio las tres vistas y aprobó el texto.
- [ ] La aplicación está desplegada y el enlace quedó en `README.md`.
