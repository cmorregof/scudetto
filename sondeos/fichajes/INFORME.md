# Sondeo 2 · Probabilidad de que un fichaje funcione

29 de noviembre de 2026. Cada cifra sale de `resultados/`.

## Mapa de fuentes

| Fuente | Licencia | Cubre | Falta | Uso |
|---|---|---|---|---|
| Wikipedia en inglés, temporada de cada club | CC BY-SA 4.0 | Titularidades de liga, 2014/15 a 2025/26 | Tabla completa en 17 a 20 clubes hasta 2020/21. En 7 a 11 después | Sí |
| Wikipedia en inglés, traspasos de verano | CC BY-SA 4.0 | Jugador, origen, destino y pago, 2014 a 2024 | Edad y cantera | Sí |
| Wikidata | CC0 | Nacimiento | 32 de 1212 sin fecha | Sí |
| StatsBomb Open Data | Libre citando a StatsBomb | Alineaciones de 2015/16 | El resto | Contraste |
| openfootball/italy | CC0 | Resultados | Alineaciones | No |
| Wyscout en Figshare | CC BY 4.0 | Alineaciones de una temporada | El resto | No |

Otras tres candidatas, las URL, la licencia citada y la fecha de lectura están en `resultados/mapa_fuentes.csv`. Las 298 páginas leídas, con su revisión, en `resultados/fuentes_leidas.csv`.

**Contraste.** En 2015/16 las titularidades de Wikipedia coinciden con StatsBomb en 572 de 592 jugadores. La diferencia máxima es 1.

## Criterio de descarte

- **La fuente: se cumple, con un límite.** Licencia clara y siete temporadas casi completas. Desde 2021/22 cubre la mitad de los clubes o menos.
- **Mejorar a la tasa base: se cumple por poco.** El sondeo no se descarta. El resultado es frágil.

## Datos

- 2340 filas hacia clubes de la Serie A. Entran 1212. Salen 229 por no ser llegadas nuevas y 899 por falta de tabla completa en las dos temporadas.
- Tasa base: funcionan 261 de 1212, el 21,5 % (IC 95 %: 19,3 a 23,9).
- Por edad: 7,4 % hasta 20 años, 20,0 % de 21 a 23, 29,6 % de 24 a 26, 28,4 % de 27 a 29, 27,6 % desde 30. Figura: `resultados/tasa_por_edad.png`.

## Modelo y medición

Regresión logística jerárquica con franja de edad, origen, cesión y club comprador. Registro previo en el commit `73117e1`, antes de calcular resultados de 2019 en adelante.

- Ajuste: 797 llegadas de 2014 a 2018. R-hat máximo 1,005, tamaño efectivo mínimo 1127, cero divergencias.
- **Reserva principal, 2019: 164 llegadas de 17 clubes. Brier 0,1607 contra 0,1718 de la tasa base. Diferencia −0,0111, IC 95 % de −0,0213 a −0,0004 remuestreando clubes.**
- Remuestreando filas el intervalo va de −0,0234 a +0,0011. Con la puntuación log, de −0,0616 a +0,0030. Los dos tocan el cero.
- Reserva secundaria, 2020 a 2024: 251 llegadas de 11 clubes. Diferencia −0,0166, de −0,0215 a −0,0119. Cobertura sesgada.
- Ejemplo: una compra de 24 a 26 años desde la Serie A tiene probabilidad 0,34, con intervalo del 90 % de 0,26 a 0,43.

## Límites

- Ganancia pequeña y margen mínimo. Una sola cohorte de prueba, la de la temporada de la pandemia.
- Buena parte de la señal separa llegadas de primer equipo de llegadas juveniles. Desde otras categorías italianas funcionan 5 de 133. Cuánto queda sin eso: por confirmar.
- La vara cuenta como fallo a quien sale del club, por la razón que sea.
- Quedan fuera los clubes sin tabla completa, sobre todo descendidos.
- Las tablas las llenan voluntarios. Se contrastó una temporada. Que la lista de traspasos esté completa: por confirmar.

## Desviaciones

1. Reserva principal en 2019 y no en 2024, por cobertura. La de 2024 va en la secundaria.
2. Indicador de cesión añadido al modelo.
3. Edad por franjas, con una franja «sin dato».
4. Sin categoría de cantera: la fuente no la trae.
5. La terminal sí llegó a la API de Wikipedia. Sus límites de frecuencia se respetaron con lotes y esperas.

## Qué costaría completarlo

Titularidades de unos 10 clubes por temporada desde 2021/22: un proveedor con licencia, o armarlas desde actas oficiales con condiciones por confirmar.
