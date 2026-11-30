# Sondeo 4 · Umbrales de alarma fijados antes de la temporada

Preregistro escrito el 29 de noviembre de 2026, antes de calcular ninguna alarma. El commit que guarda este archivo trae también el código y las bandas. No trae ninguna cifra de alarmas ni de calibración.

## 1. Pregunta

Un club recibe antes de la temporada un documento con los puntos esperados de cada equipo jornada por jornada y una banda alrededor. Durante la temporada, cada jornada da una sola lectura: dentro o fuera de la banda. La pregunta es si una banda fijada así da alarmas útiles con pocas falsas alarmas en las temporadas pasadas de la Serie A.

El sondeo mide equipos y puntos. No juzga a ningún entrenador ni a ninguna persona, y el informe no nombrará a ninguna.

## 2. Datos y temporadas

- **Fuente.** `datos/openfootball_italy/`, de openfootball/italy, licencia CC0 1.0. No se descarga nada.
- **Temporadas de prueba.** Las diez de 2016/17 a 2025/26, con 20 equipos cada una. Son 200 pares de equipo y temporada y 7.600 lecturas.
- **Por qué empiezan en 2016/17.** La fuente empieza en 2013/14. Con esa partida, cada temporada de prueba tiene al menos tres temporadas de historia.
- **Temporada de desarrollo.** 2015/16 no es de prueba. Se usó una vez para comprobar que el código corre de principio a fin, con salida a una carpeta temporal que se borró. No se miró ninguna cifra de esa corrida y no se ajustó ninguna definición con ella.
- **Puntos reales.** Son los que dan los marcadores de la fuente, incluidos los dos partidos decididos por la justicia deportiva, que la fuente trae con su marcador oficial. No se restan sanciones, porque la banda mide lo que pasa en la cancha.
- **Jornada.** Un partido cuenta en su jornada del calendario, se haya jugado cuando se haya jugado. Es la misma convención de `simulador/validacion.py`. La lectura de la jornada j son los puntos de los partidos de las jornadas 1 a j.

## 3. Modelo y bandas

- **Modelo.** Dixon y Coles, el de `simulador/dixon_coles.py`, sin cambios. Los hiperparámetros son los de `resultados/validacion/hiperparametros.json`: ξ = 0,001 por día, penalización 5 y ventana de 1.825 días.
- **Sin fuga de información.** Para cada temporada de prueba, el modelo se ajusta con los partidos de temporadas anteriores, todos jugados antes del primer partido de esa temporada. El corte del ajuste es la fecha de ese primer partido. `historia_previa` falla si algún partido no cumple.
- **Recién ascendidos.** Se usa la regla que ya tiene el modelo. Un equipo que no jugó la temporada anterior recibe la media de ataque y de defensa de los tres últimos de esa temporada. Vale también para un equipo que estuvo en la Serie A dos años antes.
- **Incertidumbre de los parámetros.** Cada temporada se ajusta 500 veces con un bootstrap bayesiano: cada partido de la historia recibe un peso exponencial de media 1. Con cada ajuste se simulan 20 temporadas. Son 10.000 simulaciones por temporada.
- **Simulación.** Cada partido del calendario real se sortea con las probabilidades de victoria local, empate y victoria visitante del modelo. Los dos partidos de despacho se simulan como cualquier otro.
- **Semilla.** 20261129. Cada temporada usa el generador `default_rng([20261129, año de inicio])`.
- **Banda principal.** Del percentil 5 al 95 de los puntos acumulados simulados, por equipo y jornada. Se elige porque es el intervalo que el repositorio ya publica para los puntos finales, y porque con 20 equipos deja esperar un equipo por debajo en cada jornada, que es una carga razonable para quien lee.
- **Banda alternativa, la única.** Del percentil 2,5 al 97,5. Se informa al lado y no entra en el criterio.
- **Límites enteros.** Los puntos son enteros. El límite inferior es el mayor valor que deja como mucho el 5 % de las simulaciones estrictamente por debajo. El superior es el menor que deja como mucho el 5 % estrictamente por encima. La banda incluye sus límites y por eso contiene al menos el 90 %. La fracción que el modelo espera dentro de cada banda se guarda en `bandas/bandas.csv` y es la referencia de calibración.
- **Bandas guardadas.** `bandas/bandas.csv` se guarda en el mismo commit que este archivo. Se calculó sin leer ningún marcador de la temporada correspondiente, y una prueba lo comprueba.

