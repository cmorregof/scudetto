# Bibliografía y fuentes de datos

Lista levantada el 28 de noviembre de 2026 por un agente de búsqueda. El agente encontró o abrió la página de cada ítem. Lo que no pudo confirmar va marcado «por confirmar». Ningún texto se ha descargado ni indexado todavía.

Antes de indexar conviene distinguir dos cosas. Que un texto sea de acceso abierto no implica que se pueda redistribuir. Para el RAG se indexa lo que tenga licencia explícita o lo que Carlos entregue, y el resto se enlaza.

## Para descargar primero (acceso abierto)

| # | Texto | Enlace | Para qué sirve |
|---|---|---|---|
| 1 | Decroos, Bransen, Van Haaren y Davis (2019). *Actions Speak Louder than Goals* (VAEP) | https://arxiv.org/pdf/1802.07127v2 | Valor de cada acción con balón |
| 2 | Baio y Blangiardo (2010). *Bayesian hierarchical model for the prediction of football results* | https://discovery-pp.ucl.ac.uk/16040/1/16040.pdf | Fuerza de equipos, aplicado a la Serie A |
| 3 | Ley, Van de Wiele y Van Eetvelde (2019). *Ranking soccer teams on the basis of their current strength* | https://arxiv.org/pdf/1705.09575 | Comparación de modelos de Poisson |
| 4 | Brechot y Flepp (2020), versión de trabajo. *Dealing with randomness in match outcomes* | https://ideas.repec.org/p/zrh/wpaper/374.html | Separar suerte y rendimiento en la tabla |
| 5 | Davis y Robberechts (2024). *Biases in Expected Goals Models Confound Finishing Ability* | https://arxiv.org/abs/2401.09940v1 | Por qué goles menos goles esperados mide mal al rematador |
| 6 | ElHabr (2023). *The Replication Project: Measuring Shooting Overperformance* | https://www.americansocceranalysis.com/home/2023/8/28/the-replication-project-measuring-shooting-overperformance | La puntería casi no se repite de un año a otro |
| 7 | Müller, Simons y Weinmann (2017). *Beyond crowd judgments* | https://repub.eur.nl/pub/120757/Repub_120757_O-A.pdf | Valor de mercado estimado con datos |
| 8 | Kalén y otros (2019). *Are Soccer Players Older Now Than Before?* | https://pmc.ncbi.nlm.nih.gov/articles/PMC6360147 | Edad y valor de mercado en la Champions |
| 9 | Csató y otros (2025). *The uncertainty of a tournament draw* | https://arxiv.org/abs/2507.15320v3 | Azar del sorteo en el formato nuevo de la Champions |
| 10 | Csató (2023). *Club coefficients in the UEFA Champions League* | https://arxiv.org/abs/2304.09078 | Elo como entrada para simular la Champions |
| 11 | Fernández, Bornn y Cervone (2021). Valor esperado de la posesión | https://arxiv.org/pdf/2011.09426 | Valor de la posesión con datos de seguimiento |
| 12 | Kharrat, McHale y Peña (2020). *Plus-Minus Player Ratings for Soccer* | https://arxiv.org/abs/1706.04943v1 | Impacto de cada jugador en el marcador |
| 13 | Pappalardo y otros (2019). *PlayeRank* | https://arxiv.org/abs/1802.04987v3 | Ranking por rol con datos que incluyen la Serie A |
| 14 | Decroos y Davis (2019). *Player Vectors* | https://lirias.kuleuven.be/retrieve/543014 | Estilo de juego para buscar jugadores parecidos |
| 15 | Anzer y Bauer (2021). Modelo de probabilidad de gol con datos de posición | https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2021.624475/text | Referencia de buenas prácticas en goles esperados |
| 16 | Ben-Naim, Vazquez y Redner (2006). *Parity and Predictability of Competitions* | https://arxiv.org/abs/physics/0608007 | Frecuencia de sorpresas por deporte |
| 17 | Aoki, Assunção y Vaz de Melo (2017). *Luck is Hard to Beat* | https://arxiv.org/pdf/1706.02447 | Habilidad y suerte por liga |
| 18 | Devriesere, Goossens y Spieksma. *Beyond Round Robin* | https://arxiv.org/abs/2508.08290 | Competitividad del formato nuevo de la Champions |
| 19 | Tuyls y otros (2021). *Game Plan* | https://arxiv.org/pdf/2011.09192 | Panorama de IA aplicada al fútbol |
| 20 | Eugster, Gertheiss y Kaiser (2011), informe técnico | https://epub.ub.uni-muenchen.de/11483/1/tr080.pdf | Ventaja de jugar la vuelta en casa |

