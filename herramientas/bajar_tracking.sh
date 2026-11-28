#!/usr/bin/env bash
# Baja los datos abiertos de SkillCorner (licencia MIT, piden dar crédito) a datos/skillcorner_opendata.
# Son 20 partidos de la A-League australiana 2024/25, unos 2 GB. Se puede reanudar.
set -uo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
D="$RAIZ/datos/skillcorner_opendata"
LFS=https://media.githubusercontent.com/media/SkillCorner/opendata/master/data
RAW=https://raw.githubusercontent.com/SkillCorner/opendata/master
mkdir -p "$D/matches"
curl -sS -m 60 -o "$D/LICENSE" "$RAW/LICENSE"
curl -sS -m 60 -o "$D/matches.json" "$RAW/data/matches.json"
while read -r _ ruta; do
  id="$(basename "$(dirname "$ruta")")"
  mkdir -p "$D/matches/$id"
  for s in match.json dynamic_events.csv phases_of_play.csv; do
    [ -s "$D/matches/$id/${id}_$s" ] || curl -sS -m 120 -o "$D/matches/$id/${id}_$s" "$RAW/data/matches/$id/${id}_$s"
  done
  curl -sS -C - --retry 5 --retry-delay 3 -o "$D/$ruta" "$LFS/$ruta"
done < "$RAIZ/herramientas/skillcorner_tracking.sha256"
cd "$D" && { sha256sum -c "$RAIZ/herramientas/skillcorner_tracking.sha256" 2>/dev/null || shasum -a 256 -c "$RAIZ/herramientas/skillcorner_tracking.sha256"; }
