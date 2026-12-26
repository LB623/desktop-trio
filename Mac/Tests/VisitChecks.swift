// Real scene clocks, masks and packaged outfits, with no window or event tap.
import SpriteKit

private let screen=CGRect(x:0,y:40,width:1512,height:850)
private let away=CGPoint(x:-800,y:-800)
private let team=["dali","aliu","laojiao"]

private func check(_ ok:Bool,_ reason:@autoclosure ()->String,line:UInt = #line) {
    if !ok {
        fflush(stdout)
        FileHandle.standardError.write(Data("FAIL VisitChecks.swift:\(line) \(reason())\n".utf8))
        exit(1)
    }
}

// Use the initial positions and real idle/active timer cadence from Player.
private final class Clock {
    let visits:Visits
    var actors=[VisitActor]()
    var tick=0
    var invitations=[Visit]()
    var departures=[Visit]()
    var deliveries=[Visit]()
    var first=0
    var diagnostic=""
    init(_ cast:Cast,auto:Bool=false,guest:Bool=false,reverse:Bool=false,upper:Bool=false) throws {
        visits=try Visits(resources:URL(fileURLWithPath:CommandLine.arguments[1]))
        if !auto { visits.automatic=false }
        let area=Placement.playArea(screen)
        for id in team+(guest ? ["xiaoman"] : []) {
            let actor=cast.actors.first { $0.characterID==id }!
            let dx=CGFloat(actors.count-1)*Placement.spacing*(reverse ? -1 : 1)
            let placement=Placement(saved:[(area.width/2+dx-40)/(area.width-80),2/(area.height-102)])
            let left=Facing.auto.looksLeft(at:placement.preferred(in:area),in:area,current:false)
            let s=Stage(actor:actor,props:cast.props,facingLeft:left,choose:{ upper ? $0.upperBound : $0.lowerBound })
            s.joinVisit={ [weak visits] in visits?.join($0) ?? false }
            s.pointer={ away }
            s.update(1000)
            actors.append(VisitActor(stage:s,origin:placement.restore(in:area,wide:false,left:left)))
        }
    }
    subscript(_ id:String)->Stage { actors.first { $0.id==id }!.stage }
    func step(_ count:Int=1) {
        for _ in 0..<count {
            tick+=1
            for a in actors { a.stage.update(1000+Double(tick)/60) }
            let v=visits
            guard v.engaged || v.automatic && tick%6==0 else { continue }
            let old=v.playing,age=v.age,hit=v.landed
            v.step(actors,screen:screen,idleTicks:6)
            if let k=v.playing {
                if old==nil {
                    if first==0 { first=tick }
                    invitations.append(k)
                }
                if let age,age<0,(v.age ?? -1)>=0 { departures.append(k) }
                if !hit && v.landed { deliveries.append(k) }
            } else if let old,!hit {
                diagnostic="\(old) cancelled at tick \(tick), age \(String(describing:age)), receiver \(self[old.receiver].state.motion)"
            }
        }
    }
    func wait(_ n:Int=900,_ reason:String,until:()->Bool) {
        for _ in 0..<n {
            if until() { return }
            step()
        }
        check(until(),"\(reason) tick \(tick) launched \(departures), delivered \(deliveries) \(diagnostic)")
    }
    func start(_ k:Visit) {
        check(visits.request([k]),"\(k) queue")
        wait(160,"\(k) launch") { visits.route != nil }
    }
    func finish() {
        wait(2100,"visits failed to finish") { !visits.engaged }
        check(!visits.air.showing && actors.allSatisfy { !$0.stage.state.expectingPartner },"orphaned prop or actor")
    }
}

private func defaults(_ cast:Cast) throws {
    for upper in [false,true] {
        let c=try Clock(cast,auto:true,upper:upper)
        c.wait(480,"automatic first invitation") { c.visits.playing != nil }
        c.finish()
        check(c.invitations == [.plane] && c.departures == [.plane,.plane] && c.deliveries == c.departures,"first automatic \(c.first), \(c.invitations), \(c.diagnostic)")
        print("PASS first automatic after split at",c.first,"delivered and cleared by",c.tick,"upper habits",upper)
    }
}

private func layer(_ s:Stage,_ name:String)->SKSpriteNode? {
    guard let node=s.toy.childNode(withName:name) as? SKSpriteNode,!node.isHidden,!s.toy.isHidden else { return nil }
    return node
}

