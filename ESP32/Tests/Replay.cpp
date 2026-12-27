// Headless LCD replay. Feed the production packet reader and display driver
// without opening a USB device. Output only pixels that reached controller RAM.
#include "Display.h"
#include "Link.h"
#include "VirtualBus.h"
#include <cassert>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

using namespace pocket;

int main(int argc,char **argv) {
    const bool continuous=argc==3 && std::string(argv[2])=="--continuous";
    assert(argc==2 || continuous);
    const bool custom=std::string(argv[1])=="--portrait";
    if (std::string(argv[1])=="--native" || custom) {
        Receiver board;
        board.start(701);
        std::string line;
        uint8_t image[BufferSize];
        uint32_t frame=0;
        if (custom) {
            // The initial S establishes the same binding and reserved seat
            // that the virtual board acknowledges before accepting P.
            assert(std::getline(std::cin,line));
            for (auto b:line) assert(!board.receive(b,0));
            assert(board.receive('\n',0) && board.sequence()==0 && board.hasPortraitSeat());
            board.offerPortrait(true);
        }
        while (std::getline(std::cin,line)) {
            const uint32_t now=++frame*1000/60;
            if (custom && line.compare(0,2,"@P")==0) {
                for (auto b:line) assert(!board.receive(b,now));
                assert(!board.receive('\n',now));
                assert(std::getline(std::cin,line));
            }
            for (auto b:line) assert(!board.receive(b,now));
            assert(board.receive('\n',now));
            Snapshot pose=board.sample(now);
            assert(pose.sequence==frame && pose.tick==frame && (custom || !(pose.flags&Hidden)));
            if (custom) board.offerPortrait(pose.hasPortraitSeat());
            render(pose,image);
            std::cout.write(reinterpret_cast<const char *>(image),BufferSize);
        }
        assert(frame && std::cout);
        std::cerr<<"PASS "<<frame<<" native LCD frames\n";
        return 0;
    }
    std::ofstream log(argv[1]);
    log<<"frame,source,sequence,scene,pose,count,prop,owners,focus,flags,ink,uploads,ageMS\n";
    Receiver board;
    VirtualBus bus;
    Display<VirtualBus> lcd(bus);
    assert(lcd.begin([](uint32_t){}));
    std::vector<std::string> packets;
    std::string line;
    while (std::getline(std::cin,line)) packets.push_back(line+"\n");
    assert(!packets.empty());
    uint8_t image[BufferSize];
    auto feed=[&](const std::string &text,uint32_t now) {
        int count=0;
        for (auto byte:text) count+=board.receive(byte,now);
        assert(count<2);
        return count==1;
    };
    uint32_t next=0,received=0,old=0;
    int last=-1,joined=0,visible=0,screen=0,ink=0;
    Snapshot sample={};
    sample.flags=Hidden;
    board.start(701);
    for (unsigned frame=0; frame<packets.size(); ++frame) {
        // 25 Hz submissions and display refreshes. Include 8N1 serialization
        // at 115200 and a fixed, simulated 13 ms screen transfer allowance.
        // These are model inputs, never measurements of a real screen.
        const uint32_t now=frame*1000/60;
        if (now>=next+33) {
            const int src=next*60/1000;
            const std::string &message=packets[src];
            const uint32_t arrival=next+(message.size()*10000+115199)/115200;
            if (board.expired(arrival)) {
                board.start(702);
                assert(!feed(packets[old],arrival));
                ++joined;
            }
            if (message!="-\n") {
                assert(feed(message,arrival));
                if (last>=0 && src>last) assert(!feed(packets[last],arrival));
                received=arrival;
                old=src;
                last=src;
            }
            sample=board.sample(next+20);
            render(sample,image);
            assert(lcd.show(image) && !memcmp(bus.ram,image,BufferSize));
            ink=0;
            for (uint8_t b:bus.ram) ink+=__builtin_popcount(b);
            assert((ink==0)==bool(sample.flags&Hidden));
            if (ink) ++visible;
            ++screen;
            next+=40;
        }
        log<<frame<<","<<last<<","<<sample.sequence<<","<<int(sample.scene)<<","<<sample.frame
           <<","<<int(sample.count)<<","<<int(sample.prop)<<","<<int(sample.owners)
           <<","<<int(sample.focus)<<","<<int(sample.flags)<<","<<ink<<","<<bus.uploads
           <<","<<(received ? now-received:0)<<"\n";
        std::cout.write(reinterpret_cast<const char *>(bus.ram),BufferSize);
    }
    assert((continuous ? joined==0 && visible==screen : joined==1) && visible>0 && log && std::cout);
    std::cerr<<"PASS "<<screen<<" LCD refreshes, "<<visible<<" visible, "
             <<joined<<" timeout + new handshake, "<<bus.uploads<<" I2C writes\n";
}
