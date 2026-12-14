package gncbf;

import org.car2x.veins.modules.application.ieee80211p.DemoBaseApplLayer;

// Sertifikasiz dis dugum: yeni bir GBC'yi ilk duydugunda yalnizca imzasiz Basic Header'daki
// RHL'yi degistirip yeniden yayinlar. Beacon gondermez (imzasiz beacon'lar reddedilir),
// bu yuzden alicilarin LocT'sinde yer almaz.
simple GnAttacker extends DemoBaseApplLayer
{
    parameters:
        @class(GnAttacker);
        bool active = default(true);
        int attRhl = default(2);
        double relayDelay @unit(s) = default(0s);
        bool trace = default(false);
}