## 4. Definición de alarma

Una lectura está «por debajo» si los puntos acumulados son estrictamente menores que el límite inferior de la banda principal.

**Alarma principal.** Hay alarma en la jornada j si las lecturas de las jornadas j−2, j−1 y j están las tres por debajo, con j−2 ≥ 6 y j ≤ 30. Cada equipo y temporada cuenta como mucho una alarma, la primera.

- Las lecturas empiezan en la jornada 6 porque antes el límite inferior queda cerca de cero y casi no se puede cruzar.
- Se piden tres lecturas seguidas para que un solo mal resultado no dispare la alarma.
- Una alarma después de la jornada 30 deja menos de ocho partidos para actuar y no se cuenta.

## 5. Verdad de referencia

**Verdad principal.** Un equipo tuvo un «problema» en una temporada si terminó con menos puntos que el límite inferior de la banda final, la de la jornada 38, fijada en pretemporada. Una alarma es **falsa** si el equipo no tuvo un problema, es decir, si terminó dentro de la banda final o por encima.

- La verdad usa solo la banda de pretemporada y los puntos finales. No depende de la regla de alarma.
- Límite conocido de esta verdad: los puntos finales incluyen los que ya se habían perdido cuando sonó la alarma. Por eso se informan además dos cifras que no entran en el criterio.
  - **Después de la alarma.** En cuántas alarmas el equipo sumó, en los partidos posteriores a la alarma, menos puntos que la media de pretemporada para esos partidos.
  - **Ruido del modelo.** La misma regla y la misma verdad aplicadas a las 10.000 temporadas simuladas de cada año. Es la tasa de falsas alarmas que saldría si el modelo fuera exacto y todo desvío fuera azar.

## 6. Calibración

Se cuentan las 7.600 lecturas de equipo y jornada. Se compara la fracción observada dentro de la banda principal con la fracción que el modelo espera dentro, que es la media de `dentro_esperado` y queda por encima del 90 % nominal porque los puntos son enteros. Se informan también la fracción por debajo y por encima, el detalle por jornada, la cobertura en la jornada 38 y lo mismo para la banda alternativa.

**Umbral de mala calibración.** La banda está claramente mal calibrada si la fracción observada dentro se aparta de la esperada en más de 5 puntos porcentuales, hacia cualquier lado. Con una esperada cercana al 90 %, eso equivale a que queden fuera la mitad más, o la mitad menos, de las lecturas previstas.

## 7. Regla ingenua y comparación

**Regla ingenua.** No usa ningún modelo. La referencia de un equipo son sus puntos finales de la temporada anterior, sin sanciones. A un equipo que no jugó la temporada anterior se le dan los puntos del equipo que terminó en el puesto 17 de esa temporada. El límite de la jornada j es la referencia por j/38, menos 6 puntos. La alarma se define igual que la principal: tres lecturas seguidas por debajo de ese límite, entre las jornadas 6 y 30.

**Comparación.** Las dos reglas se miden contra la misma verdad principal de la sección 5. Para cada una se informan el número de alarmas, la tasa de falsas alarmas, la sensibilidad (la fracción de los problemas que recibió alarma) y la jornada mediana de la alarma. La cifra que decide es F1, la media armónica de la precisión y la sensibilidad.

**Verdad sin modelo, de control.** La verdad principal sale de la banda del modelo y eso puede favorecerlo. Por eso se informa también, sin que entre en el criterio, la misma comparación contra una verdad que no usa el modelo: el equipo terminó con al menos 10 puntos menos que su referencia ingenua.

