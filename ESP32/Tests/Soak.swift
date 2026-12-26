// No app or physical USB device. The only path opened by PocketPort belongs
// to this process's private PTY. See soak.sh for the real-time test entry.
import Foundation
import Darwin

private enum Part:String, CaseIterable {
    case worker, outfit, nap, paused, mixed, friends, group, stall, loss
    case noPanel, repair, unplug, replug, suspend, wake, hidden

    static let phases:[(Int,Part)]=[
        (0,.worker),(3000,.outfit),(6000,.nap),(9000,.paused),(12000,.mixed),
        (16000,.friends),(19000,.group),(22000,.stall),(22650,.loss),
        (26000,.noPanel),(28200,.repair),(31000,.unplug),(38000,.replug),
        (42000,.suspend),(49000,.wake),(52000,.hidden)]
    // The same six fixed centres used by PocketScene.snapshot.
    static let seats=[10,31,52,79,99,118]
    static let cycle:[Part]=[.group,.worker,.outfit,.nap,.paused,.mixed,.friends]

    static func at(_ ms:Int)->Part {
        if ms>=54000 { return cycle[((ms-54000)/30000)%cycle.count] }
        return phases.last { $0.0<=ms }!.1
    }

    func show(_ ms:Int)->Pocket.Show {
        let tick=ms*60/1000
        let bunny=Pocket.Actor(id:254,role:.bunny,move:.cheer,frame:tick%216,duration:216,x:47)
        let seal=Pocket.Actor(id:255,role:.seal,left:true,slow:true,move:.cheer,
                              frame:(tick/2)%216,duration:216,x:81)
        let fixed=Pocket.Actor(id:2,role:.aliu,paused:true,move:.walk,frame:17,duration:180,x:47)
        var s=Pocket.Show()
        switch self {
        case .worker,.outfit,.repair:
            s.actors=[Pocket.Actor(id:1,role:.dali,night:self != .worker,frame:12,duration:0)]
        case .nap: s.actors=[Pocket.Actor(id:3,role:.laojiao,move:.nap,frame:55,duration:0)]
        case .paused: s.actors=[fixed]; s.actors[0].x=64
        case .mixed: s.actors=[fixed,seal]
        case .friends:
            s.actors=[bunny,Pocket.Actor(id:255,role:.seal,left:true,move:.nap,
                                        frame:tick%180,duration:180,x:81)]
        case .replug: s.actors=[bunny,seal]
        case .suspend,.hidden: s.hidden=true
        default:
            // Exercise both edges of the braid against the neighbouring ear.
            let turned=(ms/3000)%2==0
            s.actors=[Pocket.Actor(id:1,role:.dali,move:.walk,frame:tick%180,duration:180),
                      Pocket.Actor(id:2,role:.aliu,night:true,move:.nap,frame:55,duration:0),
                      Pocket.Actor(id:3,role:.laojiao,left:true,move:.watch,frame:tick%72,duration:72),
                      Pocket.Actor(id:4,role:.xiaoman,left:turned,night:true,move:.pat,frame:tick%60,duration:60),
                      bunny,seal]
            for i in s.actors.indices { s.actors[i].x=Self.seats[i] }
        }
        return s
    }
}

// Build the reference directly from the requested actors, without calling
// the firmware decoder. A snapshot can advance for at most 100 ms.
private func expected(_ show:Pocket.Show,_ age:Int)->[UInt8] {
    let actors=show.actors.map { a -> SoakActor in
        let step=min(age,100)*(a.slow ? 30:60)/1000
        let f=a.paused || a.duration==0 ? a.frame:min(a.frame+step,a.duration-1)
        let look=(a.night ? 2:0) | (a.left ? 1:0) | (a.paused ? 16:0) | (a.slow ? 32:0)
        return SoakActor(id:a.id,role:a.role.rawValue,look:UInt8(look),move:a.move.rawValue,
                         x:UInt8(a.x),y:UInt8(a.y),frame:UInt16(f),duration:UInt16(a.duration))
    }
    var pixels=[UInt8](repeating:0,count:512)
    expectedLCD(actors,Int32(actors.count),&pixels)
    return pixels
}

