#pragma once
#include <deque>
#include <map>
#include <set>
#include <string>
#include "veins/veins.h"
#include "veins/modules/application/ieee80211p/DemoBaseApplLayer.h"
#include "GnPackets_m.h"

namespace gncbf {

// Konum tablosu kaydi (madde 8.1.2), yalnizca kullanilan alanlar
struct LocTE {
    veins::Coord pos;
    omnetpp::simtime_t expiry;
    bool pai = true;
    bool isNeighbour = false;
};

// CBF paket tamponundaki kayit; pkt'deki RHL 10.3.11.3 adim 9'da azaltilmis degerdir
struct CbfEntry {
    GnGbc* pkt = nullptr;
    omnetpp::cMessage* timer = nullptr;
    bool victim = false;   // kayit saldirgan kaynakli (taint) bir kopyayla olustu
    bool timely = false;   // kayit tampondayken daha yuksek RHL'li mesru kopya geldi
    bool raised = false;   // yalnizca gosterim etiketi: RHL bu kayitta yukseltildi
};

class GnStats;

class GnRouter : public veins::DemoBaseApplLayer {
public:
    ~GnRouter() override;
    void initialize(int stage) override;
    void finish() override;
    int getAddr() const { return addr; }
    bool isVehicle() const { return vehicle; }
    bool inArea(const GnGbc* p) { return insideArea(ego(), p); }
    veins::Coord curPos() { return ego(); }

protected:
    void onWSM(veins::BaseFrame1609_4* wsm) override;
    void handleSelfMsg(omnetpp::cMessage* msg) override;

    void sendBeacon();
    void onBeacon(GnBeacon* b);
    void generateGbc();
    void onGbc(GnGbc* p);
    void areaCbf(GnGbc* p, int rhlDec);
    void reconcile(CbfEntry& e, GnGbc* p, int rhlP, bool posValid, double d2);
    void onCbfTimer(omnetpp::cMessage* t);

    veins::Coord ego();
    const LocTE* findLocTe(int a) const;
    void updateLocTe(int a, const veins::Coord& pos, bool neighbour);
    bool inDpl(int so, int sn) const;
    void addDpl(int so, int sn);
    bool insideArea(const veins::Coord& pos, const GnGbc* p) const;
    omnetpp::simtime_t toCbf(double fdist) const;
    omnetpp::simtime_t toUpdate(omnetpp::simtime_t to, omnetpp::simtime_t toRp) const;
    std::string nameOf(int moduleId) const;
    void tr(const char* ev, const GnGbc* p, const std::string& extra = "");
    void closeEntry(const CbfEntry& e);
    void paint(const char* color, const std::string& text);

private:
    GnStats* stats = nullptr;
    bool statsRegistered = false;
    bool vehicle = false;
    using Key = std::pair<int, int>;  // (SO GN_ADDR, SN)
    int addr = -1;
    std::string policy;
    double rMax = 750, eps = 150, distMax = 1000;
    int mhl = 10, dplLength = 8, gbcBytes = 200, beaconBytes = 40;
    omnetpp::simtime_t toMin, toMax, beaconTimer, beaconJitterMax, locTeLifetime;
    veins::Coord areaCenter;
    double areaA = 0, areaB = 0;
    bool isSource = false, trace = false, colorize = false;
    omnetpp::simtime_t genStart, genInterval;
    int genCount = 0, genDone = 0, nextSn = 0;

    omnetpp::cMessage* beaconMsg = nullptr;
    omnetpp::cMessage* genMsg = nullptr;
    std::map<int, LocTE> locT;
    std::map<int, std::deque<int>> dpl;
    std::map<Key, CbfEntry> cbf;
    std::map<omnetpp::cMessage*, Key> timerKey;
    std::set<Key> delivered;

    long nBeaconTx = 0, nGbcRx = 0, nFwd = 0, nCancel = 0, nDup = 0, nE4 = 0, nRaise = 0,
         nIgnore = 0, nRejectBound = 0, nRejectNoPos = 0, nFalseAccept = 0,
         nFalseRejectBound = 0, nFalseRejectNoPos = 0, nDropMhl = 0, nDropRhl0 = 0, nDeliver = 0;
};

} // namespace gncbf
