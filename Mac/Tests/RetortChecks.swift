// SpriteKit scene clocks and real masks. No window, live cursor or OS input.
import SpriteKit

private let display=CGRect(x:0,y:40,width:1512,height:850)
private let roster=["dali","aliu","laojiao"]
private let point=CGPoint(x:40,y:32)

private func check(_ ok:Bool,_ reason:@autoclosure ()->String,line:UInt = #line) {
    guard !ok else { return }
    fflush(stdout)
    FileHandle.standardError.write(Data("FAIL RetortChecks.swift:\(line) \(reason())\n".utf8))
    exit(1)
}

private func paper(_ s:Stage)->Bool {
    guard let layer=s.toy.childNode(withName:"prop_glider") else { return false }
    return s.toy.playing && !s.toy.isHidden && !layer.isHidden
}

private final class Flight {
    var actors=[VisitActor]()
    let v:Visits
    var tick=0
    var landings=[String]()
    var launches=0
    var reverse:Bool
    var initial=[Bool]()
    var middle:Stage { actors[1].stage }
    var dali:Stage { actors[0].stage }
    var lao:Stage { actors[2].stage }
    init(_ cast:Cast,reverse:Bool=false,spacing:CGFloat=144) throws {
        v=try Visits(resources:URL(fileURLWithPath:CommandLine.arguments[1]))
        v.automatic=false
        self.reverse=reverse
        for (i,id) in roster.enumerated() {
            let a=cast.actors.first { $0.characterID==id }!
            let left=i==1 ? reverse : i==0 ? !reverse : reverse
            let s=Stage(actor:a,props:cast.props,facingLeft:left,choose:{$0.lowerBound})
            s.joinVisit={ [weak v] in v?.join($0) ?? false }
            s.update(1000)
            let dx=CGFloat(i-1)*spacing*(reverse ? -1 : 1)
            actors.append(VisitActor(stage:s,origin:CGPoint(x:710+dx,y:80)))
            initial.append(left)
        }
    }
    func shift(_ index:Int,_ dx:CGFloat,_ dy:CGFloat) {
        let old=actors[index]
        actors[index]=VisitActor(stage:old.stage,origin:CGPoint(x:old.origin.x+dx,y:old.origin.y+dy))
    }
    var note:String {
        "tick \(tick), return \(v.returning), age \(v.age ?? -999), launches \(launches), landings \(landings), roles \(actors.map{ String(describing:$0.stage.toy.role) })"
    }
    func advance(_ count:Int=1) {
        for _ in 0..<count {
            tick+=1
            for a in actors { a.stage.update(1000+Double(tick)/60) }
            if !v.engaged { continue }
            let air=v.air.showing,hit=v.landed
            v.step(actors,screen:display)
            if !air && v.air.showing { launches+=1 }
            if !hit && v.landed {
                let id = !v.returning ? "dali" : v.stolen ? "aliu" : "laojiao"
                let s=actors.first { $0.id==id }!.stage
                check(!v.air.showing && paper(s) && s.toy.sample==30,"contact \(id) \(note)")
                landings.append(id)
            }
        }
    }
    func wait(_ reason:String,limit:Int=1400,until:()->Bool) {
        for _ in 0..<limit {
            if until() { return }
            advance()
        }
        check(until(),"\(reason) \(note)")
    }
    func queue(_ ending:PlaneEnding) {
        check(v.request([.plane],ending:ending),"request \(note)")
        wait("first arrival") { v.landed }
    }
    func start(_ ending:PlaneEnding) {
        queue(ending)
        wait("no return") { v.returning }
        check(dali.toy.role == .retort && dali.toy.sample==103 && paper(dali),"retort seam \(note)")
        check(dali.state.facingLeft==reverse && lao.state.facingLeft != reverse,"pair direction \(note)")
    }
    func seek(_ age:Int) {
        wait("age \(age)") { v.returning && v.age==Double(age) }
    }
    func end(_ expected:[String],restored:Bool=false) {
        wait("cleanup") { !v.engaged }
        check(landings==expected && !v.air.showing,"wanted \(expected) \(note)")
        check(actors.allSatisfy { !$0.stage.state.expectingPartner && !$0.stage.state.watchingPlane },"stale reservation \(note)")
        wait("posture leaked",limit:540) {
            actors.allSatisfy {
                let s=$0.stage
                return !s.toy.recovering && s.toy.role==nil && !s.state.dragging && !s.pressed && !s.state.turning
            }
        }
        if restored {
            wait("facing not restored",limit:100) {
                zip(actors,initial).allSatisfy { !$0.0.stage.state.turning && $0.0.stage.state.facingLeft==$0.1 }
            }
        }
    }
}

