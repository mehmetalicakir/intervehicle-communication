package gncbf;

import org.car2x.veins.modules.application.ieee80211p.DemoBaseApplLayer;

// Her arac isinma suresinden sonra calibInterval araliklarla bir yayin paketi gonderir.
simple CalibApp extends DemoBaseApplLayer
{
    parameters:
        @class(CalibApp);
        double calibInterval @unit(s) = default(1s);
        double warmup @unit(s) = default(60s);
        int payloadBytes = default(200);
}
