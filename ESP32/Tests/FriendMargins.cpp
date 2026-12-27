// Test each solo silhouette in isolation while keeping its real neighbours.
// Calling pose() with a one-person Snapshot would select the wrong hand reach.
#include "../src/Render.cpp"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <map>
#include <set>
#include <tuple>

using namespace pocket;
namespace {
struct Clip { Move move; int lengths[8]; };
// Distinct clocks in the character, Moment, Toy, Visits and Lantern tracks.
const Clip actions[]={
    {Move::Rest,{25,107}}, {Move::Blink,{11}}, {Move::Walk,{225,17,169}},
    {Move::Turn,{35}}, {Move::Hop,{31}}, {Move::Pat,{24,26,51,63,91}},
    {Move::Yawn,{121}}, {Move::Watch,{115}}, {Move::Nap,{61}}, {Move::Wake,{44}},
    {Move::Grab,{13,41}}, {Move::Drop,{27}}, {Move::Hold,{31,21,56}}, {Move::Lift,{29,49}},
    {Move::Type,{214}}, {Move::Cinema,{222}}, {Move::Coffee,{229}}, {Move::Cell,{222}},
    {Move::Heat,{222}}, {Move::Forge,{224}}, {Move::Gum,{222}}, {Move::Plane,{228}},
    {Move::Firefly,{264}}, {Move::Throw,{144,186,190,194,224,240}},
    {Move::Catch,{142,144,149,155,160,182,227}}, {Move::Cheer,{75,94}}
};
const Clip visitors[]={
    {Move::Rest,{180}}, {Move::Watch,{72}}, {Move::Pat,{60}}, {Move::Cheer,{216}},
    {Move::Lift,{12}}, {Move::Grab,{72}}, {Move::Drop,{36}}, {Move::Yawn,{48}},
    {Move::Nap,{180}}, {Move::Wake,{48}}
};

struct Span {
    int left=0,right=0,peak=0;
    void add(const uint8_t *pixels,const Actor &a) {
        for (int i=0; i<BufferSize; ++i) if (pixels[i]) {
            int x=i%Width-a.x;
            left=std::max(left,-x);
            if (x>right) { right=x; peak=a.frame; }
        }
    }
};

Span pets;
int guests=0,frames=0,checks=0,failures=0,minimum=Width;
void measurePets() {
    for (int id:{252,253,254,255}) for (int d:{0,1})
        for (const Clip &c:visitors) for (int f=0; f<c.lengths[0]; ++f) {
            Role role=id%2 ? Role::Seal:Role::Bunny;
            Actor a{uint8_t(id),role,uint8_t(d),c.move,uint16_t(f),uint16_t(c.lengths[0]),64,30};
            uint8_t data[BufferSize]={};
            friendPose(Ink{data},a);
            for (int x=0; x<Width; ++x)
                assert(!(data[x]&1) && !(data[BufferSize-Width+x]&128));
            if (id<=253) {
                uint8_t fallback[BufferSize]={};
                Actor legacy=a;
                legacy.id+=2;
                friendPose(Ink{fallback},legacy);
                assert(memcmp(data,fallback,BufferSize)!=0);
            }
            pets.add(data,a);
            ++guests;
        }
    assert(pets.left==8 && pets.right==8);
}

// Horizontal reach depends on role, direction, costume, action, crowd size
// and closeQuarters(). Cache only equivalent poses, never a pass/fail result.
using Key=std::tuple<Role,int,Move,int,bool>;
std::map<Key,Span> cache;

void check(Snapshot s,int at,int first,int side) {
    Actor &a=s.actors[at];
    int gap=int(s.actors[first].x)-a.x;
    for (int d:{0,1}) {
        if (side>=0 && side!=d) continue;
        for (const Clip &clip:actions) {
            a.move=clip.move;
            if ((a.move==Move::Forge && a.role!=Role::Dali) ||
                (a.move==Move::Gum && a.role!=Role::Aliu) ||
                (a.move==Move::Plane && a.role!=Role::Laojiao) ||
                (a.move==Move::Firefly && a.role!=Role::Xiaoman)) continue;
            for (int look:{d,d|Night,d|Encore,d|Night|Encore}) {
                if ((look&Encore) && (a.move<Move::Type || a.move>Move::Firefly)) continue;
                a.look=look;
                bool tucked=closeQuarters(s,a,d ? -1:1);
                auto entry=cache.emplace(Key(a.role,look,a.move,s.count,tucked),Span{});
                Span &box=entry.first->second;
                if (entry.second) {
                    for (int length:clip.lengths) {
                        if (!length) break;
                        a.duration=a.move==Move::Nap ? 0:length;
                        for (int f=0; f<length; ++f) {
                            a.frame=f;
                            Pose p=pose(s,a);
                            assert(p.tucked==tucked);
                            uint8_t mask[BufferSize]={};
                            worker(Ink{mask},a,p);
                            individual(Ink{mask},a,p,motionTime(s,a),false);
                            box.add(mask,a);
                            ++frames;
                        }
                    }
                }
                // A whole blank column between the two envelopes protects
                // every combination of phases, even with one actor paused.
                int free=gap-box.right-pets.left-1;
                minimum=std::min(minimum,free);
                ++checks;
                if (free<1 && failures++<12)
                    fprintf(stderr,"n=%d role=%d look=%d move=%d f=%d x=%d pet=%d right=%d free=%d\n",
                            s.count,int(a.role),look,int(a.move),box.peak,a.x,s.actors[first].x,box.right,free);
            }
        }
    }
}

void seats(const Snapshot &s,int first,int side=-1) {
    for (int i=0; i<first; ++i) check(s,i,first,i==0 ? side:-1);
    for (int i=first+1; i<s.count; ++i) {
        int left=s.actors[i-1].x,right=s.actors[i].x;
        int free=right-left-pets.left-pets.right-1;
        minimum=std::min(minimum,free);
        if (free<1 && failures++<12) fprintf(stderr,"pets x=%d,%d free=%d\n",left,right,free);
    }
}

// Mirror PocketScene.slot and soloCrate. The eased reveal is monotone, so
// each rounded position is covered by the breakpoints and their two sides.
void layout(int cast,int count,bool table) {
    Snapshot s{};
    const Role roster[]={Role::Dali,Role::Aliu,Role::Laojiao,Role::Xiaoman};
    for (int k=0; k<4; ++k) if (cast & (1<<k)) {
        Actor &a=s.actors[s.count++];
        a.id=k+1;
        a.role=roster[k];
    }
    const int first=s.count,n=first+count;
    for (int j=0; j<count; ++j) {
        Actor &pet=s.actors[s.count++];
        pet.role=j%2 ? Role::Seal:Role::Bunny;
        pet.id=j<2 ? 254+j:250+j;
    }
    const int six[]={10,31,52,79,99,118};
    for (int i=0; i<n; ++i) {
        int margin=table && n==5 && i>=3 ? 3:0;
        s.actors[i].x=n==6 ? six[i]:64+(2*i-n+1)*std::min(34,120/n)/2+margin;
        if (count>=3 && first>0 && i>=first) {
            if (first==1) s.actors[i].x=52+(i-1)*(66/(n-2));
            if (n==6) s.actors[i].x=118-18*(n-1-i);
        }
        s.actors[i].y=30;
    }
    seats(s,first);
    if (table || !(cast&1)) return;
    for (int left:{0,1}) {
        int dx[Capacity]={};
        std::set<double> fractions{0,1};
        for (int i=0; i<n; ++i) {
            bool small=n>=5;
            int to=i==0 ? (small ? (left ? 24:9) : left ? 48:11) :
                n==2 ? 92 : (small ? 43:70)+(i-1)*(small ? 75:44)/(n-2);
            if (small && count>=3 && i>0) to=i>=first ? s.actors[i].x : 42+(i-1)*18;
            dx[i]=to-s.actors[i].x;
            for (int j=0; j<std::abs(dx[i]); ++j)
                for (double epsilon:{-1e-7,0.0,1e-7})
                    fractions.insert((j+0.5)/std::abs(dx[i])+epsilon);
        }
        for (double t:fractions) {
            Snapshot p=s;
            for (int i=0; i<n; ++i) p.actors[i].x+=std::lround(t*dx[i]);
            seats(p,first,left);
        }
    }
}
} // namespace

int main() {
    measurePets();
    for (int cast=0; cast<16; ++cast) for (int count:{1,2,3,4}) {
        if (__builtin_popcount(cast)+count>Capacity) continue;
        layout(cast,count,false);
        if ((cast&7)==7) layout(cast,count,true);
    }
    printf("%s %d visitor and %d worker poses, %d seat checks, %d min blank columns, %d failures\n",
           failures ? "FAIL":"PASS",guests,frames,checks,minimum,failures);
    return failures!=0;
}
