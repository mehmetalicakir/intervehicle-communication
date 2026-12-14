# ETSI GeoNetworking Release 2 alan içi CBF'de geometrik sınırlı koşullu RHL uzlaştırması


## Gereksinimler

| Bileşen | Sürüm |
|---|---|
| OMNeT++ | 6.3.0 (6.x) |
| Veins | 5.3.1 (derlenmiş, `MODE=release`) |
| SUMO | 1.19.0 |
| Python | 3.9+ (`numpy`, `pandas`, `scipy`, `matplotlib`; yalnızca analiz için) |

Geliştirme ortamı macOS (Apple M1) idi. Betikler Linux'ta da çalışır; kampanya betikleri `zsh` kullanır.

## Kurulum

1. Ortam değişkenlerini ayarlayın:
   ```
   cp env.sh.ornek env.sh     # yolları kendi kurulumunuza göre düzenleyin
   ```
   Betikler `env.sh` dosyasını otomatik yükler. Gerekli değişkenler: `VEINS_HOME`, `SUMO_HOME` ve OMNeT++ ortamı (`setenv`).
2. Yönlendiriciyi derleyin:
   ```
   ./scripts/derle.sh
   ```
3. Doğrulama testlerini koşun (46 test, beklenen çıktı `46/46`):
   ```
   ./scripts/run_tests.sh
   ```

## Gösterim (Qtenv)

```
./gosterim/gosterim.sh <otoyol|luksemburg|manhattan> <A|B|C>
```


## Deneyler

| Betik | Ne koşar |
|---|---|
| `scripts/run_campaign.sh` | Otoyol  (E2-E5, `experiments.ini`) |
| `scripts/run_campaign_urban.sh` | Kentsel  (ızgara ve Lüksemburg, `urban.ini`) |
| `scripts/run_one.sh <config> <run>` | Tek otoyol koşusu |
| `scripts/run_one_urban.sh <config> <run>` | Tek kentsel koşu |
| `scripts/run_calib.sh` | Menzil kalibrasyonu (R_max) |

Sonuçlar `simulations/highway/results/` altına yazılır. Şekiller `analysis/` altındaki betiklerle üretilir (`final_figures.py`, `urban_prep.py`, `demo3.py`, `grid_demo.py`, `lux_demo.py`). Kentsel kampanyanın özet tablosu `simulations/highway/urban_runs.csv` dosyasındadır.

## Klasörler

| Klasör | İçerik |
|---|---|
| `src/` | GN yönlendiricisi (`GnRouter`), saldırgan (`GnAttacker`), istatistik (`GnStats`), kalibrasyon modülleri, NED ve mesaj tanımları |
| `simulations/highway/` | Tüm yapılandırmalar (`omnetpp.ini`, `experiments.ini`, `urban.ini`, `demo.ini`, `tests.ini`), SUMO ağları, trafik ve bina dosyaları |
| `simulations/grid/`, `simulations/lux/` | Izgara ve Lüksemburg haritalarının üretim dosyaları |
| `scripts/` | Derleme, test ve kampanya betikleri |
| `gosterim/` | Qtenv gösterim betiği ve macOS kısayolları |
| `analysis/` | Analiz ve şekil betikleri |

Lüksemburg haritası LuST senaryosundan (Codecá vd., 2017) alınan bir kesittir.
