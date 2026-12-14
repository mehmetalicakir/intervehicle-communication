#include "GnAttacker.h"
#include "GnStats.h"
#include "GnUtil.h"
#include <iomanip>
#include <iostream>

using namespace omnetpp;
using namespace veins;

namespace gncbf {

Define_Module(GnAttacker);

GnAttacker::~GnAttacker()
{
    for (auto& kv : pending) {
        cancelAndDelete(kv.first);
        delete kv.second;
    }
}

void GnAttacker::initialize(int stage)
{
    DemoBaseApplLayer::initialize(stage);
    if (stage != 0) return;
    addr = getParentModule()->getId();
    active = par("active").boolValue();
    attRhl = par("attRhl").intValue();
    relayDelay = par("relayDelay").doubleValue();
    trace = par("trace").boolValue();
    if (active && hasGUI()) {
        cDisplayString& ds = getParentModule()->getDisplayString();
        ds.setTagArg("i", 1, "red");
        ds.setTagArg("i", 2, "100");
        ds.setTagArg("t", 0, "saldirgan");
    }
}

void GnAttacker::onWSM(BaseFrame1609_4* wsm)
{
    auto* p = dynamic_cast<GnGbc*>(wsm);
    if (!p || !active) return;
    if (!seen.insert({p->getSoAddr(), p->getSn()}).second) return;  // her paketi bir kez
    auto* f = new GnGbc("gnGbc");
    populateWSM(f);
    copyGnFields(p, f);
    f->setRhl(attRhl);
    f->setLlSrc(addr);
    f->setTaint(true);
    f->setTrueHops(p->getTrueHops() + 1);
    if (trace)
        std::cout << "GNTRACE t=" << std::fixed << std::setprecision(3) << simTime().dbl() * 1000
                  << " n=" << getParentModule()->getFullName() << " ev=att_relay sn=" << p->getSn()
                  << " rhl=" << attRhl << " delay=" << relayDelay.dbl() * 1000 << std::endl;
    nRelay++;
    if (auto* st = dynamic_cast<GnStats*>(getSystemModule()->getSubmodule("gnStats")))
        if (MsgStat* m = st->msg(p->getSn())) m->attRelay++;
    if (relayDelay == SIMTIME_ZERO) {
        sendDown(f);
        return;
    }
    auto* m = new cMessage("attRelay");
    pending[m] = f;
    scheduleAt(simTime() + relayDelay, m);
}

void GnAttacker::handleSelfMsg(cMessage* msg)
{
    auto it = pending.find(msg);
    if (it != pending.end()) {
        GnGbc* f = it->second;
        pending.erase(it);
        delete msg;
        sendDown(f);
        return;
    }
    DemoBaseApplLayer::handleSelfMsg(msg);
}

void GnAttacker::finish()
{
    DemoBaseApplLayer::finish();
    recordScalar("attRelay", nRelay);
}

} // namespace gncbf
