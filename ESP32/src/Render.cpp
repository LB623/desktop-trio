#include "Pocket.h"
#include <string.h>

namespace pocket {
namespace {
// All coordinates are native panel pixels. Hands, visors and free props use
// the same integer contact points, so the two sides round only once.
struct Point { int x, y; };
int distance(int x) { return x < 0 ? -x : x; }
int clamp(int x, int low, int high) { return x < low ? low : x > high ? high : x; }
int mix(int a, int b, int t, int n) {
    t = clamp(t, 0, n);
    int v = (b-a)*t;
    return a+(v+(v<0 ? -n/2 : n/2))/n;
}
int pulse(int t, int peak, int length, int height) {
    return mix(height, 0, distance(t-peak), length);
}
int arc(int t, int length, int height) {
    t = clamp(t, 0, length);
    return (4*height*t*(length-t)+length*length/2)/(length*length);
}

struct Ink {
    uint8_t *pages;

    void pixel(int x, int y, bool on=true) const {
        if (unsigned(x) >= Width || unsigned(y) >= Height) return;
        uint8_t &v = pages[(y>>3)*Width+x];
        uint8_t bit = uint8_t(1u << (y&7));
        if (on) v |= bit;
        else v &= uint8_t(~bit);
    }
    void rect(int x, int y, int w, int h, bool on=true) const {
        for (int j=0; j<h; ++j)
            for (int i=0; i<w; ++i) pixel(x+i,y+j,on);
    }
    void box(int x, int y, int w, int h) const {
        rect(x,y,w,h);
        rect(x+1,y+1,w-2,h-2,false);
    }
    void line(int x, int y, int u, int v, bool on=true) const {
        int dx=distance(u-x), dy=-distance(v-y), sx=x<u ? 1 : -1, sy=y<v ? 1 : -1;
        int err=dx+dy;
        while (true) {
            pixel(x,y,on);
            if (x==u && y==v) break;
            const int twice=2*err;
            if (twice>=dy) { err+=dy; x+=sx; }
            if (twice<=dx) { err+=dx; y+=sy; }
        }
    }
    void star(int x, int y, int radius=2) const {
        rect(x-radius,y,2*radius+1,1);
        rect(x,y-radius,1,2*radius+1);
        if (radius==2) pixel(x,y,false);
    }
    void spark(int x, int y, int d) const {
        line(x,y,x+2*d,y-2);
        rect(x+2*d-1,y+1,3,1);
        rect(x-d,y-4,1,3);
    }
    void bubble(int x, int y, int r) const {
        if (r<=1) { pixel(x,y); return; }
        for (int j=-r; j<=r; ++j) {
            int w=r-(distance(j)==r ? (r>3 ? 2 : 1) : distance(j)==r-1 && r>3 ? 1 : 0);
            rect(x-w,y+j,2*w+1,1);
            if (distance(j)<r) rect(x-w+1,y+j,2*w-1,1,false);
        }
        if (r>=3) line(x-r+2,y-1,x-r+3,y-2);
    }
};

bool trio(Role role) {
    return role==Role::Dali || role==Role::Aliu || role==Role::Laojiao;
}
const Actor *find(const Snapshot &s, Role role) {
    for (int i=0; i<s.count; ++i)
        if (s.actors[i].role==role) return &s.actors[i];
    return nullptr;
}
bool cards(Scene scene) { return scene>=Scene::Open && scene<=Scene::Fold; }
bool passenger(Scene scene) {
    return scene==Scene::Ride || scene==Scene::Evict || scene==Scene::Stow;
}
bool rolling(Scene scene) { return scene>=Scene::Cart && scene<=Scene::Stow; }
int cartSide(const Snapshot &s) { return s.count>=5 ? 8 : 13; }
int loadSide(const Snapshot &s) {
    if (rolling(s.scene)) return cartSide(s);
    if (s.scene==Scene::Parcel) return 6;
    if (s.count>=5) return s.scene==Scene::Solo ? 6 : 12;
    return 19;
}

enum Mouth { Frown, Grin, Gasp };
struct Pose {
    int x, feet, head, eye, dir, gaze, stride, cap;
    bool blink;
    Mouth lips;
    Point left, right;
    int bootL, bootR, swing;
    bool tucked;

