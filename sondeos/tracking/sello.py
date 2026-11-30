"""Sondeo 3, parte B, segundo diseño: sello por campos declarados.

Especificación: `PREREGISTRO_B2.md`. Función única:

    comprobar_sello(situacion: dict, frases: list[dict]) -> list[dict]

`situacion` es el JSON de `esquema.py`. Cada elemento de `frases` es
`{"frase": str, "campos": [ruta, ...]}`; cualquier otra clave se ignora. Sale un
diccionario por frase:

    {"frase": str, "veredicto": "sellada" | "rechazada",
     "motivos": [str], "hechos": [{"campo": ruta, "valor": valor del JSON}]}

El comprobador es determinista y de vocabulario abierto: una palabra que no
reconoce no rechaza nada. Solo rechazan las reglas escritas aquí. El valor de cada
campo sale siempre del JSON, nunca del redactor. Comprueba que la frase sea
consistente con el JSON, no que el cálculo o el modelo sean correctos.

REGLAS

1. Rutas. Cada ruta declarada debe existir y ser un campo con regla (`CAMPOS`).
   Una ruta inexistente, o una sin regla (id, player_id, detectado...), rechaza.

2. Átomos. Se extraen de la frase y cada uno debe coincidir con un campo declarado:
   - Números con unidad: `%` o «por ciento» (espacio), `m` o «metros» (distancias,
     paso, radio), «puntos», «puntos porcentuales», «pp» y «décimas de punto»
     (reducción), «minutos» (minuto) y sin unidad (minuto, dorsal, conteos). Se
     leen con coma o punto decimal, con signo menos, y escritos con letras (cero a
     veintidós; «un/una» solo ante «punto», «décima», «de las»,
     «dirección»; «ninguna» vale 0; «medio punto», «medio metro»).
   - Fracción cruda del JSON: un decimal sin unidad entre 0 y 1 con dos o más
     decimales se lee como porcentaje (0,3432 es 34,32 %) o, si la cláusula dice
     «reducción» y coincide, como puntos (0,0036 es 0,36 puntos).
   - Unidad elidida: un decimal sin unidad tras «a», «hasta» o «en» vale por
     metros si la frase ya trae otra distancia en metros. Tras «de A a B %» o
     «de A a B m», A hereda la unidad de B.
   - Un comparador detrás de una cantidad con unidad («0,5 puntos por debajo del
     49,4 %») es una diferencia y no modifica el número que sigue.
   - Fracciones con letras, como porcentaje: «la mitad» 50, «un tercio» 33,3,
     «una cuarta parte» 25, «una quinta parte» 20, «dos tercios», «tres cuartos».
   - Nombres de jugador: nombre completo, sin inicial («Thomas» por «L. Thomas») o
     último apellido. Nombres de equipo: completo o sin el « FC» final.
   - Una palabra con mayúscula a mitad de frase que no es un nombre del JSON
     rechaza («nombre que no está en el dato»).
   - Dirección: conjunto de componentes en toda la frase (portería propia, portería
     rival, banda izquierda, banda derecha). «Atrás», «retrocede», «su área» y
     «su campo» valen portería propia. Una portería tras «N m de» es una
     distancia, no una dirección.
   - Periodo: «primer/segundo tiempo», «primera/segunda parte», «mitad», «periodo».
   - Sentido del cambio de distancia: «acerc-», «más cerca», «recorta la
     distancia», «se aproxima» frente a «alej-», «más lejos», «aumenta la
     distancia», «se separa». «Se acerca a su portería» no cuenta: es un lugar.

3. Tolerancia de los números. Un número escrito con d decimales tiene paso
   u = 10^-d. Las unidades de comparación son: espacio * 100 en porcentaje,
   |reduccion| * 100 en puntos, distancias en metros.
   - Sin modificador: |v - n| <= u / 2 (redondeo normal).
   - Aproximado («unos», «aproximadamente», «alrededor de», «cerca de»...):
     |v - n| <= u.
   - «casi», «algo menos de»: n - u <= v < n.
   - «algo más de», «poco más de»: n < v <= n + u.
   - «más de», «supera», «por encima de»: v > n. «menos de», «por debajo de», «no
     llega a»: v < n. «al menos»: v >= n. «como máximo»: v <= n.
   - «exactamente»: v = n.
   Minuto, dorsal, conteos, paso y radio son exactos y no admiten modificador
   (los conteos sí admiten «al menos» y parecidos).

4. Valores derivados. Solo dos: la fracción direcciones_que_reducen /
   direcciones_evaluadas (con los dos campos declarados y «direcciones» en la
   frase) y el total de jugadores, detectados más extrapolados (con los dos
   declarados). No se admiten diferencias de distancias ni reducciones relativas:
   un número así no coincide con ningún campo y rechaza. La reducción solo se
   acepta en puntos, nunca con «%».

5. Anclas por campo. Una cláusula es el trozo entre «;», punto, « y », « pero ».
   La ventana de un número va desde el número anterior de su misma unidad (o el
   inicio de la cláusula; el «2 m» del paso no cuenta) hasta la coma, los dos
   puntos o el paréntesis siguiente.
   - espacio_original, distancia_poseedor_defensor_m: su ventana no puede llevar
     marcas de «después» (tras, después, queda, deja, baja, cae, sube, pasa a,
     hasta, acerc-, alej-, paso, movimiento, mov-, desplaz-, si, condicional en
     -ría...). En «de A a B», A es el valor de antes y B el de después; en «B en
     lugar de A» y «B frente a A», también.
   - espacio_contrafactual, distancia_contrafactual_m: su ventana debe llevar una
     marca de «después» (o ser el B de «de A a B») y su ventana no puede llevar
     marcas de «antes» (antes, original, inicial, previo, de partida, real, actual).
     Una marca de «antes» en la ventana deja pasar el valor original aunque su
     ventana lleve una de «después» («antes del movimiento»).
   - espacio_*: unidad de porcentaje. El verbo de cambio de la ventana del valor
     contrafactual debe ir con el signo: no «sube» si baja, no «baja» si sube.
   - reduccion: unidad de puntos (o número decimal entre paréntesis en una
     cláusula que habla de puntos). Si es positiva, la cláusula no puede llevar
     «sube», «gana», «aumenta», «negativa». Si es negativa, debe llevar una de
     esas o el signo menos.
   - distancia_poseedor_porteria_m: detrás debe venir «de la portería» (arco, meta,
     puerta) y no «su propia portería». La mención de jugador anterior más cercana
     no puede ser el defensor.
   - distancias entre los dos jugadores y paso: justo detrás no puede venir «de la
     portería», «de la línea», «de la banda» ni «del área».
   - paso_m: no puede ir tras «se acerca/aleja» ni tras «está/queda a».
   - radio_zona_m: la cláusula debe llevar «zona», «radio», «delante», «frente» o
     «área», y detrás no puede venir «de la portería».
   - minuto: «minuto N», «N minutos», «N'» o «en el N».
   - direcciones_*: «direcci-», «opcion-» o «alternativ-» en la frase. En «A de (las) B», A son las que
     reducen y B las evaluadas. En «de las B direcciones», B son las evaluadas.
   - jugadores_*: manda la primera palabra «detectad-» o «extrapolad-» que sigue
     al número en la cláusula.
   - dorsal: entero sin unidad. Su dueño es el jugador del equipo que sigue («el 17
     de Equipo») o, si no, la mención de jugador más cercana en la cláusula. Debe ser el dorsal de ese jugador y ese campo debe estar
     declarado.
   - equipo: el dueño de un nombre de equipo se decide así, en orden: aposición
     («Nombre (Equipo», «Nombre, el 9 de Equipo», «el defensor de Equipo»); si no,
     contexto de espacio o posesión («Equipo controla», «el control de Equipo»,
     «tiene el balón para Equipo»), que es siempre del equipo del poseedor;
     «portería de Equipo» es del equipo del defensor; si no, el jugador más
     cercano. El equipo debe ser el de su dueño. partido.equipo_local y
     partido.equipo_visitante piden además «local» o «visitante» en la frase, y
     esa palabra debe ir con el equipo correcto; también vale «A contra B», con
     el local primero.
   - papeles de los nombres: quien «tiene», «lleva» o «conduce» el balón, o va
     «con el balón», debe ser el poseedor; «X es el
     defensor» y «el defensor, X» piden que X lo sea, y lo mismo con «poseedor»;
     «el espacio de X» pide que X sea el poseedor; «X controla/tiene/pierde...
     espacio, control, % o puntos» no vale con el defensor; «X da», «X se mueve»,
     «X se desplaza» y «X retrocede» no valen con el poseedor.

6. Declaración y uso. Todo átomo debe coincidir con un campo declarado. Todo campo
   declarado debe usarse. Dos campos numéricos distintos no pueden apoyarse en el
   mismo número. Una frase que solo declara nombres de jugador debe atarlos a su
   papel («X tiene el balón», «X es el defensor»); un nombre solo no es un hecho.

7. Marcas de contenido no comprobable. Rechazan la frase entera: causa (porque, ya
   que, debido a, gracias a, por eso, se debe a...), intención y consejo (para +
   infinitivo, para que, quería, buscaba, intenta, debería, tendría que...),
   valoración (demasiado, error, acierto, peligro...), negación («no», nunca,
   tampoco; «no llega a» es un comparador y no cuenta) y universales (todos,
   siempre, único, mayoría, cualquier, «la mayor del partido»). «Así que» y «hace que» no son marcas.

DECISIONES Y LÍMITES

- Punto de compromiso: ante la duda se rechaza. Se eligió fuga baja a costa de
  cobertura con redactores de otro estilo. En desarrollo (cifras de desarrollo,
  no de medición; `resultados/sello_desarrollo.json`) el sello acepta 130 de 131
  frases correctas y 0 de 180 falsas. Las marcas del punto 7 no cuestan ninguna
  frase correcta en desarrollo; sin ellas se cuelan 5 falsas (4 de causa
  inventada y 1 de hecho ausente). Las de negación, valoración y universales no
  cambian nada en desarrollo: se dejan por prudencia y pueden costar cobertura.
- Lo que más cobertura puede costar fuera de desarrollo: las anclas de antes y
  después (un valor contrafactual sin ninguna marca de «después» se rechaza), los
  campos declarados que la frase no nombra de forma literal y los nombres de
  equipo abreviados de otra manera.
- No se puede detectar un hecho inventado sin átomos ni marcas dentro de una frase
  que además lleva un átomo correcto («La jugada de X terminó en remate, en el
  minuto 72»). Tampoco un comparador que no esté en la lista.
- Una dirección vaga («hacia la banda» sin lado, «en diagonal» sin más) no sella.
"""
from __future__ import annotations

