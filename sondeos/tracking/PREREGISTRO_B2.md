# Sondeo 3, parte B, segundo diseño: sello por campos declarados

Escrito el 30 de noviembre de 2026, antes de construir el comprobador nuevo y antes de que existan los conjuntos ciegos nuevos.

## Por qué hay un segundo diseño

El primer comprobador leía prosa libre con patrones y vocabulario cerrado. En la medición ciega (`resultados/comprobador_medicion_ciega.json`, commit `0712faf`) no dejó pasar ninguna de 180 frases falsas, pero solo aceptó 6 de 131 frases correctas. Ese resultado no se toca y se informa tal cual.

## Diseño nuevo

El redactor entrega cada frase con los campos del JSON que la respaldan: `{"frase": str, "campos": [ruta, ...]}`. El valor verdadero de cada campo lo pone el programa desde el JSON de la situación, nunca el redactor. El comprobador es determinista y trabaja con vocabulario abierto. Hace tres cosas:

1. **Átomos.** Extrae de la frase los átomos comprobables: números con su unidad, nombres de jugador y de equipo, dorsales, direcciones, periodo y sentido del cambio de distancia. Cada átomo debe coincidir con el valor de algún campo declarado, con una tolerancia de redondeo fijada en el código antes de medir. Un átomo que no coincide con ningún campo declarado rechaza la frase.
2. **Anclas.** Cada campo declarado exige que la frase lleve palabras de un conjunto de sinónimos propio de ese campo, y puede prohibir otras cerca de su valor. Así se intenta atar cada número a su magnitud y cada nombre a su papel.
3. **Campos sin usar.** Un campo declarado cuyo valor no aparece en la frase la rechaza.

El comprobador devuelve por frase «sellada» o «rechazada», con motivos, y la lista canónica de hechos verificados (campo y valor) que se mostraría al lector junto a la frase.

Lo que este diseño no puede garantizar, dicho de antemano: una frase puede llevar todos sus átomos correctos y aun así afirmar una relación falsa, una causa, una intención o un hecho sin átomos. La medición dirá cuánto de eso se cuela, por tipo de error.

## Conjuntos

- **Desarrollo.** El conjunto ciego anterior (rama `sondeo-3-ciego`, commit `5885217`), 131 frases correctas y 180 falsas escritas por Claude Opus 5.5. Ya se usó y se miró, así que ahora solo sirve para construir.
- **Prueba.** Dos conjuntos nuevos, de 30 situaciones cada uno, escritos por redactores que no ven el comprobador, ni el anterior, ni los textos anteriores: uno por Claude Opus 5.5 (mismo estilo que el desarrollo) y otro por Claude Sonnet 5.5 (estilo no visto). Cada uno con sus explicaciones correctas y 6 frases falsas por situación. Las situaciones excluyen las 60 ya usadas.

## Medición

Una sola vez, por el orquestador, después del commit que fija el comprobador. Función: `comprobar_sello(situacion: dict, frases: list[dict]) -> list[dict]` en `sondeos/tracking/sello.py`. Se informa por conjunto y en total:

- **Cobertura:** fracción de frases correctas selladas.
- **Fuga:** fracción de frases falsas selladas, total y por tipo.

## Criterio de descarte

No se cambia después de medir. Decide el total de los dos conjuntos de prueba, con la estimación puntual:

1. Se descarta si la cobertura es menor que 70 %.
2. Se descarta si la fuga es mayor que 10 %.

Se informa también la fuga separando los tipos de error con átomo falso (número, nombre, dirección, unidad) de los relacionales y de contenido inventado. Si el diseño pasa el criterio solo en los primeros, se dice así y no se presenta como comprobación completa.

## Límites conocidos

Los dos redactores son modelos de la misma familia. Veinte partidos de una liga. Las frases falsas las escribe quien no conoce el comprobador, así que no son un ataque adaptativo.