private func normal(_ cast:Cast,_ ending:PlaneEnding,_ reversed:Bool,_ slow:Bool) throws {
    let f=try Flight(cast,reverse:reversed)
    if slow { f.lao.state.slow=true }
    if reversed { check(f.dali.wear("night"),"night") }
    f.start(ending)
    let intercepted=ending == .intercept
    let track=f.v.route!
    let receiver=intercepted ? f.middle : f.lao
    let end=intercepted ? track.crossing! : track.ticks
    let socket=receiver.skin.visits!.reply!.socket
    let at=socket.point(f.actors[intercepted ? 1 : 2].origin,!reversed)
    let u=CGFloat(end)/CGFloat(track.ticks)
    let spot=track.point(u)
    check(hypot(spot.x-at.x,spot.y-at.y)<0.001 && abs(track.angle(u)-(180-socket.angle))<0.01,"crossing socket \(f.note)")
    while f.v.returning && !f.v.landed {
        let age=f.v.age!
        check(f.v.air.showing==(age>=0) && paper(f.dali)==(age<0),"release \(f.note)")
        if age>=Double(end-socket.cue) {
            check(receiver.state.facingLeft != reversed && !receiver.state.turning && receiver.toy.role == .reply,"not facing plane \(f.note)")
            check(receiver.toy.time==age-Double(end-socket.cue) && !paper(receiver),"early prop \(f.note)")
        }
        if age == -15 || age==1 {
            let before=f.dali.toy.time
            let next=f.dali.skin.skinID=="night" ? "classic":"night"
            check(f.dali.wear(next) && f.dali.skin.skinID==next && f.dali.toy.time==before,"costume seam")
            let h=f.dali.skin.visits!.reply!.book
            let texture=h.ordinary[f.dali.toy.sample].first { $0.name=="dali" }!
            let node=f.dali.toy.childNode(withName:"dali") as? SKSpriteNode
            check(node?.texture === h.bank[texture.id],"stale texture")
        }
        f.advance()
    }
    check(f.v.landed && f.v.stolen==intercepted && f.launches==2,"wrong arrival \(f.note)")
    if intercepted {
        f.advance(131)
        check(paper(receiver) && f.lao.toy.role==nil && !f.lao.state.expectingPartner,"hat or idle foreman \(f.note)")
    }
    f.end(["dali",receiver.actor.characterID],restored:true)
}

private func drag(_ cast:Cast,_ intercepted:Bool,_ target:Int,_ age:Int) throws {
    let f=try Flight(cast,reverse:target==0)
    f.start(intercepted ? .intercept:.retort)
    let end=intercepted ? f.v.route!.crossing! : f.v.route!.ticks
    let n=target==0 ? age : end+age
    f.seek(n)
    let stage=f.actors[target].stage
    let acting=stage.toy.playing
    check(stage.press(at:point),"press at \(target) \(age) \(f.note)")
    stage.drag(by:6)
    check(stage.state.dragging && !stage.toy.playing && stage.toy.recovering==acting,"pickup \(target) \(age) \(f.note)")
    f.shift(target,6,10)
    for j in 1...20 {
        f.advance()
        check(stage.toy.recovering==(acting && j<9),"recovery step \(j) \(f.note)")
    }
    check(stage.state.motion == .swing,"no swing \(f.note)")
    stage.release(at:point)
    let missed=(target==0 && n<0) || (target==2 && n<end)
    let caught=intercepted && (target != 1 || n>=end)
    f.end(missed ? ["dali"]:["dali",caught ? "aliu":"laojiao"])
}

private func taps(_ cast:Cast) throws {
    for i in [0,1] {
        let f=try Flight(cast)
        f.queue(.pocket)
        f.advance(43)
        let s=f.actors[i].stage
        if i==1 { check(s.visitReady && s.state.watchingPlane,"missed tap during idle habit at \(f.note)") }
        check(s.press(at:point),"press \(i) \(f.note)")
        s.release(at:point)
        f.end(["dali",i==0 ? "laojiao":"aliu"],restored:true)
    }
    let f=try Flight(cast)
    f.start(.retort)
    f.seek(-55)
    check(f.middle.press(at:point),"tap while winding up")
    f.middle.release(at:point)
    f.end(["dali","aliu"],restored:true)
    print("PASS actual stage presses on the hat, on the middle actor, and during windup")
}

private func interruptions(_ cast:Cast) throws {
    for i in 0...2 {
        for op in ["shift","pause","face"] {
            let f=try Flight(cast)
            f.start(i==1 ? .intercept:.retort)
            f.seek(i==0 ? -1 : (i==1 ? f.v.route!.crossing! : f.v.route!.ticks)-1)
            let s=f.actors[i].stage
            let old=s.toy.time
            let turn = !s.state.facingLeft
            switch op {
            case "pause":s.pause(true)
            case "face":s.face(left:turn)
            default:f.shift(i,0,60)
            }
            f.advance(16)
            if op=="pause" {
                check(s.toy.time==old,"paused actor moved \(f.note)")
                s.pause(false)
            }
            f.end(i==1 ? ["dali","laojiao"]:["dali"])
            if op=="face" {
                f.wait("turn lost") { s.state.facingLeft==turn && !s.state.turning }
            }
        }
    }
    print("PASS same-facing relocation, pause, requested direction on each of three actors one tick before contact or release")
}

