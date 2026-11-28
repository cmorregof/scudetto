# Reglas de la Serie A que usa el simulador

Revisado el 28 de noviembre de 2026. Cada regla lleva su fuente. Lo que no se pudo confirmar dice «por confirmar». El código que aplica estas reglas está en `simulador/tabla.py`, y los datos que no vienen en openfootball están en `simulador/reglas/`.

## Orden de la tabla y desempates

La tabla se ordena por puntos: tres por victoria, uno por empate y ninguno por derrota. Así lo fija el art. 51, comma 2, de las NOIF de la FIGC ([Título III, versión del 19-jun-2024](https://figc.it/media/241848/tit3_noif_art_da47a70_-19062024.pdf)). Cada temporada la FIGC publica una excepción a ese artículo para la Serie A, y es la que manda.

**2026/27.** Rige el [Comunicato Ufficiale 244/A](https://files.figc.it/version/c:ZmUzYzk0MzUtMzU0Zi00:YTk3YzZiZGEtYmExYi00/244%20-%20Deroga%20art.%2051%20NOIF%20-%20Determinazione%20classifica%20Campionato%20Serie%20A%20ss%202026%20-%202027.pdf), publicado el 27 de mayo de 2026. Tiene cuatro reglas.

1. Si dos equipos empatan a puntos en el primer puesto, el título se decide en un partido único en casa del mejor clasificado según la classifica avulsa. No hay prórroga, así que un empate va directo a los penales.
2. Si empatan a puntos el 17.º y el 18.º, la permanencia se decide en dos partidos. La vuelta se juega en casa del mejor clasificado según la avulsa. Gana quien marque más goles en total, sin valor doble del gol de visitante. Con igualdad de goles no hay prórroga y se va a los penales.
3. Si empatan más de dos equipos, se arma la classifica avulsa entre todos ellos. La avulsa elige los dos equipos que juegan cada partido de desempate y fija las demás posiciones. Sus criterios van en este orden: puntos en los partidos entre los empatados, diferencia de goles en esos partidos, diferencia de goles en todo el campeonato, goles marcados en todo el campeonato y sorteo.
4. Si uno de los equipos del partido de desempate juega una final de una competición de la UEFA, no hay partido. El título o la permanencia se asignan con la avulsa.

**Hueco del texto, por confirmar.** El comunicado no dice cómo se ordenan dos equipos empatados en un puesto distinto del primero o del límite del descenso. La regla 3 habla de «più di due squadre». `tabla.py` aplica la avulsa también a dos equipos. Las trece tablas finales oficiales coinciden con ese criterio, como se explica abajo, pero el texto no lo dice.

**Temporadas anteriores.** Lo que cambia entre temporadas es si hay partido de desempate.

| Temporadas | Regla | Fuente |
|---|---|---|
| 2013/14 a 2018/19 | **Por confirmar.** No se encontraron los comunicados. Lo probable es la avulsa para todas las posiciones, sin partidos de desempate, porque así fue en 2007/08, 2008/09 y 2019/20 a 2021/22 | Antecedentes: CU 10/A de 2007 y CU 28/A de 2008 de la FIGC |
| 2019/20 y 2020/21 | Avulsa entre dos o más equipos para todas las posiciones, sin partidos de desempate. Mismos criterios de hoy | [CU 23/A, 12-jul-2019](https://www.figc-campania.it/attachments/article/2849/7.%20cu23a%20figc%20deroga-art-51-noif-classifica-avulsa-serie-a-2019-2020.pdf) (copia del comité regional de Campania), [CU 86/A, 8-sep-2020](https://figc.it/media/124575/86-deroga-art-51-noif-classifica-avulsa-lnp-serie-a-stagione-sporti.pdf) |
| 2021/22 | Avulsa en lugar de partidos de desempate. No se encontró el número del comunicado | [Comunicado de prensa FIGC, 15-jul-2021](https://figc.it/media/143582/15-07-2021_comunicato-stampa-figc.pdf) |
| 2022/23 | Primera temporada con partido de desempate por el título y por la permanencia. **Por confirmar** el formato exacto, porque no se encontró el texto oficial. El único partido jugado fue Spezia 1-3 Verona por la permanencia, el 11 de junio de 2023 | [Sky, 28-jun-2022](https://sport.sky.it/calcio/2022/06/28/consiglio-federale-figc-news) |
| 2023/24 a 2025/26 | Igual que 2026/27, sin la excepción europea. El título se jugaba en casa del mejor clasificado, o en la sede de la final de Coppa Italia si había prohibición de orden público | [CU 23/A 2023](https://figc.it/media/208461/23-deroga-art-51-noif-determinazione-classifica-campionato-serie-a-ss-2023-2024.pdf), [CU 214/A 2024](https://www.figc.it/media/233508/214-deroga-art-51-noif-determinazione-classifica-campionato-serie-a-ss-2024-2025.pdf), [CU 331/A 2025](https://figc.it/media/274515/331-deroga-art-51-noif-determinazione-classifica-campionato-serie-a-ss-2025-2026.pdf) |

**Lo que hace el código.** `tabla.py` ordena por puntos y resuelve cada grupo empatado con la avulsa. El sorteo usa el generador aleatorio que se le pase, así que con semilla fija es reproducible. Desde 2022/23 corrige después el primer puesto y el límite del descenso con el partido de desempate. En una temporada cerrada lee el ganador de `simulador/reglas/spareggi.csv`. En una simulación lo decide la función que reciba, que el paso 6 implementará con el modelo de goles: partido único con penales para el título y dos partidos con penales para la permanencia.

**Simplificación.** El simulador no sabe qué equipos jugarán una final europea, así que supone que ninguno la juega y siempre aplica el partido de desempate. `tabla.py` ya acepta la lista de finalistas por si hace falta.

## Puestos de Champions y descensos en 2026/27

**Descensos: tres.** El art. 49 de las NOIF manda a la Serie B a los clasificados en los puestos 18.º, 19.º y 20.º. El texto se lee en el [CU 209/A del 6 de mayo de 2026](https://files.figc.it/version/c:ODYyNzIyOWUtZDljZS00:MzQyZjhjMjYtODNmYy00/209%20-%20Modifica%20art.%20%2049%20NOIF.pdf), que reformó ese artículo sin cambiar este punto.

**Champions: cuatro puestos directos, y un quinto por confirmar.** La Serie A 2026/27 reparte las plazas de la Champions League 2027/28. El reglamento de la UEFA para 2027/28 no está publicado todavía. El de 2026/27 ([art. 3](https://documents.uefa.com/r/Regulations-of-the-UEFA-Champions-League-2026/27/Article-3-Entries-for-the-competition-Online)) da cuatro plazas a las federaciones mejor clasificadas en el ranking de cinco años. Además da una plaza extra, el European Performance Spot, a las dos federaciones con mejor coeficiente de la temporada. Si el formato se mantiene, Italia tendrá un quinto puesto solo si queda entre las dos primeras en el coeficiente de 2026/27, y eso se sabrá al terminar la temporada. Para 2026/27 ese puesto extra fue para Inglaterra y España ([UEFA](https://www.uefa.com/uefachampionsleague/news/02a2-1fdbe9a25733-8d37ff5f9226-1000--2026-27-uefa-champions-league-liverpool-and-real-betis-se/)).

El simulador usa cuatro puestos. La aplicación muestra la probabilidad de terminar entre los cuatro primeros y dice que un quinto puesto es posible y está por confirmar.

## Sanciones de puntos, 2013/14 a 2025/26

Las sanciones no vienen en openfootball. Están en `simulador/reglas/sanciones.csv`, que `tabla.py` lee al armar la tabla final. Solo tres quitas de puntos quedaron en la tabla final de las trece temporadas.

| Temporada | Club | Puntos | Motivo | Fuente |
|---|---|---|---|---|
| 2014/15 | Parma | −7 | Impagos. Fueron tres sanciones, de 1, 2 y 4 puntos, entre diciembre de 2014 y abril de 2015 | [Il Post, 16-abr-2015](https://www.ilpost.it/2015/04/16/parma-penalizzazione-quattro-punti-serie-a/), [Calcio e Finanza, 13-mar-2015](https://www.calcioefinanza.it/2015/03/13/ufficiale-parma-altri-2-punti-di-penalizzazione-ghirardi-e-leonardi-inibiti-per-4-mesi/), [Sky, 9-dic-2014](https://sport.sky.it/calcio/2014/12/09/parma_penalizzazione_classifica_irpef_ghirardi) |
| 2018/19 | Chievo | −3 | Plusvalías ficticias. Tribunal federal nacional, 13 de septiembre de 2018 | [Sky, 13-sep-2018](https://sport.sky.it/calcio/serie-a/2018/09/13/plusvalenze-chievo-tre-punti-penalizzazione/amp) |
| 2022/23 | Juventus | −10 | Plusvalías. Corte federal de apelación, 22 de mayo de 2023, después de anularse una quita de 15 | [FIGC](https://figc.it/en/figc/news/juventus-deducted-ten-points) |

Tres sanciones se impusieron y se anularon antes del final, así que no cuentan: Parma −5 en 2018/19, anulada el 9 de agosto de 2018; Napoli −1 en 2020/21, anulada por el Colegio de Garantía del CONI el 22 de diciembre de 2020; Salernitana −1 en 2021/22, anulada en apelación el 23 de febrero de 2022. Los dos partidos de esos casos se jugaron después, y openfootball trae el resultado jugado.

Las demás temporadas no tienen sanciones en la tabla final. Las tablas finales de Wikipedia solo registran ajustes de puntos en los tres casos de arriba, y `pruebas/test_tabla.py` comprueba que `sanciones.csv` coincide con esos ajustes.

Hasta el 28 de noviembre de 2026 no se encontró ninguna sanción aplicada a un club de Serie A en 2026/27. **Por confirmar** si llega alguna durante la temporada. El simulador la tendría que agregar a `sanciones.csv`.

## Comprobación contra la tabla oficial

`pruebas/test_tabla.py` arma la tabla final de las trece temporadas con los partidos de openfootball, las sanciones y el spareggio de 2022/23. Después la compara con la tabla final de Wikipedia en inglés. `herramientas/bajar_tablas_wikipedia.py` baja esas tablas en revisiones fijas y las guarda en `pruebas/referencia/tablas_finales_wikipedia.csv`, con el enlace a cada revisión. Las trece coinciden en el orden de los veinte equipos y en puntos, partidos, victorias, empates, derrotas y goles a favor y en contra.

La comparación prueba los casos que exigen las reglas. Por ejemplo, en 2018/19 Genoa y Empoli terminaron con 38 puntos y el duelo directo salvó al Genoa. En 2022/23 Spezia y Verona terminaron con 31 y el spareggio salvó al Verona, aunque la classifica avulsa ponía primero al Spezia. Las sanciones de Parma, Chievo y Juventus también quedan probadas.

## Condiciones de uso de las fuentes consultadas

Las reglas se leyeron en documentos públicos de la FIGC, la Lega Serie A y la UEFA. Ningún archivo de esos sitios quedó en el repositorio. Se citan y se resumen, sin reproducirlos.

- **FIGC** ([condiciones de uso](https://www.figc.it/it/condizioni-di-utilizzo-del-servizio)). Permite reproducir contenidos solo para uso personal. Cualquier otro uso requiere autorización escrita. Pide también acceder solo con el navegador.
- **Lega Serie A** ([términos de uso](https://www.legaseriea.it/terms-and-conditions), actualizados el 1 de diciembre de 2025). Permite el uso personal y no comercial. Prohíbe extraer o usar contenidos sin consentimiento escrito, y prohíbe los robots y la minería de datos. Por eso ninguna tabla de ese sitio se guarda en el proyecto.
- **Wikipedia** ([términos de uso de Wikimedia](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use)). El texto tiene licencia CC BY-SA 4.0, que permite reutilizarlo con atribución y bajo la misma licencia. El acceso automático se permite si no carga los servidores y respeta la política de User-Agent. El script baja trece páginas por la API, una tras otra y con pausas, y respeta las esperas que pide el servidor. El archivo de referencia lleva la licencia, la atribución y el enlace a la revisión de cada tabla.

El 28 de noviembre de 2026 se compararon las tablas de Wikipedia con las de legaseriea.it, leídas en el navegador. Coincidieron en las 260 filas. Esa copia de legaseriea.it se borró después.
