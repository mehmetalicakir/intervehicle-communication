#!/bin/zsh
# Deney kampanyasi: run_campaign.sh <config> [<config> ...]
# Ortam degiskenleri: JOBS (paralel kosu, varsayilan 6), EXTRA_OPTS (ornegin "--repeat=2")
setopt NO_NOMATCH
P=${GNCBF_HOME:-$(cd "$(dirname "$0")/.." && pwd)}
source "$P/scripts/ortam.sh"
cd $P/simulations/highway || exit 1
JOBS=${JOBS:-6}
export EXTRA_OPTS=${EXTRA_OPTS:-}
if lsof -nP -iTCP:9999 -sTCP:LISTEN > /dev/null 2>&1; then
  echo "HATA: 9999 portu dolu. Acik veins_launchd'yi kapat:"; lsof -nP -iTCP:9999 -sTCP:LISTEN; exit 1
fi
python3 $V/bin/veins_launchd -vv -c $SUMO_HOME/bin/sumo > logs/launchd_campaign.out 2>&1 &
LPID=$!
trap 'kill $LPID 2>/dev/null' EXIT
sleep 2
OPP=(opp_run -u Cmdenv -l $V/out/$BUILD/src/veins -l $P/src/out/$BUILD/gncbf -n .:$P/src:$V/src/veins)
T0=$(date +%s)
for cfg in "$@"; do
  N=$("${OPP[@]}" -c $cfg $=EXTRA_OPTS -q numruns experiments.ini 2>/dev/null | grep -oE '[0-9]+' | tail -1)
  if [ -z "$N" ]; then echo "HATA: $cfg icin kosu sayisi alinamadi"; continue; fi
  mkdir -p logs/$cfg
  rm -f logs/$cfg/*.log results/${cfg}-*
  S=$(date +%s)
  echo "$cfg: $N kosu basliyor ($(date +%H:%M))"
  seq 0 $(( N - 1 )) | xargs -P $JOBS -n 1 zsh $P/scripts/run_one.sh $cfg
  echo "$cfg: bitti, $(( $(date +%s) - S )) s"
  NERR=$(grep -l "<!> Error" logs/$cfg/*.log 2>/dev/null | wc -l | tr -d ' ')
  echo "$cfg: hata iceren kosu sayisi = $NERR"
  [ "$NERR" != "0" ] && grep -h "<!> Error" logs/$cfg/*.log | sort | uniq -c | head -5
  opp_scavetool export -F CSV-R -o results/$cfg.csv results/${cfg}-*.sca 2>&1 | tail -1
done
echo "--- SUMO baslatmalari (yogunluk dosyasina gore):"
grep -oE 'hw_d[0-9]+\.rou\.xml' logs/launchd_campaign.out | sort | uniq -c
echo "--- tohum dagilimi:"; grep -oE "Seed is [0-9]+" logs/launchd_campaign.out | sort | uniq -c | head -12
echo "toplam sure: $(( $(date +%s) - T0 )) s"
