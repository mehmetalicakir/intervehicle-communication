#include "CalibStats.h"
#include "CalibApp.h"
#include <algorithm>
#include <cmath>
#include <string>

using namespace omnetpp;

namespace gncbf {

Define_Module(CalibStats);

void CalibStats::initialize()
{
    binWidth = par("binWidth").doubleValue();
    numBins = par("numBins").intValue();
    pairs.assign(numBins, 0);
    rx.assign(numBins, 0);
}

double CalibStats::dist2d(const veins::Coord& a, const veins::Coord& b)
{
    double dx = a.x - b.x;
    double dy = a.y - b.y;
    return std::sqrt(dx * dx + dy * dy);
}

void CalibStats::onSend(const CalibApp* sender, const veins::Coord& pos)
{
    sent++;
    for (auto* a : apps) {
        if (a == sender || !a->hasPos()) continue;
        int b = static_cast<int>(dist2d(pos, a->getPos()) / binWidth);
        if (b < numBins) pairs[b]++;
    }
}

void CalibStats::onRecv(const veins::Coord& s, const veins::Coord& r)
{
    received++;
    double d = dist2d(s, r);
    maxRxDist = std::max(maxRxDist, d);
    int b = static_cast<int>(d / binWidth);
    if (b < numBins) rx[b]++;
}

void CalibStats::notePosition(const veins::Coord& p)
{
    minX = std::min(minX, p.x);
    maxX = std::max(maxX, p.x);
    minY = std::min(minY, p.y);
    maxY = std::max(maxY, p.y);
}

void CalibStats::finish()
{
    recordScalar("calibSent", sent);
    recordScalar("calibReceived", received);
    recordScalar("maxRxDist", maxRxDist);
    recordScalar("posMinX", minX);
    recordScalar("posMaxX", maxX);
    recordScalar("posMinY", minY);
    recordScalar("posMaxY", maxY);
    for (int b = 0; b < numBins; b++) {
        if (pairs[b] == 0 && rx[b] == 0) continue;
        std::string k = std::to_string(b);
        recordScalar(("pairs_" + k).c_str(), pairs[b]);
        recordScalar(("rx_" + k).c_str(), rx[b]);
    }
}

} // namespace gncbf
