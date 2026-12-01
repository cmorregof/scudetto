# Datos de las otras ligas y de las copas europeas

Escrito el 1 de diciembre de 2026 por Claude Code. Cubre los pendientes 1 a 8 de `docs/ENCARGO_FUERZA_ENTRE_LIGAS.md`, que son también la parte común con `docs/ENCARGO_ENTRENADOR.md`: bajar los datos, leerlos, dar a cada club un identificador único y decir qué hay y qué falta. Aquí no se ajusta ningún modelo.

## Resumen

El lector nuevo lee 77.061 partidos de 34 competiciones en 272 archivos, de 2013/14 a 2026/27. De ellos 72.757 tienen marcador a los noventa minutos, y 72.709 se jugaron en la cancha y sirven para ajustar un modelo. Cada club tiene un identificador único, y son 1.631. En ligas y copas europeas todos salen de `openfootball/clubs` o de una tabla manual de 34 filas. Las cifras están en `resultados/europa/` y salen de `python -m simulador.europa`.

Tres cosas de la fuente no eran como decía la búsqueda del 29 de noviembre:

- **A Bélgica le faltan 2021/22 y 2022/23, y sí tiene 2020/21.** La carpeta `2021-22` del repositorio trae en realidad la temporada 2020/21.
- **La temporada 2025/26 está incompleta fuera de las primeras divisiones.** Las segundas divisiones de Alemania, España, Francia, Austria e Italia se quedan a mitad de temporada, y Bélgica también. De 2025/26 no hay Europa League ni Conference League.
- **`openfootball/clubs` junta clubes que son distintos.** Pasa con el CSKA Sofia y el CSKA 1948 Sofia, y con Os Belenenses y la sociedad que se separó de él. Están corregidos a mano.

## Fuentes

Los nueve repositorios son de la organización openfootball en GitHub y tienen licencia CC0 1.0. Se leyó el archivo `LICENSE.md` de cada uno. Los commits están fijos en `herramientas/bajar_datos.sh`, y el 1 de diciembre de 2026 cada uno era el último de su repositorio.

| Repositorio | Commit | Fecha del commit | Qué se usa |
|---|---|---|---|
| `italy` | `48954d1` | 21 de septiembre de 2026 | Serie A, Serie B y Coppa Italia |
| `england` | `9ee7a0c` | 15 de octubre de 2026 | Premier League, Championship, FA Cup y EFL Cup |
| `deutschland` | `c34532a` | 21 de septiembre de 2026 | Bundesliga, 2. Bundesliga y DFB-Pokal |
| `espana` | `80035a9` | 15 de octubre de 2026 | Primera, Segunda y Copa del Rey |
| `austria` | `627ba1b` | 1 de octubre de 2026 | Bundesliga, 2. Liga y ÖFB-Cup |
| `belgium` | `1166d3c` | 9 de agosto de 2026 | First Division A y copa |
| `europe` | `63df627` | 15 de octubre de 2026 | Francia, Países Bajos y Portugal: primera, segunda y copa |
| `champions-league` | `abfaedd` | 2 de julio de 2026 | Champions, Europa League y Conference League, con sus fases previas |
| `clubs` | `ae38002` | 3 de enero de 2025 | Nombres canónicos y alias de los clubes |

La descarga pesa 15 MB. Usa clon sin blobs y saca solo los archivos que se leen. `datos/` no va al repositorio.

## Cómo se lee

El lector está en `simulador/europa.py`. `simulador/datos.py` no cambió: sigue siendo el lector de la Serie A que usaron la validación, la prueba y el pronóstico registrado. Una prueba comprueba que los dos dan los mismos partidos de la Serie A en las catorce temporadas.

El lector nuevo es estricto. Cada línea de un archivo es un comentario, un título, un encabezado de ronda, una fecha, una nota entre paréntesis o un partido. Cualquier otra cosa detiene la lectura con un error, para que ningún partido se pierda ni se lea mal sin que nadie lo note. El lector de la Serie A, en cambio, salta lo que no entiende. Con una línea de copa como `Carlisle United v Wigan Athletic 0-2 a.e.t. (0-0)` dejaría el marcador dentro del nombre del visitante y daría el partido por no jugado.

Estos son los casos que el lector nuevo entiende, cada uno con su prueba en `pruebas/test_europa.py`:

- **Sufijo de país.** En las copas europeas el nombre trae el país, como `Manchester United (ENG)`. El sufijo se separa del nombre y se guarda aparte.
- **Prórroga y penaltis.** El marcador que se guarda es el de los noventa minutos, porque es el que ajusta un modelo de fuerza. El de la prórroga y el de la tanda quedan en campos aparte. La fuente escribe cuatro formas: `2-1 (1-1)`, `3-1 a.e.t. (1-1, 1-0)`, `4-5 pen. 4-4 a.e.t. (3-3, 2-0)` y `5-4 pen. (1-1, 0-0)`. En las tres últimas el primer marcador del paréntesis es el de los noventa minutos.
- **Resultados de despacho, partidos anulados y aplazados.** Vienen con las etiquetas `[awarded]`, `[cancelled]` y `[postponed]`. Una etiqueta desconocida es un error.
- **Fases dentro de una liga.** Los ascensos, las fases finales de Austria y Bélgica y las eliminatorias de la Championship vienen en el mismo archivo que la liga. El campo `jornada` solo tiene número en la fase regular, así que se pueden separar.
- **Goleadores.** Los archivos de 2025/26 traen los goleadores en líneas aparte, a veces en varias. Se saltan.
- **El archivo belga de 2026/27.** Es un calendario escrito a mano, con comentarios en neerlandés, fechas por confirmar y un solo partido jugado. Se lee, y sus 305 partidos sin jugar no tienen marcador.
- **Los archivos `.conf.txt` de Inglaterra.** No son partidos. Traen las clasificaciones finales hasta 2018/19. Se usan como comprobación: las nueve tablas que hay de la Premier League y la Championship coinciden con los partidos leídos, equipo por equipo. La única diferencia es Blackpool contra Huddersfield de 2014/15, que se suspendió con 0-0. El archivo de partidos lo trae y la tabla no lo cuenta.

Tres comprobaciones corren sobre todos los archivos:

1. **Partidos declarados.** La cabecera de cada archivo dice cuántos partidos trae. Lo leído coincide en los 271 archivos que lo declaran.
2. **Fechas.** Muchas fechas vienen sin año, y el lector lo deduce. La cabecera da el primer y el último día, y el rango leído coincide en los 264 archivos que lo declaran. En los ocho restantes todas las fechas caen dentro de su temporada.
3. **Copas a un partido.** Una prórroga solo llega con empate a los noventa minutos. Se cumple en las ocho copas que se juegan a un partido, lo que confirma la lectura del paréntesis. La Copa del Rey y la EFL Cup quedan fuera de esta comprobación porque tienen semifinales a doble partido.

## Lo que se corrigió de la fuente

- **Carpeta belga mal rotulada.** `belgium/2021-22/be1.txt` se titula «2020/21», sus fechas van de agosto de 2020 a mayo de 2021 y en él juegan Mouscron y Waasland-Beveren. Se lee como 2020/21. La corrección está escrita en `CARPETA_CORREGIDA`, y un título que no coincide con su temporada es un error en cualquier otro archivo.
- **Cuatro partidos de copa con la prórroga repetida.** Tres de la copa de Austria de 2023/24 y uno de la Copa del Rey de 2023/24 vienen como `1-2 a.e.t. (1-2, 1-2)`. Una prórroga sin penaltis no puede terminar con el mismo marcador de los noventa minutos si ese marcador tiene ganador. El marcador a los noventa minutos queda «por confirmar» y esos partidos no entran en un modelo. Están listados en `resultados/europa/meta.json`.
- **Equipos por definir.** Tres partidos de la copa de Alemania de 2025/26 traen `N.N.` en lugar de los equipos. Se leen como partidos sin jugar y sin equipos.

## Cobertura

`resultados/europa/cobertura.csv` tiene una fila por competición y temporada, 476 en total. La columna `estado` separa tres casos: la temporada se leyó, la competición se jugó pero no está en la fuente, o la competición no existía. Así un modelo no confunde un hueco de la fuente con partidos que no hubo.

La tabla muestra los partidos con marcador desde 2020/21, que es donde arranca el modelo. «380» quiere decir que están todos los del archivo. «50 de 380» quiere decir que el archivo trae 380 y solo 50 tienen marcador.