private func outfit(_ s:Stage,_ skin:String) {
    let old=s.toy.time
    check(s.wear(skin) && s.skin.skinID==skin && old==s.toy.time,"changing costume skipped a beat")
    let clip=s.skin.visits!.clip(s.toy.role!).book
    let piece=clip.ordinary[s.toy.sample].first { $0.name=="dali" }!
    check(layer(s,"dali")?.texture === clip.bank[piece.id],"stale costume \(skin) frame \(s.toy.sample)")
}

// Check the held and received objects against the visible body's mask,
// including negative local coordinates above the helmet and behind the hand.
private func handoffMask(_ s:Stage,_ prop:String) {
    let book=s.skin.visits!.clip(s.toy.role!).book
    let parts=book.ordinary[s.toy.sample].filter {
        !$0.name.hasPrefix("fx_") && !$0.name.lowercased().contains("shadow")
    }
    var exposed=0
    for y in stride(from:-128,to:204,by:3) {
        for x in stride(from:-60,to:224,by:3) {
            var held=false,other=false
            for p in parts where book.bank.hit(p.id,x-p.x,y-p.y) {
                if p.name==prop { held=true } else { other=true }
            }
            if held && !other { exposed+=1 }
            let col=s.state.facingLeft ? Int(4*Placement.pivot)-1-x : x
            let point=CGPoint(x:(CGFloat(col)+0.5)/2,y:(CGFloat(y)+0.5)/2)
            check(s.hit(point)==(held || other),"\(prop) hit discrepancy \(point)")
        }
    }
    check(exposed>0,"no independent \(prop) pixels")
}

private func single(_ cast:Cast,_ k:Visit,_ reverse:Bool,_ slow:Bool) throws {
    let c=try Clock(cast,reverse:reverse)
    let v=c.visits, a=c[k.sender],b=c[k.receiver]
    let original=c.actors.map { $0.stage.state.facingLeft }
    if slow { (reverse ? a : b).state.slow=true }
    if reverse { check(c["dali"].wear("night"),"missing night") }
    c.start(k)
    let path=v.route!
    let prop=k == .plane ? "prop_glider" : k == .star ? "prop_star" : "prop_bubble"
    check(a.state.facingLeft != b.state.facingLeft && !a.state.turning && !b.state.turning,"not facing each other")
    check(!v.request([k]) && !v.request([]),"double booking")
    let inc=slow ? 2 : 1
    let out=path.out.cue,land=out+path.ticks,ready=land-path.into.cue
    let end=ready+b.skin.visits!.receive.book.ordinary.count
    for n in 0..<(end*inc) {
        if n>0 { c.step() }
        let i=n/inc
        check(v.playing==k && v.age==Double(n)/Double(inc)-Double(out),"\(k) time at \(n): \(c.diagnostic)")
        check(v.air.showing==(out..<land).contains(i) && v.landed==(i>=land),"\(k) wrong air interval \(n)")
        if i<a.skin.visits!.send.book.ordinary.count {
            check(a.toy.role == .sender && a.toy.sample==i && !a.toy.open,"\(k) sender \(n)")
        } else { check(a.toy.role==nil,"\(k) sender held past end") }
        if i<ready { check(!b.toy.playing,"early catcher") }
        else { check(b.toy.role == .receiver && b.toy.sample==i-ready && !b.toy.open,"\(k) receiver at \(n)") }
        if i==out-1 || i==out { check((layer(a,prop) != nil)==(i<out),"\(k) prop release") }
        if i==land-1 || i==land { check((layer(b,prop) != nil)==(i==land),"\(k) prop catch") }
        if n==(out-1)*inc { handoffMask(a,prop) }
        if n==land*inc { handoffMask(b,prop) }
        if n==out*inc { check(v.air.point==path.start,"\(k) wrong origin") }
        if k != .bubble && n==(k == .plane ? land+3 : out-10)*inc {
            let d=c["dali"]
            outfit(d,reverse ? "classic" : "night")
            outfit(d,reverse ? "night" : "classic")
        }
    }
    c.step()
    check(!v.engaged && c.deliveries==[k] && c.departures==[k],"\(k) did not finish exactly once")
    c.finish()
    c.wait(170,"restore directions") { zip(c.actors,original).allSatisfy {
        !$0.0.stage.state.turning && $0.0.stage.state.facingLeft==$0.1
    }}
}