    Point &hand(int d) { return d>0 ? right : left; }
    int crown() const { return eye-8+cap; }
};

// Brim, cheek and pupils each turn independently of the planted boots.
void portrait(Ink b, const Actor &a, const Pose &p) {
    int x=p.head, y=p.eye, d=p.dir;
    bool boss=a.role==Role::Laojiao, tired=a.role==Role::Aliu;
    bool glasses=a.role==Role::Xiaoman, night=a.look & Night;
    b.rect(x-7,y-2,15,6);
    b.rect(x-6,y+4,13,1);
    b.rect(x-5,y+5,11,1);
    b.rect(x-6,y-2,13,6,false);
    b.rect(x-5,y+4,11,1,false);
    b.rect(x-7*d-1,y-2,3,3);
    b.rect(x-8*d,y,1,3);
    b.pixel(x-7*d,y+2);
    if (glasses) {
        // Three alternating plaits end in a ribbon outside the shoulder.
        // Fold the plait across the sleeve when the neighbouring seat is close.
        int base=p.tucked ? p.x : x, length=p.tucked ? 7:10;
        for (int j=0; j<3; ++j) {
            int u=base-(length+(j&1))*d, v=y+1+2*j;
            b.rect(u-1,v,3,2);
            b.pixel(u+d,v,false);
        }
        int bow=base-(p.tucked ? 7:11)*d;
        b.line(x-8*d,y,base-length*d,y+1);
        b.rect(bow-2,y+7,5,1);
        b.rect(bow-1,y+8,3,1);
        b.pixel(base-length*d,y+6);
        b.pixel(bow,y+9);
    }
    if (!glasses) x+=d;
    for (int k=-1; k<=1; k+=2) {
        int u=x+3*k;
        if (glasses) {
            b.box(u-2,y-2,5,5);
            b.pixel(x,y-1);
            if (p.blink) b.rect(u-1,y,3,1);
            else b.pixel(u+p.gaze,y);
        } else if (p.blink) {
            b.rect(u-2,y+1,4,1);
        } else if (tired) {
            b.rect(u-2,y,4,1);
            b.pixel(u+p.gaze,y+1);
            b.pixel(u+p.gaze-1,y+1);
        } else {
            b.rect(u+(p.gaze<0 ? -1 : 0),y-int(boss),2,2);
            if (a.role==Role::Dali) {
                b.rect(u-1,y-2,3,1);
                b.pixel(u-k,y-1);
            }
        }
    }
    if (boss) {
        b.rect(x-3,y+2,7,1);
        b.rect(x-4,y+3,9,1);
        b.pixel(x-4,y+4); b.pixel(x+4,y+4);
        if (p.lips==Gasp) b.rect(x-1,y+4,3,1);
    } else if (p.lips==Gasp) {
        b.rect(x-1,y+2,3,3);
        b.pixel(x,y+3,false);
    } else {
        b.rect(x-1,y+3,3,1);
        b.pixel(x+2*d,y+(p.lips==Grin ? 2 : 4));
    }
    int h=p.crown();
    x=p.head;
    b.rect(x-7,h+3,15,2);
    b.rect(x-6,h+2,13,1);
    b.rect(x-5,h+1,11,1);
    b.rect(x-3,h,7,1);
    b.rect(x-7+d,h+5,15,1);
    b.rect(x+7*d-(d<0),h+4,2,1);
    if (tired || night) {
        b.rect(x-3*d-1,h+1,3,1,false);
        b.pixel(x-5*d,h+2,false);
        b.line(x+d,h+1,x+3*d,h+4,false);
    } else {
        b.rect(x-5,h+2,11,3,false);
        b.rect(x-3,h+1,7,1,false);
        b.line(x,h+1,x+2*d,h+4);
        if (boss) b.line(x-3*d,h+2,x-d,h+4);
        if (glasses) b.rect(x-6,h+3,13,1);
    }
    if (night) {
        b.box(x+2*d-2,h,5,5);
        b.pixel(x+2*d,h+2);
    }
}

void arm(Ink b, int sx, int sy, Point wrist, int side) {
    int ex=(sx+wrist.x)/2+2*side, ey=(sy+wrist.y)/2+1;
    for (int k=-1; k<=1; ++k) {
        b.line(sx+k,sy,ex+k,ey);
        b.line(sx,sy+k,ex,ey+k);
        b.line(ex+k,ey,wrist.x+k,wrist.y);
        b.line(ex,ey+k,wrist.x,wrist.y+k);
    }
    b.line(sx,sy,ex,ey,false);
    b.line(ex,ey,wrist.x,wrist.y,false);
    b.rect(sx-1,sy,3,1);
    b.box(wrist.x-2,wrist.y-1,5,4);
    b.pixel(wrist.x+side,wrist.y+1);
}

void worker(Ink b, const Actor &a, const Pose &p) {
    const int x=p.x, y=p.feet, cx=p.tucked ? x : (x+p.head)/2;
    int shoulder=p.eye+5;
    for (int k=-1; k<=1; k+=2) {
        int ankle=x+k*(4+p.stride)+(k<0 ? p.bootL : p.bootR);
        int lift=k*p.swing>0 ? distance(p.swing) : k*p.stride<0 ? 2 : 0;
        int heel=y-lift;
        b.rect(ankle-2,heel-3,5,4);
        b.rect(ankle+p.dir*3,heel-1,1,2);
        b.rect(ankle-1,heel-2,3,1,false);
        if (p.stride || p.bootL || p.bootR) b.line(cx+2*k,shoulder+3,ankle,heel-3);
    }
    b.rect(cx-5,shoulder,11,y-shoulder-2);
    if (a.role==Role::Dali) {
        b.rect(cx-2,shoulder,5,3,false);
        b.rect(cx-2,y-6,5,1,false);
        b.pixel(cx-4,shoulder+1,false);
        b.pixel(cx+4,shoulder+1,false);
    } else if (a.role==Role::Laojiao) {
        b.rect(cx-1,shoulder,3,y-shoulder-3,false);
        b.rect(cx-4,shoulder+3,9,2,false);
        b.rect(cx-1,y-5,3,1);
    } else {
        b.rect(cx-4,shoulder+1,9,y-shoulder-5,false);
        b.rect(cx,shoulder,1,y-shoulder-2);
        b.rect(cx+2,shoulder+2,2,2);
    }
    if (a.look & Night) b.rect(cx-4,y-5,9,1,false);
    arm(b,cx-5,shoulder+1,p.left,-1);
    arm(b,cx+5,shoulder+1,p.right,1);
    portrait(b,a,p);
}

void shift(Pose &p, int horizontal, int vertical) {
    p.head+=horizontal;
    p.eye+=vertical;
    p.left.y+=vertical/2;
    p.right.y+=vertical/2;
}

int motionTime(const Snapshot &s, const Actor &a) {
    if (a.duration || a.frame || a.move==Move::Nap || (a.look & Paused)) return int(a.frame);
    return int(s.tick%3600);
}

void soloPose(Pose &p, const Actor &a, int f) {
    const int x=p.x, y=p.feet, d=p.dir;
    const int age=a.duration ? clamp((f*100)/a.duration,0,100) : f%100;
    int reach=50-distance(age-50);
    switch (a.move) {
    case Move::Blink:
        p.blink=age>=18 && age<=72;
        break;
    case Move::Walk:
        p.stride=2-pulse(f%32,16,16,4);
        shift(p,d,1-distance(p.stride)/2);
        p.left.x+=2*p.stride; p.right.x-=2*p.stride;
        p.left.y-=2+p.stride; p.right.y-=2-p.stride;
        break;
    case Move::Turn:
        p.gaze=age<50 ? -d : d;
        p.head+=p.gaze;
        p.blink=age>=37 && age<58;
        break;
    case Move::Hop:
    case Move::Cheer: {
        int hop=arc(age-18,62,5);
        if (!(a.look & Airborne)) {
            p.feet-=hop;
            shift(p,0,-hop+pulse(age,14,12,2)+pulse(age,84,11,2));
        }
        p.left.y-=hop*2; p.right.y-=hop*2;
        p.lips=Grin;
        break;
    }
    case Move::Grab:
        shift(p,d,mix(0,2,age,34));
        p.left={x-10,y-6-mix(0,5,age,47)};
        p.right={x+10,p.left.y};
        p.lips=Gasp;
        break;
    case Move::Drop:
        shift(p,0,pulse(age,42,24,3));
        p.blink=distance(age-42)<12;
        p.left.y-=pulse(age,10,40,5);
        p.right.y=p.left.y;
        break;
    case Move::Pat:
        shift(p,0,pulse(age,24,30,3));
        p.cap=age<25;
        p.blink=age<40;
        p.lips=Gasp;
        p.left.x-=2; p.right.x+=2;
        break;
    case Move::Yawn:
        p.blink=age>22 && age<72;
        p.lips=p.blink ? Gasp : Grin;
        shift(p,-mix(0,2,reach,30),-mix(0,1,reach,30));
        p.hand(-d)={x-d*mix(8,5,reach,28),y-mix(6,11,reach,28)};
        break;
    case Move::Watch:
        p.gaze=(age/16)%2 ? -d : d;
        shift(p,d*mix(0,2,reach,20),1);
        p.hand(-d)={x-d*7,y-mix(6,17,reach,20)};
        break;
    case Move::Nap: {
        int depth=clamp(f,0,60);
        shift(p,mix(0,2*d,depth,60),mix(0,4,depth,60));
        p.blink=depth>=28;
        p.cap=int(p.blink);
        if (depth>=35) p.lips=Gasp;
        break;
    }
    case Move::Wake:
        shift(p,-d,-pulse(f,7,8,2)+pulse(f,17,6,2));
        p.blink=f>=14 && f<=19;
        p.cap=-pulse(f,10,8,2);
        p.lips=Gasp;
        break;
    case Move::Type:
        p.left={x-5,y-6-2*((f/6)&1)};
        p.right={x+5,y-8+2*((f/6)&1)};
        shift(p,d,(f/9)&1);
        break;
    case Move::Cinema:
        p.hand(-d)={x-6*d,y-6};
        p.hand(d)={x+7*d,y-6-pulse(f,86,23,6)};
        p.lips=f>=104 && f<134 ? Gasp : Grin;
        break;
    case Move::Coffee:
    case Move::Cell:
    case Move::Heat:
        p.hand(d)={x+11*d,y-mix(6,9,reach,29)};
        shift(p,a.move==Move::Heat ? -d : d,1);
        break;
    case Move::Forge:
        p.hand(d)={x+13*d,y-15+pulse(f,105,8,5)};
        shift(p,d,pulse(f,108,9,2));
        break;
    case Move::Gum:
        p.lips=Gasp;
        p.blink=f>134 && f<143;
        shift(p,-d*pulse(f,131,30,2),0);
        break;
    case Move::Lift:
        shift(p,d,pulse(age,19,20,2));
        p.left={x-9,y-6-mix(0,5,age-19,62)}; p.right={x+9,p.left.y};
        break;
    case Move::Hold:
        p.left={x-9,y-8}; p.right={x+9,y-8};
        break;
    case Move::Plane:
    case Move::Throw:
    case Move::Catch:
    case Move::Firefly:
        p.hand(d)={x+d*11,y-mix(6,14,reach,27)};
        shift(p,d,0);
        break;
    default:
        shift(p,0,(f+a.id*23)%109<28);
        break;
    }
    if (a.duration>32 && a.move>=Move::Type && a.move<=Move::Firefly) {
        int enter=clamp(f,0,12)-clamp(f-a.duration+13,0,12);
        p.head=mix(x,p.head,enter,12);
        p.eye=mix(y-16,p.eye,enter,12);
        for (int k=-1; k<=1; k+=2) {
            Point &w=p.hand(k);
            w={mix(x+8*k,w.x,enter,12),mix(y-6,w.y,enter,12)};
        }
    }
}

struct Seat { int takeoff, sit, leave, land; };
Seat seat(Scene scene) {
    if (scene==Scene::Ride) return {14,40,116,149};
    if (scene==Scene::Evict) return {59,83,119,171};
    return {132,162,252,283};
}
bool rider(const Snapshot &s, const Actor &a) {
    if (s.prop!=Prop::Crate) return false;
    return (a.role==Role::Aliu && passenger(s.scene)) ||
           (a.role==Role::Dali && s.scene==Scene::Cart);
}

void sit(Pose &p, const Snapshot &s) {
    Seat q=seat(s.scene);
    int f=s.frame;
    if (f<q.takeoff || f>q.land) {
        shift(p,0,pulse(f,q.takeoff-6,6,2)+pulse(f,q.land+4,5,2));
        return;
    }
    int t=f<q.sit ? f-q.takeoff : q.land-f;
    int n=f<q.sit ? q.sit-q.takeoff : q.land-q.leave;
    int jump=arc(t,n,4);
    int seatY=s.y-8;
    int seatX=s.scene==Scene::Cart ? s.x-3 : s.x;
    p.head=p.x=mix(p.x,seatX,t,n);
    p.eye=clamp(mix(p.eye,seatY-8,t,n)-jump,9,20);
    p.feet=clamp(mix(p.feet,seatY+5,t,n)-2*jump,p.eye+9,31);
    if (f>=q.sit && f<q.leave) p.stride=1-pulse(f%42,21,21,2);
    p.left={clamp(p.x-9-jump/2,3,124),p.eye+6-jump}; p.right={p.x+9+jump/2,p.left.y};
    p.blink=distance(f-q.sit)<=4;
    p.lips=jump ? Gasp : Grin;
    if (rolling(s.scene)) {
        int lean=mix(0,2,f-162,23)-mix(0,2,f-229,23);
        p.head-=lean;
        p.left.x=p.x-8; p.right.x=p.x+(s.scene==Scene::Cart ? 8 : 7);
        int recline=mix(0,4,f-153,15)-mix(0,4,f-245,16);
        p.left.y-=recline;
        p.right.y-=recline+lean/2;
        p.blink|=lean==2;
    }
}

// Use travelled pixels, so the support boot stays planted even when a
// repeated or skipped snapshot changes the pace of the trolley.
void walk(Pose &p, int from, int to) {
    int n=distance(to-from), d=distance(p.x-from);
    if (!d || d>=n) return;
    int steps=clamp((n+2)/4,2,n), i=d*steps/n;
    int a=(i*n+steps-1)/steps, z=((i+1)*n+steps-1)/steps;
    auto anchor=[&](int beat) {
        return beat<=0 ? from : beat>=steps-1 ? to : mix(from,to,2*beat+1,2*steps);
    };
    int plant=anchor(i)-p.x, moving=mix(anchor(i-1),anchor(i+1),d-a,z-a)-p.x;
    bool left=(from>to)!=bool(i&1);
    p.bootL=left ? moving : plant;
    p.bootR=left ? plant : moving;
    p.swing=(left ? -1 : 1)*arc(d-a,z-a,2);
    p.eye-=int(distance(p.swing)==2);
}

// The driver's inside fist and the end of the rising handle share a pixel.
int handleY(const Snapshot &s) {
    int stow=s.scene==Scene::Cart ? 278 : 269;
    return 25-mix(0,10,s.frame-114,28)+mix(0,10,s.frame-stow,26);
}

void wagonPose(Pose &p, const Snapshot &s, const Actor &a) {
    int f=s.frame;
    bool cart=s.scene==Scene::Cart, stow=s.scene==Scene::Stow;
    bool driver=a.role==(stow ? Role::Laojiao : Role::Aliu);
    bool marshal=!stow && a.role==Role::Laojiao;
    bool turn=driver && a.role==Role::Aliu;
    const bool compact=s.count>=5;
    int start=s.count==6 ? 28 : s.count==5 ? 31 : s.count>3 ? 44 : 61;
    int end=compact ? 25 : 34;
    int axle=s.prop==Prop::Crate ? s.x : f<150 ? start : end;
    int span=compact ? 16 : 23;
    int offset=driver ? span : a.role==Role::Dali ? -span : 0;
    int mark=marshal ? (s.count==6 ? 61 : s.count==5 ? 66 : s.count>3 ? 87 : 110) : axle+offset;
    int enter=turn ? 26 : 4, arrive=marshal ? 34 : 57;
    int leave=marshal && s.count<=3 ? 243 : 351;
    int x=f<leave ? mix(a.x,mark,f-enter,arrive-enter) : mix(mark,a.x,f-leave,turn ? 19 : 49);
    p.head=p.x=x;
    p.left.x=x-8; p.right.x=x+8;
    if (f<arrive) walk(p,a.x,mark);
    else if (f>=leave) walk(p,mark,a.x);
    else if (!marshal && !rider(s,a)) walk(p,start+offset,end+offset);
    if (turn && f>=15 && f<385) p.dir=p.gaze=-1;
    if (marshal) {
        int wave=pulse(f,cart ? 178 : 186,23,9)+pulse(f,cart ? 204 : 231,22,10);
        p.left={x-7-2*(wave>3),p.feet-6-wave};
        p.right.x=x+4;
        p.lips=wave ? Gasp : Grin;
        p.gaze=-1;
        return;
    }
    if (rider(s,a) && (stow || (f>=120 && f<=295))) {
        sit(p,s);
        return;
    }
    if (s.prop!=Prop::Crate) return;
    int grip=clamp(f-42,0,18)-clamp(f-346,0,18);
    if (cart && !driver) {
        if (f<120) grip=clamp(119-f,0,9)*grip/9;
        else grip=clamp(f-295,0,9)*grip/9;
    }
    int side=driver ? -1 : 1;
    int effort=pulse(f,74,15,2)+pulse(f,317,15,2)+pulse(f,202,43,1);
    shift(p,side*mix(0,1+(!driver && !stow && effort>0),grip,18),mix(0,s.y>27 ? 2 : 1,grip,18));
    int edge=driver ? axle+cartSide(s)-1-int(handleY(s)<20) : axle-cartSide(s);
    int y=driver ? clamp(handleY(s),0,s.y-4) : s.y-4;
    p.hand(side)={mix(x+side*8,edge,grip,18),mix(p.feet-6,y,grip,18)};
    p.hand(-side).x=x-side*6;
    p.hand(-side).y-=effort;
    if (effort) p.lips=Gasp;
}

int lastParent(const Snapshot &s) {
    for (int i=0; i<s.count; ++i) if (s.actors[i].id==s.focus) return i;
    for (int i=0; i<s.count; ++i) if (s.actors[i].role==Role::Dali) return i;
    return 0;
}

int boardHeight(const Snapshot &s) {
    int t=s.scene==Scene::Caught ? s.frame-25 : s.scene==Scene::Resume ? s.frame-2 : 40;
    return 7-pulse(t,8,5,6)+pulse(t,15,3,1);
}
int boardY(const Snapshot &s) {
    int f=s.scene==Scene::Fold ? 31-s.frame : s.scene==Scene::Close ? 25-s.frame : s.frame;
    int lift=s.scene==Scene::Open || s.scene==Scene::Fold || s.scene==Scene::Close
        ? mix(12,0,f,14) : 0;
    return s.y-7+lift;
}

int eggX(const Snapshot &s);

void scenePose(Pose &p, const Snapshot &s, const Actor &a) {
    int f=s.frame, x=p.x, y=p.feet;
    bool dali=a.role==Role::Dali, aliu=a.role==Role::Aliu;
    if (cards(s.scene)) {
        bool caught=s.scene==Scene::Caught;
        int tension=caught ? pulse(f,10,17,2) : 0;
        shift(p,-p.dir*tension,tension);
        if (tension) p.lips=Gasp;
        if (s.scene==Scene::Peek) { shift(p,p.dir*2,0); p.gaze=-p.dir; }
        if (aliu) {
            int top=boardY(s)-boardHeight(s)/2;
            p.left={x-8,clamp(top+1,17,24)};
            p.right={x+8,p.left.y};
            if (s.scene==Scene::Deal) {
                p.right.y-=pulse(f,49,10,3);
                p.right.x-=pulse(f,56,11,6);
            }
            shift(p,0,caught ? pulse(f,34,9,2) : int(f%97<22));
        } else {
            p.hand(p.dir)={x+p.dir*(10+tension),y-8-tension};
            p.hand(-p.dir).y-=tension;
        }
    } else if (s.scene==Scene::Hatch) {
        int lag=dali ? 6 : aliu ? 12 : 0;
        if (f>lag && f<373+lag) {
            int d=s.actors[lastParent(s)].role==Role::Laojiao ? -1 : 1;
            int target=eggX(s)+d*mix(0,31,f-334,40);
            p.gaze=target>p.x+4 ? 1 : target<p.x-4 ? -1 : 0;
            if (aliu) p.dir=p.gaze<0 ? -1 : 1;
        }
        int hit=dali ? 98 : aliu ? 150 : 37;
        bool chosen=f>156 && a.id==s.actors[lastParent(s)].id;
        int tap=pulse(f,hit+3,6,2)+(chosen ? pulse(f,201,6,2) : 0);
        if (dali && chosen) tap+=pulse(f,285,5,2)+pulse(f,316,5,2);
        int duck=mix(0,2,f-lag,24)+mix(0,1,f-208-lag,26)-mix(0,3,f-336-lag,42);
        shift(p,0,duck+tap);
        p.cap=tap>1;
        p.blink|=tap>0;
        p.lips=tap ? Gasp : f>=247 && f<372 ? Grin : p.lips;
        if (aliu && chosen && f>=282 && f<325) { p.blink=true; p.lips=Gasp; }
        if (f>336+lag && f<376+lag) p.hand(p.dir).y-=5+(((f-lag)/5)&1);
    } else if (rider(s,a)) {
        sit(p,s);
    } else if (s.scene==Scene::Hammer) {
        int t=pulse(f,55,9,3)+pulse(f,94,9,3)+pulse(f,137,9,3);
        shift(p,dali ? 1 : -t,t/2);
        if (!dali && t) { p.blink=true; p.lips=Gasp; }
        if (dali) p.right={x+13,y-16+t*2};
    } else if (s.scene==Scene::Fan) {
        if (!dali && !aliu && f>=119 && f<210) {
            shift(p,2*((f/6)%2),1);
            p.left.y=p.right.y=y-13;
            p.lips=Gasp;
        }
        if (dali) { p.left.y=p.right.y=y-8; }
    } else if (s.prop==Prop::Crate) {
        int side=x<s.x ? 1 : -1;
        bool small=s.scene==Scene::Parcel;
        int edge=s.x-side*loadSide(s);
        int t=s.scene==Scene::Reach ? f-(dali ? 0 : 21) : s.scene==Scene::Release ? 69-f : 69;
        int reach=clamp(t-42,0,27);
        if (small && dali && distance(s.x-x)<16) {
            shift(p,clamp(s.x-x,-3,3),1);
            p.left={s.x-6,s.y-4}; p.right={s.x+6,s.y-4};
            return;
        }
        if (!aliu && distance(edge-x)<=19 && (dali || !small)) {
            shift(p,side*mix(0,2,reach,27),mix(0,2,reach,27)-(30-s.y)/3);
            p.hand(side)={mix(x+side*8,edge,reach,27),mix(y-6,s.y-4,reach,27)};
        }
        if (s.scene==Scene::Evict && dali) p.right.y-=pulse(f,128,17,10);
    }
}

bool closeQuarters(const Snapshot &s, const Actor &a, int direction) {
    if (a.role==Role::Xiaoman && s.count>=5) return true;
    for (int i=0; i<s.count; ++i) {
        const Actor &other=s.actors[i];
        if (other.role!=Role::Bunny && other.role!=Role::Seal) continue;
        int ahead=(int(other.x)-a.x)*direction;
        // Each friend can use eight columns either side of its centre.
        // Both the braid and a swinging arm can trail behind the shoulder.
        // Handheld props fly ahead of it.
        if ((a.role==Role::Xiaoman || a.move==Move::Walk) && distance(ahead)<=24) return true;
        if (ahead>0 && ((a.move>=Move::Type && a.move<=Move::Heat && ahead<=30) ||
                        ((a.move==Move::Throw || a.move==Move::Catch) && ahead<=22) ||
                        (a.move==Move::Plane && ahead<=37) ||
                        (a.move==Move::Gum && ahead<=27))) return true;
    }
    return false;
}

Pose pose(const Snapshot &s, const Actor &a) {
    int x=a.x, y=a.y, d=(a.look & Left) ? -1 : 1;
    // USB carries unsigned column numbers. Finish the last half-step off-panel.
    if (s.scene==Scene::Errand && a.role==Role::Dali && a.move==Move::Walk && x<19)
        x-=mix(15,0,x,19);
    int f=motionTime(s,a);
    Pose p{x,y,x,y-16,d,d,0,0,(f+a.id*41)%159<5,
           a.role==Role::Aliu || a.role==Role::Xiaoman ? Grin : Frown,{x-8,y-6},{x+8,y-6},0,0,0,
           closeQuarters(s,a,d)};
    if (!trio(a.role) || s.scene==Scene::Solo || s.scene==Scene::Errand || s.scene==Scene::Interlude)
        soloPose(p,a,f);
    else if (s.scene==Scene::Nap || s.scene==Scene::Rise) soloPose(p,a,f);
    else if (rolling(s.scene)) wagonPose(p,s,a);
    else scenePose(p,s,a);
    if (s.count>=5 && a.move==Move::Rest && (s.scene==Scene::Solo || !trio(a.role))) {
        ++p.left.x; --p.right.x;
    }
    if (p.tucked) {
        p.head=clamp(p.head,x-1,x+1);
        int reach=a.move==Move::Coffee ? 4 : a.move==Move::Heat ? 3 :
                  a.move==Move::Firefly || a.move==Move::Cell ? 6 : 7;
        for (int side=-1; side<=1; side+=2) {
            Point &w=p.hand(side);
            int extent=side==d ? reach : 7;
            w.x=clamp(w.x,x-extent,x+extent);
        }
        if (a.move==Move::Plane) {
            int lean=clamp(f-12,0,15)-clamp(f-209,0,15);
            p.head=x-d*mix(0,3,lean,15);
            p.hand(d).x=x+d*mix(7,9,lean,15);
            if (f>=123 && f<174) p.gaze=-d;
        }
    }
    return p;
}

void sleeping(Ink b, int x, int y, int f) {
    int t=f%54;
    y=clamp(y-t/13,1,27);
    b.rect(x-2,y,5,1);
    b.line(x+2,y,x-2,y+4);
    b.rect(x-2,y+4,5,1);
}
#include "Friends.inc"

void plane(Ink b, int x, int y, int d) {
    b.line(x-5*d,y-3,x+5*d,y);
    b.line(x-5*d,y+2,x+5*d,y);
    b.line(x-5*d,y-3,x-2*d,y);
    b.line(x-5*d,y+2,x-2*d,y);
    b.line(x-d,y,x+3*d,y);
    b.line(x-6*d,y-1,x-8*d,y-1);
}
void strike(Ink b, Point palm, int x, int y, int t) {
    int u=mix(palm.x,x,t,6), v=mix(palm.y-7,y-2,t,6);
    b.line(palm.x,palm.y,u,v);
    b.line(palm.x+1,palm.y,u+1,v);
    b.box(u-3,v-1,7,4);
    b.rect(u-1,v,3,2);
    if (t>=5) b.spark(x+5,y-2,1);
}
void individual(Ink b, const Actor &a, const Pose &p, int f, bool linked) {
    int x=p.x, y=p.feet, d=p.dir, e=p.eye;
    Point hand=d==1 ? p.right : p.left;
    int u=hand.x, v=hand.y;
    bool extra=a.look & Encore;
    if (a.duration>32 && a.move>=Move::Type && a.move<=Move::Firefly) {
        if (f<4 || f>=a.duration-4) return;
        y+=mix(8,0,f-4,8)+mix(0,8,f-a.duration+12,8);
    }
    switch (a.move) {
    case Move::Watch:
        if (p.blink || (d>0 ? p.left.y : p.right.y)>p.eye+1) break;
        b.box(p.head-6*d-2,p.eye-4,6,3);
        break;
    case Move::Yawn:
        if (p.lips==Gasp) b.box(p.head-3*d-2,p.eye+3,5,4);
        break;
    case Move::Nap:
        if (f>=35) sleeping(b,x+5*d,e-14,clamp(f-43,0,17)*3);
        break;
    case Move::Wake:
    case Move::Pat:
    case Move::Cheer:
        if (f%50<26) b.spark(p.tucked ? x+d*6:p.head+d*9,e-5,d);
        break;
    case Move::Type:
        b.box(x-(p.tucked ? 9:10),y-5,p.tucked ? 19:21,5);
        for (int i=-4; i<=4; ++i) b.pixel(x+2*i,y-3);
        b.rect(x-5,y-2,10,1);
        if (extra && f>103 && f<165) {
            int t=clamp(f-104,0,48);
            b.box(x+d*mix(p.tucked ? 8:12,0,t,18)-1,clamp(y-5-arc(t,48,22),1,30),3,3);
        }
        break;
    case Move::Cinema: {
        int tub=x-(p.tucked ? 5:6)*d;
        b.box(tub-4,y-8,9,8);
        for (int k=-2; k<=2; k+=2) b.rect(tub+k,y-6,1,5);
        b.rect(tub-3,y-9,7,1); b.pixel(tub+1,y-10); b.pixel(tub-2,y-10);
        if (f>=86 && f<=118) {
            int t=f-86;
            int j=clamp(mix(y-12,e+3,t,32)-arc(t,32,15),0,30);
            b.rect(x+d*mix(p.tucked ? 8:10,2,t,32),j,2,2);
        }
        break;
    }
    case Move::Coffee:
        b.box(u+3*d-2,v-4,5,4);
        b.box(u-3,v-5,7,6);
        b.rect(u-2,v-4,5,1);
        for (int i=0; i<3; ++i) b.pixel(u+d*((f/5+i)&1),v-7-i);
        break;
    case Move::Cell:
        b.box(u-3,v-6,7,8);
        b.rect(u-1,v-7,3,1);
        b.rect(u-1,v-1-(f/15)%4,3,1+(f/15)%4);
        if (extra && f>99 && f<156) b.spark(p.tucked ? u:u+3*d,v-7,d);
        break;
    case Move::Heat:
        for (int k=-2; k<=2; ++k) {
            int w=u+d*(2+3*k+((f/6)&1));
            if (p.tucked) w=x+d*(2+3*k);
            int h=v-9+distance(k);
            b.line(u,v,w,h);
            b.rect(w-1,h,3,1);
        }
        b.rect(u+d-2,v-11,3+f%3,1);
        break;
    case Move::Forge:
        b.box(x+14*d-4,y-4,9,5);
        strike(b,hand,x+14*d,y-4,pulse(f,105,9,6));
        if (!linked && f>105 && f<160)
            b.star(x+13*d,y-7-arc(f-105,55,extra ? 20 : 14));
        break;
    case Move::Gum:
        if (!linked && f<137) {
            int r=mix(0,p.tucked ? (extra ? 4 : 3) : (extra ? 7 : 5),f-39,87);
            if (r) b.bubble(p.head+(r+4)*d,e+3,r);
        } else if (f<150 && f>=137) b.spark(x+d*(p.tucked ? 8 : 10),e+3,d);
        break;
    case Move::Plane:
        if (!linked && f>36 && f<209) {
            int flight=pulse(f,148,61,9);
            int face=f>156 ? -d : d;
            if (p.tucked) {
                // Bank over the cap and return to the hand without cutting
                // through the next seat. Keep the folded wing and nose intact.
                int lift=clamp(f-83,0,38)-clamp(f-170,0,38);
                face=f>148 ? d : -d;
                int cx=u+d*((face!=d)-pulse(f,148,26,12)), cy=mix(v-3,2,lift,38);
                b.line(cx-2*face,cy-2,cx+3*face,cy);
                b.line(cx-2*face,cy+2,cx+3*face,cy);
                b.line(cx-2*face,cy-2,cx,cy);
                b.line(cx-2*face,cy+2,cx,cy);
                b.line(cx,cy,cx+2*face,cy);
            } else plane(b,u+d*flight,v-3-flight,face);
        }
        break;
    case Move::Firefly:
        b.box(u-3,v-5,7,7); b.rect(u-2,v-6,5,1);
        b.star(u,v-2,1);
        if (f>105 && f<210) {
            int spread=p.tucked ? 6:11;
            b.star(x+spread*d,4+(f/13)%3);
            if (extra) b.star(x-spread*d,7-(f/11)%4,1);
        }
        break;
    default: break;
    }
}

void card(Ink b, int x, int y, bool heart) {
    b.box(x-3,y-4,7,9);
    if (heart) {
        b.pixel(x-1,y-1); b.pixel(x+1,y-1);
        b.rect(x-1,y,3,1); b.pixel(x,y+1);
    } else {
        b.pixel(x,y-2); b.rect(x-1,y-1,3,2); b.pixel(x,y+1);
    }
}

// The wrists and both faces of the board share one projected edge.
void table(Ink b, const Snapshot &s, const Pose *poses) {
    int x=s.x, y=boardY(s), h=boardHeight(s), top=y-h/2, f=s.frame;
    for (int d=-1; d<=1; d+=2) {
        int u=x+13*d;
        b.line(u-4,y,u+4,y+7); b.line(u+4,y,u-4,y+7);
        b.rect(u-5,y+7,3,1); b.rect(u+3,y+7,3,1);
    }
    bool plans=s.scene==Scene::Caught ? f>=33 : s.scene==Scene::Resume ? f<10 : s.prop==Prop::Plans;
    b.rect(x-21,top,43,h);
    if (h<5) {
        for (int sign=-1; sign<=1; sign+=2) b.box(x+8*sign-2,top,5,4);
        return;
    }
    if (plans) {
        b.rect(x-20,top+1,41,h-2,false);
        b.line(x-4,y,x,y-2); b.line(x,y-2,x+4,y);
        b.rect(x-3,y,1,3); b.rect(x+3,y,1,3); b.rect(x-3,y+2,7,1);
        for (int j=0; j<3; ++j) {
            b.rect(x-13,y-2+2*j,6+j,1);
            b.rect(x+8,y-2+2*j,5+j,1);
        }
    } else if (s.scene!=Scene::Hammer && s.scene!=Scene::Fan) {
        b.rect(x-4,y-2,4,5,false);
        b.rect(x+1,y-2,4,5,false);
        b.pixel(x-2,y); b.pixel(x+2,y);
        b.rect(x-17,y,4,1,false); b.rect(x+14,y,4,1,false);
    } else {
        b.rect(x-20,y-2,41,2,false);
    }
    if (!cards(s.scene)) return;
    for (int i=0; i<s.count; ++i) {
        const Pose &p=poses[i];
        Role role=s.actors[i].role;
        if (role==Role::Aliu && top<=23) {
            for (int k=0; k<2; ++k) {
                Point w=k ? p.left : p.right;
                b.box(w.x-2,w.y-1,5,4);
                b.pixel(w.x,w.y+1);
            }
            if (s.scene==Scene::Deal && f>=38 && f<=62) {
                int u=mix(p.right.x,x+2,f-49,10), v=mix(p.right.y+1,y,f-49,10);
                b.box(u-3,v-2,6,5); b.rect(u-1,v,2,1);
            }
        }
        if (role==Role::Laojiao && y<=26) {
            if (!plans || (s.scene==Scene::Caught && f<129)) {
                card(b,p.x+8,p.right.y-4,false);
                card(b,p.x+12,p.right.y-3,true);
                b.box(p.x+7,p.right.y,5,3);
            }
            if ((s.flags & Bonus) && plans && (s.scene!=Scene::Caught || f>=122))
                card(b,p.head+7,p.eye-4,true);
        }
        if (s.scene==Scene::Caught && f<22) {
            if (role==Role::Dali) b.spark(p.head+10,p.eye-5,1);
            if (role==Role::Laojiao) {
                b.line(p.head+9,p.eye-6,p.head+11,p.eye-8);
                b.pixel(p.head+11,p.eye-5);
            }
        }
    }
}

void tools(Ink b, const Snapshot &s, const Pose *poses) {
    int f=s.frame, x=s.x, y=s.y-10;
    const Actor *dali=find(s,Role::Dali);
    if (s.scene==Scene::Hammer && dali) {
        int height=4-int(f>=55)-int(f>=94)-int(f>=137);
        int u=x-15;
        b.rect(u,y-height,1,height);
        b.rect(u-1,y-height,3,1);
        int hit=pulse(f,55,11,6)+pulse(f,94,11,6)+pulse(f,137,11,6);
        strike(b,poses[dali-s.actors].right,u,y-height,hit);
    } else if (s.scene==Scene::Fan) {
        int u=x-14+mix(0,5,f-68,30)-mix(0,5,f-205,28);
        int v=y-6;
        b.rect(u-1,v,3,7); b.rect(u-4,y-1,9,1);
        b.bubble(u,v,5);
        int k=(clamp(f,39,207)/4)&1;
        for (int sign=-1; sign<=1; sign+=2) {
            b.line(u,v,u+3*sign,v+k*3*sign);
            b.line(u,v,u-k*3*sign,v+3*sign);
        }
        if (f>=39 && f<200)
            for (int j=0; j<3; ++j) b.rect(x+9+(f/3+2*j)%4,v-2+2*j,4,1);
        if (const Actor *boss=find(s,Role::Laojiao)) {
            const Pose &p=poses[boss-s.actors];
            int fly=clamp(f-101,0,22)-clamp(f-196,0,22);
            int sheetX=mix(x+12,p.head,fly,22), sheetY=mix(y-1,p.eye,fly,22);
            b.box(sheetX-6,sheetY-3,13,8);
            b.rect(sheetX-4,sheetY-1,8,1);
            b.rect(sheetX-4,sheetY+1,5,1);
        }
    }
}

void trolley(Ink b, const Snapshot &s) {
    int f=s.frame, depart=s.scene==Scene::Cart ? 318 : 316;
    int x=f<112 ? mix(-16,s.x,f-77,35) : mix(s.x,-16,f-depart,22);
    if (x<=-16) return;
    int radius=cartSide(s)+1;
    b.rect(x-radius,25,2*radius+1,1);
    int top=handleY(s);
    if (top<25) {
        b.rect(x+radius,top,1,26-top);
        b.rect(x+radius-3,top,4,1);
    }
    // The tyre touches row 30. Rotate spokes by distance, including roll-in.
    const int spoke[]={1,1,0,-1,-1,-1,0,1};
    int angle=(x+16)%8;
    for (int side=-1; side<=1; side+=2) {
        int hub=x+(s.count>=5 ? 5 : 8)*side;
        b.rect(hub-2,27,5,3);
        b.rect(hub-1,26,3,5);
        b.rect(hub-1,27,3,3,false);
        int u=spoke[angle], v=spoke[(angle+6)%8];
        b.line(hub-u,28-v,hub+u,28+v);
    }
}

void crate(Ink b, const Snapshot &s, const Pose *poses) {
    int x=s.x, y=s.y, w=2*loadSide(s);
    int u=x-w/2;
    b.box(u,y-8,w,9);
    b.rect(u,y-7,w,1);
    for (int k=-1; k<=1; k+=2) {
        int v=x+k*(w/2-3);
        b.rect(v,y-7,1,7);
        if (w>20) b.line(v,y-1,x+(rolling(s.scene) ? 4 : 7)*k,y-6);
    }
    b.rect(x-1,y-6,3,6);
    b.rect(x-2,y-4,5,1);
    for (int i=0; i<s.count; ++i) {
        const Pose &p=poses[i];
        if (rider(s,s.actors[i]) && (!rolling(s.scene) || (s.frame>=120 && s.frame<=295))) {
            Seat q=seat(s.scene);
            if (s.frame>=q.sit-10 && s.frame<=q.leave+10) {
                worker(b,s.actors[i],p);
                if (distance(s.frame-q.sit)<6) {
                    int d=s.scene==Scene::Cart ? -1 : 1;
                    b.spark(x+11*d,y-10,d);
                }
            }
        } else if ((s.scene!=Scene::Solo && trio(s.actors[i].role)) || (s.owners & (1u<<i))) {
            if (s.scene==Scene::Parcel && s.actors[i].role==Role::Dali) {
                b.box(p.left.x-2,p.left.y-1,5,4);
                b.box(p.right.x-2,p.right.y-1,5,4);
                continue;
            }
            Point h=p.x<x ? p.right : p.left;
            if (distance(h.x-x)>=w/2-(rolling(s.scene) ? 2 : 1) && distance(h.x-x)<=w/2+1) {
                b.box(h.x-2,h.y-1,5,4); b.pixel(h.x,h.y);
            }
        }
    }
}

int eggX(const Snapshot &s) {
    const Actor *red=find(s,Role::Laojiao), *yellow=find(s,Role::Dali), *blue=find(s,Role::Aliu);
    int f=s.frame, last=s.actors[lastParent(s)].x;
    int r=red ? red->x : last, y=yellow ? yellow->x : last, a=blue ? blue->x : last;
    if (f<=44) return mix(r-18,r,f-10,27);
    if (f<=105) return mix(r,y,f-44,54);
    if (f<=156) return mix(y,a,f-105,45);
    return mix(a,last,f-156,42);
}

void egg(Ink b, int x, int y, bool cracked) {
    b.rect(x-1,y-5,3,6);
    b.rect(x-2,y-4,5,4);
    b.rect(x-3,y-3,7,2);
    b.rect(x-1,y-4,3,4,false);
    b.rect(x-2,y-3,5,2,false);
    b.pixel(x-1,y-2); b.pixel(x+1,y-3);
    if (cracked) { b.pixel(x-2,y-3); b.pixel(x,y-3); b.pixel(x+2,y-2); }
}

void chick(Ink b, int x, int y, const Actor &a, const Pose &p, int f) {
    int wing=(f/4)&1;
    bool flying=f>334, nap=!flying && a.role==Role::Aliu && f>=279 && f<324;
    if (a.role==Role::Laojiao && !flying) {
        if (f>=280) card(b,x-8,y-3,false);
        if (f>=267) card(b,mix(x+6,x-12,f-278,23),mix(p.eye-3,y-2,f-278,23),true);
    }
    b.rect(x-2,y-6,5,6);
    b.rect(x-3,y-5,7,4);
    b.rect(x-4,y-4,9,2);
    b.rect(x-2,y-5,5,4,false);
    b.pixel(x-1,y-4); b.pixel(x+1,y-4); b.pixel(x,y-3);
    b.pixel(x-3,y-4,false); b.pixel(x+3,y-4,false);
    b.pixel(x,y-7); b.pixel(x+1,y-7);
    for (int k=-1; k<=1; k+=2) {
        b.pixel(x+k,y);
        b.line(x+3*k,y-3,x+6*k,y-(wing ? 6 : 2));
        b.line(x+3*k,y-2,x+5*k,y-(wing ? 3 : 1));
    }
    if (flying || f<260) return;
    if (a.role==Role::Dali) {
        int swing=pulse(f,282,8,5)+pulse(f,313,8,5);
        b.line(x+4,y-3,x+9,y-6+swing*2);
        b.box(x+7,y-7+swing*2,6,3);
        if (swing==5) b.spark(x+12,y+3,1);
    } else if (a.role==Role::Aliu) {
        if (nap) {
            b.bubble(x+6,y-3,2+wing);
            b.bubble(p.head+9,p.eye+2,3+wing);
            sleeping(b,x-9,3,f-279);
        } else if (f>=324 && f<335) b.spark(x+7,y-3,1);
    } else if (a.role==Role::Laojiao) {
        b.rect(x-2,y-2,5,1);
        b.pixel(x-3,y-1); b.pixel(x+3,y-1);
    }
}

void hatch(Ink b, const Snapshot &s, const Pose *poses) {
    int f=s.frame, i=lastParent(s);
    const Actor &a=s.actors[i];
    const Pose &p=poses[i];
    int x=eggX(s), y=p.crown()-1;
    if (f<=243) {
        Role recipient=f<=44 ? Role::Laojiao : f<=105 ? Role::Dali : f<=156 ? Role::Aliu : a.role;
        const Actor *target=f>156 ? &a : find(s,recipient);
        if (target) y=poses[target-s.actors].crown()-1;
        if (f<37) y=mix(5,y,f-11,26);
        else if (f>44 && f<98) y-=arc(f-44,54,3);
        else if (f>105 && f<150) y-=arc(f-105,45,3);
        else if (f>156 && f<198) y-=arc(f-156,42,3);
        else if (f>204) y-=arc(f-204,12,2);
        if (f>219) x+=(f/4)%2 ? 1 : -1;
        if (f>=5) egg(b,x,clamp(y,5,31),f>=220);
        else if (f) b.star(x,3,1);
        if ((f>=37 && f<44) || (f>=98 && f<105) || (f>=150 && f<157) ||
            (f>=198 && f<205)) b.spark(x+5,y-2,1);
    } else if (f<374) {
        int d=a.role==Role::Laojiao ? -1 : 1;
        if (f<263) {
            int t=f-243;
            for (int sign=-1; sign<=1; sign+=2)
                b.star(x+sign*mix(3,13,t,20),y-3-arc(t,20,3),t<13 ? 2 : 1);
        }
        if (f>334) {
            x+=d*mix(0,31,f-334,40);
            y=8-mix(0,11,f-354,20);
        }
        chick(b,x,y,a,p,f);
    }
}

}  // namespace

void render(const Snapshot &s, uint8_t *pixels) {
    memset(pixels,0,BufferSize);
    if ((s.flags & Hidden) || s.count>Capacity) return;
    Ink b{pixels};
    Pose poses[Capacity];
    if (s.prop==Prop::Crate && rolling(s.scene)) trolley(b,s);
    for (int i=0; i<s.count; ++i) {
        const Actor &a=s.actors[i];
        Pose &p=poses[i];
        p=pose(s,a);
        bool linked=(s.owners & (1u<<i))!=0;
        if (a.role==Role::Bunny || a.role==Role::Seal) {
            if (a.id==251 && a.role==Role::Bunny && s.portrait.ready) portraitPose(b,a,s.portrait);
            else friendPose(b,a);
            continue;
        }
        if (s.scene==Scene::Solo && s.prop==Prop::Crate && (linked || distance(p.x-s.x)==loadSide(s)+9)) {
            int side=p.x<s.x ? 1 : -1;
            if (linked) p.hand(side)={s.x-side*loadSide(s)-int(side<0),s.y-4};
            else p.hand(side).x=p.x+side*6;
            p.hand(-side).x=clamp(p.hand(-side).x,3,124);
        }
        bool lantern=s.scene==Scene::Solo && s.prop==Prop::Star && s.focus;
        bool onCap=lantern && a.role==Role::Dali && s.y<9;
        if (linked && onCap) {
            p.blink=a.frame>=37 && a.frame<=41;
            p.lips=a.frame<54 ? Gasp : Grin;
            p.cap=int(p.blink);
        }
        if (linked && !onCap && (a.move==Move::Throw || a.move==Move::Catch) && distance(s.x-p.x)<=16)
            p.hand(s.x>p.x ? 1 : -1)={s.x,s.y+2};
        worker(b,a,p);
        individual(b,a,p,motionTime(s,a),linked);
    }
    switch (s.prop) {
    case Prop::Table:
    case Prop::Plans:
        table(b,s,poses); tools(b,s,poses); break;
    case Prop::Crate: crate(b,s,poses); break;
    case Prop::Egg: if (s.count) hatch(b,s,poses); break;
    case Prop::Star:
        if (s.scene==Scene::Solo && s.focus) {
            int x=s.x, y=s.y;
            int lift=1;
            for (int i=0; i<s.count; ++i) if (s.actors[i].id==s.focus)
                lift=((motionTime(s,s.actors[i])/5)&1) ? 1:2;
            b.box(x-1,y-1,3,4);
            for (int d=-1;d<=1;d+=2) {
                b.pixel(x+2*d,y-1);
                b.line(x+3*d,y-lift,x+3*d,y-1);
            }
        } else b.star(s.x,s.y);
        break;
    case Prop::Bubble: b.bubble(s.x,s.y,4); break;
    case Prop::Plane: plane(b,s.x,s.y,(s.flags & FlightLeft) ? -1 : 1); break;
    default: break;
    }
}
}  // namespace pocket