import re

SELLADA, RECHAZADA = "sellada", "rechazada"

# Campos con regla de sello y su clase.
CAMPOS = {
    "minuto": "num", "periodo": "periodo",
    "poseedor.nombre": "nombre", "defensor.nombre": "nombre",
    "poseedor.dorsal": "num", "defensor.dorsal": "num",
    "poseedor.equipo": "equipo", "defensor.equipo": "equipo",
    "partido.equipo_local": "equipo", "partido.equipo_visitante": "equipo",
    "jugadores_detectados": "num", "jugadores_extrapolados": "num",
    "distancia_poseedor_defensor_m": "num", "distancia_contrafactual_m": "num",
    "distancia_poseedor_porteria_m": "num", "paso_m": "num", "radio_zona_m": "num",
    "direcciones_evaluadas": "num", "direcciones_que_reducen": "num",
    "espacio_original": "num", "espacio_contrafactual": "num", "reduccion": "num",
    "direccion_optima": "direccion", "cambio_distancia": "cambio",
}

L = r"[^\W\d_]"                      # una letra
IZQ, DER = r"(?<![\w·])", r"(?![\w·])"

PALABRAS = {"cero": 0, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
            "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13,
            "catorce": 14, "quince": 15, "dieciséis": 16, "diecisiete": 17, "dieciocho": 18,
            "diecinueve": 19, "veinte": 20, "veintiuno": 21, "veintiún": 21, "veintidós": 22,
            "ninguna": 0, "ninguno": 0, "ningún": 0}
FRACCIONES = [
    (r"tres cuart[oa]s(?: partes)?", 75.0), (r"dos tercios|dos terceras partes", 200 / 3),
    (r"(?:la )?mitad", 50.0), (r"un tercio|una tercera parte", 100 / 3),
    (r"una cuarta parte|un cuarto", 25.0), (r"una quinta parte|un quinto", 20.0),
]
_RE_NUM = re.compile(r"(?<![\w,.·])([−–-]?)(\d+(?:[.,]\d+)?)(?![\w·]|[.,]\d)")
_RE_PAL = re.compile(IZQ + r"(" + "|".join(PALABRAS) + r")" + DER)
_RE_UNO = re.compile(IZQ + r"(un|una|uno)(?=\s+(?:de\s+las|de\s+los|de\s+ellas|punto|décima|"
                     r"sola|solo|dirección|jugador|metro)" + DER + ")")
_RE_MEDIO = re.compile(IZQ + r"(medio|media)(?=\s+(?:punto|metro)" + DER + ")")
_RE_FRAC = re.compile(IZQ + r"(?:" + "|".join(f"(?P<f{i}>{p})" for i, (p, _) in
                                               enumerate(FRACCIONES)) + r")" + DER)
UNIDADES = [
    ("pct", re.compile(r"\s*(?:%|por\s+ciento" + DER + ")")),
    ("dec", re.compile(r"\s*décimas?(?:\s+de\s+punto)?" + DER)),
    ("cen", re.compile(r"\s*centésimas?(?:\s+de\s+punto)?" + DER)),
    ("pts", re.compile(r"\s*(?:puntos?(?:\s+porcentuales?)?|pp|pts|p\.\s?p\.)" + DER)),
    ("m", re.compile(r"\s*(?:metros?|mts?|m)" + DER)),
    ("min", re.compile(r"\s*(?:minutos?" + DER + "|min" + DER + r"|['′’])")),
]

