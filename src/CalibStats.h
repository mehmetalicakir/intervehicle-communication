#pragma once
#include <omnetpp.h>
#include <set>
#include <vector>
#include "veins/base/utils/Coord.h"

namespace gncbf {

class CalibApp;

class CalibStats : public omnetpp::cSimpleModule {
public:
    void registerApp(CalibApp* a) { apps.insert(a); }
    void unregisterApp(CalibApp* a) { apps.erase(a); }
    void onSend(const CalibApp* sender, const veins::Coord& pos);
    void onRecv(const veins::Coord& senderPos, const veins::Coord& rxPos);
    void notePosition(const veins::Coord& p);

protected:
    void initialize() override;
    void finish() override;

private:
    static double dist2d(const veins::Coord& a, const veins::Coord& b);
    std::set<CalibApp*> apps;
    double binWidth = 10;
    int numBins = 300;
    std::vector<long> pairs;
    std::vector<long> rx;
    long sent = 0;
    long received = 0;
    double maxRxDist = 0;
    double minX = 1e18, maxX = -1e18, minY = 1e18, maxY = -1e18;
};

} // namespace gncbf
