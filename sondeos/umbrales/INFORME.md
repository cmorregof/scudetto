# Sondeo 4 · Umbrales de alarma fijados antes de la temporada

Las definiciones están en `PREREGISTRO.md`, commit `3d75eab`, anterior a la medición. Las cifras salen de `resultados/resumen.json`.

## Veredicto

El sondeo se descarta. El criterio pedía como mucho un 25 % de falsas alarmas y la medición dio un 29,2 %. Las otras dos condiciones se cumplen. El resultado es nulo.

## Qué se midió

Se probaron diez temporadas de la Serie A, de 2016/17 a 2025/26. Para cada una, Dixon y Coles se ajustó solo con partidos anteriores y simuló la temporada 10.000 veces. La banda va del percentil 5 al 95 de los puntos acumulados. Hay alarma cuando un equipo queda tres jornadas seguidas por debajo de la banda, entre las jornadas 6 y 30. La alarma es falsa si el equipo termina dentro de su banda final o por encima.

## Falsas alarmas

La banda dio 24 alarmas y 7 fueron falsas. La tasa es 29,2 %, con intervalo del 95 % de 11,1 % a 50,0 %. El intervalo contiene el 25 %, y el veredicto sigue la estimación puntual, como estaba escrito.

Las alarmas avisaron de la mayoría de los problemas. De los 22 equipos que terminaron por debajo de su banda final, 17 habían recibido alarma, un 77,3 %, con intervalo de 57,9 % a 94,1 %.

Dos cifras quedan fuera del criterio. Después de la alarma, 21 de los 24 equipos sumaron menos puntos que lo esperado en los partidos restantes. Además, si todo desvío fuera azar, la tasa de falsas alarmas del modelo sería 66,0 %.

## Calibración

La banda cumple el umbral de calibración por muy poco. El 87,5 % de las 7.600 lecturas cayó dentro, con intervalo de 84,5 % a 90,4 %, y el modelo esperaba 92,5 %. La diferencia es de 4,98 puntos y el umbral era 5.

La cobertura empeora con las jornadas. En la jornada 38 quedó dentro el 81,0 % de los equipos, frente a un 91,2 % esperado, así que la banda es angosta al final.

## Frente a la regla ingenua

La banda mejora a la regla ingenua con la verdad principal. Esa regla compara con el ritmo del año anterior menos 6 puntos. Dio 59 alarmas, con un 66,1 % de falsas e intervalo de 53,8 % a 78,2 %. El F1 de la banda es 0,74 y el de la regla ingenua 0,49. La diferencia es 0,25, con intervalo de 0,11 a 0,38.

Con la verdad de control, que no usa el modelo, el orden se invierte. Ahí el F1 de la banda es 0,54 y el de la regla ingenua 0,76. La ventaja depende entonces de definir la verdad con la propia banda.

## Ejemplo de 2026/27

El ejemplo queda fuera del criterio. La banda del Milan es retrospectiva, calculada hoy con partidos anteriores al 22 de agosto de 2026, y es distinta del pronóstico registrado en `6562028`. El Milan lleva 27 puntos en 12 partidos, cifra cotejada con el corte del 29 de noviembre. En la jornada 12 la banda va de 13 a 28. Las doce lecturas caen dentro (`resultados/ejemplo_2026-27_milan.json`).

## Límites

- Con 24 alarmas los intervalos son anchos.
- Los hiperparámetros se eligieron en 2024/25, que es temporada de prueba.
- El modelo no ve los cambios de plantilla del verano y mantiene la fuerza fija.
- Un aplazado cuenta en su jornada original y no se restan sanciones.

## Desviaciones del preregistro

Ninguna definición cambió y la medición se corrió una vez. El ejemplo se añadió después, con las figuras.