private final class Soak {
    private var master:Int32 = -1, slave:Int32 = -1
    private var link:PocketPort!
    private var port:PocketPort.State?
    private var reader=Pocket.Reader(), line=[UInt8]()
    private var challenge:UInt32=0, session:UInt32=0, seq:UInt32=0
    private var elapsed=0, began=0, lastSend = -100, arrival = -1, lastLog = -100
    private var part=Part.worker
    private var recent=[(Int,Pocket.Show)](), live:Pocket.Show?
    private var lcd=[UInt8](repeating:0,count:512)
    private var history=[(Int,[UInt8])]()
    private var initial=[Part:[UInt8]](), still=[UInt8]()
    private var halfChanges=0, checked=0, received=0, beats=0, lastBeat=0, maxBeat=0
    private var sessions=0, expired=0, discarded=0, maxGap=0, maxPass=0
    private var recovered=false, lost=false, unplugged=false, dropped=false, firstPicture=true
    private var errors=[String:Int]()
    private let log=fopen("trace.tsv","w")!
    private var before=[(Int,[UInt8])](), after=[Int]()
    private var lastSample = -300
    private var capturedTurn=false

    private func message(_ what:String) {
        print("\(elapsed) ms \(what)")
        fflush(stdout)
    }

    private func check(_ pass:Bool,_ name:String) {
        if pass { return }
        if errors[name]==nil {
            message("FAIL \(name) at \(part.rawValue)")
            picture("error-\(name)",lcd)
        }
        errors[name,default:0]+=1
    }

    private func picture(_ name:String,_ image:[UInt8]) {
        var data=Data("P4\n128 32\n".utf8)
        for y in 0..<32 {
            var bits:UInt8=0
            for x in 0..<128 {
                bits=(bits<<1) | ((image[(y/8)*128+x]>>(y%8))&1)
                if x%8==7 { data.append(bits) }
            }
        }
        try! data.write(to:URL(fileURLWithPath:"\(elapsed)-\(name).pbm"))
    }

    private func pair()->String {
        precondition(openpty(&master,&slave,nil,nil,nil)==0)
        precondition(fcntl(master,F_SETFL,O_NONBLOCK)==0)
        return String(cString:ttyname(slave))
    }

    private func state(_ next:PocketPort.State) {
        port=next
        message("port \(next)")
        switch next {
        case .missing:
            check(part == .unplug && master<0,"unexpected-disconnect")
            if master<0 {
                unplugged=true
                // Recreate the same private node before PocketPort retries.
                // Never let a retry use a name that we have not reclaimed.
                guard pair()==link.path else {
                    link.stop()
                    message("cannot reclaim private PTY")
                    exit(2)
                }
            }
        case .noLCD,.busError:
            check(part == .noPanel || part == .repair,"unexpected-panel-loss")
            lost=true
        case .connected,.waiting:break
        default:check(false,"port-\(next)")
        }
    }

    // Match an actual PTY frame to a recent submission, preserving the real
    // challenge, random session, sequence and host tick in the comparison.
    private func accept(_ frame:[UInt8])->Bool {
        guard (67...187).contains(frame.count) else { check(false,"length");return false }
        func word(_ start:Int)->UInt32 {
            var value:UInt32=0
            for i in 0..<4 {
                let p=2+2*(start+i)
                guard let byte=UInt8(String(decoding:frame[p...p+1],as:UTF8.self),radix:16)
                    else { return 0 }
                value|=UInt32(byte)<<(8*i)
            }
            return value
        }
        let sid=word(6), number=word(10), tick=word(14)
        guard let (_,show)=recent.reversed().first(where:{ _,s in
            Pocket.packet(s,challenge:challenge,session:sid,sequence:number,tick:tick)==frame
        }) else { check(false,"unexpected-packet");return false }
        if live==nil {
            check(sid != 0 && sid != session && number==1,"old-session")
            check(show.actors.map(\.id)==part.show(0).actors.map(\.id),"replayed-roster")
            sessions+=1
            message("fresh session \(sessions)")
            history.removeAll()
        } else {
            check(sid==session && number==seq+(dropped ? 2:1),"sequence")
            maxGap=max(maxGap,elapsed-arrival)
        }
        if part == .loss && elapsed-began>900 && discarded==0 {
            dropped=true
            discarded+=1
            message("dropped snapshot \(number)")
            return false
        }
        if live?.hidden != show.hidden {
            history.removeAll()
            message("hidden \(show.hidden) after \(elapsed-began) ms")
        }
        session=sid; seq=number; live=show; arrival=elapsed
        dropped=false
        received+=1
        return true
    }

