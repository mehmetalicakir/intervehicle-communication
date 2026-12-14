#include "CalibApp.h"
#include "CalibStats.h"
#include "CalibPacket_m.h"

using namespace omnetpp;
using namespace veins;

namespace gncbf {

Define_Module(CalibApp);

CalibApp::~CalibApp()
{
    cancelAndDelete(timer);
    if (registered && stats) stats->unregisterApp(this);
}

void CalibApp::initialize(int stage)
{
    DemoBaseApplLayer::initialize(stage);
    if (stage == 0) {
        interval = par("calibInterval").doubleValue();
        warmup = par("warmup").doubleValue();
        payloadBytes = par("payloadBytes").intValue();
        stats = check_and_cast<CalibStats*>(getSystemModule()->getSubmodule("calibStats"));
        stats->registerApp(this);
        registered = true;
        nodeIndex = getParentModule()->getIndex();
        timer = new cMessage("calibTimer");
        simtime_t start = simTime() > warmup ? simTime() : warmup;
        scheduleAt(start + uniform(0, interval.dbl()), timer);
    }
}

void CalibApp::handlePositionUpdate(cObject* obj)
{
    DemoBaseApplLayer::handlePositionUpdate(obj);
    posValid = true;
    if (simTime() >= warmup) stats->notePosition(curPosition);
}

void CalibApp::handleSelfMsg(cMessage* msg)
{
    if (msg == timer) {
        if (posValid) {
            auto* p = new CalibPacket("calib");
            populateWSM(p);
            p->setSenderNode(nodeIndex);
            p->setSenderPos(curPosition);
            p->setByteLength(payloadBytes);
            stats->onSend(this, curPosition);
            sendDown(p);
        }
        scheduleAt(simTime() + interval, timer);
        return;
    }
    DemoBaseApplLayer::handleSelfMsg(msg);
}

void CalibApp::onWSM(BaseFrame1609_4* wsm)
{
    if (auto* p = dynamic_cast<CalibPacket*>(wsm)) {
        if (posValid) stats->onRecv(p->getSenderPos(), curPosition);
    }
}

void CalibApp::finish()
{
    DemoBaseApplLayer::finish();
    if (registered) {
        stats->unregisterApp(this);
        registered = false;
    }
}

} // namespace gncbf
