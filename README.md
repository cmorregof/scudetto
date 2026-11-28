# La anatomía de un Scudetto

Una guía sobre cómo se gana un Scudetto.

Proyecto personal de Carlos Manuel Orrego Franco. Estudia con datos qué distingue a un campeón de la Serie A y cuánto de esa distancia es rendimiento repetible y cuánto es azar. Nació en el Taller en Ciencia de Datos y Aprendizaje Automático de la Universidad Nacional de Colombia, sede Manizales.

## Tres piezas

| Pieza | Qué es | Estado |
|---|---|---|
| El simulador | Probabilidad de título, de puestos de Champions y de descenso, con su incertidumbre | Lector de datos listo y probado. Modelos por construir |
| La guía | Cinco capítulos con datos de eventos de la Serie A | Por empezar |
| El tracking | Trabajo con datos de seguimiento para el Analytics Cup 2027 | Por definir |

El diseño completo está en `docs/DISENO.md` y la especificación del simulador en `docs/ESPECIFICACION_SIMULADOR.md`.

## Cómo correrlo

```bash
bash herramientas/bajar_datos.sh        # baja openfootball/italy en una versión fija
python -m simulador.datos datos/openfootball_italy
python -m pytest -q pruebas
```

## Datos

Los resultados salen de [openfootball/italy](https://github.com/openfootball/italy), con licencia CC0 1.0. Comprobado el 28 de noviembre de 2026 con el lector de este repositorio:

- Trece temporadas completas, de 2013/14 a 2025/26, con 380 partidos cada una.
- La temporada 2026/27 trae 50 partidos jugados. La última actualización de la fuente es del 21 de septiembre de 2026.
- Dos partidos tienen resultado decidido por la justicia deportiva y van marcados: Sassuolo contra Pescara en 2016/17 y Verona contra Roma en 2020/21.

Los datos no se guardan en este repositorio. Las sanciones de puntos tampoco están en la fuente, así que una tabla calculada con estos partidos puede diferir de la oficial.

## Bibliografía

`docs/bibliografia.md` lista los textos y las fuentes de datos revisadas, con sus permisos. `bibliografia/MANIFIESTO.md` registra los veinte textos de acceso abierto descargados. Los archivos no se suben, porque acceso abierto no implica permiso de redistribución.

## Reglas del proyecto

Solo datos reales. Cada cifra sale de código y queda en un archivo. Ninguna descarga de un sitio antes de leer sus condiciones de uso. La selección de modelos se hace en validación y se mide una sola vez en prueba.
