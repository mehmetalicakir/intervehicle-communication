package gncbf;

import org.car2x.veins.nodes.Scenario;
import org.car2x.veins.nodes.RSU;

// Otoyol senaryosu: Veins Scenario + sabit dugumler (kaynak, saldirgan, gozlemci, test dugumleri)
network Highway extends Scenario
{
    parameters:
        int numRsu = default(0);
        int densityTag = default(0);   // yalnizca ini'deki yogunluk degiskenini tasir
    submodules:
        calibStats: CalibStats {
            @display("p=60,60");
        }
        gnStats: GnStats {
            @display("p=60,120");
        }
        rsu[numRsu]: RSU {
            @display("p=150,140;i=veins/sign/yellowdiamond;is=vs");
        }
}
