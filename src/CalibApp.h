#pragma once
#include "veins/veins.h"
#include "veins/modules/application/ieee80211p/DemoBaseApplLayer.h"

namespace gncbf {

class CalibStats;

class CalibApp : public veins::DemoBaseApplLayer {
public:
    ~CalibApp() override;
    void initialize(int stage) override;
    void finish() override;
    const veins::Coord& getPos() const { return curPosition; }
    bool hasPos() const { return posValid; }

protected:
    void onWSM(veins::BaseFrame1609_4* wsm) override;
    void handleSelfMsg(omnetpp::cMessage* msg) override;
    void handlePositionUpdate(omnetpp::cObject* obj) override;

private:
    CalibStats* stats = nullptr;
    bool registered = false;
    bool posValid = false;
    omnetpp::cMessage* timer = nullptr;
    omnetpp::simtime_t interval;
    omnetpp::simtime_t warmup;
    int payloadBytes = 200;
    int nodeIndex = -1;
};

} // namespace gncbf
