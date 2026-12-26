#pragma once

#include "Pocket.h"

namespace pocket {
constexpr uint32_t ShowMillis = 8400;

// A firefly leaves Xiaoman's hand, becomes an egg, and lands on three
// helmets. The chick borrows Laojiao's cards before flying back to her.
inline Snapshot standalone(uint32_t elapsed) {
    Snapshot s{};
    const int tick=elapsed*60/1000;
    s.tick=tick;
    s.count=4;
    s.actors[0]={4,Role::Xiaoman,0,Move::Rest,0,0,15,30};
    s.actors[1]={3,Role::Laojiao,Left,Move::Rest,0,0,44,30};
    s.actors[2]={2,Role::Aliu,Left,Move::Rest,0,0,77,30};
    s.actors[3]={1,Role::Dali,Left,Move::Rest,0,0,109,30};
    auto act=[&](int seat,Move move,int start,int length) {
        if (tick<start || tick>=start+length) return;
        Actor &a=s.actors[seat];
        a.move=move;
        a.frame=tick-start;
        a.duration=length;
    };
    act(0,Move::Throw,0,66);
    if (tick<=52) {
        s.prop=Prop::Star;
        s.focus=s.actors[0].id;
        s.x=s.actors[0].x+11;
        if (tick<35) {
            s.owners=1;
            s.y=22-8*tick/34;
        } else {
            // Clear the brim on the way up, then return to the first egg column.
            int rise=tick-34;
            s.x+=(rise<=9 ? rise : 18-rise)/3;
            s.y=14-11*rise/18;
        }
    } else if (tick<448) {
        s.scene=Scene::Hatch;
        s.frame=tick-52;
        s.duration=396;
        s.prop=Prop::Egg;
        s.focus=s.actors[1].id;
        act(0,Move::Pat,86,31);
        act(0,Move::Watch,134,82);
        act(0,Move::Hop,233,39);
        act(0,Move::Cheer,297,49);
        act(0,Move::Hop,397,44);
    } else {
        for (int i=0; i<s.count; ++i) act(i,Move::Cheer,448+6*i,34);
    }
    return s;
}
}  // namespace pocket
