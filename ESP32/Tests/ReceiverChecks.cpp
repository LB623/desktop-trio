#include "VirtualBus.h"
#include "Display.h"
#include "Link.h"
#include <cassert>
#include <iostream>
#include <string>
#include <vector>

using namespace pocket;

static std::string hello() {
    char line[40];
    size_t count=heartbeat(line,0x1234abcd,0x3ac7,87,1,12);
    assert(count==39);
    return std::string(line,count);
}

static bool feed(Receiver &rx,const std::string &s,uint32_t t) {
    int count=0;
    for (char c:s) if (rx.receive(c,t)) ++count;
    assert(count<=1);
    return count==1;
}

// Change a field while retaining a correct checksum to exercise the
// protocol's semantic checks independently from USB transmission errors.
static std::string edit(std::string s,int offset,int value) {
    char digits[]="0123456789ABCDEF";
    s[2+2*offset]=digits[value>>4];
    s[3+2*offset]=digits[value&15];
    uint16_t sum=crcStep(0xffff,'S');
    for (size_t i=2; i<s.size()-5; i+=2)
        sum=crcStep(sum,std::stoi(s.substr(i,2),nullptr,16));
    for (int i=0; i<4; ++i) s[s.size()-5+i]=digits[(sum>>(12-i*4))&15];
    return s;
}

static void checkSeats(const std::string &line) {
    // A full-length frame still fits the receiver. Artwork 1 cannot represent
    // either visitor or a per-actor clock, and must not bind the session.
    Receiver rx;
    rx.start(701);
    assert(line.size()==187 && !feed(rx,edit(line,1,1),0));
    assert(rx.updateNeeded() && !rx.session());
    assert(!feed(rx,edit(line,81,7),0) && !rx.session()); // unknown seat-six role
    assert(!feed(rx,edit(line,82,64),0) && !rx.session()); // unknown look bit
    assert(feed(rx,line,1) && !rx.updateNeeded());
    const Snapshot now=rx.sample(1), later=rx.sample(101);
    const Actor expected[]={
        {1,Role::Dali,Night,Move::Walk,40,180,10,30},
        {2,Role::Aliu,0,Move::Nap,55,0,31,30},
        {3,Role::Laojiao,Left,Move::Plane,225,228,52,30},
        {4,Role::Xiaoman,Paused,Move::Pat,17,60,79,30},
        {254,Role::Bunny,Paused,Move::Rest,0,0,99,30},
        {255,Role::Seal,Left|HalfSpeed,Move::Cheer,130,216,118,30}
    };
    const int after[]={46,55,227,17,0,133};
    assert(now.count==6 && later.tick==606);
    for (int i=0;i<now.count;++i) {
        const Actor &a=now.actors[i], &b=expected[i];
        assert(a.id==b.id && a.role==b.role && a.look==b.look && a.move==b.move);
        assert(a.frame==b.frame && a.duration==b.duration && a.x==b.x && a.y==b.y);
        assert(later.actors[i].frame==after[i] && rx.sample(501).actors[i].frame==after[i]);
    }
}

// Record commands together with the number of successful data transfers.
// Software waits are separate from I2C transmission time.
static std::vector<int> startup;
struct BootBus : VirtualBus {
    int failAt=-1, transfers=0;
    int endTransmission() {
        if (++transfers==failAt) return 3;
        if (count==2 && bytes[0]==0) startup.push_back(bytes[1]+256*uploads);
        return VirtualBus::endTransmission();
    }
};