ART = r"(?:\s+(?:el|la|los|las|un|una|unos|unas))?\s*$"
MODIFICADORES = [
    ("poco_mas", r"(?:algo|poco|un\s+poco|ligeramente|apenas|levemente)\s+(?:más|por\s+encima)\s+(?:de|del|que)" + ART),
    ("casi", r"(?:algo|poco|un\s+poco|ligeramente|apenas|levemente)\s+(?:menos|por\s+debajo)\s+(?:de|del|que)" + ART),
    ("casi", r"(?:casi|rozando|rozan|roza)(?:\s+(?:de|del))?" + ART),
    ("exacto", r"(?:exactamente|justamente|exactos)(?:\s+(?:de|del|en))?" + ART),
    ("ge", r"(?:al\s+menos|como\s+mínimo|por\s+lo\s+menos|mínimo)(?:\s+(?:de|del))?" + ART),
    ("le", r"(?:como\s+máximo|como\s+mucho|a\s+lo\s+sumo|máximo)(?:\s+(?:de|del))?" + ART),
    ("menos", r"(?:menos|menor|inferior|por\s+debajo|debajo|no\s+lleg\w+|no\s+alcanz\w+|no\s+super\w+|"
              r"sin\s+llegar|sin\s+alcanzar)(?:\s+(?:de|del|que|a|al))?" + ART),
    ("mas", r"(?:más|mayor|superior|por\s+encima|encima|arriba|super\w+|sobrepas\w+|exced\w+|rebas\w+)"
            r"(?:\s+(?:de|del|que|a|al))?" + ART),
    ("aprox", r"(?:unos|unas|aproximadamente|aprox\.?|alrededor|en\s+torno|cerca|más\s+o\s+menos|"
              r"rond\w+|prácticamente|~)(?:\s+(?:de|del|a|al))?" + ART),
]
MODIFICADORES = [(k, re.compile(IZQ + p)) for k, p in MODIFICADORES]

DESPUES = re.compile(IZQ + r"(?:tras|después|luego|qued\w+|dej\w+|baj\w+|cae\w*|caer\w*|cayó|sub\w+|"
                     r"pasa\w*|pasó|hasta|acerc\w+|alej\w+|desciend\w+|descend\w+|disminu\w+|aument\w+|"
                     r"recort\w+|reduc\w+|termina\w*|acaba\w*|si|(?!porter|mayor|minor|categor|teor|trayector)"
                     + L + r"{3,}rían?|nuev[oa]|"
                     r"contrafactual\w*|hipotétic\w+|result\w+|final\w*|paso|movimiento|desplazamiento|mov\w+|muev\w+|desplaz\w+)" + DER)
ANTES = re.compile(r"(?<!que )" + IZQ + r"(?:antes|original\w*|inicial\w*|previ[oa]\w*|de\s+partida|"
                   r"al\s+principio|de\s+entrada|real|reales|actual\w*)" + DER)
SUBE = re.compile(IZQ + r"(?:sub\w+|aument\w+|gan[aóe]\w*|crec\w+|increment\w+|ampl[ií]\w+|negativ\w+)" + DER
                  + r"|puntos?(?:\s+porcentuales?)?\s+más" + DER + r"|" + IZQ + r"más\s+(?:espacio|control)")
SUBE_ESP = re.compile(IZQ + r"(?:sub\w+|aument\w+|gan[aóe]\w*|crec\w+|increment\w+|ampl[ií]\w+)" + DER)
BAJA_ESP = re.compile(IZQ + r"(?:baj\w+|cae\w*|caer\w*|cayó|reduc\w+|pierd\w+|perd\w+|disminu\w+|"
                      r"desciend\w+|descend\w+|recort\w+)" + DER)
ANCLA_RADIO = re.compile(IZQ + r"(?:zona|radio|delante|frente|área)" + DER)
PORTERIA = r"(?:portería|arco|meta|puerta|marco)"
TRAS_M_PORTERIA = re.compile(r"\s*(?:de|del|a|al|hasta)\s+(?P<det>la\s+|el\s+|su\s+)?(?P<pro>propi[ao]\s+)?"
                             + PORTERIA + DER + r"(?P<cola>\s+propi[ao])?")
NO_JUGADOR = re.compile(r"\s*(?:de|del|a|al)\s+(?:la\s+|el\s+|su\s+)?(?:propia\s+)?(?:" + PORTERIA +
                        r"|línea|banda|área|córner|centro|medio\s+campo|fondo)" + DER)
ANTE_PASO = re.compile(r"(?:(?:acerc|alej)\w+(?:\s+(?:otros|unos|esos|los))?|"
                       r"(?:está|estaba|estaría|qued\w+|sitúa|encuentra|halla)\s+a"
                       r"(?:\s+(?:solo|sólo|tan\s+solo|apenas))?)\s*$")

MARCAS = [
    ("causa", r"porque|ya\s+que|puesto\s+que|dado\s+que|debido\s+a|debido\s+al|gracias\s+a|gracias\s+al|"
              r"por\s+es[oa]|por\s+ello|por\s+lo\s+que|por\s+culpa|a\s+causa|a\s+raíz|se\s+deb\w+\s+a|pues"),
    ("intención o consejo", r"para\s+que|para\s+(?:no\s+)?" + L + r"{2,}(?:ar|er|ir)(?:se|le|lo|la|les|los|las)?|"
                            r"con\s+el\s+fin|con\s+la\s+intención|con\s+la\s+idea|quer[íi]\w+|quier\w+|"
                            r"busc\w+|intent\w+|pretend\w+|trat\w+\s+de|deber[íi]a\w*|debe|deben|"
                            r"tendría\w*\s+que|tiene\w*\s+que|hay\s+que|conviene\w*|oblig\w+|decid\w+"),
    ("valoración", r"demasiado|buen[oa]s?|mal[oa]s?|error\w*|aciert\w+|peligr\w+|excelente\w*|brillante\w*|"
                   r"correctamente|perfect\w+|decisiv\w+"),
    ("negación", r"no(?!\s+(?:lleg|alcanz|super))|nunca|jamás|tampoco|ni"),
    ("universal", r"tod[oa]s|siempre|cualquier\w*|únic[oa]s?|mayoría|minoría|"
                  r"(?:más|mayor|menor|mejor|peor)\s+(?:\w+\s+)?(?:del|de\s+la|de\s+toda\s+la|de\s+todo\s+el)\s+"
                  r"(?:partido|encuentro|muestra|temporada|liga|jornada|torneo|campeonato)"),
]
MARCAS = [(k, re.compile(IZQ + r"(?:" + p + r")" + DER)) for k, p in MARCAS]

ACERCA, ALEJA = "se acerca al poseedor", "se aleja del poseedor"
_LUGAR = r"\s+(?:más\s+)?(?:a|al|hacia|de|del)\s+(?:su|la|el)\s+(?:propia\s+)?(?:" + PORTERIA + \
         r"|banda|área|línea|centro)"
