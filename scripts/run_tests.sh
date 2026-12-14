#!/bin/zsh
# Model dogrulama testleri
setopt NO_NOMATCH
P=${GNCBF_HOME:-$(cd "$(dirname "$0")/.." && pwd)}
source "$P/scripts/ortam.sh"
cd $P/simulations/highway || exit 1
mkdir -p logs/tests
if lsof -nP -iTCP:9999 -sTCP:LISTEN > /dev/null 2>&1; then
  echo "HATA: 9999 portu dolu. Acik veins_launchd'yi kapat:"; lsof -nP -iTCP:9999 -sTCP:LISTEN; exit 1
fi
rm -f logs/tests/*.log
python3 $V/bin/veins_launchd -vv -c $SUMO_HOME/bin/sumo > logs/launchd_tests.out 2>&1 &
LPID=$!
trap 'kill $LPID 2>/dev/null' EXIT
sleep 2
OPP=(opp_run -u Cmdenv -l $V/out/$BUILD/src/veins -l $P/src/out/$BUILD/gncbf -n .:$P/src:$V/src/veins)
run() { "${OPP[@]}" -c $1 -r $2 tests.ini > logs/tests/$1_r$2.log 2>&1; echo "$1 r$2 exit=$?"; }
run V1_line 0
run V2_rhl1 0
for r in 0 1 2; do run V3_rhl2 $r; done
run V3R_bound 0
run V4_overMhl 0
for r in 0 1 2; do run V5_lateHigh $r; done
run V7_e4 0
grep -h -E "<!>.*rror" logs/tests/*.log | head -5
python3 $P/analysis/check_tests.py logs/tests