private func relay(_ cast:Cast) throws {
    let c=try Clock(cast,guest:true)
    let guest=c["xiaoman"]
    check(guest.acceptsVisits && guest.actor.skins.allSatisfy {
        $0.visits==nil && $0.visitClip(.sender,for:.firefly) != nil
    },"guest can only dispatch her own lantern")
    let list=Visit.trio
    check(c.visits.request(list),"relay queue")
    let outsider=c["aliu"]
    outsider.perform()
    guest.state.gesture(.helmet)
    c.step(45)
    check(outsider.toy.role==nil && outsider.toy.sample==45 && outsider.toy.playing && guest.state.motion == .helmet,"relay froze spectator")
    check(c.visits.playing == .plane,"plane missing during independent performance")
    let p=CGPoint(x:40,y:29)
    check(guest.press(at:p),"guest press")
    guest.drag(by:-3)
    c.step(115)
    check(guest.state.dragging && guest.state.motion == .swing,"guest drag during plane")
    guest.release(at:p)
    c.finish()
    check(c.invitations==list && c.departures==list && c.deliveries==list,"relay incomplete \(c.deliveries) \(c.diagnostic)")
    check(!guest.pressed && !guest.state.dragging && !guest.toy.playing,"guest took part")
    print("PASS ordered relay",c.deliveries.map(\.art),"elapsed ticks",c.tick,"independent solo + fourth actor drag")
}

private enum Cut:CaseIterable { case start,windup,throwing,midair,waiting,justBefore,contact,late }
private func drag(_ cast:Cast,_ k:Visit,_ sender:Bool,_ cut:Cut) throws {
    let c=try Clock(cast,reverse:sender)
    let label="\(k) \(sender ? "sender" : "receiver") \(cut)"
    if sender { check(c["dali"].wear("night"),label) }
    c.start(k)
    let v=c.visits, path=v.route!
    let a=c[k.sender],b=c[k.receiver],s=sender ? a : b
    let out=path.out.cue,land=out+path.ticks
    let n:Int
    switch cut {
    case .start: n=1
    case .windup: n=out-1
    case .throwing: n=out
    case .midair: n=out+8
    case .waiting: n=land-path.into.cue+3
    case .justBefore: n=land-1
    case .contact: n=land
    case .late: n=land+45
    }
    c.step(n)
    check(v.playing==k && !s.pressed,"\(label) already stopped \(c.diagnostic)")
    let p=CGPoint(x:40,y:32)
    let toy=s.toy.playing
    check(s.press(at:p),"\(label) press")
    s.drag(by:sender ? -3 : 3)
    check(s.state.dragging && !s.toy.playing && s.toy.recovering==toy,"\(label) pickup")
    let wasFlying=v.air.showing
    for j in 1...20 {
        c.step()
        check(s.toy.recovering==(toy && j<9) && s.hit(p),"\(label) recovery \(j)")
        if !sender && wasFlying {
            check(v.air.showing==(j<=10),"\(label) air fade \(j)")
        }
        if !sender && n<out {
            check(a.toy.role==nil && a.toy.playing && a.toy.sample==n+j-1,"\(label) failed to resume solo \(j)")
        }
    }
    check(s.state.motion == .swing,"\(label) no suspended pose")
    s.release(at:p)
    c.finish()
    let expected=(sender ? n>=out : n>=land)
    check(c.deliveries==(expected ? [k] : []) && c.departures==(n>=out ? [k] : []),"\(label) wrong delivery \(c.deliveries)")
    c.wait(350,label+" stuck after drag") {
        !s.state.dragging && !s.pressed && !s.toy.recovering && !a.toy.playing && !b.toy.playing &&
        !s.state.turning && ![Motion.land,.pickup,.swing].contains(s.state.motion)
    }
}

// Toggle on an odd half-tick just before the receiver enters, then switch
// back before impact. There must be no one-tick gap in prop ownership.
private func changeRate(_ cast:Cast) throws {
    for k in Visit.trio {
        let c=try Clock(cast)
        c.start(k)
        let v=c.visits,b=c[k.receiver],path=v.route!
        c.step(path.out.cue+path.ticks-path.into.cue-1)
        b.state.slow=true
        c.step()
        b.state.slow=false
        c.step(path.into.cue)
        check(v.air.showing && !v.landed && b.toy.sample==path.into.cue-1,"\(k) early catch during rate change")
        b.state.slow=true
        c.step()
        check(v.landed && !v.air.showing && b.toy.sample==path.into.cue,
              "\(k) transfer gap at age \(String(describing:v.age)) catcher \(b.toy.time), cue \(path.into.cue)")
        c.finish()
    }
    print("PASS half-tick playback changes before approach and impact")
}

