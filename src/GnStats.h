#pragma once
#include <map>
#include <set>
#include <omnetpp.h>
#include "veins/base/utils/Coord.h"

namespace gncbf {

class GnRouter;
class GnGbc;

// Tek bir GBC mesajinin (SN) olcumleri. Tek kaynak oldugu icin anahtar SN'dir.
struct MsgStat {
    omnetpp::simtime_t genTime;
    veins::Coord src;
    std::set<int> eligible;   // uretim aninda hedef bolgedeki araclar
    std::set<int> got;        // bunlardan suresi icinde ilk kez teslim alanlar
    std::set<int> far;        // uretim aninda kaynaga farDist'ten uzak olan hedef araclar
    double maxDist = 0;       // kaynaktan en uzak alicinin mesafesi
    int maxHops = 0;
    double latSum = 0;
    long latN = 0;
    long fwd = 0, fwdTainted = 0, attRelay = 0, cancels = 0, raises = 0, falseAccept = 0,
         frBound = 0, frNoPos = 0, ignoreHigher = 0, victims = 0, victimsTimely = 0;
};

class GnStats : public omnetpp::cSimpleModule {
public:
    void registerRouter(GnRouter* r) { routers.insert(r); }
    void unregisterRouter(GnRouter* r) { routers.erase(r); }
    void onGen(GnGbc* p);
    void onDeliver(int sn, int node, double latency, int hops, const veins::Coord& pos);
    MsgStat* msg(int sn);

protected:
    void initialize() override;
    void finish() override;

private:
    std::set<GnRouter*> routers;
    std::map<int, MsgStat> msgs;
    double deadline = 2;
    double farDist = 0;
};

} // namespace gncbf
