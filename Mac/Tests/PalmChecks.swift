import SpriteKit

// No windows or hardware. All input is addressed to an offscreen Stage or
// to the production board loop compiled with its private fake pin bank.
private final class Desk {
    let cast:Cast,visits:Visits,lead:Stage
    var team:[Stage]
    var link:PocketScene
    var signal:Pocket.LightInput?=Pocket.LightInput(canSense:true,covered:false)
    var frame=0
    init(_ cast:Cast,_ visits:Visits,left:Bool=false,slow:Bool=false,extra:Int=0) {
        self.cast=cast
        self.visits=visits
        visits.stop()
        visits.automatic=false
        link=PocketScene(cast)
        let actor=cast.actors.first { $0.standard.lantern[.sender] != nil }!
        lead=Stage(actor:actor,props:cast.props,facingLeft:left,choose:{$0.upperBound})
        lead.state.slow=slow
        team=[lead]+cast.actors.filter { $0.actorID != actor.actorID }.prefix(extra).map {
            Stage(actor:$0,props:cast.props,choose:{$0.upperBound})
        }
        for stage in team { stage.update(500) }
    }
    func press() {
        link.press(table:nil,solos:team,visits:visits,light:signal)
    }
    func show()->Pocket.Show {
        link.snapshot(table:nil,solos:team,visits:visits,light:signal)
    }
    func update() {
        frame+=1
        for stage in team { stage.update(500+Double(frame)/60) }
    }
    @discardableResult func step(_ count:Int=1)->Pocket.Show {
        var s=show()
        for _ in 0..<count {
            update()
            s=show()
            require(s.actors.count==team.count,"lost performer \(frame)")
            let lit=(s.light==nil ? 0:1)+(lead.palm?.visible==true ? 1:0)+(lead.toy.hasLantern ? 1:0)
            require(lit<=1,"duplicate light \(frame)")
        }
        return s
    }
    func reach(_ phase:PalmLight.Phase) {
        for _ in 0..<1000 {
            if lead.palm?.phase==phase { return }
            step()
        }
        require(false,"never reached \(phase)")
    }
    func shade(_ value:Bool) {
        signal=Pocket.LightInput(canSense:true,covered:value)
        _=show()
    }
}

