import Metal
import SpriteKit

// One 300 Hz timeline. At 100 Hz only the host-compiled LightBoard gets
// synthetic pin levels. SpriteKit draws 60 Hz and the Mac sends at 25 Hz.
private final class Tabletop {
    let board=Process(),input=Pipe(),output=Pipe()
    private var reader=Pocket.Reader()
    private var ack:Pocket.Status?
    private var session:UInt32=16,sequence:UInt32=0
    private(set) var light:Pocket.LightInput?
    private(set) var rgb=Data(count:3),pixels=Data(count:512)
    private(set) var last=Pocket.Show()
    private(set) var state="waiting"
    var visible:Bool { pixels.contains { $0 != 0 } }

    init(_ exe:URL) throws {
        board.executableURL=exe
        board.standardInput=input
        board.standardOutput=output
        try board.run()
    }
    func close() {
        input.fileHandleForWriting.closeFile()
        board.waitUntilExit()
        require(board.terminationStatus==0,"board")
    }
    func step(time:Int,send:Bool,link:Bool,button:Bool,dark:Bool,
              snapshot:()->Pocket.Show,tap:()->Void) {
        if !link {
            ack=nil
            light=nil
        }
        var data=[UInt8]()
        if send,link,let ack {
            sequence+=1
            last=snapshot()
            if let rgb=last.light {
                require(light != nil && !last.hidden,"unnegotiated lamp")
                data=Pocket.lamp(rgb,challenge:ack.challenge,session:session,sequence:sequence)
            }
            data+=Pocket.packet(last,challenge:ack.challenge,session:session,sequence:sequence,
                                tick:UInt32(time*60/1000))
        }
        input.fileHandleForWriting.write(Data([dark ? 0:200,button ? 1:0,UInt8(data.count)]+data))
        let pipe=output.fileHandleForReading
        let result=pipe.readData(ofLength:516)
        require(result.count==516,"board frame")
        rgb=result.prefix(3)
        pixels=Data(result[3..<515])
        if result[515]>0 {
            let bytes=pipe.readData(ofLength:Int(result[515]))
            if link {
                for byte in bytes {
                    if let h=reader.read(byte) {
                        if h.challenge != ack?.challenge {
                            session+=1
                            sequence=0
                            light=nil
                        } else if let ack,h.session==session,ack.session==session,h.presses &- ack.presses == 1 {
                            tap()
                        }
                        ack=h
                    } else if let a=reader.accessory {
                        require(a.challenge==ack?.challenge && a.session==session && a.sequence==ack?.sequence,"stale event")
                        light=a.input
                    }
                }
            }
        }
        if link { state=ack?.session==session ? "connected":"waiting" }
        else { state=visible ? "lost":"off" }
        if !data.isEmpty {
            let desired=last.light ?? Pocket.RGB(r:0,g:0,b:0)
            require(Array(rgb)==[desired.r,desired.g,desired.b],"wrong lamp at \(time)")
            require(visible != last.hidden,"unexpected LCD state at \(time)")
        }
    }
}