private func fallback(_ cast:Cast) throws {
    for reason in ["sleep","busy","away","out of line","disabled","paused"] {
        let f=try Flight(cast)
        let mid=f.middle
        if reason=="sleep" { mid.sleep() }
        if reason=="away" { f.actors.remove(at:1) }
        if reason=="out of line" { f.shift(1,0,26) }
        if reason=="disabled" { mid.state.setPointer(false) }
        if reason=="paused" { mid.pause(true) }
        f.queue(.intercept)
        if reason=="busy" { mid.perform();check(mid.toy.playing && mid.toy.role==nil,"solo did not start") }
        f.end(["dali","laojiao"])
        if reason=="sleep" { check(mid.state.sleeping,"woke the bystander") }
        if reason=="paused" { check(mid.playbackPaused,"unpaused the bystander") }
    }
    print("PASS fallback to foreman for sleeper, ongoing solo, absent, out of reach, pointer off or paused middle actor")
}

private func rate(_ cast:Cast) throws {
    for intercepted in [false,true] {
        let f=try Flight(cast)
        f.start(intercepted ? .intercept:.retort)
        let end=intercepted ? f.v.route!.crossing! : f.v.route!.ticks
        let catcher=intercepted ? f.middle:f.lao
        f.seek(end-31)
        catcher.state.slow=true
        f.advance()
        catcher.state.slow=false
        f.advance(30)
        check(f.v.air.showing && !f.v.landed && catcher.toy.sample==29,"early half step \(f.note)")
        f.dali.state.slow=true
        f.advance()
        check(f.v.landed && f.v.stolen==intercepted,"skipped handoff \(f.note)")
        f.dali.state.slow=false
        f.end(["dali",catcher.actor.characterID])
    }
    print("PASS odd half tick across both reply lead-ins and touchdown")
}

private func edges(_ cast:Cast) throws {
    // The last input before the jump is valid. After that point it must
    // never steal the plane without the anticipation and takeoff frames.
    for lead in [31,30] {
        let f=try Flight(cast,reverse:true,spacing:320)
        f.start(.retort)
        f.seek(f.v.route!.crossing!-lead)
        check(f.middle.press(at:point),"late tap \(f.note)")
        f.middle.release(at:point)
        f.end(["dali",lead==31 ? "aliu":"laojiao"])
    }
    for dy:CGFloat in [16,17,-16,-17] {
        let f=try Flight(cast,reverse:dy<0,spacing:118)
        f.shift(1,0,dy)
        f.start(.intercept)
        f.end(["dali",abs(dy)<=16 ? "aliu":"laojiao"])
    }
    print("PASS one tick either side of the jump deadline, minimum spacing, positive and negative height boundaries")
}

private func stop(_ cast:Cast) throws {
    for offset in [-52,-18,-1,0,66,131] {
        let f=try Flight(cast)
        f.start(.intercept)
        f.seek(f.v.route!.crossing!+offset)
        f.v.stop()
        for a in f.actors { a.stage.resetForRest() }
        f.advance(90)
        check(!f.v.engaged && !f.v.air.showing && f.actors.allSatisfy {
            !$0.stage.toy.playing && !$0.stage.state.expectingPartner && !$0.stage.state.watchingPlane
        },"rest leaked \(f.note)")
        f.landings=[]
        f.start(.retort)
        f.end(["dali","laojiao"])
    }
    print("PASS six stop, reset and replay cases from windup through hat salute")
}

@main struct RetortChecks {
    static func main() throws {
        let cast=try Cast(resources:URL(fileURLWithPath:CommandLine.arguments[1]))
        for ending in [PlaneEnding.intercept,.retort] {
            for reversed in [false,true] {
                for slow in [false,true] {
                    try autoreleasepool { try normal(cast,ending,reversed,slow) }
                }
            }
        }
        print("PASS both endings, directions, exact sockets, normal and slow clocks, costume swaps during and after windup, facing restoration")
        try rate(cast)
        for intercepted in [false,true] {
            for n in [-1,0,8] { try autoreleasepool { try drag(cast,intercepted,0,n) } }
            for n in [-18,-1,0,1,46,83,110] { try autoreleasepool { try drag(cast,intercepted,intercepted ? 1:2,n) } }
        }
        print("PASS 20 drag interrupts across release, jump, impact, sneeze, folding and hat toss")
        try interruptions(cast)
        try fallback(cast)
        try stop(cast)
        try taps(cast)
        try edges(cast)
    }
}