    private func pump() {
        if live != nil && elapsed-arrival>=1400 {
            check(part == .unplug || part == .suspend,"watchdog")
            message("timeout after \(elapsed-arrival) ms")
            expired+=1
            live=nil
            history.removeAll()
        }
        var input=[UInt8]()
        if master>=0 && part != .unplug {
            var bytes=[UInt8](repeating:0,count:4096)
            let n=Darwin.read(master,&bytes,bytes.count)
            if n<0 && errno != EAGAIN && errno != EINTR { check(false,"pty-read") }
            if n>0 { line+=bytes.prefix(n) }
            // Keep whole snapshots for the deliberate one-frame loss, and
            // do not charge a frame before loop() can consume its final byte.
            while let end=line.firstIndex(of:10),input.count+end<512 {
                let frame=Array(line[...end])
                if accept(frame) { input+=frame }
                line.removeFirst(end+1)
            }
        }
        var reply=[UInt8](repeating:0,count:39)
        let n=boardLoop(UInt32(elapsed),input,Int32(input.count),part == .noPanel ? 1:0,&lcd,&reply)
        if n==0 { return }
        maxBeat=max(maxBeat,elapsed-lastBeat)
        lastBeat=elapsed
        beats+=1
        guard let h=reply.compactMap({ reader.read($0) }).first else {
            check(false,"heartbeat");return
        }
        check(h.version==1 && h.artwork==2,"protocol")
        if part != .noPanel && (part != .repair || recovered) {
            check(h.screen==1,"display-status")
        }
        check(h.session==(live==nil ? 0:session) && h.sequence==(live==nil ? 0:seq),"ack")
        if master>=0 && part != .unplug && port != nil && port != .missing {
            challenge=h.challenge
            check(Darwin.write(master,reply,reply.count)==reply.count,"pty-write")
        }
    }

    private func inspect() {
        let age=elapsed-began
        if part == .noPanel { return }
        if part == .repair && !recovered {
            if lcd.allSatisfy({$0==0xaa}) { return }
            check(age<=1700,"late-repair")
            recovered=true
            message("panel restored after \(age) ms")
            history.removeAll()
        }
        if age>1100 && ![Part.unplug,.suspend,.repair].contains(part) {
            check(port == .connected && live != nil,"missing-link")
        }
        guard let show=live,!show.hidden else {
            if sessions>0 { check(lcd.allSatisfy{$0==0},"stale-lcd") }
            return
        }
        let image=expected(show,elapsed-arrival)
        // Between display writes the previous complete image remains valid
        // for one 40 ms refresh interval. Hidden and timeout clear at once.
        history.removeAll { elapsed-$0.0>=40 }
        history.append((elapsed,image))
        check(history.contains(where:{$0.1==lcd}),"wrong-lcd")
        check(lcd.contains(where:{$0 != 0}),"white-flash")
        if firstPicture { picture("first",lcd); firstPicture=false }
        checked+=1
        if age<220 { return }
        if part == .paused || part == .mixed {
            // The solo seat is centred. With a neighbour it moves left.
            let x=part == .paused ? 64:47
            let left=(0..<4).flatMap { row -> ArraySlice<UInt8> in
                let center=128*row+x
                return lcd[center-13...center+13]
            }
            if still.isEmpty { still=left }
            check(still==left,"paused-moved")
            if part == .mixed,let first=initial[part],first != lcd { halfChanges+=1 }
        }
        if part == .group {
            for (i,x) in Part.seats.enumerated() {
                check((0..<4).contains { y in lcd[(128*y+x-7)...(128*y+x+7)].contains{$0 != 0} },
                      "empty-seat-\(i)")
            }
        }
    }

