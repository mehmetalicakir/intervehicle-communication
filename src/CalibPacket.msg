import veins.base.utils.Coord;
import veins.modules.messages.BaseFrame1609_4;

namespace gncbf;

// Kalibrasyon paketi: gonderenin kimligi ve gonderim anindaki konumu
packet CalibPacket extends veins::BaseFrame1609_4
{
    int senderNode;
    veins::Coord senderPos;
}