RE_ACERCA = re.compile(IZQ + r"(?:acerc\w+(?!" + _LUGAR + r")|aproxim(?:a|an|ó|e|aría|arse|ándose)" + DER + r"|más\s+cerca(?!\w)|"
                       r"(?:recort|reduc|acort|cierr|disminu)\w*\s+(?:la\s+|su\s+)?distancia|"
                       r"distancia\s+(?:se\s+)?(?:reduc|baj|disminu|acort|cae)\w*)")
RE_ALEJA = re.compile(IZQ + r"(?:alej\w+(?!" + _LUGAR + r")|se\s+separ\w+|más\s+lejos(?!\w)|"
                      r"(?:aument|ampl[ií]|abr|agrand|increment|gan)\w*\s+(?:la\s+|su\s+)?distancia|"
                      r"distancia\s+(?:se\s+)?(?:aument|sub|crec|ampl[ií])\w*)")

RE_PERIODO = re.compile(IZQ + r"(?:(?P<p1>primer|primera|1\.?[ºªer]+)|(?P<p2>segundo|segunda|2\.?[ºªo]+))\s+"
                        r"(?:tiempo|parte|mitad|periodo|período)" + DER)
RE_M_DE_PORTERIA = re.compile(r"(?:metros?|mts?|m)\s+(?:de|del|a|al)\s+(?:la\s+|el\s+|su\s+)?(?:propia\s+)?"
                              + PORTERIA + r"(?:\s+(?:propi[ao]|rival|contrari[ao]|que\s+ataca\w*))?")
COMPONENTES = [
    ("propia", re.compile(IZQ + r"(?:su\s+(?:propi[ao]\s+)?(?:" + PORTERIA + r"|área|campo)|(?:la|el)\s+propi[ao]\s+"
                          + PORTERIA + r"|" + PORTERIA + r"\s+(?:propi[ao]|que\s+defiende)|"
                          r"(?:hacia\s+|para\s+)?atrás|retroced\w+|retras\w+)" + DER)),
    ("rival", re.compile(IZQ + r"(?:(?:" + PORTERIA + r"|área|campo)\s+(?:rival|contrari[ao]|del\s+rival|que\s+ataca\w*)|"
                         r"hacia\s+(?:a)?delante|avanz\w+)" + DER)),
    ("izquierda", re.compile(IZQ + r"izquierd[ao]" + DER)),
    ("derecha", re.compile(IZQ + r"derech[ao]" + DER)),
    ("banda sin lado", re.compile(IZQ + r"bandas?(?!\s+(?:izquierd|derech))" + DER)),
]
RE_DIAGONAL = re.compile(IZQ + r"diagonal\w*")
RE_Y_DIRECCION = re.compile(r"\s(?:y|e)\s(?=(?:hacia\s+|a\s+)?(?:la\s+|su\s+)?(?:propia\s+)?"
                            r"(?:banda|portería|izquierda|derecha))")
RE_CORTE = re.compile(r";|\s(?:y|e|pero|mientras|aunque)\s|\.\s")

POS, DEF, RPOS, RDEF, LOC, VIS = "①", "②", "③", "④", "⑤", "⑥"
JUG = POS + DEF + RPOS + RDEF
GLUE = re.compile(r"^\s*(?:\(\s*)?(?:,\s*)?(?:(?:el|la|dorsal|con\s+el|número|con\s+dorsal|con\s+el\s+dorsal)\s+)?"
                  r"(?:\d+\s*)?(?:\)\s*)?(?:,\s*)?(?:(?:jugador|futbolista|delantero|centrocampista|lateral|"
                  r"central|extremo)\s+)?(?:(?:de|del)\s+)?$")
ESP_ANTES = re.compile(r"(?:(?:control|espacio|dominio|posesión|balón|pelota|zona)\s+(?:de|del|para|a\s+favor\s+de|a)|"
                       r"(?:deja|dejando|dejar|dejaría|deje)\s+a)\s+$")
ESP_DESPUES = re.compile(IZQ + r"(?:control\w*|domin\w+|balón|pelota|posesión|espacio)" + DER + r"|%|"
                         + IZQ + r"puntos?" + DER)
PORT_ANTES = re.compile(PORTERIA + r"\s+(?:de|del|que\s+defiende|defendida\s+por)\s+$")
_BALON = r"(?:balón|pelota|posesión|esférico)"
# Posesión dicha antes del balón («X tiene el balón») o después («el balón lo tiene X»).
RE_TIENE_BALON = re.compile(IZQ + r"(?:tien\w+|ten[íi]a\w*|llev\w+|conduc\w+|recib\w+|pose[eíy]\w*|manej\w+|con)\s+"
                            r"(?:el\s+|la\s+)" + _BALON + DER)
RE_BALON_DE = re.compile(IZQ + _BALON + r"\s+(?:lo\s+|la\s+)?(?:tien\w+|llev\w+|conduc\w+|es\s+de|está\s+en|en\s+poder\s+de)" + DER)
RE_LOCAL = re.compile(IZQ + r"(?:local|locales|casa|anfitri\w+)" + DER)
RE_VISITA = re.compile(IZQ + r"(?:visitantes?|visita|fuera\s+de\s+casa|forastero\w*)" + DER)


def _valor(s: dict, ruta: str):
    v = s
    for parte in ruta.split("."):
        v = v[parte]
    return v


def _existe(s: dict, ruta: str) -> bool:
    try:
        _valor(s, ruta)
    except (KeyError, TypeError, IndexError):
        return False
    return True


def variantes_nombre(nombre: str) -> list[str]:
    """Formas aceptadas de un nombre de jugador: completo, sin inicial, último apellido."""
    partes = nombre.split()
    sin = [p for p in partes if not re.fullmatch(r"[A-ZÁÉÍÓÚÑ]\.", p)]
    v = [nombre]
    if sin and len(sin) < len(partes):
        v.append(" ".join(sin))
    if sin and len(sin[-1]) >= 3:
        v.append(sin[-1])
    return list(dict.fromkeys(v))


def variantes_equipo(nombre: str) -> list[str]:
    v = [nombre]
    if nombre.endswith(" FC") and len(nombre) > 6:
        v.append(nombre[:-3])
    return v


def coincide(v: float, n: float, d: int, mod: str) -> bool:
    """¿El número escrito `n`, con `d` decimales y modificador `mod`, vale por `v`?"""
    u, e = 10.0 ** -d, 1e-9
    if mod == "":
        return abs(v - n) <= u / 2 + 1e-6
    if mod == "aprox":
        return abs(v - n) <= u + 1e-6
    if mod == "casi":
        return n - u - e <= v < n - e
    if mod == "poco_mas":
        return n + e < v <= n + u + e
    if mod == "mas":
        return v > n + e
    if mod == "menos":
        return v < n - e
    if mod == "ge":
        return v >= n - e
    if mod == "le":
        return v <= n + e
    if mod == "exacto":
        return abs(v - n) <= e
    return False