    private func record() {
        if elapsed-lastLog>=40 {
            lastLog=elapsed
            let ink=lcd.reduce(0) { $0+$1.nonzeroBitCount }
            fputs("\(elapsed)\t\(part.rawValue)\t\(sessions)\t\(seq)\t\(elapsed-arrival)\t\(ink)\t\(Pocket.crc(lcd))\n",log)
        }
        if elapsed-lastSample>=200 {
            lastSample=elapsed
            before.append((elapsed,lcd))
            if before.count>11 { before.removeFirst() }
        }
        if let t=after.first,elapsed>=t {
            picture("after-\(t-2000)",lcd)
            after.removeFirst()
        }
        if part == .group && !capturedTurn && elapsed-began>=3950 {
            picture("group-right",lcd)
            capturedTurn=true
        }
        let delay=part == .stall ? 400 : (part == .unplug || part == .repair ? 2000:950)
        if initial[part]==nil && elapsed-began>=delay {
            initial[part]=lcd
            picture(part.rawValue,lcd)
        }
    }

    private func transition(_ next:Part) {
        let duration=elapsed-began
        switch part {
        case .stall: check((400...800).contains(duration) && live != nil,"short-stall")
        case .unplug,.suspend: check(live==nil && duration>=6000,"no-timeout")
        case .hidden: check(live?.hidden==true,"hide-not-sent")
        default:break
        }
        if initial[next]==nil {
            if let (t,image)=before.first { picture("before-\(next.rawValue)-\(t)",image) }
            after.append(elapsed+2000)
        }
        part=next
        began=elapsed
        message("phase \(part.rawValue), packets \(received), checks \(checked), errors \(errors)")
        fflush(log)
        if part == .unplug {
            Darwin.close(slave); Darwin.close(master)
            slave = -1; master = -1
            line.removeAll()
        }
    }

    private func step(_ ms:Int) {
        maxPass=max(maxPass,ms-elapsed)
        elapsed=ms
        let next=Part.at(ms)
        if next != part { transition(next) }
        let first=began==ms
        if part != .stall && (first || (part != .suspend && ms-lastSend>=16)) {
            let s=part.show(ms-began)
            recent.append((ms,s))
            link.submit(s)
            lastSend=ms
        }
        recent.removeAll { ms-$0.0>420 }
        pump()
        inspect()
        record()
        if (part == .hidden || part == .suspend) && ms-began>=100 {
            check(live?.hidden != false,"late-hide")
        }
    }

    func run(_ seconds:Int) {
        fputs("ms\tpart\tsession\tsequence\trx_age_ms\tink\tlcd_crc\n",log)
        link=PocketPort(path:pair(),change:{ self.state($0) },tap:{ self.check(false,"phantom-tap") })
        bootBoard()
        let clock=ProcessInfo.processInfo
        let start=clock.systemUptime
        message("begin real-time \(seconds)s, \(Date())")
        link.start()
        repeat {
            step(Int((clock.systemUptime-start)*1000))
            RunLoop.current.run(until:Date(timeIntervalSinceNow:0.008))
        } while elapsed<seconds*1000
        link.stop()
        fclose(log)
        picture("last",lcd)
        check(initial.count==Part.allCases.count,"coverage")
        check(initial[.worker] != initial[.outfit],"outfit")
        check(sessions==3 && expired==2 && unplugged,"reconnect")
        check(discarded==1 && !dropped,"drop")
        check(lost && recovered,"wire")
        check(halfChanges>0,"half-speed-stalled")
        check(maxGap<1400 && maxPass<1400 && maxBeat<1400 && elapsed-lastBeat<1400,"long-gap")
        message("end \(Date()), sessions \(sessions), timeouts \(expired), drops \(discarded), heartbeats \(beats)")
        message("packets \(received), visible checks \(checked), max live gap \(maxGap)ms, max pass \(maxPass)ms, heartbeat gap \(maxBeat)ms")
        message("error count \(errors.values.reduce(0,+)), \(errors)")
        if !errors.isEmpty { exit(1) }
        message("PASS PocketPort, PTY, firmware loop, virtual LCD")
    }
}

@main private enum SoakMain {
    static func main() {
        Soak().run(Int(CommandLine.arguments[1])!)
    }
}
