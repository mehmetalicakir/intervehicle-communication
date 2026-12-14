#!/bin/zsh
# Tek bir deney kosusu: run_one.sh <config> <run>
setopt NO_NOMATCH
P=${GNCBF_HOME:-$(cd "$(dirname "$0")/.." && pwd)}
source "$P/scripts/ortam.sh"
cd $P/simulations/highway || exit 0
cfg=$1
r=$2
opp_run -u Cmdenv -l $V/out/$BUILD/src/veins -l $P/src/out/$BUILD/gncbf -n .:$P/src:$V/src/veins \
  -c $cfg -r $r $=EXTRA_OPTS experiments.ini > logs/$cfg/r$r.log 2>&1
code=$?
[ $code -ne 0 ] && echo "HATA: $cfg r$r exit=$code"
exit 0
