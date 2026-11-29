# Encargo para Claude Code en sesión remota

Escrito el 29 de noviembre de 2026 por Claude en la nube, a pedido de Carlos. Es para una sesión que corre en la nube y no en el Mac de Carlos. Quien lo lea no vio la conversación anterior.

## Con quién trabajas

Carlos Manuel Orrego Franco. Háblale en español y tutéalo. Respuestas cortas, con lo importante primero. Repositorio: `cmorregof/scudetto`, rama `main`.

## Antes de tocar nada

Lee `docs/PENDIENTES.md`, `docs/INFORME_SIMULADOR.md`, `fuentes/README.md`, `docs/ENCARGO_FUERZA_ENTRE_LIGAS.md` y `docs/ENCARGO_ENTRENADOR.md`.

Estás en una máquina limpia. No hay `datos/`, ni `.env`, ni CmdStan instalado.

1. Crea el entorno con `entorno.yml`. Trae CmdStan.
2. Baja los resultados con `bash herramientas/bajar_datos.sh`. Pesa unos 3 MB.
3. Corre `python -m pytest -q pruebas` con el entorno activo. Si las pruebas de Stan se saltan, el entorno no quedó bien: arréglalo antes de seguir.
4. No necesitas la llave de Sportmonks para nada de este encargo. No la pidas.

Si no logras instalar CmdStan en esta máquina, para y dilo. No sustituyas Stan por otra cosa para el corte nuevo.

## Tarea 1 · Corte nuevo del pronóstico de 2026/27. Es la urgente

Carlos necesita la cifra actual del Milan para una carta al club.

**Lo que hay.** El pronóstico registrado usa 50 partidos, hasta el 20 de septiembre de 2026. Su commit de registro previo es `6562028`. `fuentes/serie_a_2026-27_wikipedia.csv` trae 126 partidos, de la jornada 1 a la 13, leídos de Wikipedia el 29 de noviembre. `fuentes/README.md` dice de dónde salen y cómo se comprobaron. `fuentes/serie_a_2026-27_wikipedia_nombres.json` traduce los nombres cortos a los de openfootball.

**Lo que hay que hacer.**

1. Completa la jornada 13 si se puede. Faltan Roma contra Monza, Como contra Juventus, Cagliari contra Milan y Lecce contra Atalanta. Léelos de la misma página de Wikipedia. Solo entra un marcador que esté escrito en el calendario de la página. No deduzcas ninguno de la tabla de posiciones. Anota la revisión de la página y la hora. Si un partido no aparece jugado, queda fuera y se dice.
2. Repite las tres comprobaciones de `fuentes/README.md` con el archivo actualizado: contra openfootball, contra el calendario y contra la tabla de posiciones de la página. Actualiza ese README.
3. Añade al lector una fuente adicional para 2026/27 que lea ese CSV. Los 50 partidos de openfootball deben seguir saliendo idénticos. Escribe una prueba que lo compruebe.
4. Haz un commit de registro previo con el código fijo, antes de correr.
5. Corre el corte nuevo con el mismo modelo y los mismos hiperparámetros del registrado: jerárquico de mezcla, ventana de 1095 días, Stan, 10.000 simulaciones.
6. Guarda los resultados aparte. No sobrescribas `resultados/probabilidades.csv`, `resultados/puestos.csv` ni `resultados/meta.json`. Usa una carpeta nueva, por ejemplo `resultados/corte_2026-11-29/`, con su propio `meta.json`: fecha de corte, partidos jugados, fuente, commit de registro y diagnósticos.
7. Muestra el corte nuevo en la página del pronóstico de la aplicación, junto al registrado. Cada uno con su fecha. La página debe decir que la fuente del nuevo es Wikipedia y cuántos partidos de la jornada 13 faltan.
8. Actualiza `docs/INFORME_SIMULADOR.md` con una sección corta sobre el corte nuevo.

**Lo que no se toca.** El pronóstico registrado, `resultados/prueba/` y cualquier métrica de 2025/26. La prueba se midió una vez y no se repite.

**Qué entregar a Carlos al terminar.** Una frase con la cifra del Milan: probabilidad de terminar entre los cuatro primeros, de título, puntos esperados con su intervalo, fecha de corte y partidos jugados. Y la comparación con el 46 % del corte registrado.

## Tarea 2 · Parte común: lector y nombres de clubes

Solo cuando la tarea 1 esté en `main` y revisada.

Los dos encargos que siguen comparten el lector de otras ligas y la tabla de equivalencias de nombres. Haz esa parte una sola vez: pendientes 1 a 8 de `docs/ENCARGO_FUERZA_ENTRE_LIGAS.md`. Las decisiones de Carlos ya están escritas ahí: el modelo arranca en 2020/21, sin cuotas, con las cinco grandes ligas más Austria, Países Bajos, Portugal y Bélgica.

## Tarea 3 · Puntos sobre lo esperado del entrenador

`docs/ENCARGO_ENTRENADOR.md`. Carlos ya dio el visto bueno. Verifica las fechas de cada tramo contra una fuente antes de calcular. Si los puntos de un tramo no coinciden con la tabla del encargo, para y avisa.

## Reglas que no cambian

- Solo datos reales. Lo no confirmado se escribe «por confirmar». Cada cifra sale de código y queda en un archivo.
- Registro previo con commit antes de cada corrida que produzca una cifra citada.
- Ninguna afirmación sobre personas que no salga del dato. Las salidas sobre el entrenador son tablas, sin adjetivos.
- No raspes sitios cuyas condiciones lo prohíban. No rodees bloqueos ni captchas. football-data.co.uk no se usa.
- `datos/` no va al repositorio. Los datos de Wikipedia sí, en `fuentes/`, con su licencia CC BY-SA 4.0 y su atribución.
- Nada sale a nombre de Carlos sin su sí: ni correos, ni publicaciones.
- Paleta: rojo #D7263D, azul #1D4E89, morado #6C4AB6, gris #9AA5B1, fondo #FBFAF7, sin cafés.
- Texto en español con una idea por frase. Sin rayas para incisos, sin «no es X, sino Y», sin aforismos de cierre. La aplicación y el README van en inglés.
- Trabaja en una rama por tarea. Fusiona a `main` solo con todas las pruebas en verde, y verifica `origin/main` después.
- Edita solo tu sección de `docs/PENDIENTES.md`.

## Si algo no cuadra

Para y pregunta. Un corte nuevo con una cifra dudosa es peor que no tener corte.
