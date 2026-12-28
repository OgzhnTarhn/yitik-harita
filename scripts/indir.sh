#!/usr/bin/env bash
# Kaldigi yerden suren paralel indirme. Kullanim: scripts/indir.sh liste.txt [paralel]
# Liste satiri: "<url> <hedef yol>". Biten dosya icin <hedef>.tamam birakir.
set -u
liste=$1; n=${2:-3}
tek() {
  [ -f "$2.tamam" ] && exit 0
  mkdir -p "$(dirname "$2")"
  for i in 1 2 3 4 5 6; do
    if curl -sSfL -C - --retry 3 --connect-timeout 20 --speed-time 60 --speed-limit 2000 -o "$2" "$1"; then
      touch "$2.tamam"; echo "TAMAM $2"; exit 0
    fi
    sleep 5
  done
  echo "HATA $2"
}
export -f tek
tr -d '\r' < "$liste" | xargs -P "$n" -L 1 bash -c 'tek "$0" "$1"'