private final class Film {
    private let cast:Cast,visits:Visits,device:MTLDevice,queue:MTLCommandQueue
    private let board:URL
    private var ram=Data(),frame=0
    private var rows="frame\tms\tphase\tlink\thand\tcovered\tred\tgreen\tblue\tlampX\tlampY\tleft\tmotion\tcount\tink\tevent\ttake\tn\tbodyX\tbodyY\tflyX\tflyY\tfly\tmsRender\tmsBlend\n"
    init(_ folder:URL,_ board:URL) throws {
        cast=try Cast(resources:folder)
        visits=try Visits(resources:folder)
        visits.automatic=false
        self.board=board
        device=MTLCreateSystemDefaultDevice()!
        queue=device.makeCommandQueue()!
    }
    func save(_ out:URL) throws {
        try ram.write(to:out.appendingPathComponent("palm-film.bin"))
        try rows.write(to:out.appendingPathComponent("palm-film.tsv"),atomically:true,encoding:.utf8)
    }
    func scene(_ cut:PalmLight.Phase?=nil,rest:Bool=false) throws {
        let main=cut==nil && !rest
        let name=cut?.rawValue ?? (rest ? "rest":"story")
        let board=try Tabletop(board)
        defer { board.close() }
        var link=PocketScene(cast)
        let actors=["dali","xiaoman","aliu"].map { id in cast.actors.first { $0.characterID==id }! }
        let team=actors.enumerated().map { i,actor in
            Stage(actor:actor,props:cast.props,skinID:main ? "classic":"night",
                  facingLeft:i==2 || (i==1 && !main),choose:{$0.upperBound})
        }
        let lead=team[1]
        let surfaces=team.map { Surface($0,device) }
        var buffers=surfaces.map { Data(count:$0.texture.width*$0.texture.height*4) }
        var drag:Int?,action="",last="",presses=0,stop=false
        let touch=CGPoint(x:40,y:32)
        var dx=0,dy=0
        var start:UInt64=0
        var states=Set<String>()
        for tick in 0..<(main ? 1080:rest ? 610:540)*5 {
            let n=tick/5,time=tick*10/3
            let linked = !main || !(13300..<15800).contains(time)
            let hand=main ? (4170..<6930).contains(time) : (3140..<5140).contains(time)
            let key=main ? (900..<1010).contains(time) || (9860..<9970).contains(time) : (500..<610).contains(time)
            if tick%5==0 {
                start=DispatchTime.now().uptimeNanoseconds
                autoreleasepool {
                    if !stop {
                        for surface in surfaces { surface.renderer.update(atTime:500+Double(n)/60) }
                    }
                    if n==5 { require(team[0].react(Act(.type)),"work") }
                    if n==14 { require(team[2].react(Act(.coffee)),"coffee") }
                    if main {
                        if n==275 { team[2].state.gesture(.yawn) }
                        if n==437 { team[0].state.gesture(.helmet) }
                        if (570..<600).contains(n) {
                            // Keep the two other performers in their own
                            // solos through the second round-robin tap.
                            for i in [0,2] where team[i].availableForMoment { team[i].perform() }
                        }
                        if n==798 { link.disconnect();action="disconnect" }
                        if n==846 { lead.wear("night");action="change" }
                        if n==878 { team[0].sleep();action="sleep" }
                        if n==948 { action="reconnect" }
                        if n==1024 { team[0].wake();action="wake" }
                    } else if rest {
                        switch n {
                        case 69:lead.wear("classic");action="change"
                        case 180:lead.pause(true);action="pause"
                        case 244:lead.pause(false);action="resume"
                        case 282:lead.sleep();action="sleep"
                        case 390:lead.wake();action="wake"
                        case 465:
                            stop=true
                            for actor in team { actor.resetForRest() }
                            action="lock"
                        case 518:stop=false;action="unlock"
                        default:break
                        }
                    } else if let cut {
                        if drag==nil,let light=lead.palm,light.phase==cut {
                            let threshold:[PalmLight.Phase:Double]=[.hand:44,.up:15,.lamp:12,.search:32,.back:38,.brim:12]
                            if light.age>=threshold[cut]! {
                                require(lead.press(at:touch),"pickup \(name)")
                                drag=n
                                action="pickup"
                            }
                        }
                        if let drag {
                            let age=n-drag
                            let t=min(1,Double(age)/72)
                            let x=Int((48*(1-cos(t * .pi))).rounded())
                            if age<=72 {
                                lead.drag(by:CGFloat(dx-x))
                                dx=x
                                dy=Int((103*sin(t * .pi)).rounded())
                            }
                            if age==72 { lead.release(at:touch);action="drop" }
                        }
                    }
                }
            }
            if tick%3==0 {
                board.step(time:time,send:tick%12==0 && time>=240,link:linked,button:key,dark:hand,
                    snapshot:{ link.snapshot(table:nil,solos:team,visits:visits,stopped:stop,light:board.light) },
                    tap:{
                        link.press(table:nil,solos:team,visits:visits,light:board.light)
                        require(lead.palm != nil,"missed tap \(time) \(team.map { ($0.state.motion,$0.toy.playing,$0.canLight,$0.availableForMoment) })")
                        presses+=1
                        action="button"
                    })
            }
            guard tick%5==0 else { continue }
            try autoreleasepool {
                let phase=lead.palm?.phase.rawValue ?? "idle"
                let p=lead.palm?.point ?? CGPoint.zero
                let visible=lead.palm?.visible==true
                let flyX=640-dx+(lead.state.facingLeft ? -1:1)*Int((p.x-2*Placement.pivot).rounded())
                let flyY=34+dy+Int(p.y.rounded())
                let stamp=phase+"-"+board.state
                if stamp != last {
                    last=stamp
                    states.insert(stamp)
                    FileHandle.standardError.write(Data("\(name) \(n) \(time) ms \(stamp)\n".utf8))
                }
                let command=queue.makeCommandBuffer()!
                if !stop { for surface in surfaces { surface.draw(command) } }
                command.commit()
                command.waitUntilCompleted()
                require(command.status == .completed,"Metal")
                let t1=DispatchTime.now().uptimeNanoseconds
                var data=Data(count:w*h*4)
                if !stop {
                    data.withUnsafeMutableBytes { dst in
                        for i in surfaces.indices {
                            buffers[i].withUnsafeMutableBytes { buf in
                                surfaces[i].read(buf.baseAddress!)
                                let x=260+i*380-(i==1 ? dx:0)-Int(2*(Placement.extensionWidth+Placement.pivot))
                                let count=surfaces[i].place(buf.baseAddress!,dst.baseAddress!,x:x,y:34+(i==1 ? dy:0))
                                require(count>0,"blank actor \(i)")
                            }
                        }
                    }
                }
                let render=Double(t1-start)/1e6
                let blend=Double(DispatchTime.now().uptimeNanoseconds-t1)/1e6
                let ink=board.pixels.reduce(0) { $0+$1.nonzeroBitCount }
                let prop=board.last.prop == .star && board.visible
                let motion=lead.toy.playing ? "launch":lead.state.motion.rawValue
                let count=board.visible ? board.last.actors.count:0
                rows+="\(frame)\t\(time)\t\(phase)\t\(board.state)\t\(hand ? 1:0)\t\(board.light?.covered==true ? 1:0)\t"
                rows+="\(board.rgb[0])\t\(board.rgb[1])\t\(board.rgb[2])\t\(prop ? board.last.x:-1)\t\(prop ? board.last.y:-1)\t"
                rows+="\(lead.state.facingLeft ? 1:0)\t\(motion)\t\(count)\t\(ink)\t\(action)\t\(name)\t\(n)\t\(640-dx)\t\(34+dy)\t"
                rows+="\(flyX)\t\(flyY)\t\(visible ? 1:0)\t\(render)\t\(blend)\n"
                action=""
                ram.append(board.pixels)
                try FileHandle.standardOutput.write(contentsOf:data)
                frame+=1
            }
            if let drag,n-drag>=125 { break }
        }
        require(presses==(main ? 2:1),"tap count")
        if main {
            for phase in ["hand","up","lamp","search","back","brim"] {
                require(states.contains(phase+"-connected"),"no \(phase)")
            }
            require(states.contains("idle-lost") && states.contains("idle-off") && board.state=="connected","restore")
        }
        if cut != nil { require(drag != nil && lead.palm==nil && !lead.state.dragging,"pickup") }
    }
}

@main private enum PalmFilm {
    static func main() throws {
        let args=CommandLine.arguments
        let film=try Film(URL(fileURLWithPath:args[1]),URL(fileURLWithPath:args[2]))
        if args.contains("--cuts") {
            for cut in [PalmLight.Phase.hand,.up,.lamp,.search,.back,.brim] {
                try autoreleasepool { try film.scene(cut) }
            }
            try film.scene(rest:true)
        } else { try film.scene() }
        try film.save(URL(fileURLWithPath:args[3]))
    }
}
