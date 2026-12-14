#!/bin/bash
# Qtenv gosterimi: gosterim.sh <otoyol|luksemburg|manhattan> <A|B|C> [Cmdenv]
#   A: Release 2 (degisiklik yok)   B: kosulsuz yukseltme   C: onerilen kural
P=${GNCBF_HOME:-$(cd "$(dirname "$0")/.." && pwd)}
source "$P/scripts/ortam.sh"
ORTAM=${1:-}; KURAL=${2:-}; ARAYUZ=${3:-Qtenv}
case "$ORTAM/$KURAL" in
  otoyol/A) CFG=Demo; R=0; INI=demo.ini ;;
  otoyol/B) CFG=DemoB; R=0; INI=demo.ini ;;
  otoyol/C) CFG=Demo; R=1; INI=demo.ini ;;
  luksemburg/A) CFG=DemoLux; R=0; INI=urban.ini ;;
  luksemburg/B) CFG=DemoLuxB; R=0; INI=urban.ini ;;
  luksemburg/C) CFG=DemoLux; R=1; INI=urban.ini ;;
  manhattan/A) CFG=DemoGrid; R=0; INI=urban.ini ;;
  manhattan/B) CFG=DemoGridB; R=0; INI=urban.ini ;;
  manhattan/C) CFG=DemoGrid; R=1; INI=urban.ini ;;
  *) echo "Kullanim: $0 <otoyol|luksemburg|manhattan> <A|B|C> [Cmdenv]"; exit 1 ;;
esac
LIB="$P/src/out/$BUILD/gncbf"
if ! ls "$LIB".* > /dev/null 2>&1 && ! ls "$P/src/out/$BUILD/libgncbf".* > /dev/null 2>&1; then
  echo "HATA: libgncbf derlenmemis. Once: $P/scripts/derle.sh"; exit 1
fi
if command -v lsof > /dev/null 2>&1 && lsof -nP -iTCP:9999 -sTCP:LISTEN > /dev/null 2>&1; then
  echo "HATA: 9999 portu dolu (acik bir veins_launchd var). Kapatip tekrar deneyin."; exit 1
fi
cd "$P/simulations/highway"
python3 "$V/bin/veins_launchd" -vv -c "$SUMO_HOME/bin/sumo" > /tmp/gncbf_launchd.out 2>&1 &
LP=$!
trap 'kill $LP 2> /dev/null' EXIT
sleep 2
opp_run -u "$ARAYUZ" -l "$V/out/$BUILD/src/veins" -l "$P/src/out/$BUILD/gncbf" \
  -n ".:$P/src:$V/src/veins" -c "$CFG" -r "$R" "$INI"
