package gncbf;

// Mesafeye gore alim basarisini (PDR) toplayan merkezi modul.
// pairs_k: gonderim anindaki verici-alici ciftlerinin k. mesafe araligindaki sayisi
// rx_k   : bu ciftlerden basarili alimlarin sayisi
simple CalibStats
{
    parameters:
        double binWidth @unit(m) = default(10m);
        int numBins = default(300);
        @display("i=block/table");
}
