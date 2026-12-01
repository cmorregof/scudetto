#!/usr/bin/env bash
# Baja de openfootball (CC0 1.0) las versiones con las que se comprobaron los lectores.
#
#   bash herramientas/bajar_datos.sh           # todo
#   bash herramientas/bajar_datos.sh italia    # solo openfootball/italy, que es lo que usa el simulador
#
# openfootball/italy se clona completo. Los demás repositorios se clonan sin blobs y solo
# se sacan los archivos que lee simulador/europa.py: unos 15 MB en total.
set -euo pipefail
DATOS="$(dirname "$0")/../datos"

COMMIT=48954d163c312aa705efacb64f771267031fe6eb   # 21 de septiembre de 2026
DESTINO="$DATOS/openfootball_italy"
if [ ! -d "$DESTINO/.git" ]; then
  git clone https://github.com/openfootball/italy "$DESTINO"
fi
git -C "$DESTINO" fetch --quiet origin
git -C "$DESTINO" checkout --quiet "$COMMIT"
echo "openfootball/italy en $COMMIT"

if [ "${1:-}" = "italia" ]; then
  exit 0
fi

# Temporadas desde 2013/14, que es donde empieza openfootball/italy.
T1='/201[3-9]-[0-9][0-9]'
T2='/202[0-9]-[0-9][0-9]'

bajar() {  # bajar REPOSITORIO COMMIT PATRÓN...
  local repo=$1 commit=$2
  shift 2
  local destino="$DATOS/openfootball_${repo//-/_}"
  if [ ! -d "$destino/.git" ]; then
    git clone --quiet --filter=blob:none --no-checkout \
      "https://github.com/openfootball/$repo" "$destino"
  fi
  git -C "$destino" sparse-checkout set --no-cone /LICENSE.md /README.md /NOTES.md "$@"
  git -C "$destino" fetch --quiet origin
  git -C "$destino" checkout --quiet "$commit"
  echo "openfootball/$repo en $commit"
}

temporadas() {  # temporadas ARCHIVO... -> un patrón por década y archivo
  local archivo
  for archivo in "$@"; do
    printf '%s\n' "$T1/$archivo" "$T2/$archivo"
  done
}

# Los commits se comprobaron el 1 de diciembre de 2026: cada uno era el último de su
# repositorio. La fecha es la del commit.
bajar england 9ee7a0c351805c99cc334478a9bf04b7d0432fec \
  $(temporadas .conf.txt 1-premierleague.txt 2-championship.txt facup.txt eflcup.txt)   # 15-oct-2026
bajar deutschland c34532ab6950aa0089ef1c736ffdb8c818c3356f \
  $(temporadas 1-bundesliga.txt 2-bundesliga2.txt cup.txt)                              # 21-sep-2026
bajar espana 80035a93dd4920985af52aa097a54a6fb888563b \
  $(temporadas 1-liga.txt 2-liga2.txt cup.txt)                                          # 15-oct-2026
bajar austria 627ba1b3ebddc5a513420239356f490bef2453ec \
  $(temporadas 1-bundesliga.txt 2-liga1.txt 2-liga2.txt cup.txt)                        # 1-oct-2026
bajar belgium 1166d3c9c5725aec01e1bbeaa20f6467e39ddbb8 \
  $(temporadas be1.txt becup.txt)                                                       # 9-ago-2026
bajar europe 63df627f3c87ce71708f016522ea236cf74332c3 \
  /france/ /netherlands/ /portugal/                                                     # 15-oct-2026
bajar champions-league abfaeddc2ee3d14f99ecc163c9ddb46cb4d67cef \
  "$T1/" "$T2/"                                                                         # 2-jul-2026
bajar clubs ae3800227c449447b3a337fc0aac79a8f02f4c8b \
  /europe/ /asia/kazakhstan/ /middle-east/israel/                                       # 3-ene-2025
