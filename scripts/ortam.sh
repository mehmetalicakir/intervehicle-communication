# Ortak ortam ayarlari. Diger betikler bu dosyayi "source" ile yukler.
# Gerekenler: OMNeT++ 6.x ortami (setenv), VEINS_HOME (derlenmis Veins 5.3.1), SUMO_HOME (SUMO 1.19).
# Bu degiskenler gncbf/env.sh dosyasina yazilabilir (ornek: env.sh.ornek).
[ -f "$P/env.sh" ] && . "$P/env.sh"
V=${VEINS_HOME:-}
if [ -z "$V" ] || [ ! -d "$V/src/veins" ]; then
  echo "HATA: VEINS_HOME tanimli degil ya da Veins kaynak agaci bulunamadi (env.sh.ornek dosyasina bakin)."; exit 1
fi
if [ -z "${SUMO_HOME:-}" ] || [ ! -x "$SUMO_HOME/bin/sumo" ]; then
  echo "HATA: SUMO_HOME tanimli degil ya da $SUMO_HOME/bin/sumo bulunamadi."; exit 1
fi
if ! command -v opp_run > /dev/null 2>&1; then
  echo "HATA: opp_run bulunamadi. OMNeT++ ortamini yukleyin (omnetpp-6.x/setenv)."; exit 1
fi
if [ -z "${BUILD:-}" ]; then
  BUILD=$(ls -d "$V"/out/*-release 2> /dev/null | head -1)
  BUILD=${BUILD##*/}
  [ -n "$BUILD" ] || BUILD=clang-release
fi