| Competición | 2020/21 | 2021/22 | 2022/23 | 2023/24 | 2024/25 | 2025/26 | 2026/27 |
|---|---|---|---|---|---|---|---|
| Serie A (`it.1`) | 380 | 380 | 380 | 380 | 380 | 380 | 50 de 380 |
| Serie B (`it.2`) | 388 | 390 | 390 | 390 | 387 de 390 | 309 de 380 | falta |
| Coppa Italia (`it.copa`) | 79 | 45 | 45 | 45 | 45 | falta | falta |
| Premier League (`eng.1`) | 380 | 380 | 380 | 380 | 380 | 380 | 50 de 380 |
| Championship (`eng.2`) | 552 | 557 | 557 | 557 | 557 | 557 | 95 de 552 |
| FA Cup (`eng.copa`) | 123 | 136 | 144 | 149 | 123 | falta | falta |
| EFL Cup (`eng.copa_liga`) | 90 de 91 | 92 de 93 | 93 | 93 | 93 | falta | falta |
| Bundesliga (`de.1`) | 306 | 306 | 306 | 306 | 306 | 306 | 36 de 306 |
| 2. Bundesliga (`de.2`) | 306 | 306 | 306 | 306 | 306 | 99 de 306 | falta |
| DFB-Pokal (`de.copa`) | 63 | 63 | 63 | 63 | 63 | 48 de 59 | falta |
| Primera División (`es.1`) | 380 | 380 | 380 | 380 | 380 | 380 | 69 de 380 |
| Segunda División (`es.2`) | 462 | 462 | 462 | 462 | 453 de 462 | 131 de 462 | falta |
| Copa del Rey (`es.copa`) | 126 de 127 | 127 | 126 | 125 de 126 | 126 | falta | falta |
| Ligue 1 (`fr.1`) | 380 | 380 | 380 | 306 | 306 | 306 | 45 de 306 |
| Ligue 2 (`fr.2`) | 380 | 380 | 380 | 380 | 306 | 116 de 306 | falta |
| Coupe de France (`fr.copa`) | falta | falta | falta | falta | 200 | falta | falta |
| Bundesliga de Austria (`at.1`) | 195 | 195 | 195 | 195 | 194 de 195 | 195 | 42 de 132 |
| 2. Liga de Austria (`at.2`) | 240 | 240 | 240 | 240 | 240 | 96 de 240 | falta |
| ÖFB-Cup (`at.copa`) | 62 | 63 | 63 | 60 de 63 | 63 | 56 | falta |
| First Division A (`be.1`) | 330 | falta | falta | 313 | 313 | 121 de 240 | 1 de 306 |
| Copa de Bélgica (`be.copa`) | falta | falta | falta | falta | 49 | falta | falta |
| Eredivisie (`nl.1`) | 306 | 306 | 306 | 306 | 306 | 305 de 306 | 63 de 306 |
| Eerste Divisie (`nl.2`) | 380 | 380 | 380 | 380 | 370 de 380 | falta | falta |
| KNVB Beker (`nl.copa`) | falta | falta | falta | falta | 109 | falta | falta |
| Primeira Liga (`pt.1`) | 306 | 306 | 306 | 306 | 306 | 306 | 62 de 306 |
| Liga Portugal 2 (`pt.2`) | 306 | 306 | 306 | 306 | 234 de 306 | falta | falta |
| Taça de Portugal (`pt.copa`) | falta | falta | falta | falta | 110 de 111 | falta | falta |
| Champions League (`uefa.cl`) | 125 | 125 | 125 | 125 | 189 | 189 | falta |
| Europa League (`uefa.el`) | 205 | 139 de 141 | 141 | 141 | 189 | falta | falta |
| Conference League (`uefa.conf`) | no existía | 141 | 141 | 141 | 153 | falta | falta |
| Champions League, fases previas (`uefa.clq`) | falta | falta | falta | falta | 90 | 92 | falta |
| Europa League, fases previas (`uefa.elq`) | falta | falta | falta | falta | 80 | 82 | falta |
| Conference League, fases previas (`uefa.confq`) | no existía | falta | falta | falta | 256 | 256 | falta |

La segunda división de Bélgica no está en la fuente en ninguna temporada.

Antes de 2020/21 la fuente trae lo siguiente. Italia, Inglaterra, Alemania, España y Austria tienen primera y segunda división desde 2013/14. Francia las tiene desde 2014/15. Bélgica, Países Bajos y Portugal tienen solo la primera, desde 2018/19. La Champions está desde 2013/14, sin fases previas. No hay Europa League anterior a 2020/21.

Hay dos límites que la tabla no muestra. El primero es que las copas nacionales no empiezan todas en la misma ronda, así que el número de partidos no se puede comparar entre países. El segundo es que 2026/27 se detiene el 20 de septiembre de 2026 en todas las ligas, igual que la Serie A, y no tiene ningún partido europeo. De Bélgica solo hay un partido, del 7 de agosto.

## Nombres de clubes

`simulador/clubes.py` da a cada club un identificador con la forma `país:nombre canónico`, por ejemplo `it:AC Milan`. El nombre canónico y los alias salen de `openfootball/clubs`. El país de una liga es el suyo, más el de los clubes vecinos que juegan en ella: Gales en Inglaterra, Mónaco en Francia y Andorra en España. En las copas europeas el país sale del sufijo del nombre.

