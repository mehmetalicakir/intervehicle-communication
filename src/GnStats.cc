#include "GnStats.h"
#include "GnRouter.h"
#include "GnPackets_m.h"
#include <algorithm>
#include <cmath>
#include <string>

using namespace omnetpp;

namespace gncbf {

Define_Module(GnStats);

void GnStats::initialize()
{
    deadline = par("deadline").doubleValue();
    farDist = par("farDist").doubleValue();
}

MsgStat* GnStats::msg(int sn)
{
    auto it = msgs.find(sn);
    return it == msgs.end() ? nullptr : &it->second;
}

void GnStats::onGen(GnGbc* p)
{
    MsgStat& m = msgs[p->getSn()];
    m.genTime = p->getGenTime();
    m.src = p->getSoPos();
    for (auto* r : routers)
        if (r->isVehicle() && r->inArea(p)) {
            m.eligible.insert(r->getAddr());
            if (r->curPos().distance(m.src) > farDist) m.far.insert(r->getAddr());
        }
}

void GnStats::onDeliver(int sn, int node, double latency, int hops, const veins::Coord& pos)
{
    MsgStat* m = msg(sn);
    if (!m || !m->eligible.count(node) || latency > deadline) return;
    if (!m->got.insert(node).second) return;
    m->latSum += latency;
    m->latN++;
    m->maxDist = std::max(m->maxDist, pos.distance(m->src));
    m->maxHops = std::max(m->maxHops, hops);
}

void GnStats::finish()
{
    int n = 0;
    double sPdr = 0, sDist = 0, sHops = 0, sLat = 0, sFwd = 0, sCancel = 0, sAtt = 0, sElig = 0;
    long tRaise = 0, tFA = 0, tFRB = 0, tFRN = 0, tIgn = 0, tVic = 0, tVicT = 0, tFwdT = 0;
    int nLat = 0;
    double sPdrFar = 0, sCutFar = 0, sFarN = 0;
    int nFar = 0;
    for (auto& kv : msgs) {
        const MsgStat& m = kv.second;
        std::string k = std::to_string(kv.first);
        double pdr = m.eligible.empty() ? NAN : (double) m.got.size() / m.eligible.size();
        recordScalar(("pdr_m" + k).c_str(), pdr);
        recordScalar(("dist_m" + k).c_str(), m.maxDist);
        recordScalar(("fwd_m" + k).c_str(), m.fwd);
        long gotFar = 0;
        for (int a : m.far) gotFar += m.got.count(a);
        double pdrFar = m.far.empty() ? NAN : (double) gotFar / m.far.size();
        recordScalar(("pdrFar_m" + k).c_str(), pdrFar);
        if (!std::isnan(pdrFar)) { sPdrFar += pdrFar; nFar++; sCutFar += pdrFar < 0.5; }
        sFarN += m.far.size();
        n++;
        sPdr += std::isnan(pdr) ? 0 : pdr;
        sDist += m.maxDist;
        sHops += m.maxHops;
        if (m.latN > 0) {
            sLat += m.latSum / m.latN;
            nLat++;
        }
        sFwd += m.fwd;
        sCancel += m.cancels;
        sAtt += m.attRelay;
        sElig += m.eligible.size();
        tRaise += m.raises;
        tFA += m.falseAccept;
        tFRB += m.frBound;
        tFRN += m.frNoPos;
        tIgn += m.ignoreHigher;
        tVic += m.victims;
        tVicT += m.victimsTimely;
        tFwdT += m.fwdTainted;
    }
    recordScalar("numMsgs", n);
    if (n == 0) return;
    recordScalar("pdr", sPdr / n);
    recordScalar("propDist", sDist / n);
    recordScalar("maxHops", sHops / n);
    recordScalar("latencyMs", nLat ? 1000.0 * sLat / nLat : NAN);
    recordScalar("fwdPerMsg", sFwd / n);
    recordScalar("cancelPerMsg", sCancel / n);
    recordScalar("attRelayPerMsg", sAtt / n);
    recordScalar("eligiblePerMsg", sElig / n);
    recordScalar("raises", tRaise);
    recordScalar("falseAccept", tFA);
    recordScalar("falseRejectBound", tFRB);
    recordScalar("falseRejectNoPos", tFRN);
    recordScalar("ignoreHigher", tIgn);
    recordScalar("victims", tVic);
    recordScalar("victimsTimely", tVicT);
    recordScalar("fwdTainted", tFwdT);
    recordScalar("pdrFar", nFar ? sPdrFar / nFar : NAN);
    recordScalar("cutFar", nFar ? sCutFar / nFar : NAN);
    recordScalar("farPerMsg", sFarN / n);
}

} // namespace gncbf
