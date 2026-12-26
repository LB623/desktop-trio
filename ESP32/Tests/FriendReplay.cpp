// Replay the 60 Hz FriendFilm snapshots through the board at its 25 Hz link rate.
// Include the production loop so the test can read its actual paint time and
// accepted packet number without adding a trace API to the firmware.
#include "../src/main.cpp"
#include <algorithm>
#include <iostream>
#include <vector>

TwoWire Wire;
TestSerial Serial;
static uint32_t clockMS=0, nonce=700;
void pinMode(int pin,int mode) { assert(pin==27 && mode==INPUT_PULLUP); }
int digitalRead(int pin) { assert(pin==27); return 1; }
uint32_t millis() { return clockMS; }
void delay(uint32_t ms) { clockMS+=ms; }
uint32_t esp_random() { return ++nonce; }

int main() {
    std::vector<std::string> packets;
    std::string line;
    while (std::getline(std::cin,line))
        packets.push_back(line=="-" ? "" : line+"\n");
    assert(std::cin.eof() && packets.size()==3960);
    setup();
    const uint32_t start=millis();
    assert(nonce==701 && Wire.ready);
    int received=-1, changed=-1, expired=0, joins=0;
    Snapshot shown{};
    std::cerr << "tick,source,sendMS,bytes,rxMS,sequence,challenge,session,"
                 "paintMS,shownSource,changedMS,readMS,uploads,ink,paused\n";
    for (int tick=0; tick*12/5<int(packets.size()); ++tick) {
        // At 115200 baud (8N1) a full six-seat packet takes 17 ms. An LCD
        // refresh can fall between the first and last byte of a snapshot.
        const int source=tick*12/5, sent=tick*40;
        const std::string &packet=packets[source];
        int before=Wire.uploads;
        size_t bytes=0;
        for (int ms=0; ms<40; ++ms) {
            const int t=sent+ms;
            assert(millis()==start+t);
            size_t end=std::min(packet.size(),size_t(ms*115200/10000));
            Serial.input.append(packet,bytes,end-bytes);
            bytes=end;
            const uint32_t oldSession=linkState.session(), seq=linkState.sequence();
            const int writes=Wire.uploads;
            loop();
            assert(Serial.input.empty() && !linkState.updateNeeded() && screen==1);
            if (linkState.session() && seq!=linkState.sequence()) {
                assert(bytes==packet.size() && linkState.sequence()==uint32_t(source+1));
                received=t;
                if (!oldSession) {
                    ++joins;
                    assert(lastPaint==start+t);
                }
            }
            if (oldSession && !linkState.session()) {
                ++expired;
                assert(t-received==int(LinkTimeout) && lastPaint==start+t);
            }
            if (Wire.uploads!=writes) {
                changed=t;
                assert(lastPaint==start+t);
            }
            if (lastPaint==start+t && pairedOnce) {
                shown=linkState.sample(lastPaint);
                // An independent full raster must equal the LCD's cumulative
                // partial page writes, even on the first frame after a cut.
                uint8_t expected[BufferSize];
                render(shown,expected);
                assert(memcmp(Wire.ram,expected,BufferSize)==0);
                if (shown.count==6) {
                    // Two blank columns between each of the three right seats.
                    for (int x : {89,90,108,109})
                        for (int page=0; page<4; ++page) assert(!Wire.ram[page*Width+x]);
                }
            }
        }
        assert(bytes==packet.size() && (packet.empty() ? received<sent : received>=sent));
        int ink=0;
        for (uint8_t byte : Wire.ram) ink+=__builtin_popcount(byte);
        assert((ink!=0)==(linkState.session()!=0));
        int paused=shown.count==1 && (shown.actors[0].look & Paused);
        std::cerr << tick << ',' << source << ',' << sent << ',' << bytes << ','
                  << received << ',' << linkState.sequence() << ',' << nonce << ','
                  << linkState.session() << ',' << lastPaint-start << ','
                  << int(shown.sequence)-1 << ',' << changed << ',' << sent+39 << ','
                  << Wire.uploads-before << ',' << ink << ',' << paused << '\n';
        std::cout.write(reinterpret_cast<const char *>(Wire.ram),BufferSize);
    }
    assert(std::cout && joins==2 && expired==1 && nonce==702 && linkState.session()==29);
}
