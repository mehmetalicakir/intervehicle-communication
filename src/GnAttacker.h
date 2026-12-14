#pragma once
#include <map>
#include <set>
#include "veins/veins.h"
#include "veins/modules/application/ieee80211p/DemoBaseApplLayer.h"
#include "GnPackets_m.h"

namespace gncbf {

class GnAttacker : public veins::DemoBaseApplLayer {
public:
    ~GnAttacker() override;
    void initialize(int stage) override;
    void finish() override;

protected:
    void onWSM(veins::BaseFrame1609_4* wsm) override;
    void handleSelfMsg(omnetpp::cMessage* msg) override;

private:
    int addr = -1;
    bool active = true, trace = false;
    int attRhl = 2;
    omnetpp::simtime_t relayDelay;
    std::set<std::pair<int, int>> seen;
    std::map<omnetpp::cMessage*, GnGbc*> pending;
    long nRelay = 0;
};

} // namespace gncbf
