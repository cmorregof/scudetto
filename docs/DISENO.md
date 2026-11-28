# Diseño de «La anatomía de un Scudetto»

Propuesta del 28 de noviembre de 2026. Carlos aprobó las tres piezas. El detalle de cada una está por aprobar, una a la vez.

## Por qué tres piezas

Las ofertas de empleo de clubes y proveedores leídas en 2025 y 2026 repiten tres requisitos. El primero es trabajar con datos de eventos y de tracking. El segundo es construir herramientas que use alguien no técnico. El tercero es cuantificar la incertidumbre y explicarla. La guía sola cubre el tercero. Por eso el proyecto se reparte en tres piezas, y cada una responde a un requisito.

| Pieza | Requisito que cubre | Datos | Entregable | Dónde se presenta |
|---|---|---|---|---|
| 1. La guía | Criterio estadístico e incertidumbre | Eventos de la Serie A | Serie de posts con cuaderno reproducible | LinkedIn |
| 2. El tracking | Datos de tracking | SkillCorner Open Data | Cuaderno y texto de método | Analytics Cup 2027 |
| 3. La herramienta | Producto para un usuario no técnico | Resultados de la Serie A | Aplicación desplegada | Hackatones y portafolio |

## Pieza 1 · La guía

**Pregunta.** Qué distingue a un campeón de la Serie A de quienes lo persiguen, y cuánto de esa distancia es rendimiento repetible y cuánto es azar.

**Capítulos propuestos.** Cada capítulo es un post.

1. Cuántos puntos hacen falta y cuánto varían de un año a otro.
2. Crear ocasiones frente a convertirlas. Aquí entra el resultado del curso: los goles esperados por remate se repiten entre mitades de temporada y la puntería no.
3. La tabla que debió ser. Puntos esperados frente a puntos reales, al modo de Brechot y Flepp.
4. Gasto y puntos. La relación entre plantilla y posición, y quién rinde por encima o por debajo de su gasto. Aquí se contrasta la idea del gigante dormido.
5. El caso del Milan. Qué le falta según los capítulos anteriores y qué perfil de jugador lo corrige, con la regla de recomendación guardada antes de mirar nombres.

**Datos.** StatsBomb Open Data para la Serie A 2015/2016. Wyscout, publicado por Pappalardo y otros con licencia CC BY 4.0, para la 2017/2018. La temporada actual depende de una fuente por definir.

**Por decidir.** La fuente de la temporada actual. La fuente de gasto o valor de plantilla. Cuántas temporadas cubre el capítulo 1, que solo necesita resultados.

## Pieza 2 · El tracking

**Lo comprobado el 28 de noviembre de 2026.**

- El Analytics Cup 2.0 de SkillCorner y PySport cerró inscripciones. Quien ya estaba inscrito entrega hasta el 18 de diciembre de 2026. Las finales son el 17 de febrero de 2027 en París y el 24 de febrero en Boston. Fuente: https://pysport.org/analytics-cup/editions/analytics-cup2
- Carlos no está inscrito, así que esta edición queda fuera salvo que la organización acepte una inscripción tardía.
- Los datos abiertos de SkillCorner (`SkillCorner/opendata`) tienen licencia MIT y piden dar crédito. Según la página del concurso son 20 partidos de tracking de la A-League australiana 2024/25, eventos dinámicos de 10 de ellos, agregados físicos de 175 partidos y pose corporal de dos partidos. No es la Serie A.

**Lo que el concurso enseña sobre qué se valora.**

- El tema que propusieron para fútbol es el posicionamiento defensivo: forma del equipo, espacios, presión, compacidad y marcas.
- La entrega es un video de tres minutos como máximo y código reproducible sin software propietario.
- El trabajo ganador de 2026 fue una optimización posicional con recocido simulado, que después entró a un paquete abierto.

**Pregunta propuesta, por aprobar.** Cuánto espacio le concede una defensa al rival antes de un remate, medido con control del campo. Responde al tema del concurso y conecta con la guía, porque explica de dónde salen las ocasiones.

**Destino.** Portafolio, con forma de entrega de concurso: cuaderno reproducible, video de tres minutos y texto corto. Sirve para la edición siguiente y para cualquier prueba técnica de un proveedor.

## Pieza 3 · La herramienta

**Qué es.** Un simulador de la temporada de la Serie A. Estima la fuerza de ataque y defensa de cada equipo y simula lo que falta del campeonato. Muestra la probabilidad de título, de puestos de Champions y de descenso, con sus franjas.

**Método.** El modelo bayesiano jerárquico de Baio y Blangiardo, que sus autores aplicaron a la Serie A, comparado con Dixon y Coles. La selección se hace en temporadas pasadas y se mide una sola vez.

**Por qué esa.** Solo necesita resultados de partidos, que tienen fuentes con licencia limpia, así que no depende de ninguna API. Es la base del capítulo 1 de la guía. Sirve también para el proyecto de la Champions, que quedó replanteado como simulación.

**Entregable.** Aplicación desplegada, con una pantalla que un aficionado entienda y una sección de método para quien quiera el detalle.

**Por decidir.** La fuente de resultados, entre openfootball con licencia CC0 y football-data.co.uk con condiciones por confirmar. Dónde se despliega.

## Orden propuesto

1. Pieza 3. No depende de decisiones abiertas sobre datos y produce el primer capítulo de la guía.
2. Pieza 1, capítulos 1 a 3, con las dos temporadas históricas.
3. Pieza 2, cuando se conozcan las bases del Analytics Cup.
4. Pieza 1, capítulos 4 y 5, cuando esté resuelta la fuente de la temporada actual.

## Reglas

Las del encargo. Solo datos reales. Cada cifra sale de código y queda en un archivo. Ninguna descarga antes de leer las condiciones de uso. La regla de recomendación de jugadores se guarda con commit antes de mirar nombres.