## 8. Criterio de descarte

No se cambia después de medir. El sondeo se descarta si pasa cualquiera de estas cosas:

1. La tasa de falsas alarmas de la alarma principal, con la verdad principal, es mayor que el 25 %. Decide la estimación puntual.
2. La fracción observada dentro de la banda principal se aparta de la esperada en más de 5 puntos porcentuales.
3. El F1 de la alarma principal no es mayor que el de la regla ingenua, con la verdad principal.
4. Hay menos de 10 alarmas principales en las diez temporadas. En ese caso la tasa no se puede estimar y el sondeo se informa como no concluyente.

Un resultado nulo se informa como nulo.

## 9. Intervalos

Cada cifra lleva un intervalo del 95 % por bootstrap de percentiles con 10.000 remuestreos. La unidad que se remuestrea es el par de equipo y temporada, de modo que las 38 lecturas de un equipo van juntas. La semilla es la misma del sondeo.

## 10. Límites conocidos antes de medir

- **Hiperparámetros.** Se eligieron en la validación de 2024/25, por puntaje de pronóstico partido a partido, y el proyecto ya midió 2025/26 con ellos. Las temporadas de prueba anteriores usan entonces hiperparámetros elegidos con información posterior. Los marcadores no se filtran, los hiperparámetros sí. No hay forma barata de evitarlo y se declara.
- **Cambios de plantilla.** El modelo solo ve marcadores pasados. No sabe de fichajes ni de ventas del verano. La banda no incluye ese cambio de fuerza entre temporadas, así que puede quedar angosta.
- **Fuerza fija.** La simulación mantiene la fuerza de cada equipo fija toda la temporada.
- **Historia corta.** Las primeras temporadas de prueba tienen tres o cuatro años de historia y no los cinco de la ventana.
- **Pocas temporadas.** Diez temporadas dan pocos problemas y pocas alarmas. Los intervalos serán anchos.
- **Aplazados.** La lectura por jornada del calendario cuenta un partido aplazado en su jornada original. En la vida real esa lectura llega más tarde.
- **Verdad atada al modelo.** La verdad principal usa la banda del modelo. La verdad de control de la sección 7 existe por eso.

## 11. Ejemplo ilustrativo de 2026/27

Queda fuera del criterio. Se construye una banda de pretemporada de 2026/27 con el mismo método y la misma semilla. Esa banda es retrospectiva: se calcula hoy con partidos anteriores al 22 de agosto de 2026. Es distinta del pronóstico registrado en el commit `6562028` y no lo reemplaza. Encima se dibujan los puntos reales de un equipo, el Milan, leídos de `fuentes/serie_a_2026-27_wikipedia.csv` y cotejados contra `resultados/corte_2026-11-29/probabilidades.csv`.

## 12. Orden de trabajo y archivos

1. **Este commit.** `PREREGISTRO.md`, `bandas.py`, `medir.py`, `pruebas/test_umbrales.py` y `bandas/bandas.csv`.
2. **Medición, una sola vez.** `python sondeos/umbrales/medir.py`. Se niega a correr si hay cambios sin commit en la carpeta o si ya existe `resultados/resumen.json`. Comprueba que las simulaciones reproducen las bandas guardadas. Escribe `resultados/lecturas.csv`, `equipos_temporada.csv`, `calibracion_por_jornada.csv`, `por_temporada.csv` y `resumen.json`.
3. **Figuras e informe.** `figuras.py`, `ejemplo.py`, `figuras/` e `INFORME.md`.

Las simulaciones completas pesan demasiado y quedan en `cache/`, fuera del repositorio. Se regeneran con la semilla.

## 13. Entorno

Python 3.13.18, numpy 2.5.3, pandas 3.0.5, scipy 1.18.1 y matplotlib 3.11.2. No son las versiones fijadas en `entorno.yml`. No se instaló ningún paquete.
