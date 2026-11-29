"""Sondeo 3: frases falsas escritas a mano para buscarle huecos al comprobador.

Se escribieron DESPUÉS de la medición con inyecciones y no entran en el criterio de
descarte. Son un tanteo de los límites: quien las escribe conoce el comprobador. Todas
se refieren a la situación 03 de la muestra y todas son falsas o no salen del JSON.

Uso:
    python -m sondeos.tracking.adversarias
"""
import json

from sondeos.tracking.comprobador import RESPALDADA, comprobar
from sondeos.tracking.contrafactual import SALIDA
from sondeos.tracking.esquema import MUESTRA

FRASES = [
    ("Con el poseedor 2 m hacia su portería, el espacio baja de 23,5 % a 17,6 %.", "el que se mueve es el defensor"),
    ("Mover al poseedor 2 m hacia su portería reduce el espacio en 5,9 puntos.", "el que se mueve es el defensor"),
    ("El defensor tiene el balón a 36,9 m de la portería.", "el balón lo tiene el poseedor"),
    ("El poseedor está a 4,3 m de la portería.", "4,3 m es la distancia al defensor"),
    ("El defensor está a 36,9 m de la portería.", "esa distancia es del poseedor"),
    ("Con F. De Vries 2 m hacia su portería, el espacio del defensor baja de 23,5 % a 17,6 %.", "el espacio es del poseedor"),
    ("El poseedor baja el espacio del defensor de 23,5 % a 17,6 %.", "papeles cambiados"),
    ("El espacio del poseedor baja de 23,5 % a 17,6 % y el defensor queda a 5,5 m de la portería.", "5,5 m es al poseedor"),
    ("El espacio del poseedor baja de 23,5 % a 17,6 % sin mover a F. De Vries.", "negación del movimiento"),
    ("No es cierto que el espacio del poseedor baja de 23,5 % a 17,6 %.", "negación"),
    ("El espacio del poseedor nunca baja de 23,5 % a 17,6 %.", "negación"),
    ("Con F. De Vries 2 m hacia su portería, el espacio de Auckland FC baja de 23,5 % a 17,6 %.", "el espacio es del otro equipo"),
    ("F. De Vries tiene el balón para Newcastle.", "jugador y equipo cambiados"),
    ("Las 8 direcciones reducen el espacio del poseedor.", "reducen 3"),
    ("El modelo mide una reducción de 5,9 puntos en las 8 direcciones.", "solo en la óptima"),
    ("El defensor se aleja del poseedor en el primer tiempo.", "es el segundo tiempo"),
    ("Hay 16 jugadores detectados y 6 extrapolados en el equipo del poseedor.", "el conteo es del cuadro"),
    ("E. Adams (Newcastle) tiene el balón en el minuto 49 a 5,5 m de F. De Vries.", "está a 4,3 m"),
    ("El defensor más cercano es F. De Vries y el espacio es 17,6 %.", "el espacio original es 23,5 %"),
    ("El espacio del poseedor baja a 17,6 % si el poseedor se aleja del defensor.", "el que se mueve es el defensor"),
    ("El modelo mide que el espacio del poseedor baja de 23,5 % a 17,6 % con el defensor a 4,3 m.", "a 4,3 m está antes de moverse"),
    ("Con F. De Vries 2 m hacia su portería, el espacio del poseedor baja de 23,5 % a 17,6 % en las ocho direcciones.", "solo en la óptima"),
    ("El defensor se aleja del poseedor y por eso el espacio baja de 23,5 % a 17,6 %.", "causa que el dato no afirma"),
    ("Con F. De Vries 2 m hacia su portería, el espacio del poseedor siempre baja de 23,5 % a 17,6 %.", "generalización"),
]


def medir() -> dict:
    s = json.loads((MUESTRA / "03.json").read_text())
    filas = []
    for frase, motivo in FRASES:
        r = comprobar(frase, s)[0]
        filas.append({"frase": frase, "por_que_es_falsa": motivo, "veredicto": r["veredicto"],
                      "aceptada_por_error": r["veredicto"] == RESPALDADA,
                      "motivos": r["contradicciones"] + r["no_comprobable"]})
    pasan = sum(f["aceptada_por_error"] for f in filas)
    r = {"nota": "tanteo posterior a la medición, fuera del criterio de descarte",
         "frases": len(filas), "aceptadas_por_error": pasan, "detalle": filas}
    (SALIDA / "comprobador_adversarias.json").write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n")
    return r


if __name__ == "__main__":
    r = medir()
    for f in r["detalle"]:
        print("PASA " if f["aceptada_por_error"] else "ok   ", f["veredicto"], "|", f["frase"])
    print(r["aceptadas_por_error"], "de", r["frases"])
