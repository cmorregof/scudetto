#!/usr/bin/env bash
# Baja openfootball/italy (CC0 1.0) en la versión con la que se comprobó el lector.
set -euo pipefail
COMMIT=48954d163c312aa705efacb64f771267031fe6eb   # 21 de septiembre de 2026
DESTINO="$(dirname "$0")/../datos/openfootball_italy"
if [ ! -d "$DESTINO/.git" ]; then
  git clone https://github.com/openfootball/italy "$DESTINO"
fi
git -C "$DESTINO" fetch --quiet origin
git -C "$DESTINO" checkout --quiet "$COMMIT"
echo "openfootball/italy en $COMMIT"