class _Frase:
    def __init__(self, s: dict, frase: str):
        self.s, self.frase = s, frase
        self.motivos: list[str] = []
        self.menciones: list[tuple[int, int, str]] = []     # jugadores: ① ② ③ ④
        self.equipos: list[tuple[int, int, str]] = []       # ⑤ ⑥
        self._enmascarar()
        self.tl = self.t.lower()
        if len(self.tl) != len(self.t):                     # caso raro de Unicode
            self.tl = self.t
        self._periodos()
        self._clausulas()
        self._numeros()

    # -- nombres --------------------------------------------------------------------
    def _enmascarar(self) -> None:
        s, t = self.s, self.frase
        pos, dfn = variantes_nombre(s["poseedor"]["nombre"]), variantes_nombre(s["defensor"]["nombre"])
        loc = variantes_equipo(s["partido"]["equipo_local"])
        vis = variantes_equipo(s["partido"]["equipo_visitante"])
        tabla: dict[str, set[str]] = {}
        for marca, formas in ((POS, pos), (DEF, dfn), (LOC, loc), (VIS, vis)):
            for f in formas:
                tabla.setdefault(f, set()).add(marca)
        for forma in sorted(tabla, key=lambda x: -len(x)):
            for m in list(re.finditer(IZQ + re.escape(forma) + DER, t)):
                if len(tabla[forma]) > 1:
                    self.motivos.append(f"nombre ambiguo entre dos entidades del dato: «{forma}»")
                marca = sorted(tabla[forma])[0]
                (self.menciones if marca in JUG else self.equipos).append((m.start(), m.end(), marca))
                t = t[:m.start()] + marca + "·" * (len(forma) - 1) + t[m.end():]
        for marca, patron in ((RPOS, r"[Pp]oseedor(?:es)?|[Pp]ortador(?:es)?"), (RDEF, r"[Dd]efensor(?:es)?")):
            for m in list(re.finditer(IZQ + r"(?:" + patron + r")" + DER, t)):
                self.menciones.append((m.start(), m.end(), marca))
                t = t[:m.start()] + marca + "·" * (m.end() - m.start() - 1) + t[m.end():]
        self.menciones.sort()
        self.equipos.sort()
        for m in re.finditer(IZQ + r"[A-ZÁÉÍÓÚÑ][\w'’-]*", t):
            previo = t[:m.start()].rstrip(" \t«\"'“¿¡(")
            if previo == "" or previo[-1] in ".:;!?":
                continue
            self.motivos.append(f"nombre que no está en el dato: «{m.group()}»")
        self.t = t

    # -- periodo --------------------------------------------------------------------
    def _periodos(self) -> None:
        self.periodos: list[int] = []
        for m in list(RE_PERIODO.finditer(self.tl)):
            self.periodos.append(1 if m.group("p1") else 2)
            self.tl = self.tl[:m.start()] + "⑦" + "·" * (m.end() - m.start() - 1) + self.tl[m.end():]

    # -- cláusulas ------------------------------------------------------------------
    def _clausulas(self) -> None:
        base = RE_Y_DIRECCION.sub(lambda m: "·" * len(m.group()), self.tl)
        cortes = [0]
        for m in RE_CORTE.finditer(base):
            cortes.append(m.end())
        cortes.append(len(base))
        self.cls = [(a, b) for a, b in zip(cortes, cortes[1:]) if b > a]

    def clausula(self, p: int) -> tuple[int, int]:
        for a, b in self.cls:
            if a <= p < b:
                return a, b
        return self.cls[-1] if self.cls else (0, len(self.tl))

    # -- números --------------------------------------------------------------------
    def _numeros(self) -> None:
        tl, crudos = self.tl, []
        for m in _RE_NUM.finditer(tl):
            txt = m.group(2).replace(".", ",")
            d = len(txt.split(",")[1]) if "," in txt else 0
            crudos.append({"a": m.start(), "b": m.end(), "n": float(txt.replace(",", ".")), "d": d,
                           "neg": bool(m.group(1)) and (m.start() == 0 or tl[m.start() - 1] in " (")})
        for m in _RE_PAL.finditer(tl):
            crudos.append({"a": m.start(), "b": m.end(), "n": float(PALABRAS[m.group(1)]), "d": 0, "neg": False})
        for m in _RE_UNO.finditer(tl):
            crudos.append({"a": m.start(), "b": m.end(), "n": 1.0, "d": 0, "neg": False})
        for m in _RE_MEDIO.finditer(tl):
            crudos.append({"a": m.start(), "b": m.end(), "n": 0.5, "d": 1, "neg": False})
        for m in _RE_FRAC.finditer(tl):
            k = next(i for i in range(len(FRACCIONES)) if m.group(f"f{i}"))
            crudos.append({"a": m.start(), "b": m.end(), "n": FRACCIONES[k][1], "d": 0, "neg": False,
                           "u": "pct", "fin": m.end()})
        crudos.sort(key=lambda x: x["a"])
        # Una palabra de número dentro de una fracción («dos tercios») no cuenta aparte.
        fr = [(x["a"], x["b"]) for x in crudos if x.get("u") == "pct" and "fin" in x]
        crudos = [x for x in crudos if "fin" in x or not any(a <= x["a"] < b for a, b in fr)]
        for x in crudos:
            if "u" not in x:
                x["u"], x["fin"] = "", x["b"]
                for nombre, patron in UNIDADES:
                    mu = patron.match(tl, x["b"])
                    if mu:
                        x["u"], x["fin"] = nombre, mu.end()
                        break
            if x["u"] == "dec":
                x["n"], x["d"], x["u"] = x["n"] / 10, x["d"] + 1, "pts"
            elif x["u"] == "cen":
                x["n"], x["d"], x["u"] = x["n"] / 100, x["d"] + 2, "pts"
            previo = tl[max(0, x["a"] - 40):x["a"] - (1 if x["neg"] else 0)]
            x["mod"] = ""
            for k, p in MODIFICADORES:
                mm = p.search(previo)
                # «0,5 puntos por debajo del 49,4 %» es una diferencia, no un comparador.
                if mm and not re.search(r"(?:puntos?(?:\s+porcentuales?)?|%|metros?|\dm|\d\s+m)\s+$", previo[:mm.start()]):
                    x["mod"] = k
                if mm:
                    break
            x["paren"] = bool(re.search(r"\(\s*[−–-]?$", tl[:x["a"]] + ("" if not x["neg"] else "")) or
                              re.search(r"\(\s*$", tl[:x["a"] - (1 if x["neg"] else 0)]))
            x["par"] = ""
        # «de A a B»: A es el valor de antes y hereda la unidad de B.
        # «B en lugar de A», «B frente a A»: lo mismo, en el otro orden.
        det = r"(?:\s+(?:estar|quedar|quedarse))?(?:\s+a)?(?:\s+(?:el|los|un|unos))?\s+"
        for x, y in zip(crudos, crudos[1:]):
            entre = tl[x["fin"]:y["a"]]
            if re.fullmatch(r"\s+(?:a|al|hasta)" + det, entre) and \
                    re.search(IZQ + r"(?:de|del|desde)" + det + "$", tl[:x["a"]]):
                if x["u"] == "" and y["u"] in ("pct", "m"):
                    x["u"] = y["u"]
                if x["u"] == y["u"] and x["u"] in ("pct", "m"):
                    x["par"], y["par"] = "de", "a"
            elif re.fullmatch(r"\s+(?:en\s+lugar\s+de|en\s+vez\s+de|frente\s+a|respecto\s+a|desde)" + det, entre) \
                    and x["u"] == y["u"] and x["u"] in ("pct", "m"):
                x["par"], y["par"] = "a", "de"
        for x in crudos:                                    # «desde el 34,3 %»
            if x["par"] == "" and x["u"] in ("pct", "m") and \
                    re.search(IZQ + r"(?:desde|partiendo\s+de)(?:\s+(?:el|los|un|unos))?\s+$", tl[:x["a"]]):
                x["par"] = "de"
        # Unidad elidida: «a 5,44 metros; tras el paso, a 7,19».
        hay_m = any(x["u"] == "m" for x in crudos)
        for x in crudos:
            if x["u"] == "" and x["d"] >= 1 and hay_m and re.search(IZQ + r"(?:a|hasta|en)\s+$", tl[:x["a"]]) \
                    and not x["paren"]:
                x["u"] = "m"
        self.nums = crudos
        paso = float(self.s.get("paso_m", -1))
        for x in self.nums:
            ca, cb = self.clausula(x["a"])
            x["cl"] = (ca, cb)
            ini = ca
            fin = cb
            if x["u"] in ("pct", "m"):
                for y in self.nums:
                    if y is not x and y["u"] == x["u"] and ca <= y["a"] < cb and \
                            not (y["u"] == "m" and y["n"] == paso and y["d"] == 0):
                        if y["fin"] <= x["a"]:
                            ini = max(ini, y["fin"])
                        elif y["a"] >= x["fin"]:
                            fin = min(fin, y["a"])
            corte = re.search(r"[,:(]", tl[x["fin"]:fin])
            if corte:
                fin = x["fin"] + corte.start()
            x["ventana"] = tl[ini:x["a"]] + " # " + tl[x["fin"]:fin]
            x["clausula"] = tl[ca:cb]
            x["despues"] = bool(DESPUES.search(x["ventana"]))
            x["antes"] = bool(ANTES.search(x["ventana"]))

    # -- utilidades de cercanía -----------------------------------------------------
    def cercana(self, p: int, lista: list, clausula: bool = True, solo_antes: bool = False):
        """La mención más cercana a la posición `p`; primero dentro de su cláusula."""
        def dist(m):
            return p - m[1] if m[1] <= p else m[0] - p + 0.5
        ca, cb = self.clausula(p)
        dentro = [m for m in lista if ca <= m[0] < cb and (not solo_antes or m[1] <= p)]
        if dentro:
            return min(dentro, key=dist)
        if clausula:
            antes = [m for m in lista if m[1] <= p]
            if antes:
                return max(antes, key=lambda m: m[1])
            if not solo_antes:
                despues = [m for m in lista if m[0] >= p]
                if despues:
                    return min(despues, key=lambda m: m[0])
        return None


