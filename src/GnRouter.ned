package gncbf;

import org.car2x.veins.modules.application.ieee80211p.DemoBaseApplLayer;

// Release 2 alan ici CBF yonlendiricisi (A/B/C politikalari).
simple GnRouter extends DemoBaseApplLayer
{
    parameters:
        @class(GnRouter);
        string policy = default("A");                 // A: Release 2, B: kosulsuz yukseltme, C: onerilen kural
        double rMax @unit(m) = default(750m);         // C: atlama basina en buyuk mesafe (kalibrasyon)
        double epsilon @unit(m) = default(150m);      // C: konum/hareket toleransi
        int mhl = default(10);                        // itsGnDefaultHopLimit (Ek H madde 18)
        double distMax @unit(m) = default(1000m);     // itsGnDefaultMaxCommunicationRange (madde 30)
        double toCbfMin @unit(s) = default(1ms);      // itsGnCbfMinTime (madde 28)
        double toCbfMax @unit(s) = default(100ms);    // itsGnCbfMaxTime (madde 29)
        double beaconTimer @unit(s) = default(3s);    // itsGnBeaconServiceRetransmitTimer (madde 16)
        double beaconJitterMax @unit(s) = default(0.75s); // itsGnBeaconServiceMaxJitter (madde 17)
        double locTeLifetime @unit(s) = default(20s); // itsGnLifetimeLocTE (madde 9)
        int dplLength = default(8);                   // itsGnDPLLength (madde 19)
        int gbcBytes = default(200);
        int beaconBytes = default(40);
        double areaCenterX @unit(m) = default(2525m);
        double areaCenterY @unit(m) = default(25m);
        double areaA @unit(m) = default(2500m);
        double areaB @unit(m) = default(50m);
        bool isSource = default(false);
        double genStart @unit(s) = default(60s);
        double genInterval @unit(s) = default(5s);
        int genCount = default(10);
        bool trace = default(false);
        bool colorize = default(false);              // Qtenv gosterimi: dugum rengini ve metnini durumla degistir
}
