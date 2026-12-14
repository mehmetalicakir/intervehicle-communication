package gncbf;

// Deney metriklerini mesaj (SN) bazinda toplayan merkezi modul
simple GnStats
{
    parameters:
        double deadline @unit(s) = default(2s);   // teslim icin en fazla gecikme
        double farDist @unit(m) = default(0m);    // uzak bolge: kaynaga bundan uzak araclar
        @display("i=block/table");
}