static void checkDisplay(Snapshot show) {
    BootBus bus;
    Display<BootBus> lcd(bus);
    auto wait=[](uint32_t ms) { startup.push_back(-int(ms)); };
    const std::vector<int> expected={-10,0xe2,-10,0xa3,0xa0,0xc8,0x22,0x81,0x30,0x2c,0x2e,0x2f,
        0x8ff,0x872,0x8fe,0x8d6,0x890,0x89d,0x8af,0x840};
    memset(bus.ram,0xff,sizeof bus.ram);
    assert(lcd.probe()==0 && lcd.begin(wait));
    assert(startup==expected && bus.uploads==16);
    for (uint8_t b:bus.ram) assert(b==0);
    const int writes=bus.transfers-1;
    for (int i=1; i<=writes; ++i) {
        BootBus bad;
        Display<BootBus> retry(bad);
        bad.failAt=i;
        assert(!retry.begin(wait) && bad.transfers==i);
        bad.uploads=0;
        startup.clear();
        assert(retry.begin(wait) && startup==expected && bad.uploads==16);
    }
    uint8_t screen[BufferSize];
    for (unsigned n=0; n<169; ++n) {
        show.frame=n;
        render(show,screen);
        assert(lcd.show(screen));
        int before=bus.uploads;
        assert(memcmp(bus.ram,screen,BufferSize)==0);
        assert(lcd.show(screen) && bus.uploads==before);
    }
    bus.fail=true;
    screen[0]^=1;
    assert(lcd.probe()==2 && !lcd.show(screen));
    bus.fail=false;
    int before=bus.uploads;
    assert(lcd.show(screen) && bus.uploads==before+8);
    show.flags=Hidden;
    render(show,screen);
    for (uint8_t b:screen) assert(b==0);
}

int main(int argc,char **) {
    if (argc==2) {
        auto line=hello(),bad=line;
        bad[8]^=1;
        std::cout<<"BOOT\n@H0123"<<bad<<std::string(4096,'F')<<line;
        return 0;
    }
    std::vector<std::string> lines;
    std::string line;
    while (std::getline(std::cin,line)) lines.push_back(line+"\n");
    assert(lines.size()==10 && lines[0].size()==127 && lines[5].size()==67);
    checkSeats(lines[9]);
    Receiver rx;
    rx.start(0x1234abcd);
    assert(!feed(rx,"boot log\n@S0"+std::string(8192,'0')+"\n",0));
    assert(!feed(rx,lines[0].substr(0,16),0));
    std::string bad=lines[0];
    bad[10]^=1;
    assert(!feed(rx,bad,10) && !rx.session());
    assert(!feed(rx,edit(lines[0],1,0),30) && rx.updateNeeded());
    assert((rx.sample(32).flags&Hidden)!=0);
    assert(!feed(rx,edit(lines[0],29,99),50));  // capacity
    assert(!feed(rx,edit(lines[0],26,8),50));   // prop owner
    assert(!feed(rx,edit(lines[0],40,9),50));   // duplicate actor
    assert(!feed(rx,edit(lines[0],38,128),50)); // coordinates
    assert(!feed(rx,edit(lines[0],24,7),50));   // missing focus
    assert(feed(rx,lines[0],60) && !rx.updateNeeded());
    Snapshot s=rx.sample(60);
    assert(s.scene==Scene::Ride && s.frame==43 && s.duration==169 && s.tick==121);
    assert(s.focus==4 && s.owners==5 && s.prop==Prop::Crate && s.y==26 && s.count==3);
    assert(s.actors[0].look==Night && s.actors[1].move==Move::Hop && s.actors[2].look==Left);
    assert(rx.sample(100).frame==44 && rx.sample(600).frame==46);
    checkDisplay(s);
    assert(feed(rx,lines[1],110));
    for (int i=1; i<=4; ++i) assert(!feed(rx,lines[i],112));
    assert(rx.sequence()==3 && feed(rx,lines[5],150));
    assert(rx.sample(151).flags==Hidden && rx.sample(151).count==0);
    assert(!rx.expired(1549) && rx.expired(1550));
    rx.start(1234);
    assert(!feed(rx,lines[0],1600));
    assert(feed(rx,lines[6],0xfffffff0) && rx.sample(24).frame==41);
    assert(feed(rx,lines[7],25) && !feed(rx,lines[8],26));
    assert(rx.sample(1425).flags==Hidden);
    std::cout<<"PASS Swift → board, six seats, individual clocks, artwork 1→2, framing, checksum, joins, privacy pause, "
               "owner, loss, order, stale session, timer wrap, LCD RAM and I2C retry\n";
}
