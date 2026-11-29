# Encargo: puntos sobre lo esperado del entrenador del Milan

Escrito el 29 de noviembre de 2026 por Claude en la nube, a pedido de Carlos. Queda en espera: Carlos decide cuándo se le entrega a Claude Code. Aplica el método que Ian Graham describe para evaluar entrenadores, con los límites que se declaran abajo.

**Regla de este documento.** Solo hechos con fuente y cifras que salen de código. Ningún juicio sobre la persona. La salida es una tabla, sin adjetivos.

## De dónde sale esto

Una búsqueda del 29 de noviembre armó la línea de tiempo con prensa y comunicados, y contó partidos en los archivos de openfootball. **No se verificó por segunda vez.** Cada fecha y cada cifra de abajo se comprueba antes de usarse. Lo marcado [OF] lo calculó la búsqueda con openfootball.

## La premisa, verificada

El AC Milan anunció a Rúben Amorim como entrenador el 16 de junio de 2026, según el comunicado del club de esa fecha. Su primer partido de Serie A fue el 23 de agosto de 2026, en la jornada 1. La fecha de inicio del contrato está por confirmar.

## Tramos

Un tramo es un par de club y temporada, solo en liga. Cuentan los partidos entre su primer y su último partido, ambos incluidos. No se cuenta desde la fecha de nombramiento.

| Club y temporada | Primer partido suyo | Último partido suyo | Partidos | Puntos [OF] | Estado |
|---|---|---|---|---|---|
| SC Braga 2019/20 | 4 de enero de 2020, jornada 15 | jornada 23 | 9 | 25 | Parcial |
| Sporting CP 2019/20 | 8 de marzo de 2020, jornada 24 | jornada 34 | 11 | 21 | Parcial |
| Sporting CP 2020/21 | jornada 1 | jornada 34 | 34 | 85 | Completa |
| Sporting CP 2021/22 | jornada 1 | jornada 34 | 34 | 85 | Completa |
| Sporting CP 2022/23 | jornada 1 | jornada 34 | 34 | 74 | Completa |
| Sporting CP 2023/24 | jornada 1 | jornada 34 | 34 | 90 | Completa |
| Sporting CP 2024/25 | jornada 1 | 10 de noviembre de 2024, jornada 11 | 11 | 33 | Parcial |
| Manchester United 2024/25 | 24 de noviembre de 2024, jornada 12 | jornada 38 | 27 | 27 | Parcial |
| Manchester United 2025/26 | jornada 1 | 4 de enero de 2026, jornada 20 | 20 | 31 | Parcial |
| AC Milan 2026/27 | 23 de agosto de 2026, jornada 1 | en curso | 5 con datos | 11 | Incompleta. La fuente llega al 20 de septiembre |

Quedan fuera Casa Pia 2018/19, que jugaba en tercera división y no tiene datos, y el filial del Braga.

## Datos

- **Portugal.** Según la búsqueda, `openfootball/europe` tiene la primera división desde 2018/19, con 306 partidos por temporada. No hay 2016/17 ni 2017/18. Los tramos de 2019/20 tienen una sola temporada de historia previa.
- **Inglaterra.** `openfootball/england` tiene la primera división completa, con historia de sobra.
- **Italia.** Ya está en el proyecto. 2026/27 solo tiene 50 partidos con resultado.
- **Nombres.** Un mismo club cambia de nombre entre temporadas en los tres países. Hace falta tabla de alias.
- **Formato.** Portugal escribe el partido de una forma y las otras dos ligas de otra. Algunos archivos traen goleadores en líneas aparte y fechas sin año.

Este encargo comparte lector y tabla de alias con `docs/ENCARGO_FUERZA_ENTRE_LIGAS.md`. Conviene hacer primero esa parte común.

## Cálculo

1. **Modelo.** Secuencial y estrictamente previo al partido, por liga. Se corre con Elo, Dixon y Coles y el jerárquico, y se reportan los tres.
2. **Esperado por partido.** Tres por la probabilidad de ganar más uno por la de empatar. Se suma en el tramo.
3. **Dos esperados.**
   - *Congelado.* La fuerza de todos los equipos se fija al cierre del día anterior a su primer partido en el tramo. Mide lo que se esperaba de la plantilla que recibió.
   - *Partido a partido.* La fuerza se actualiza después de cada partido. Parte de su propio rendimiento entra en la fuerza estimada, así que la diferencia se achica.
   - Se reportan los dos y la distancia entre ellos.
4. **Percentil.** Se simulan 10.000 tramos con las probabilidades de cada partido. El percentil es la proporción de simulaciones con menos puntos que los obtenidos, contando los empates como medio.
5. **Colas.** Cuántos tramos quedan sobre el percentil 90 y bajo el 10, frente a lo que daría el azar, con su probabilidad binomial.
6. **Registro previo.** El código y la lista de tramos se fijan en un commit antes de calcular, como el pronóstico de 2026/27.

## Límites que la salida debe decir

- Son unos diez tramos. Por azar se espera uno en cada cola, así que dos o tres en una cola no prueban nada.
- Cinco tramos tienen entre 9 y 27 partidos. Su varianza es grande.
- Los percentiles dependen del modelo.
- Los tramos de Portugal 2019/20 tienen poca historia previa. Hay que mostrar cuánto cambian al variar el arranque.
- El tramo del Milan está incompleto y desactualizado.
- No hay cuotas, goles esperados, gasto, edad de plantilla ni ventas de jugadores. Sin eso, el cálculo no separa el efecto del entrenador del de la plantilla.

## Pendientes, en orden

- [ ] 1. Verificar las fechas de cada tramo contra una fuente y guardarlas en un archivo de configuración con su enlace.
- [ ] 2. Fijar commits de `openfootball/europe` y `openfootball/england`, y bajar solo Portugal e Inglaterra. Avisar a Carlos del tamaño antes.
- [ ] 3. Extender el lector a los dos formatos, ignorando goleadores y deduciendo el año cuando falta.
- [ ] 4. Tabla de alias de equipos, con prueba de que ningún equipo queda duplicado.
- [ ] 5. Validar conteos: 306 partidos por temporada en Portugal y 380 en Inglaterra e Italia.
- [ ] 6. Validar los puntos de cada tramo contra la tabla de arriba. Si no coinciden, parar y avisar.
- [ ] 7. Ajustar los modelos de fuerza para Portugal e Inglaterra.
- [ ] 8. Commit de registro previo.
- [ ] 9. Calcular los dos esperados, los percentiles y las colas. Guardar en `resultados/entrenador/`.
- [ ] 10. Sensibilidad del arranque de Portugal 2019/20.
- [ ] 11. Tabla final y una figura, sin texto valorativo.

## Fuentes de la línea de tiempo, por verificar

Comunicado del AC Milan del 16 de junio de 2026. Comunicado del Manchester United sobre su salida. Sky Sports sobre su nombramiento en noviembre de 2024. Diário de Notícias, Sábado, Observador, A Bola y Bola na Rede para las fechas de Braga y Sporting. Los enlaces completos están en el informe de la búsqueda, en el chat del 29 de noviembre.