private func busy(_ cast:Cast) throws {
    let c=try Clock(cast)
    c.step(320)
    check(c.invitations.isEmpty,"manual-only played automatically")
    let a=c["dali"],b=c["aliu"],v=c.visits
    c.wait(100,"solo setup") { a.visitReady && b.visitReady }
    b.perform()
    check(v.request([.star]),"request during solo")
    c.step(40)
    check(v.playing==nil && b.toy.sample==40 && b.toy.role==nil,"request cut into existing solo")
    c.finish()
    check(c.deliveries==[.star],"request did not retry after solo \(c.diagnostic)")
    let w=try Clock(cast)
    let d=w["dali"]
    d.state.slow=true
    d.perform()
    check(w.visits.request([.star]),"wait for slow solo")
    w.step(300)
    check(!w.visits.engaged && w.invitations.isEmpty && d.toy.sample==150,"wait timeout hijacked slow actor")
    w.step(190)
    check(!w.visits.engaged && !d.toy.playing && w.invitations.isEmpty,"late replay after timeout")

    let r=try Clock(cast,guest:true)
    let lead=r["dali"]
    func refused(_ why:String) {
        check(r.visits.request([.plane]),"queue \(why)")
        r.step()
        check(!r.visits.engaged && r.invitations.isEmpty,"ignored \(why)")
    }
    lead.setBox(true)
    lead.state.call(true)
    r.step(35)
    check(lead.state.motion == .approach,"crate approach")
    refused("crate job")
    lead.state.call(false)
    lead.setBox(false)
    r.wait(550,"crate return") { lead.visitReady }
    lead.pause(true)
    refused("pause")
    lead.pause(false)
    lead.state.setPointer(false)
    refused("pointer disabled")
    lead.state.setPointer(true)
    lead.prepareToGather()
    refused("gathering")
    lead.endGather()
    lead.sleep()
    refused("sleep request")
    r.step(210)
    refused("sleeping")
    r.actors.removeAll { $0.id=="dali" }
    refused("absent actor with fourth actor in borrowed costume")
    print("PASS manual-only, wait for solo, expire without replay, reject crate call, pause, disabled input, gathering, nap and missing actor")
}

private func interrupt(_ cast:Cast) throws {
    for sender in [true,false] {
        let c=try Clock(cast)
        c.start(.plane)
        let v=c.visits,p=v.route!
        let s=c[sender ? "laojiao" : "dali"]
        c.step(p.out.cue+p.ticks-9)
        let frozen=s.toy.time
        s.pause(true)
        c.step(24)
        check(s.toy.time==frozen && s.playbackPaused,"paused visit drift")
        s.pause(false)
        c.finish()
        c.wait(190,"stuck pause") { !s.toy.playing }
        check(c.deliveries==(sender ? [.plane] : []),"pause during flight sender=\(sender)")
    }
    for sender in [true,false] {
        let c=try Clock(cast)
        c.start(.star)
        let p=c.visits.route!,s=c[sender ? "dali" : "aliu"]
        c.step(p.out.cue+3)
        let left = !s.state.facingLeft
        s.face(left:left)
        c.finish()
        c.wait(210,"requested turn lost") { s.state.facingLeft==left && !s.state.turning }
        check(c.deliveries==(sender ? [.star] : []),"changed direction during flight sender=\(sender)")
    }
    let c=try Clock(cast)
    check(c.visits.request(Visit.trio),"interrupted relay queue")
    c.wait(140,"relay setup") { c.visits.air.showing }
    c["dali"].sleep()
    c.finish()
    c.step(400)
    check(c.invitations==[.plane] && c.deliveries.isEmpty && c["dali"].state.sleeping,"cancelled relay skipped to next act")
    print("PASS mid-flight pause and turn on either side, sleeper cancels remaining queue")
}

