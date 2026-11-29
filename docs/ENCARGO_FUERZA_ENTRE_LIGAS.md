# Encargo: datos para el modelo de fuerza entre ligas

Escrito el 29 de noviembre de 2026 por Claude en la nube, a pedido de Carlos. Queda en espera: Carlos decide cuándo se le entrega a Claude Code. No bloquea nada de lo que está en curso.

## Para qué

El protocolo de recomendación de jugadores empieza solo con la Serie A. Para comparar candidatos de otras ligas hace falta un «tipo de cambio» entre ligas. Sale de un modelo de fuerza de equipos, al estilo de Dixon y Coles, ajustado con partidos de toda Europa a la vez. Las competiciones europeas conectan países. Las segundas divisiones y las copas nacionales conectan divisiones dentro de un país.

Este encargo cubre solo los datos y el lector. El modelo se especifica aparte.

## Qué se encontró

Una búsqueda del 29 de noviembre revisó la organización openfootball en GitHub. Leyó licencias, README y árboles de archivos, sin descargar conjuntos completos. **Todo lo que sigue sale de esa búsqueda y hay que comprobarlo al fijar cada commit.**

- **Hay repositorios hermanos de `openfootball/italy`**, con licencia CC0 1.0 y el mismo formato de texto: `england`, `deutschland`, `espana`, `europe`, `austria`, `belgium` y `champions-league`. También `clubs`, con nombres canónicos y alias.
- **Grandes ligas.** Inglaterra, Alemania y España están completas de 2013/14 a 2025/26, con segunda división. Francia está en `europe` y le falta 2013/14.
- **Ligas de segundo nivel.** Austria está completa. Países Bajos y Portugal empiezan en 2018/19. Suiza, Bélgica, Escocia y Turquía tienen huecos. Dinamarca tiene dos temporadas.
- **Copas europeas, que son el punto débil.** La Champions está de 2013/14 a 2025/26, con fases previas solo en las dos últimas. La Europa League solo está de 2020/21 a 2024/25, y la Conference de 2021/22 a 2024/25. No hay nada europeo de 2026/27.
- **Copas nacionales.** Inglaterra y Alemania desde 2018/19. Italia y España desde 2020/21.
- **Temporada en curso.** Todo 2026/27 está congelado entre el 20 de septiembre y mediados de octubre.
- **Cuotas.** Ningún repositorio de openfootball las trae. football-data.co.uk sí, pero su página restringe el uso a particulares y excluye a programas automáticos y de IA. No se usa mientras Carlos no lea esas condiciones.

## Riesgos conocidos

1. **Nombres de clubes.** Cambian entre competiciones y entre temporadas. La Champions añade el país entre paréntesis y usa nombres largos. Dentro de la propia Serie A, un mismo club aparece con dos nombres según la temporada.
2. **Dos formas de escribir un partido.** Una pone el marcador al final y otra en el medio. También hay prórrogas, penaltis, archivos de configuración aparte en Inglaterra y encabezados en neerlandés en Bélgica.
3. **Huecos.** Sin la Europa League anterior a 2020/21, las ligas de segundo nivel quedan mal conectadas antes de esa fecha.

## Pendientes, en orden

- [ ] 1. Comprobar que existen los repositorios `england`, `deutschland`, `espana`, `europe`, `austria`, `belgium`, `champions-league` y `clubs`, y leer su licencia.
- [ ] 2. Fijar un commit de cada uno y anotarlo en `herramientas/bajar_datos.sh`. La búsqueda propone estos, por verificar: england `9ee7a0c`, deutschland `c34532a`, espana `80035a9`, europe `63df627`, austria `627ba1b`, belgium `1166d3c`, champions-league `abfaedd`, clubs `ae38002`.
- [ ] 3. Bajar solo los archivos de texto necesarios, con clon sin blobs y selección de carpetas. Avisar a Carlos del tamaño antes de descargar: el disco del Mac está al 96 %. La búsqueda estima pocos megas por repositorio.
- [ ] 4. Probar el lector actual con una línea de la Champions, con prórroga y penaltis y con el sufijo de país. Extenderlo solo donde falle, con una prueba por caso.
- [ ] 5. Manejar los archivos de configuración de Inglaterra y los encabezados de Bélgica.
- [ ] 6. Construir la tabla de equivalencias de nombres a partir de `clubs`, más un archivo manual de excepciones. Prueba obligatoria: todos los equipos de todos los partidos leídos tienen identificador único.
- [ ] 7. Añadir a cada partido la competición y el nivel: primera, segunda, copa nacional, Champions, Europa League, Conference y fases previas.
- [ ] 8. Escribir en `resultados/` una tabla de cobertura por competición y temporada, con el número de partidos leídos. El modelo no debe confundir datos ausentes con partidos que no existieron.
- [ ] 9. Informar qué ligas quedan conectadas con el resto y desde qué temporada, antes de ajustar ningún modelo.

## Lo que no se hace en este encargo

- No se ajusta el modelo entre ligas.
- No se usan cuotas.
- No se raspan sitios. Transfermarkt, FBref, WhoScored, Sofascore y Flashscore quedan fuera.
- No se toca la medición de 2025/26 ni el pronóstico registrado de 2026/27.

## Decisiones que quedan para Carlos

1. **Decidida el 29 de noviembre.** El modelo entre ligas arranca en 2020/21, que es desde cuando hay Europa League en la fuente. No se busca otra fuente para los años anteriores. Las temporadas previas de cada liga se pueden leer igual, para darle historia al modelo, pero la conexión entre países se estima desde 2020/21.
2. **Decidida el 29 de noviembre.** El modelo arranca sin cuotas. football-data.co.uk no se usa, porque sus condiciones excluyen a programas automáticos y de IA y Carlos no tiene tiempo de revisarlas. Claude en la nube busca aparte otra fuente de cuotas con condiciones que lo permitan.
3. **Decidida el 29 de noviembre.** Entran las cinco grandes ligas más Austria, Países Bajos, Portugal y Bélgica. Carlos pidió incluir a Bélgica por su interés para el mercado del Milan. Según la búsqueda, a Bélgica le faltan 2020/21 y 2022/23 dentro del periodo del modelo, así que entra marcada con huecos y hay que reportar qué tan bien queda conectada.