## Libros (de pago, los consigue Carlos)

- Ian Graham, *How to Win the Premier League* (Penguin, 2024). Es el marco de los dos proyectos.
- Christoph Biermann, *Football Hackers* (Blink, 2019). El más parecido a Graham.
- Simon Kuper y Stefan Szymanski, *Soccernomics* (edición del Mundial de 2022). Salarios y posición en la tabla.
- Chris Anderson y David Sally, *The Numbers Game* (Penguin). Azar en los goles y eslabón débil.
- Rory Smith, *Expected Goals* (HarperCollins). Historia de la adopción de los datos.
- Ryan O'Hanlon, *Net Gains* (Abrams, 2022). Reclutamiento desde dentro de la industria.
- David Sumpter, *Soccermatics* (Bloomsbury Sigma, 2016).

## Clásicos de pago o con acceso por confirmar

Maher (1982) y Dixon y Coles (1997) son la base de los modelos de goles. Karlis y Ntzoufras (2003) y Koopman y Lit (2015) los extienden. Hvattum y Arntzen (2010) usan Elo para predecir partidos. Hall, Szymanski y Zimbalist (2002) y Frick (2013) estudian salarios y rendimiento. Pantuso y Hvattum (2021) optimizan la plantilla con límite de presupuesto, con revista por confirmar.

## Recursos abiertos con código

- Curso Soccermatics de David Sumpter: https://soccermatics.readthedocs.io
- socceraction, de KU Leuven (VAEP y amenaza esperada): https://socceraction.readthedocs.io/
- mplsoccer, para dibujar campos: https://mplsoccer.readthedocs.io/
- LaurieOnTracking, de Friends of Tracking, con licencia MIT: https://www.github.com/Friends-of-Tracking-Data-FoTD/LaurieOnTracking
- penaltyblog, con Dixon y Coles implementado: https://penaltyblog.readthedocs.io/

## Fuentes de datos

| Fuente | Qué trae | Cobertura | Permiso |
|---|---|---|---|
| StatsBomb Open Data | Eventos con posición de jugadores | Cuatro ligas completas de 2015/2016, entre ellas la Serie A. De la Champions, un partido por temporada | Abierto con cita. Texto de la licencia por confirmar |
| Wyscout, publicado por Pappalardo y otros (2019) | Eventos con coordenadas | Serie A y las otras cuatro ligas grandes en 2017/2018, Mundial 2018, Eurocopa 2016 | CC BY 4.0, en figshare |
| transfermarkt-datasets (dcaribou) | Valores de mercado, traspasos, alineaciones | 65 competiciones hasta julio de 2026, con actualizaciones pausadas | El repositorio declara CC0. Los derechos de Transfermarkt sobre el dato no quedan resueltos |
| openfootball | Calendarios y resultados | Ligas europeas. Champions por confirmar | CC0 |
| Understat | Remates con goles esperados | Seis ligas desde 2014/15, sin Champions | Por confirmar. El sitio estaba caído el 28 de noviembre |
| Club Elo, football-data.co.uk, Capology | Elo diario, resultados y cuotas, salarios estimados | Varias | Por confirmar |
| FotMob, Sofascore, UEFA.com, FBref | Estadísticas de partido | Varias | Prohíben la extracción automática. UEFA y FBref vetan además el uso con IA |

Conclusión sobre la Champions: el agente no encontró ninguna fuente gratuita con licencia clara que traiga remates o goles esperados de la Champions reciente.