private func rest(_ cast:Cast) throws {
    for phase in 0...2 {
        let c=try Clock(cast)
        let v=c.visits
        check(v.request(Visit.trio),"queue before rest")
        c.wait(180,"rest setup") { v.route != nil }
        let p=v.route!
        c.step([11,p.out.cue+3,p.out.cue+p.ticks+12][phase])
        check(v.playing == .plane,"rest not mid-visit")
        v.stop()
        for a in c.actors { a.stage.resetForRest() }
        c.step(390)
        check(!v.engaged && !v.air.showing && c.invitations==[.plane],"rest stale air or queue")
        check(c.actors.allSatisfy {
            let s=$0.stage
            return !s.toy.playing && !s.toy.recovering && !s.state.dragging && !s.state.expectingPartner
        },"stale role after rest")
        c.start(.bubble)
        c.finish()
        check(c.deliveries.last == .bubble,"failed to request again after rest")
    }
    print("PASS stop, rest reset, resume and reinvite before, during and after flight")
}

private func longSleep(_ cast:Cast) throws {
    let c=try Clock(cast,auto:true)
    for a in c.actors {
        let id=a.id
        a.stage.sleep(delay:id=="aliu" ? 0 : id=="dali" ? 37 : 78)
    }
    c.step(290)
    let ages=c.actors.map { $0.stage.state.dreamAge }
    check(Set(ages).count==3,"staggered naps lost")
    let pointer=[CGPoint(x:40,y:16),CGPoint(x:41,y:33),CGPoint(x:232,y:74),away]
    for chunk in 0..<540 {
        autoreleasepool {
            for a in c.actors { a.stage.pointer={ pointer[chunk%pointer.count] } }
            for n in 1...200 {
                c.step()
                for (i,a) in c.actors.enumerated() {
                    let s=a.stage
                    check(s.state.sleeping && s.state.dreamAge==ages[i]+Double(chunk*200+n) &&
                          !s.toy.playing && !s.state.expectingPartner && s.dream.available,"sleep interrupted \(a.id) at \(c.tick)")
                }
            }
        }
    }
    check(!c.visits.engaged && c.invitations.isEmpty,"automatic requests woke sleepers")
    c["aliu"].wake()
    c.step(110)
    check(c["dali"].state.sleeping && !c["aliu"].state.sleeping && c["laojiao"].state.sleeping,"wake leaked across sleepers")
    print("PASS 3 × 108000 offscreen sleep ticks, automatic on, moving synthetic pointer, uninterrupted dream clocks, one wakes alone")
}

private func moveWithoutTurning(_ cast:Cast) throws {
    for kind in Visit.trio {
        for before in [true,false] {
            let c=try Clock(cast)
            c.start(kind)
            let path=c.visits.route!
            c.step(path.out.cue+(before ? -1 : path.ticks-4))
            let id=before ? kind.sender : kind.receiver
            let i=c.actors.firstIndex { $0.id==id }!
            let old=c.actors[i]
            let origin=CGPoint(x:old.origin.x,y:old.origin.y+150)
            c.actors[i]=VisitActor(stage:old.stage,origin:origin)
            c.step()
            check(c.visits.playing==nil && c.deliveries.isEmpty,"stale position accepted")
            c.finish()
            c.step(260)
            check(!old.stage.toy.playing && c.deliveries.isEmpty,"ghost hit after move")
        }
    }
    let c=try Clock(cast,reverse:true)
    c.start(.plane)
    let a=c["laojiao"],b=c["dali"]
    c.visits.rememberFacing(a,left:a.state.facingLeft)
    c.visits.rememberFacing(b,left:b.state.facingLeft)
    c.finish()
    c.step(90)
    check(!a.state.facingLeft && b.state.facingLeft,"manual change overridden")
    print("PASS six same-facing relocations, no ghost delivery, user direction preserved")
}

@main struct VisitChecks {
    static func main() throws {
        let cast=try Cast(resources:URL(fileURLWithPath:CommandLine.arguments[1]))
        try moveWithoutTurning(cast)
        try defaults(cast)
        try busy(cast)
        try interrupt(cast)
        try rest(cast)
        try longSleep(cast)
        try changeRate(cast)
        for k in Visit.trio {
            for reverse in [true,false] {
                for slow in [true,false] {
                    try autoreleasepool { try single(cast,k,reverse,slow) }
                }
            }
            print("PASS",k.art,"both directions, normal, slower sender or receiver, shared clock, release and catch masks")
        }
        try relay(cast)
        for k in Visit.trio {
            for sender in [false,true] {
                for cut in Cut.allCases {
                    try autoreleasepool { try drag(cast,k,sender,cut) }
                }
            }
            print("PASS",k.art,"16 drag interruptions at windup, release, flight, catch and recovery")
        }
    }
}
