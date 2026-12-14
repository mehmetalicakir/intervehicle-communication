#include "GnRouter.h"
#include "GnStats.h"
#include "GnUtil.h"
#include <cstring>
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <sstream>
#include "veins/base/modules/BaseMobility.h"
#include "veins/base/utils/FindModule.h"

using namespace omnetpp;
using namespace veins;

namespace gncbf {

Define_Module(GnRouter);

static double ms(simtime_t t) { return t.dbl() * 1000.0; }

GnRouter::~GnRouter()
{
    if (statsRegistered && stats) stats->unregisterRouter(this);
    cancelAndDelete(beaconMsg);
    cancelAndDelete(genMsg);
    for (auto& kv : cbf) {
        cancelAndDelete(kv.second.timer);
        delete kv.second.pkt;
    }
}

void GnRouter::initialize(int stage)
{
    DemoBaseApplLayer::initialize(stage);
    if (stage != 0) return;
    addr = getParentModule()->getId();
    policy = par("policy").stdstringValue();
    if (policy != "A" && policy != "B" && policy != "C") throw cRuntimeError("policy A, B veya C olmali");
    rMax = par("rMax").doubleValue();
    eps = par("epsilon").doubleValue();
    distMax = par("distMax").doubleValue();
    mhl = par("mhl").intValue();
    dplLength = par("dplLength").intValue();
    gbcBytes = par("gbcBytes").intValue();
    beaconBytes = par("beaconBytes").intValue();
    toMin = par("toCbfMin").doubleValue();
    toMax = par("toCbfMax").doubleValue();
    beaconTimer = par("beaconTimer").doubleValue();
    beaconJitterMax = par("beaconJitterMax").doubleValue();
    locTeLifetime = par("locTeLifetime").doubleValue();
    areaCenter = Coord(par("areaCenterX").doubleValue(), par("areaCenterY").doubleValue());
    areaA = par("areaA").doubleValue();
    areaB = par("areaB").doubleValue();
    isSource = par("isSource").boolValue();
    genStart = par("genStart").doubleValue();
    genInterval = par("genInterval").doubleValue();
    genCount = par("genCount").intValue();
    trace = par("trace").boolValue();
    colorize = par("colorize").boolValue();
    vehicle = std::strcmp(getParentModule()->getName(), "node") == 0;
    stats = dynamic_cast<GnStats*>(getSystemModule()->getSubmodule("gnStats"));
    if (stats) {
        stats->registerRouter(this);
        statsRegistered = true;
    }

    // 10.3.6.2 adim 5: Tbeacon = itsGnBeaconServiceRetransmitTimer + RAND[0, itsGnBeaconServiceMaxJitter]
    beaconMsg = new cMessage("gnBeacon");
    scheduleAt(simTime() + beaconTimer + uniform(0, beaconJitterMax.dbl()), beaconMsg);
    if (isSource && genCount > 0) {
        genMsg = new cMessage("gnGen");
        scheduleAt(std::max(simTime(), genStart), genMsg);
    }
    if (trace && isSource) {
        std::ostringstream x;
        x << "policy=" << policy << " rmax=" << rMax << " eps=" << eps;
        tr("init", nullptr, x.str());
    }
}

// ---------------------------------------------------------------- yardimcilar
Coord GnRouter::ego()
{
    if (auto* m = FindModule<BaseMobility*>::findSubModule(getParentModule())) return m->getPositionAt(simTime());
    return curPosition;
}

std::string GnRouter::nameOf(int moduleId) const
{
    cModule* m = getSimulation()->getModule(moduleId);
    return m ? std::string(m->getFullName()) : std::to_string(moduleId);
}

void GnRouter::tr(const char* ev, const GnGbc* p, const std::string& extra)
{
    if (!trace) return;
    std::cout << "GNTRACE t=" << std::fixed << std::setprecision(3) << ms(simTime())
              << " n=" << getParentModule()->getFullName() << " ev=" << ev;
    if (p) std::cout << " so=" << nameOf(p->getSoAddr()) << " sn=" << p->getSn();
    if (!extra.empty()) std::cout << " " << extra;
    std::cout << " px=" << std::setprecision(1) << ego().x << " py=" << ego().y << std::setprecision(3) << std::endl;
}

const LocTE* GnRouter::findLocTe(int a) const
{
    auto it = locT.find(a);
    if (it == locT.end() || it->second.expiry <= simTime()) return nullptr;  // 8.2.3 soft-state
    return &it->second;
}

void GnRouter::updateLocTe(int a, const Coord& pos, bool neighbour)
{
    auto it = locT.find(a);
    bool fresh = (it == locT.end() || it->second.expiry <= simTime());
    LocTE& e = locT[a];
    if (fresh) e.isNeighbour = false;
    e.pos = pos;
    e.pai = true;
    e.expiry = simTime() + locTeLifetime;
    if (neighbour) e.isNeighbour = true;
}

bool GnRouter::inDpl(int so, int sn) const
{
    auto it = dpl.find(so);
    if (it == dpl.end()) return false;
    return std::find(it->second.begin(), it->second.end(), sn) != it->second.end();
}

void GnRouter::addDpl(int so, int sn)
{
    auto& d = dpl[so];
    d.push_back(sn);
    while ((int) d.size() > dplLength) d.pop_front();
}

// TS 103 899 madde 5: dikdortgen icin F = min(1 - (x/a)^2, 1 - (y/b)^2), aci = 0
bool GnRouter::insideArea(const Coord& pos, const GnGbc* p) const
{
    double dx = pos.x - p->getAreaCenter().x;
    double dy = pos.y - p->getAreaCenter().y;
    double f = std::min(1 - (dx / p->getAreaA()) * (dx / p->getAreaA()), 1 - (dy / p->getAreaB()) * (dy / p->getAreaB()));
    return f >= 0;
}

// Esitlik F.1, F.2 ve E.3 (TO_ACC = 0)
simtime_t GnRouter::toCbf(double fdist) const
{
    int segn = std::max(1, (int) std::ceil(fdist / distMax));
    double to = toMax.dbl() * segn + (toMin.dbl() - toMax.dbl()) / distMax * (fdist - distMax * (segn - 1));
    double toAcc = 0;
    return std::max(to, toAcc);
}

// Esitlik E.4
simtime_t GnRouter::toUpdate(simtime_t to, simtime_t toRp) const
{
    if (std::fabs((to - toRp).dbl()) < toMax.dbl()) return std::min(to, toRp);
    return std::max(to, toRp);
}

// ---------------------------------------------------------------- olaylar
void GnRouter::handleSelfMsg(cMessage* msg)
{
    if (msg == beaconMsg) {
        sendBeacon();
        return;
    }
    if (msg == genMsg) {
        generateGbc();
        return;
    }
    if (timerKey.count(msg)) {
        onCbfTimer(msg);
        return;
    }
    DemoBaseApplLayer::handleSelfMsg(msg);
}

void GnRouter::onWSM(BaseFrame1609_4* wsm)
{
    if (auto* b = dynamic_cast<GnBeacon*>(wsm)) {
        onBeacon(b);
        return;
    }
    if (auto* p = dynamic_cast<GnGbc*>(wsm)) {
        onGbc(p);
        return;
    }
}

// 10.3.6.2 Beacon kaynak islemleri
void GnRouter::sendBeacon()
{
    auto* b = new GnBeacon("gnBeacon");
    populateWSM(b);
    b->setLlSrc(addr);
    b->setSoAddr(addr);
    b->setSoPos(ego());
    b->setSoTime(simTime());
    b->setSoPai(true);
    b->setByteLength(beaconBytes);
    sendDown(b);
    nBeaconTx++;
    scheduleAt(simTime() + beaconTimer + uniform(0, beaconJitterMax.dbl()), beaconMsg);
}

// 10.3.6.3 -> 10.3.10.3: SO LocTE guncelle, IS_NEIGHBOUR = TRUE
void GnRouter::onBeacon(GnBeacon* b)
{
    if (b->getLlSrc() == addr) return;
    updateLocTe(b->getSoAddr(), b->getSoPos(), true);
}

// 10.3.11.2 kaynak islemleri ve F.3.5 satir 14-19
void GnRouter::generateGbc()
{
    auto* p = new GnGbc("gnGbc");
    populateWSM(p);
    p->setLlSrc(addr);
    p->setRhl(mhl);
    p->setMhl(mhl);
    p->setSn(nextSn++);
    p->setSoAddr(addr);
    p->setSoPos(ego());
    p->setSoTime(simTime());
    p->setAreaCenter(areaCenter);
    p->setAreaA(areaA);
    p->setAreaB(areaB);
    p->setGenTime(simTime());
    p->setTrueHops(1);
    p->setTaint(false);
    p->setByteLength(gbcBytes);

    Key k{addr, p->getSn()};
    addDpl(addr, p->getSn());                          // satir 15
    CbfEntry e;                                        // satir 16-18
    e.pkt = p->dup();
    e.timer = new cMessage("gnCbf");
    timerKey[e.timer] = k;
    scheduleAt(simTime() + toMax, e.timer);
    cbf[k] = e;
    std::ostringstream x;
    x << "rhl=" << p->getRhl() << " to=" << ms(toMax);
    tr("gen", p, x.str());
    paint("cyan", "kaynak");
    if (stats) stats->onGen(p);
    // 10.3.6.2 NOT 2: LPV tasiyan her gonderim Tbeacon'i sifirlar
    cancelEvent(beaconMsg);
    scheduleAt(simTime() + beaconTimer + uniform(0, beaconJitterMax.dbl()), beaconMsg);
    sendDown(p);                                       // satir 19
    if (++genDone < genCount) scheduleAt(simTime() + genInterval, genMsg);
}

// 10.3.11.3 GBC alici/iletici islemleri
void GnRouter::onGbc(GnGbc* p)
{
    nGbcRx++;
    std::ostringstream x;
    x << "from=" << nameOf(p->getLlSrc()) << " rhl=" << p->getRhl() << " mhl=" << p->getMhl()
      << " taint=" << p->getTaint() << " hops=" << p->getTrueHops();
    tr("rx", p, x.str());

    // adim 2 -> 10.3.5 adim 1a: MHL < RHL ise at
    if (p->getMhl() < p->getRhl()) {
        nDropMhl++;
        tr("drop_mhl", p, x.str());
        return;
    }
    // adim 5-6: SO LocTE olustur/guncelle (IS_NEIGHBOUR degismez); DAD modellenmedi
    if (p->getSoAddr() != addr) updateLocTe(p->getSoAddr(), p->getSoPos(), false);

    // adim 7: alan icindeyse ust katmana teslim
    Coord me = ego();
    bool inside = insideArea(me, p);
    if (inside && p->getSoAddr() != addr) {
        bool first = delivered.insert(Key{p->getSoAddr(), p->getSn()}).second;
        nDeliver++;
        std::ostringstream y;
        y << x.str() << " first=" << first << " lat=" << ms(simTime() - p->getGenTime());
        tr("deliver", p, y.str());
        if (first) paint("green", "alindi");
        if (first && stats) stats->onDeliver(p->getSn(), addr, (simTime() - p->getGenTime()).dbl(), p->getTrueHops(), me);
    }
    // adim 9: RHL azalt; 0 ise at (tampona ve DPL'e girmez)
    int rhlDec = p->getRhl() - 1;
    if (rhlDec <= 0) {
        nDropRhl0++;
        tr("drop_rhl0", p, x.str());
        return;
    }
    // adim 11 / Ek D: alan disi iletim bu calismada modellenmedi
    if (!inside) {
        tr("outside", p, x.str());
        return;
    }
    areaCbf(p, rhlDec);
}

// Ek F.3.5 satir 20-60
void GnRouter::areaCbf(GnGbc* p, int rhlDec)
{
    Key k{p->getSoAddr(), p->getSn()};
    Coord me = ego();
    auto it = cbf.find(k);
    if (it != cbf.end()) {                                         // satir 21: P IN B
        CbfEntry& e = it->second;
        const LocTE* se = findLocTe(p->getLlSrc());
        bool seValid = se && se->pai;                              // satir 22
        bool egoPai = true;
        bool posValid = seValid && egoPai;
        double d1 = me.distance(e.pkt->getSoPos());
        double d2 = 0, d3 = 0;                                     // satir 23-26
        if (posValid) {
            d2 = se->pos.distance(e.pkt->getSoPos());
            d3 = me.distance(se->pos);
        }
        std::ostringstream x;
        x << "from=" << nameOf(p->getLlSrc()) << " d1=" << d1 << " d2=" << d2 << " d3=" << d3 << " posvalid=" << posValid;
        if (d1 < 1e-6 || (d1 < d2 && d2 > d3)) {                   // satir 27-32
            if (stats)
                if (MsgStat* m = stats->msg(p->getSn())) m->cancels++;
            closeEntry(e);
            timerKey.erase(e.timer);
            cancelAndDelete(e.timer);
            delete e.pkt;
            cbf.erase(it);
            nCancel++;
            tr("cancel", p, x.str());
            paint("gray", "iptal");
            return;
        }
        // satir 33-38: daha geride ileticiden kopya -> E.4
        simtime_t rem = e.timer->getArrivalTime() - simTime();
        simtime_t toRp = toCbf(d3);
        simtime_t upd = toUpdate(rem, toRp);
        if (upd != rem) {
            cancelEvent(e.timer);
            scheduleAt(simTime() + upd, e.timer);
        }
        nE4++;
        x << " rem=" << ms(rem) << " torp=" << ms(toRp) << " upd=" << ms(upd);
        tr("e4", p, x.str());
        // Politika: Release 2 iptal karari vermedigi icin bu daldayiz
        reconcile(e, p, rhlDec, posValid, d2);
        return;
    }
    if (inDpl(k.first, k.second)) {                                // satir 41-43
        nDup++;
        tr("dup", p, "from=" + nameOf(p->getLlSrc()));
        return;
    }
    // satir 44-57: yeni paket
    const LocTE* se = findLocTe(p->getLlSrc());
    bool posValid = se && se->pai;
    double fdist = posValid ? se->pos.distance(me) : 0;
    simtime_t to = toCbf(fdist);
    CbfEntry e;
    e.pkt = p->dup();
    e.pkt->setRhl(rhlDec);
    e.victim = p->getTaint();
    e.timer = new cMessage("gnCbf");
    timerKey[e.timer] = k;
    scheduleAt(simTime() + to, e.timer);
    cbf[k] = e;
    addDpl(k.first, k.second);
    std::ostringstream x;
    x << "from=" << nameOf(p->getLlSrc()) << " rhl=" << rhlDec << " to=" << ms(to) << " fdist=" << fdist
      << " taint=" << p->getTaint();
    tr("buffer", p, x.str());
    paint(p->getTaint() ? "red" : "yellow", "RHL=" + std::to_string(rhlDec) + (p->getTaint() ? " saldirgan" : ""));
}

// Tamponlu RHL uzlastirmasi. A: Release 2 (degisiklik yok), B: kosulsuz, C: onerilen kural
void GnRouter::reconcile(CbfEntry& e, GnGbc* p, int rhlP, bool posValid, double d2)
{
    int rhlB = e.pkt->getRhl();
    if (rhlP <= rhlB) return;
    bool taint = p->getTaint();
    MsgStat* m = stats ? stats->msg(p->getSn()) : nullptr;
    if (e.victim && !taint) e.timely = true;   // kurban, zamaninda mesru ve daha yuksek RHL'li kopya aldi
    std::ostringstream x;
    x << "from=" << nameOf(p->getLlSrc()) << " rhlP=" << rhlP << " rhlB=" << rhlB << " taint=" << taint;
    if (policy == "A") {
        nIgnore++;
        if (m && !taint) m->ignoreHigher++;
        tr("A_ignore", p, x.str());
        return;
    }
    if (policy == "B") {
        e.pkt->setRhl(std::min(rhlP, e.pkt->getMhl()));
        e.pkt->setTaint(taint);
        nRaise++;
        if (m) m->raises++;
        if (taint) {
            nFalseAccept++;
            if (m) m->falseAccept++;
        }
        e.raised = true;
        tr("B_raise", p, x.str());
        paint("orange", "RHL=" + std::to_string(e.pkt->getRhl()) + " yukseldi");
        return;
    }
    // C: SE_POS_VALID ve PAI_EGO gerekli
    if (!posValid) {
        nRejectNoPos++;
        if (!taint) {
            nFalseRejectNoPos++;
            if (m) m->frNoPos++;
        }
        tr("C_reject_nopos", p, x.str());
        return;
    }
    int hmin = 0;
    if (p->getLlSrc() != e.pkt->getSoAddr())
        hmin = std::max(1, (int) std::ceil(std::max(0.0, d2 - eps) / rMax));
    x << " hmin=" << hmin << " d2=" << d2;
    if (rhlP <= e.pkt->getMhl() - hmin - 1) {
        e.pkt->setRhl(rhlP);
        e.pkt->setTaint(taint);
        nRaise++;
        if (m) m->raises++;
        if (taint) {
            nFalseAccept++;
            if (m) m->falseAccept++;
        }
        e.raised = true;
        tr("C_raise", p, x.str());
        paint("orange", "RHL=" + std::to_string(e.pkt->getRhl()) + " yukseldi");
    }
    else {
        nRejectBound++;
        if (!taint) {
            nFalseRejectBound++;
            if (m) m->frBound++;
        }
        tr("C_reject_bound", p, x.str());
    }
}

// Ek F.3.5 satir 62-69 (TO_ACC = 0)
void GnRouter::onCbfTimer(cMessage* t)
{
    auto kit = timerKey.find(t);
    Key k = kit->second;
    timerKey.erase(kit);
    auto it = cbf.find(k);
    CbfEntry e = it->second;
    cbf.erase(it);
    delete e.timer;
    closeEntry(e);
    if (stats)
        if (MsgStat* m = stats->msg(e.pkt->getSn())) {
            m->fwd++;
            if (e.pkt->getTaint()) m->fwdTainted++;
        }

    auto* f = new GnGbc("gnGbc");
    populateWSM(f);
    copyGnFields(e.pkt, f);
    f->setLlSrc(addr);
    if (e.pkt->getSoAddr() != addr) f->setTrueHops(e.pkt->getTrueHops() + 1);
    delete e.pkt;
    nFwd++;
    std::ostringstream x;
    x << "rhl=" << f->getRhl() << " hops=" << f->getTrueHops() << " taint=" << f->getTaint();
    tr("fwd", f, x.str());
    paint(e.raised ? "orange" : (f->getTaint() ? "magenta" : "blue"),
          "iletti RHL=" + std::to_string(f->getRhl()) + (e.raised ? " kurtarildi" : (f->getTaint() ? " saldirgan" : "")));
    sendDown(f);
}

// Tampondan cikan kaydin kurban bilgisini istatistige isle
void GnRouter::closeEntry(const CbfEntry& e)
{
    if (!stats || !e.victim) return;
    if (MsgStat* m = stats->msg(e.pkt->getSn())) {
        m->victims++;
        if (e.timely) m->victimsTimely++;
    }
}

// Qtenv gosterimi: dugum ikonunu renklendirir ve ustune durum metni yazar
void GnRouter::paint(const char* color, const std::string& text)
{
    if (!colorize) return;
    cDisplayString& ds = getParentModule()->getDisplayString();
    if (color) {
        ds.setTagArg("i", 1, color);
        ds.setTagArg("i", 2, "70");
    }
    ds.setTagArg("t", 0, text.c_str());
}

void GnRouter::finish()
{
    DemoBaseApplLayer::finish();
    if (statsRegistered && stats) {
        stats->unregisterRouter(this);
        statsRegistered = false;
    }
    recordScalar("gnBeaconTx", nBeaconTx);
    recordScalar("gnGbcRx", nGbcRx);
    recordScalar("gnFwd", nFwd);
    recordScalar("gnCancel", nCancel);
    recordScalar("gnDup", nDup);
    recordScalar("gnE4", nE4);
    recordScalar("gnRaise", nRaise);
    recordScalar("gnIgnore", nIgnore);
    recordScalar("gnRejectBound", nRejectBound);
    recordScalar("gnRejectNoPos", nRejectNoPos);
    recordScalar("gnFalseAccept", nFalseAccept);
    recordScalar("gnFalseRejectBound", nFalseRejectBound);
    recordScalar("gnFalseRejectNoPos", nFalseRejectNoPos);
    recordScalar("gnDropMhl", nDropMhl);
    recordScalar("gnDropRhl0", nDropRhl0);
    recordScalar("gnDeliver", nDeliver);
}

} // namespace gncbf
