//
// GeoNetworking paketlerinin sadelestirilmis modeli (ETSI TS 103 836-4-1 V2.2.1).
// Yalnizca bu calismada kullanilan alanlar modellenmistir; bit duzeyi kodlama yoktur.
//
import veins.base.utils.Coord;
import veins.modules.messages.BaseFrame1609_4;

namespace gncbf;

// Beacon: Basic + Common Header + SO Long Position Vector (madde 9.8.6)
packet GnBeacon extends veins::BaseFrame1609_4
{
    int llSrc;             // baglanti katmani kaynak adresi (MAC basligini temsil eder)
    int soAddr;            // GN_ADDR
    veins::Coord soPos;    // SO LPV konumu
    simtime_t soTime;      // SO LPV zaman damgasi
    bool soPai = true;     // konum dogruluk gostergesi
}

// GBC paketi
packet GnGbc extends veins::BaseFrame1609_4
{
    int llSrc;             // baglanti katmani kaynak adresi (son ileten)
    int rhl;               // Basic Header RHL: imza kapsami disinda (madde 9.4, Sekil 6)
    int mhl;               // Common Header MHL: imzali
    int sn;                // GBC Extended Header: SN
    int soAddr;            // SO GN_ADDR
    veins::Coord soPos;    // SO PV konumu (PV_SO)
    simtime_t soTime;
    veins::Coord areaCenter;  // hedef bolge: dikdortgen, aci = 0
    double areaA;          // yari uzunluk (m)
    double areaB;          // yari genislik (m)
    // ---- yalnizca simulasyon olcumu icin; havada tasinmaz kabul edilir ----
    simtime_t genTime;
    int trueHops;          // bu iletimin kaynaktan itibaren gercek atlama sirasi
    bool taint;            // RHL degeri saldirgandan mi geldi (yanlis kabul/ret olcumu)
}
