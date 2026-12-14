#!/bin/bash
# GN yonlendiricisini (libgncbf) derler. Veins'in onceden derlenmis olmasi gerekir.
set -e
P=${GNCBF_HOME:-$(cd "$(dirname "$0")/.." && pwd)}
source "$P/scripts/ortam.sh"
if [ ! -d "$V/out/$BUILD/src" ]; then
  echo "HATA: $V/out/$BUILD/src yok. Once Veins'i derleyin: cd \$VEINS_HOME && ./configure && make MODE=release"; exit 1
fi
cd "$P/src"
opp_makemake -f --make-so -o gncbf -I"$V/src" -L"$V/out/$BUILD/src" -lveins -DVEINS_IMPORT
make MODE=release -j"${JOBS:-4}"
echo "Tamam: $P/src/out/$BUILD/ altinda libgncbf uretildi."