private func checks(_ cast:Cast,_ v:Visits) {
    for left in [false,true] {
        for slow in [false,true] {
            let d=Desk(cast,v,left:left,slow:slow,extra:2)
            d.press()
            require(d.lead.palm?.phase == .hand,"release")
            d.step(32)
            require(d.lead.wear("night"),"night")
            d.reach(.up)
            require(d.lead.palm?.point==CGPoint(x:176,y:142) && d.show().actors[0].night,"socket")
            require(d.lead.toy.sample==78 && d.frame==(slow ? 156:78),"clock")
            d.reach(.lamp)
            require(d.show().light != nil,"lamp")
            d.lead.pause(true)
            let held=d.show().light
            d.shade(true)
            d.step(44)
            d.shade(false)
            require(d.show().light==held && d.show().actors[0].paused,"pause")
            d.lead.pause(false)
            d.step(22)
            require(d.lead.palm?.phase == .lamp,"old shade resumed")
            d.shade(true)
            d.reach(.search)
            var glances=0
            for tick in 0..<400 {
                // Re-cover during a pivot. A previous 100 ms glimpse of
                // light must not survive until the boots are planted.
                if tick==(slow ? 45:22) { d.shade(false) }
                if tick==(slow ? 51:28) { d.shade(true) }
                let before=d.lead.state.facingLeft
                d.step()
                if d.lead.state.facingLeft != before { glances+=1 }
            }
            require(glances==2 && d.lead.palm?.phase == .search,"restarted search \(glances)")
            require(d.show().light==Pocket.RGB(r:9,g:3,b:1),"shade")
            d.shade(false)
            d.reach(.back)
            require(d.show().light==nil && d.show().prop == .star,"second light")
            d.reach(.brim)
            require(d.lead.state.facingLeft==left && d.show().owners==1,"wrong brim")
            d.step(180)
            require(d.lead.palm==nil && d.show().light==nil && !d.lead.state.expectingPartner,"hung")
        }
    }
    for cut in 0...5 {
        let d=Desk(cast,v,extra:2)
        d.press()
        if cut==0 { d.step(45) }
        if cut==1 { d.reach(.up);d.step(14) }
        if cut>=2 { d.reach(.lamp);d.step(20);d.shade(true);d.step(cut==2 ? 32:70) }
        if cut>=4 { d.shade(false);d.reach(.back);d.step(cut==4 ? 37:89) }
        let point=CGPoint(x:40,y:32)
        require(d.lead.press(at:point),"hit \(cut)")
        d.lead.drag(by:12)
        require(d.show().light==nil && d.lead.palm==nil,"drag left lamp on \(cut)")
        d.step(44)
        d.lead.release(at:point)
        d.step(160)
        require(!d.lead.toy.recovering && !d.lead.state.dragging && !d.lead.state.expectingPartner,"drag \(cut)")
    }
    for cut in 0...6 {
        let d=Desk(cast,v,extra:2)
        d.press()
        d.reach(.lamp)
        d.step(30)
        switch cut {
        case 0: d.signal=nil
        case 1: d.lead.sleep()
        case 2: d.lead.resetForRest()
        case 3: d.team.removeFirst()
        case 4: d.link.disconnect()
        case 5:
            let hidden=d.link.snapshot(table:nil,solos:d.team,stopped:true,light:d.signal)
            require(hidden.hidden && hidden.light==nil,"lock")
        default:
            d.team[0]=Stage(actor:d.lead.actor,props:cast.props)
        }
        require(d.show().light==nil && d.lead.palm==nil,"stale owner \(cut)")
        d.shade(true)
        require(d.step(85).light==nil,"reconnected stale light \(cut)")
        if cut==1 {
            require(d.show().actors[0].move == .nap,"sleep projection")
            d.lead.wake()
            require(d.step(120).actors[0].move != .nap,"wake projection")
        }
    }
    let d=Desk(cast,v,extra:2)
    d.signal=nil
    d.press()
    require(d.lead.toy.playing && d.lead.palm==nil && d.show().light==nil,"legacy button")
    d.press()
    require(d.lead.toy.boosted,"legacy encore")
    d.team=[]
    d.press()
    require(d.show().hidden,"empty roster")
    let g=Desk(cast,v,extra:2)
    let source=g.lead.actor
    let copy=ActorPackage(actorID:g.team[1].actor.actorID,characterID:"owl",name:"小鹿",
                          behavior:source.behavior,skins:source.skins,hasCrate:false)
    let other=Stage(actor:copy,props:cast.props)
    g.team=[other,g.lead,g.team[2]]
    g.signal=Pocket.LightInput(canSense:false,covered:true)
    g.press()
    g.step(154)
    require(other.palm?.phase == .lamp && g.show().light != nil && g.lead.palm==nil,"new capability")
    g.press()
    require(g.lead.toy.playing && g.lead.palm==nil && other.palm != nil,"duplicate keeper")
    g.team.swapAt(0,2)
    g.step(440)
    require(other.palm?.phase == .back && g.show().focus==g.show().actors[2].id,"reorder and timer")
    print("PASS hand, release, shade, two turns, return, brim × mirror and slow, 6 pickups, 7 interruptions, old board, no board, custom cast, timed return")
}

