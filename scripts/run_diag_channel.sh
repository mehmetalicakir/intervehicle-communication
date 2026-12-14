#!/bin/zsh
# 720 m kesilmesi tanisi: bes kanal varyanti, her biri bir kalibrasyon kosusu (paralel)
setopt NO_NOMATCH
P=${GNCBF_HOME:-$(cd "$(dirname "$0")/.." && pwd)}
source "$P/scripts/ortam.sh"
cd $P/simulations/highway || exit 1
mkdir -p logs/diagch results/diagch
if lsof -nP -iTCP:9999 -sTCP:LISTEN > /dev/null 2>&1; then echo "HATA: 9999 portu dolu"; exit 1; fi
rm -f results/diagch/* logs/diagch/*
python3 $V/bin/veins_launchd -vv -c $SUMO_HOME/bin/sumo > logs/diagch/launchd.out 2>&1 &
LPID=$!
trap 'kill $LPID 2>/dev/null' EXIT
sleep 2
OPP=(opp_run -u Cmdenv -l $V/out/$BUILD/src/veins -l $P/src/out/$BUILD/gncbf -n .:$P/src:$V/src/veins)
PIDS=()
for c in Dg_base Dg_tworay Dg_rayleigh Dg_noise110 Dg_freespace; do
  "${OPP[@]}" -c $c -r 0 --result-dir=results/diagch diag.ini > logs/diagch/$c.log 2>&1 &
  PIDS+=($!)
done
for p in $PIDS; do wait $p; done
grep -h "<!>" logs/diagch/*.log | sort | uniq -c
opp_scavetool export -F CSV-R -o results/diagch/diag.csv results/diagch/*.sca 2>&1 | tail -1
mkdir -p $P/docs/results/diag_channel; python3 $P/analysis/calib.py results/diagch/diag.csv $P/docs/results/diag_channel | grep -E "====|maxRxDist|PDR ilk kez < 0.5|PDR ilk kez < 0.01|%99.9|en uzak"
