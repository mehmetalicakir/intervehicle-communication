#pragma once
#include "GnPackets_m.h"

namespace gncbf {

// GN alanlarini kopyalar (BaseFrame1609_4 alanlari haric).
inline void copyGnFields(const GnGbc* s, GnGbc* d)
{
    d->setLlSrc(s->getLlSrc());
    d->setRhl(s->getRhl());
    d->setMhl(s->getMhl());
    d->setSn(s->getSn());
    d->setSoAddr(s->getSoAddr());
    d->setSoPos(s->getSoPos());
    d->setSoTime(s->getSoTime());
    d->setAreaCenter(s->getAreaCenter());
    d->setAreaA(s->getAreaA());
    d->setAreaB(s->getAreaB());
    d->setGenTime(s->getGenTime());
    d->setTrueHops(s->getTrueHops());
    d->setTaint(s->getTaint());
    d->setByteLength(s->getByteLength());
}

} // namespace gncbf
