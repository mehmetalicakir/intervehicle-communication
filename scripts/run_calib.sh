#!/bin/zsh
# Kalibrasyon kampanyasi: 2 yogunluk x 3 tohum, paralel.
setopt NO_NOMATCH
P=${GNCBF_HOME:-$(cd "$(dirname "$0")/.." && pwd)}
source "$P/scripts/ortam.sh"
cd $P/simulations/highway || exit 1
mkdir -p logs results
if lsof -nP -iTCP:9999 -sTCP:LISTEN > /dev/null 2>&1; then
  echo "HATA: 9999 portu dolu. Acik veins_launchd'yi kapat:"; lsof -nP -iTCP:9999 -sTCP:LISTEN; exit 1
fi
rm -f results/Calib_* logs/Calib_*
python3 $V/bin/veins_launchd -vv -c $SUMO_HOME/bin/sumo > logs/launchd_calib.out 2>&1 &
LPID=$!
trap 'kill $LPID 2>/dev/null' EXIT
sleep 2
OPP=(opp_run -u Cmdenv --debug-on-errors=false -l $V/out/$BUILD/src/veins -l $P/src/out/$BUILD/gncbf -n .:$P/src:$V/src/veins)
S=$(date +%s)
PIDS=()
for cfg in Calib_d8 Calib_d25; do
  for r in 0 1 2; do
    /usr/bin/time -p "${OPP[@]}" -c $cfg -r $r omnetpp.ini > logs/${cfg}_r$r.log 2>&1 &
    PIDS+=($!)
  done
done
for p in $PIDS; do wait $p; echo "pid $p exit=$?"; done
echo "toplam duvar saati: $(( $(date +%s) - S )) s"
for f in logs/Calib_*_r*.log; do
  echo "--- $f"; grep -E "<!>|rror|^real" $f | head -6
done
echo "--- SUMO tohumlari:"; grep "Seed is" logs/launchd_calib.out
opp_scavetool export -F CSV-R -o results/calib.csv results/Calib_*.sca 2>&1 | tail -1
python3 $P/analysis/calib.py results/calib.csv results