private func paired(_ cast:Cast,_ visits:Visits,_ board:URL,_ out:URL) throws {
    let desk=Desk(cast,visits,extra:2)
    desk.signal=nil
    let proc=Process(),input=Pipe(),output=Pipe()
    proc.executableURL=board
    proc.standardInput=input
    proc.standardOutput=output
    try proc.run()
    let send=input.fileHandleForWriting,receive=output.fileHandleForReading
    var reader=Pocket.Reader(),ack:Pocket.Status?,seq:UInt32=0
    var film=Data(),frames="",lcd="",phases=[String]()
    let session:UInt32=17
    var projection=Pocket.Show()
    // One rational timebase for 60 Hz SpriteKit, 25 Hz snapshots and
    // 100 Hz firmware slices. Only an accepted H/A pair can shade the lamp.
    for tick in 0..<3000 {
        let time=tick*10/3
        if tick%5==0 {
            desk.update()
            let phase=desk.lead.palm?.phase.rawValue ?? "idle"
            if phases.last != phase { phases.append(phase) }
            let point=desk.lead.palm?.point ?? CGPoint.zero
            frames+="\(time)\t\(phase)\t\(desk.lead.state.facingLeft)\t\(point.x)\t\(point.y)\n"
        }
        guard tick%3==0 else { continue }
        var packet=[UInt8]()
        if tick%12==0,let ack {
            seq+=1
            projection=desk.show()
            if let rgb=projection.light {
                packet=Pocket.lamp(rgb,challenge:ack.challenge,session:session,sequence:seq)
            }
            packet+=Pocket.packet(projection,challenge:ack.challenge,session:session,sequence:seq,tick:UInt32(time))
        }
        let dark=(3300..<5710).contains(time)
        let down=(300..<410).contains(time)
        send.write(Data([dark ? 0:200,down ? 1:0,UInt8(packet.count)]+packet))
        let result=receive.readData(ofLength:516)
        require(result.count==516,"short board response")
        if result[515]>0 {
            for byte in receive.readData(ofLength:Int(result[515])) {
                if let h=reader.read(byte) {
                    if let ack,h.presses != ack.presses { desk.press() }
                    ack=h
                } else if let a=reader.accessory {
                    require(a.challenge==ack?.challenge && a.session==session && a.sequence==ack?.sequence,"unbound")
                    desk.signal=a.input
                }
            }
        }
        if !packet.isEmpty {
            let rgb=projection.light ?? Pocket.RGB(r:0,g:0,b:0)
            require([rgb.r,rgb.g,rgb.b]==Array(result.prefix(3)),"RGB drift at \(time)")
            let pixels=result[3..<515]
            let ink=pixels.reduce(0) { $0+$1.nonzeroBitCount }
            require(ink>0 && projection.actors.count==3,"blank LCD at \(time)")
            film.append(pixels)
            lcd+="\(time)\t\(desk.lead.palm?.phase.rawValue ?? "idle")\t\(dark)\t\(desk.signal?.covered==true)\t\(rgb.r)\t\(rgb.g)\t\(rgb.b)\t\(projection.x)\t\(projection.y)\t\(ink)\n"
        }
    }
    send.closeFile()
    proc.waitUntilExit()
    require(proc.terminationStatus==0 && phases==["idle","hand","up","lamp","search","back","brim","idle"],"cycle \(phases)")
    try film.write(to:out.appendingPathComponent("paired.bin"))
    try ("ms\tphase\tleft\tx\ty\n"+frames).write(to:out.appendingPathComponent("paired-mac.tsv"),atomically:true,encoding:.utf8)
    try ("ms\tphase\tdark\tcovered\tr\tg\tb\tx\ty\tink\n"+lcd).write(to:out.appendingPathComponent("paired-lcd.tsv"),atomically:true,encoding:.utf8)
    print("PASS 10 s coupled, 600 Mac frames, \(seq) LCD frames after handshake, 1000 firmware steps, RGB and panel aligned")
}

@main private enum PalmChecks {
    static func main() throws {
        let args=CommandLine.arguments
        let url=URL(fileURLWithPath:args[1])
        let cast=try Cast(resources:url)
        let visits=try Visits(resources:url)
        checks(cast,visits)
        try paired(cast,visits,URL(fileURLWithPath:args[2]),URL(fileURLWithPath:args[3]))
        try lanternChecks(cast,url)
    }
}
