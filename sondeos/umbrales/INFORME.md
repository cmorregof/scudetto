# Sondeo 4 · Umbrales de alarma fijados antes de la temporada

Informe del 29 de noviembre de 2026. Las definiciones están en `PREREGISTRO.md`, guardado en el commit `3d75eab` antes de medir. Las cifras salen de `resultados/resumen.json`, salvo que se cite otro archivo.

## Veredicto

El sondeo se descarta. El criterio pedía como mucho un 25 % de falsas alarmas y la medición dio un 29,2 %. Las otras dos condiciones se cumplen, y la de calibración por muy poco. El resultado se informa como nulo frente al criterio.

## Qué se midió

Se probaron las diez temporadas de la Serie A de 2016/17 a 2025/26, con 200 pares de equipo y temporada. Para cada una, el modelo de Dixon y Coles se ajustó solo con partidos anteriores y simuló la temporada 10.000 veces. La banda va del percentil 5 al 95 de los puntos acumulados. Hay alarma cuando un equipo queda tres jornadas seguidas por debajo de la banda, entre las jornadas 6 y 30. La alarma es falsa si el equipo termina dentro de su banda final o por encima.

## Falsas alarmas

La banda dio 24 alarmas y 7 fueron falsas. La tasa es 29,2 %, con intervalo del 95 % de 11,1 % a 50,0 %. El intervalo contiene el 25 %, así que 24 alarmas no separan la tasa del umbral. El veredicto sigue la estimación puntual, como estaba escrito.

Las alarmas avisaron de la mayoría de los problemas. De los 22 equipos que terminaron por debajo de su banda final, 17 habían recibido alarma. La sensibilidad es 77,3 %, con intervalo de 57,9 % a 94,1 %. La alarma llegó en la jornada 17 de mediana.

Dos cifras fuera del criterio ayudan a leer la tasa. Después de la alarma, 21 de los 24 equipos sumaron menos puntos que lo esperado en los partidos restantes, 6,4 menos de media. Además, si el modelo fuera exacto y todo desvío fuera azar, la tasa de falsas alarmas sería 66,0 %.

## Calibración

La banda cumple el umbral de calibración por dos centésimas de punto. El 87,5 % de las 7.600 lecturas cayó dentro, con intervalo de 84,5 % a 90,4 %. El modelo esperaba 92,5 %. La diferencia es de 4,98 puntos y el umbral era 5.

La cobertura empeora con las jornadas (`resultados/calibracion_por_jornada.csv`). En la jornada 38 quedó dentro el 81,0 % de los equipos, frente a un 91,2 % esperado. Quedaron 22 por debajo y 16 por encima. La banda resulta entonces angosta al final de la temporada.

## Frente a la regla ingenua

La banda mejora a la regla ingenua con la verdad principal. Esa regla compara con el ritmo del año anterior menos 6 puntos. Dio 59 alarmas y 39 fueron falsas, un 66,1 %, con intervalo de 53,8 % a 78,2 %. El F1 de la banda es 0,74 y el de la regla ingenua 0,49. La diferencia es 0,25, con intervalo de 0,11 a 0,38.

Con la verdad de control, que no usa el modelo, el orden se invierte. Ahí el F1 de la banda es 0,54 y el de la regla ingenua 0,76. La ventaja de la banda depende entonces de definir la verdad con la propia banda.

## Ejemplo de 2026/27

El ejemplo queda fuera del criterio. La banda del Milan es retrospectiva, calculada hoy con partidos anteriores al 22 de agosto de 2026. No es el pronóstico registrado en `6562028`. El Milan lleva 27 puntos en 12 partidos, cifra cotejada con el corte del 29 de noviembre. En la jornada 12 la banda va de 13 a 28 y el esperado es 20,6. Las doce lecturas caen dentro (`resultados/ejemplo_2026-27_milan.json`).

## Límites

- Diez temporadas dan 24 alarmas y los intervalos son anchos.
- Los hiperparámetros se eligieron en 2024/25, que es temporada de prueba.
- El modelo no ve los cambios de plantilla del verano y mantiene la fuerza fija.
- Un partido aplazado cuenta en su jornada original, y no se restan sanciones.

## Desviaciones del preregistro

Ninguna definición cambió y la medición se corrió una vez. Las bandas se guardaron en el commit del preregistro. Los archivos del ejemplo se añadieron después, con las figuras.

![Resultado agregado](figuras/resultado_agregado.png)

![Ejemplo del Milan](figuras/ejemplo_milan_2026-27.png)
