# Fuentes copiadas a mano

Datos pequeños que no vienen de un repositorio fijado por commit. Cada archivo dice de dónde salió, cuándo y cómo se comprobó.

## `serie_a_2026-27_wikipedia.csv`

Marcadores de la Serie A 2026/27, de la jornada 1 a la 13, con 127 partidos.

- **Para qué.** `openfootball/italy` se quedó en el 20 de septiembre de 2026, con 50 partidos. Este archivo permite un corte nuevo del pronóstico con la temporada al día. No reemplaza al pronóstico registrado, que no se toca.
- **Fuente.** Wikipedia en italiano, artículo «Serie A 2026-2027», sección «Calendario». https://it.wikipedia.org/wiki/Serie_A_2026-2027
- **Revisión leída.** 153602364, del 29 de noviembre de 2026 a las 20:04 UTC. El registro de la lectura está en `serie_a_2026-27_wikipedia_meta.json`.
- **Cuándo y cómo.** Hubo dos lecturas, las dos el 29 de noviembre de 2026.
  - La primera, hacia las 14:15 de Colombia, la hizo Claude en la nube sobre la revisión 153601399. Leyó las tablas en el navegador y las pasó a CSV con un script. Dejó 126 partidos.
  - La segunda, a las 15:43 de Colombia, la hizo Claude Code con `herramientas/leer_calendario_wikipedia.py`, que pide el texto de una revisión fija por la API de Wikipedia. Reprodujo sin diferencias los 126 partidos de la primera lectura y agregó Roma contra Monza.
  - En ninguna de las dos se escribió un marcador a mano.
- **Regla.** Solo entra un marcador que esté escrito en el calendario de la página. Ninguno se deduce de la tabla de posiciones.
- **Licencia.** El texto de Wikipedia está bajo CC BY-SA 4.0, que pide atribución y compartir igual lo derivado. Aplica lo mismo que para `pruebas/referencia/tablas_finales_wikipedia.csv`.
- **Columnas.** `jornada`, `fecha`, `local`, `visitante`, `goles_local`, `goles_visitante`, `nota`. Los nombres son los cortos de la fuente. `serie_a_2026-27_wikipedia_nombres.json` los traduce a los nombres de `openfootball/italy`.

### Cómo repetir la lectura

```bash
python herramientas/leer_calendario_wikipedia.py 153602364
```

Con el número de revisión, el script vuelve a escribir el mismo CSV. Sin número, lee la revisión vigente. En los dos casos repite las tres comprobaciones y guarda el resultado en `serie_a_2026-27_wikipedia_meta.json`. `pruebas/test_fuentes.py` falla si ese registro deja de cuadrar con el CSV.

### Comprobaciones hechas

Las tres se repitieron con el archivo de 127 partidos.

1. **Contra `openfootball/italy`.** Los 50 partidos que esa fuente tiene jugados coinciden en marcador, fecha y jornada. Cero diferencias.
2. **Contra el calendario.** Los 77 partidos nuevos existen como pendientes en el calendario de `openfootball/italy`, con la misma jornada.
3. **Contra la tabla de posiciones de la misma página.** Con estos 127 partidos se recalcularon puntos, partidos, victorias, empates, derrotas y goles de los 20 equipos. Coinciden los 20. En la primera lectura coincidían 18, porque la tabla ya contaba Roma contra Monza y el calendario todavía no traía su marcador.

### Lo que falta y lo que hay que vigilar

- **Jornada 13 incompleta.** Faltan tres partidos, que no tenían marcador en el calendario de la revisión leída.
  - Como contra Juventus, del 29 de noviembre. Se estaba jugando a la hora de la lectura.
  - Cagliari contra Milan, del 30 de noviembre.
  - Lecce contra Atalanta, del 30 de noviembre.
- **Juventus contra Venezia, jornada 12.** La fuente le pone una nota al pie. La nota dice que el partido estaba previsto para el 23 de noviembre y se adelantó un día. El marcador es el del calendario y cuadra con la tabla.
- **Fechas.** Son las del calendario de la fuente. Coincidieron con la otra fuente en los 50 partidos comparables.
- **Sanciones.** La tabla recalculada coincide sin restar puntos a nadie, así que hasta esta jornada no hay sanciones reflejadas en la fuente.
