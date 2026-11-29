# Fuentes copiadas a mano

Datos pequeños que no vienen de un repositorio fijado por commit. Cada archivo dice de dónde salió, cuándo y cómo se comprobó.

## `serie_a_2026-27_wikipedia.csv`

Marcadores de la Serie A 2026/27, de la jornada 1 a la 13, con 126 partidos.

- **Para qué.** `openfootball/italy` se quedó en el 20 de septiembre de 2026, con 50 partidos. Este archivo permite un corte nuevo del pronóstico con la temporada al día. No reemplaza al pronóstico registrado, que no se toca.
- **Fuente.** Wikipedia en italiano, artículo «Serie A 2026-2027», sección «Calendario». https://it.wikipedia.org/wiki/Serie_A_2026-2027
- **Revisión leída.** 153601399. La página indicaba como última modificación el 29 de noviembre de 2026 a las 19:58, hora que muestra el sitio.
- **Cuándo y cómo.** 29 de noviembre de 2026, hacia las 14:15 de Colombia. Claude en la nube leyó las tablas de la página en el navegador y las pasó a CSV con un script. No se escribió ningún marcador a mano.
- **Licencia.** El texto de Wikipedia está bajo CC BY-SA 4.0, que pide atribución y compartir igual lo derivado. Aplica lo mismo que para `pruebas/referencia/tablas_finales_wikipedia.csv`.
- **Columnas.** `jornada`, `fecha`, `local`, `visitante`, `goles_local`, `goles_visitante`, `nota`. Los nombres son los cortos de la fuente. `serie_a_2026-27_wikipedia_nombres.json` los traduce a los nombres de `openfootball/italy`.

### Comprobaciones hechas

1. **Contra `openfootball/italy`.** Los 50 partidos que esa fuente tiene jugados coinciden en marcador, fecha y jornada. Cero diferencias.
2. **Contra el calendario.** Los 76 partidos nuevos existen como pendientes en el calendario de `openfootball/italy`, con la misma jornada.
3. **Contra la tabla de posiciones de la misma página.** Con estos 126 partidos se recalcularon puntos, partidos, victorias, empates, derrotas y goles de los 20 equipos. Coinciden 18. Los dos que difieren son Roma y Monza, por un solo partido: ver abajo.

### Lo que falta y lo que hay que vigilar

- **Roma contra Monza, jornada 13.** La tabla de posiciones de la página ya lo cuenta, y el calendario todavía lo mostraba con hora y sin marcador. No se incluyó, porque el marcador no estaba escrito en la fuente y no se deduce. Hay que leerlo cuando la página se actualice.
- **Jornada 13 incompleta.** Faltan además Como contra Juventus, Cagliari contra Milan y Lecce contra Atalanta, que no se habían jugado al momento de la lectura.
- **Juventus contra Venezia, jornada 12.** La fuente le pone una nota al pie. El marcador es el que aparece en el calendario y cuadra con la tabla. Queda por leer qué dice la nota.
- **Fechas.** Son las del calendario de la fuente. Coincidieron con la otra fuente en los 50 partidos comparables.
- **Sanciones.** La tabla recalculada coincide sin restar puntos a nadie, así que hasta esta jornada no hay sanciones reflejadas en la fuente.