def _papel(marca: str) -> str:
    return "poseedor" if marca in (POS, RPOS) else "defensor"


def _direccion(tl: str) -> tuple[set[str], bool]:
    limpio = RE_M_DE_PORTERIA.sub(lambda m: "·" * len(m.group()), tl)
    comp = set()
    for nombre, patron in COMPONENTES:
        if patron.search(limpio):
            comp.add(nombre)
            if nombre in ("propia", "rival"):
                limpio = patron.sub(lambda m: "·" * len(m.group()), limpio)
    return comp, bool(RE_DIAGONAL.search(limpio))


def _sellar(s: dict, obj: dict) -> dict:
    frase = str(obj.get("frase", ""))
    campos = list(dict.fromkeys(obj.get("campos") or []))
    f = _Frase(s, frase)
    mot = f.motivos
    usados: set[str] = set()

    # 1. Rutas.
    for c in campos:
        if not isinstance(c, str) or not _existe(s, c):
            mot.append(f"ruta que no existe en el dato: {c}")
        elif c not in CAMPOS:
            mot.append(f"campo sin regla de sello: {c}")
    decl = [c for c in campos if isinstance(c, str) and c in CAMPOS and _existe(s, c)]
    if not campos:
        mot.append("la frase no declara ningún campo")

    # 7. Marcas de contenido no comprobable.
    for clase, patron in MARCAS:
        for m in patron.finditer(f.tl):
            mot.append(f"marca de {clase}: «{m.group()}»")

    pos, dfn = s["poseedor"], s["defensor"]
    e0, e1, red = 100 * s["espacio_original"], 100 * s["espacio_contrafactual"], 100 * s["reduccion"]
    d0, d1 = s["distancia_poseedor_defensor_m"], s["distancia_contrafactual_m"]

    # 2. Nombres de jugador y sus papeles.
    for marca, ruta in ((POS, "poseedor.nombre"), (DEF, "defensor.nombre")):
        hay = any(m[2] == marca for m in f.menciones)
        if hay and ruta not in decl:
            mot.append(f"nombre de jugador sin campo declarado: {ruta}")
        if hay and ruta in decl:
            usados.add(ruta)
    papel_atado = False
    sujetos = [f.cercana(m.start(), f.menciones, clausula=False, solo_antes=True) or
               f.cercana(m.start(), f.menciones, clausula=False) for m in RE_TIENE_BALON.finditer(f.tl)]
    for m in RE_BALON_DE.finditer(f.tl):
        despues = [x for x in f.menciones if m.end() <= x[0] < f.clausula(m.start())[1]]
        sujetos.append(despues[0] if despues else None)
    for quien in sujetos:
        if quien and _papel(quien[2]) == "defensor":
            mot.append("papel: quien tiene el balón no es el defensor")
        elif quien and quien[2] == POS:
            papel_atado = True
    plano = re.sub(r"\([^)]*\)", " ", f.t)
    plano = re.sub(r",\s*(?:el|dorsal|con el)\s+\d+\s+del?\s+[⑤⑥]·*\s*,?", " ", plano)
    plano = re.sub(r",\s*del?\s+[⑤⑥]·*\s*,", " ", plano)
    plano = re.sub(r"·+", "", plano)
    plano = re.sub(r"\s+", " ", plano)
    plano = re.sub(r"(\d),(\d)", r"\1.\2", plano)
    MODS = r"(?: de referencia| más cercano| más próximo| detectado| en cuestión| implicado)*"
    for rol, nombre_malo, nombre_bueno, texto in ((RDEF, POS, DEF, "defensor"), (RPOS, DEF, POS, "poseedor")):
        patrones = (rol + MODS + r"(?: es| era| sería|,)? (?:el |la )?{n}",
                    r"{n},? (?:es|era|sería|como) (?:el |la |su )?" + rol,
                    r"{n}, (?:el |la )?" + rol)
        for p in patrones:
            if re.search(p.format(n=nombre_malo), plano):
                mot.append(f"papel: el {texto} no es ese jugador")
            if re.search(p.format(n=nombre_bueno), plano):
                papel_atado = True
    if re.search(r"(?:espacio|control)\s+(?:de|del|a|al|para)\s+(?:el\s+)?[" + DEF + RDEF + "]", plano):
        mot.append("papel: el espacio es del poseedor, no del defensor")
    if re.search(r"(?:[" + DEF + RDEF + r"]|equipo de(?:l)? [" + DEF + RDEF + r"]),? (?:(?:que|también|ya|aún) )?"
                 r"(?:control|domin|dispon|tien|pose|cuenta con|goz|pierd|gan|ced|conserv|mantien)\w*"
                 r"[^,;:" + JUG + r"]*?(?:%|puntos?\b|espacio|control|zona)", plano):
        mot.append("papel: el espacio es del poseedor, no del defensor")
    if re.search(r"[" + POS + RPOS + r"],? (?:se )?(?:da|diera|daría|diese|mueve|moviera|movería|moviese|"
                 r"desplaza|desplazara|desplazaría|retrocede|retrocediera|retrocedería)\b", plano):
        mot.append("papel: quien se mueve es el defensor, no el poseedor")

    # 2. Equipos y sus dueños.
    rutas_eq = {r: _valor(s, r) for r in ("poseedor.equipo", "defensor.equipo",
                                           "partido.equipo_local", "partido.equipo_visitante")}
    local, visit = s["partido"]["equipo_local"], s["partido"]["equipo_visitante"]
    hay_local, hay_visita = bool(RE_LOCAL.search(f.tl)), bool(RE_VISITA.search(f.tl))
    for a, b, marca in f.equipos:
        nombre = local if marca == LOC else visit
        ca, cb = f.clausula(a)
        prev_j = [m for m in f.menciones if m[1] <= a]
        prev_j = max(prev_j, key=lambda m: m[1]) if prev_j else None
        dueno = None
        entre = f.tl[prev_j[1]:a] if prev_j else None
        if prev_j and len(entre) <= 40 and GLUE.match(entre) and ("(" in entre or re.search(r"\bdel?\b", entre)):
            dueno = _papel(prev_j[2])
        if dueno is None and PORT_ANTES.search(f.tl[max(ca, a - 40):a]):
            dueno = "defensor"
        if dueno is None:
            tope_a = max([ca, a - 30] + [m[1] for m in f.menciones + f.equipos if m[1] <= a])
            sig = [m[0] for m in f.menciones if m[0] >= b and m[2] in (POS, DEF)]
            tope_b = min([cb, b + 60] + sig)
            if ESP_ANTES.search(f.tl[tope_a:a]) or ESP_DESPUES.search(f.tl[b:tope_b]):
                dueno = "poseedor"
        if dueno is None:
            quien = f.cercana(a, f.menciones)
            dueno = _papel(quien[2]) if quien else None
        if dueno and s[dueno]["equipo"] != nombre:
            mot.append(f"equipo: «{nombre}» no es el equipo del {dueno}")
        validas = [r for r, v in rutas_eq.items() if v == nombre and r in decl]
        if not validas:
            mot.append(f"equipo sin campo declarado con ese valor: «{nombre}»")
        for r in validas:
            if r.startswith("partido."):
                if (hay_local if r.endswith("local") else hay_visita):
                    usados.add(r)
            elif dueno is None or r == f"{dueno}.equipo":
                usados.add(r)
    for (a1, b1, m1), (a2, b2, m2) in zip(f.equipos, f.equipos[1:]):       # «Local contra Visitante»
        if re.fullmatch(r"\s*(?:contra|vs\.?|frente\s+a|ante|[-–—])\s*(?:el\s+|al\s+)?", f.tl[b1:a2]):
            if (m1, m2) != (LOC, VIS):
                mot.append("equipo: en «A contra B» el primero debe ser el local")
            else:
                usados.update(r for r in ("partido.equipo_local", "partido.equipo_visitante") if r in decl)
    for patron, quien_es, texto in ((RE_LOCAL, local, "local"), (RE_VISITA, visit, "visitante")):
        for m in patron.finditer(f.tl):
            eq = f.cercana(m.start(), f.equipos)
            if eq and (local if eq[2] == LOC else visit) != quien_es:
                mot.append(f"equipo: el {texto} es «{quien_es}»")

    # 2. Periodo.
    for p in f.periodos:
        if "periodo" not in decl:
            mot.append("periodo sin campo declarado")
        elif p != s["periodo"]:
            mot.append("periodo: no coincide con el dato")
        else:
            usados.add("periodo")

    # 2. Dirección.
    comp, diagonal = _direccion(f.tl)
    canon, _ = _direccion(s["direccion_optima"].lower())
    if comp or diagonal:
        if "direccion_optima" not in decl:
            mot.append("dirección sin campo declarado")
        elif not comp:
            mot.append("dirección vaga: solo «diagonal»")
        elif comp != canon or (diagonal and len(canon) < 2):
            mot.append("dirección: no coincide con el dato (" + ", ".join(sorted(comp)) + ")")
        else:
            usados.add("direccion_optima")

    # 2. Sentido del cambio de distancia.
    sentidos = [ACERCA for _ in RE_ACERCA.finditer(f.tl)] + [ALEJA for _ in RE_ALEJA.finditer(f.tl)]
    for sentido in sentidos:
        if "cambio_distancia" not in decl and not {"distancia_poseedor_defensor_m",
                                                   "distancia_contrafactual_m"} <= set(decl):
            mot.append("cambio de distancia sin campo declarado")
        elif sentido != s["cambio_distancia"]:
            mot.append("cambio de distancia: el dato dice «" + s["cambio_distancia"] + "»")
        elif "cambio_distancia" in decl:
            usados.add("cambio_distancia")

    # 2 a 5. Números.
    candidatos: list[set[str]] = []
    for i, x in enumerate(f.nums):
        c: set[str] = set()
        neutro = False
        n, d, mod, u = x["n"], x["d"], x["mod"], x["u"]
        cl, tras = x["clausula"], f.tl[x["fin"]:x["cl"][1]]
        if u == "" and d >= 2 and 0 < n < 1 and not x["neg"] and \
                not (x["paren"] and re.search(IZQ + "puntos?" + DER, cl)):
            # Fracción cruda del JSON: 0,3432 vale 34,32 % y 0,0036 vale 0,36 puntos.
            n, d = n * 100, d - 2
            u = "pts" if ("reducci" in cl and "reduccion" in decl and
                          coincide(abs(red), n, d, mod)) else "pct"
        ok = lambda v: coincide(v, n, d, mod)                                  # noqa: E731
        if u == "pct" and not x["neg"]:
            if "espacio_original" in decl and ok(e0) and \
                    (x["par"] == "de" or (x["par"] != "a" and (x["antes"] or not x["despues"]))):
                c.add("espacio_original")
            if "espacio_contrafactual" in decl and ok(e1) and \
                    (x["par"] == "a" or (x["par"] != "de" and x["despues"] and not x["antes"])):
                mal = SUBE_ESP.search(x["ventana"]) if e1 < e0 else BAJA_ESP.search(x["ventana"])
                if not mal:
                    c.add("espacio_contrafactual")
            if {"direcciones_evaluadas", "direcciones_que_reducen"} <= set(decl) and "direcci" in f.tl \
                    and s["direcciones_evaluadas"] and \
                    ok(100 * s["direcciones_que_reducen"] / s["direcciones_evaluadas"]):
                c.update(("direcciones_evaluadas", "direcciones_que_reducen"))
                neutro = True
        elif u == "m" and not x["neg"]:
            mp = TRAS_M_PORTERIA.match(f.tl, x["fin"])
            lugar = NO_JUGADOR.match(f.tl, x["fin"])
            if "distancia_poseedor_porteria_m" in decl and ok(s["distancia_poseedor_porteria_m"]) and mp \
                    and not mp.group("pro") and not mp.group("cola") and (mp.group("det") or "").strip() != "su":
                quien = [m for m in f.menciones if m[1] <= x["a"]]
                if not quien or _papel(max(quien, key=lambda m: m[1])[2]) == "poseedor":
                    c.add("distancia_poseedor_porteria_m")
            if "distancia_poseedor_defensor_m" in decl and ok(d0) and not lugar and \
                    (x["par"] == "de" or (x["par"] != "a" and (x["antes"] or not x["despues"]))):
                c.add("distancia_poseedor_defensor_m")
            if "distancia_contrafactual_m" in decl and ok(d1) and not lugar and \
                    (x["par"] == "a" or (x["par"] != "de" and x["despues"] and not x["antes"])):
                c.add("distancia_contrafactual_m")
            if "paso_m" in decl and mod == "" and ok(s["paso_m"]) and not lugar and \
                    not ANTE_PASO.search(f.tl[:x["a"]]):
                c.add("paso_m")
            if "radio_zona_m" in decl and mod == "" and ok(s["radio_zona_m"]) and not mp and \
                    ANCLA_RADIO.search(cl):
                c.add("radio_zona_m")
        elif u == "pts" or (u == "" and d >= 1 and x["paren"] and re.search(IZQ + "puntos?" + DER, cl)):
            if "reduccion" in decl:
                sube = bool(SUBE.search(cl))
                if x["neg"]:       # signo menos: reducción negativa, o cambio con signo sin «reducción»
                    bien = ok(abs(red)) and (red < 0 or (not sube and "reducci" not in cl))
                else:
                    bien = ok(abs(red)) and (sube if red < 0 else not sube)
                if bien:
                    c.add("reduccion")
        elif u == "min":
            if "minuto" in decl and d == 0 and mod == "" and int(n) == s["minuto"]:
                c.add("minuto")
        elif u == "" and d == 0 and not x["neg"]:
            previo = f.tl[max(0, x["a"] - 12):x["a"]]
            if "minuto" in decl and mod == "" and int(n) == s["minuto"] and \
                    re.search(r"(?:minuto|min\.?|en el|al)\s+$", previo):
                c.add("minuto")
            if re.search(r"direcci|opcion|alternativ", f.tl):
                sig = f.nums[i + 1] if i + 1 < len(f.nums) else None
                ant = f.nums[i - 1] if i else None
                es_a = sig is not None and sig["u"] == "" and \
                    re.fullmatch(r"\s+de(?:\s+(?:las|los|ellas))?\s+", f.tl[x["fin"]:sig["a"]])
                es_b = ant is not None and ant["u"] == "" and \
                    re.fullmatch(r"\s+de(?:\s+(?:las|los|ellas))?\s+", f.tl[ant["fin"]:x["a"]])
                es_b = es_b or (re.search(r"(?:de|entre)\s+(?:las|los)\s+$", previo) and
                                re.match(r"\s+direcci", tras))
                if "direcciones_que_reducen" in decl and not es_b and ok(s["direcciones_que_reducen"]):
                    c.add("direcciones_que_reducen")
                if "direcciones_evaluadas" in decl and not es_a and mod == "" and \
                        ok(s["direcciones_evaluadas"]):
                    c.add("direcciones_evaluadas")
            md = re.search(r"detectad|extrapolad", tras) or \
                (list(re.finditer(r"detectad|extrapolad", f.tl[x["cl"][0]:x["a"]])) or [None])[-1]
            if md:
                ruta = "jugadores_detectados" if md.group() == "detectad" else "jugadores_extrapolados"
                if ruta in decl and ok(s[ruta]):
                    c.add(ruta)
            if {"jugadores_detectados", "jugadores_extrapolados"} <= set(decl) and mod == "" and \
                    re.match(r"\s+jugador", tras) and \
                    int(n) == s["jugadores_detectados"] + s["jugadores_extrapolados"]:
                neutro = True
            if not c and not neutro and mod == "":
                quien = f.cercana(x["a"], f.menciones)
                papel = _papel(quien[2]) if quien else None
                eq = re.match(r"\s+del?\s+([⑤⑥])", f.tl[x["fin"]:])     # «el 17 de Equipo»
                if eq:
                    nombre_eq = local if eq.group(1) == LOC else visit
                    papel = "poseedor" if pos["equipo"] == nombre_eq else "defensor"
                if papel:
                    if int(n) == s[papel]["dorsal"]:
                        if f"{papel}.dorsal" in decl:
                            c.add(f"{papel}.dorsal")
                        else:
                            mot.append(f"dorsal sin campo declarado: {papel}.dorsal")
                            neutro = True
        if not c and not neutro:
            mot.append("número que no coincide con ningún campo declarado: «" +
                       f.frase[x["a"] - (1 if x["neg"] else 0):x["fin"]].strip() + "»")
        candidatos.append(set() if (neutro and u == "pct") else c)
        if neutro and u == "pct":
            usados.update(c)

    # 6. Cada campo numérico declarado necesita un número propio.
    numericos = [c for c in decl if CAMPOS[c] == "num"]
    pareja: dict[int, str] = {}

    def colocar(campo: str, vistos: set[int]) -> bool:
        for i, c in enumerate(candidatos):
            if campo in c and i not in vistos:
                vistos.add(i)
                if i not in pareja or colocar(pareja[i], vistos):
                    pareja[i] = campo
                    return True
        return False
    for campo in numericos:
        if campo in usados or colocar(campo, set()):
            usados.add(campo)

    for c in decl:
        if c not in usados:
            mot.append(f"campo declarado que la frase no usa: {c}")
    if decl and all(CAMPOS[c] == "nombre" for c in decl) and not papel_atado:
        mot.append("un nombre solo no es un hecho: falta atarlo a su papel")

    mot = list(dict.fromkeys(mot))
    hechos = [{"campo": c, "valor": _valor(s, c)} for c in decl if c in usados]
    return {"frase": frase, "veredicto": RECHAZADA if mot else SELLADA, "motivos": mot,
            "hechos": hechos if not mot else []}


def comprobar_sello(situacion: dict, frases: list[dict]) -> list[dict]:
    """Sella o rechaza cada frase contra el JSON de su situación. Ver el docstring del módulo."""
    salida = []
    for o in frases:
        try:
            salida.append(_sellar(situacion, o))
        except Exception as e:      # una frase rara nunca sella ni rompe la corrida
            salida.append({"frase": str(o.get("frase", "")) if isinstance(o, dict) else str(o),
                           "veredicto": RECHAZADA, "motivos": [f"error interno: {type(e).__name__}"],
                           "hechos": []})
    return salida