De los 1.631 clubes, 1.044 se resuelven solos con `clubs`. Otros 31 necesitan la tabla manual, `simulador/reglas/clubes.csv`, que tiene 34 filas con su motivo. Hay tres clases de fila:

- **Otra forma del nombre** que `clubs` no trae, como «STVV» por Sint-Truidense o «Paphos FC» por Pafos FC.
- **Clubes que no están en `clubs`.** Son seis: RAAL La Louvière, AD Ceuta FC, FK Isloch Minsk, Spaeri FC, CSKA 1948 Sofia y B-SAD.
- **Nombres que `clubs` resuelve mal.** «CSKA 1948 Sofia» figura allí como alias del CSKA Sofia, y son dos clubes que jugaron la misma competición. «Belenenses SAD» figura como alias de Os Belenenses, y son dos equipos distintos desde 2018. «Lorca FC» sirve allí para dos clubes.

Los 556 clubes restantes no tienen ficha. Todos aparecen solo en copas nacionales, casi siempre en las primeras rondas, con una mediana de dos partidos. Su identificador es su propio nombre. Para ellos no hay garantía de que dos formas de escribir el nombre terminen en el mismo identificador. Los nombres parecidos dentro de cada país se revisaron a mano. Salió un caso, la RAAL La Louvière, y está en la tabla manual. En ligas y copas europeas no se admite un club sin ficha: es un error.

Cuatro pruebas sostienen la tabla:

1. **Ningún nombre queda sin identificador ni ambiguo**, y un nombre nunca da dos identificadores.
2. **Cada liga tiene tantos identificadores como equipos declara su archivo.** Dos nombres del mismo club darían uno de más, y dos clubes fundidos darían uno de menos.
3. **Entre dos temporadas seguidas de una primera división cambian tres equipos como mucho.** Un club con dos identificadores parecería un descenso y un ascenso de más.
4. **Los clubes de las copas europeas son los de su liga.** En 4.040 participaciones de clubes de las nueve ligas, el identificador es el de un club que jugó esa liga la misma temporada o la anterior. No hay excepciones. Esta es la prueba que importa para el modelo, porque lo que conecta a los países es que el club sea el mismo en su liga y en Europa.

En la Serie A los identificadores respetan los nombres que ya usa el simulador: 38 nombres y 38 identificadores, uno a uno. `resultados/europa/clubes.csv` lista cada identificador con las formas en que la fuente lo escribe.

## Partidos que conectan a las ligas

`resultados/europa/conexiones.csv` cuenta, por liga y temporada, los partidos europeos jugados en la cancha por sus clubes contra clubes de otro país. Es un conteo y no un análisis de conexión. El pendiente 9 del encargo, que pide decir qué ligas quedan conectadas y desde cuándo, queda abierto.

| Liga | 2020/21 | 2021/22 | 2022/23 | 2023/24 | 2024/25 | 2025/26 | Total |
|---|---|---|---|---|---|---|---|
| Italia | 62 | 63 | 81 | 72 | 91 | 42 | 411 |
| Inglaterra | 81 | 74 | 72 | 72 | 89 | 71 | 459 |
| Alemania | 52 | 63 | 72 | 70 | 80 | 46 | 383 |
| España | 70 | 75 | 65 | 63 | 85 | 56 | 414 |
| Francia | 38 | 55 | 48 | 60 | 69 | 35 | 305 |
| Austria | 28 | 30 | 20 | 22 | 46 | 20 | 166 |
| Bélgica | 28 | 26 (sin liga) | 42 (sin liga) | 42 | 64 | 32 | 234 |
| Países Bajos | 32 | 51 | 38 | 32 | 68 | 30 | 251 |
| Portugal | 26 | 40 | 38 | 38 | 60 | 38 | 240 |

«Sin liga» marca las dos temporadas belgas que la fuente no trae. Sus clubes jugaron en Europa, pero no hay partidos de casa de esas temporadas con los que compararlos. La caída de 2025/26 se debe a que de esa temporada solo está la Champions y las fases previas. Antes de 2020/21 los únicos partidos que conectan países son los de la Champions, 43 como mucho por liga y temporada. Austria no tiene ninguno entre 2014/15 y 2018/19.

## Cómo repetirlo

```bash
bash herramientas/bajar_datos.sh
conda run -n scudetto python -m simulador.europa
conda run -n scudetto python -m pytest -q pruebas/test_europa.py pruebas/test_clubes.py
```

El segundo comando escribe `cobertura.csv`, `conexiones.csv`, `clubes.csv` y `meta.json` en `resultados/europa/`. Una prueba vuelve a calcular las tres tablas y comprueba que salen iguales a las guardadas.
