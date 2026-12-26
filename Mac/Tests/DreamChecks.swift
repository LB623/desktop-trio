// In-memory only. No app delegate, event source, view or window is linked in.
import SpriteKit

private let trio=["dali","aliu","laojiao"]
private let away=CGPoint(x:-800,y:-800)
private let lower:(ClosedRange<Double>)->Double = { $0.lowerBound }

private func check(_ value:Bool,_ message:@autoclosure ()->String,line:UInt = #line) {
    if !value {
        FileHandle.standardError.write(Data("FAIL DreamChecks.swift:\(line) \(message())\n".utf8))
        exit(1)
    }
}

private func actor(_ cast:Cast,_ id:String)->ActorPackage {
    guard let a=cast.actors.first(where:{ $0.characterID==id }) else {
        fatalError("Missing character \(id)")
    }
    return a
}

// This loop must never request a texture. Sample real 60 Hz simulation steps
// instead of jumping the clock, since Interaction deliberately clamps late ticks.
private func longSleep(_ cast:Cast) {
    var group=[Interaction]()
    var starts=[Int]()
    for id in trio {
        let a=actor(cast,id)
        var s=Interaction(clips:a.standard.atlas.clip.clips,behavior:a.behavior,
                          showBox:a.hasCrate,facingLeft:id=="laojiao",choose:lower)
        var count=0
        while !s.sleeping && count<60*100 {
            s.tick(point:away,interval:1/60,hz:60)
            count+=1
        }
        check(s.sleeping,"\(id) missed natural nap")
        starts.append(count)
        group.append(s)
    }
    check(Set(starts).count==trio.count,"natural naps all started together")
    let ticks=30*60*60
    for n in 0..<ticks {
        let phase=n%1200
        let p:CGPoint
        switch phase {
        case 0..<140: p=CGPoint(x:phase-30,y:17)
        case 140..<400: p=CGPoint(x:47,y:12)
        case 400..<640: p=CGPoint(x:51,y:36)
        case 640..<800: p=CGPoint(x:235,y:77)
        default: p=CGPoint(x:112,y:43)
        }
        for j in group.indices {
            group[j].tick(point:p,interval:1/60,hz:60)
            let s=group[j],nap=s.clips["nap"]!
            check(s.sleeping && (0..<nap[1]).contains(s.index-nap[0]),"\(trio[j]) woke or left nap atlas at \(n)")
            if n>190 {
                check(s.snore != nil && s.dreamAge==Double(n+1-135),"\(trio[j]) reset breath at \(n)")
            }
        }
    }
    print("PASS 3 × 108000 sleeping ticks with cursor crossings, hat, face, crate and stationary dwell. Natural onset ticks",starts)
    for which in group.indices {
        for drag in [false,true] {
            var copy=group
            copy[which].contact(at:CGPoint(x:41,y:49))
            if drag { copy[which].beginDrag() }
            var sawTransition=false
            for _ in 0..<70 {
                for j in copy.indices {
                    copy[j].tick(point:away,interval:1/60,hz:60)
                    check(copy[j].sleeping == (j != which),"contact leaked from \(which) to \(j)")
                }
                if copy[which].motion == (drag ? .swing : .wake) { sawTransition=true }
            }
            check(sawTransition,"\(trio[which]) missing wake/drag transition")
            if drag { copy[which].endDrag(at:away) }
            for _ in 0..<80 { copy[which].tick(point:away,interval:1/60,hz:60) }
            check(copy[which].canPlay && !copy[which].dragging,"\(trio[which]) stuck after waking")
        }
        var turn=group[which]
        let desired = !turn.facingLeft
        turn.face(left:desired)
        for _ in 0..<160 { turn.tick(point:away,interval:1/60,hz:60) }
        check(turn.facingLeft==desired && !turn.turning && !turn.sleeping,"\(trio[which]) turn during sleep")
    }
    var lead=group[0]
    lead.call(true)
    for _ in 0..<370 { lead.tick(point:away,interval:1/60,hz:60) }
    check(!lead.sleeping && lead.motion == .hold,"crate call failed: \(lead.motion)")
    print("PASS each press/drag wakes only its owner. Turns complete and the crate call reaches hold")
}

private final class Clock {
    let stage:Stage
    var n=0
    init(_ cast:Cast,_ id:String,_ left:Bool=false) {
        stage=Stage(actor:actor(cast,id),props:cast.props,facingLeft:left,choose:lower)
        stage.pointer={ away }
        stage.update(1000)
    }
    func advance(_ count:Int=1) {
        for _ in 0..<count {
            n+=1
            stage.update(1000+Double(n)/60)
        }
    }
    func seek(_ target:Int) {
        let t=stage.toy
        check(t.playing && t.sample<=target,"\(stage.actor.name) expected playing before \(target)")
        advance(target-t.sample)
        check(t.playing && t.sample==target,"\(stage.actor.name) got \(t.sample) instead of \(target)")
    }
    func press(_ p:CGPoint) {
        check(stage.press(at:p),"\(stage.actor.name) failed press at \(p), frame \(stage.toy.sample)")
    }
    func click(_ p:CGPoint,double:Bool=false) {
        press(p)
        stage.release(at:p,double:double)
    }
}

// Compare Stage.hit with the source sprite masks, including isolated tool pixels
// above the helmet, exposed shadows and blank space on both sides of the pivot.
private func checkInk(_ stage:Stage)->(body:CGPoint,prop:CGPoint?) {
    let toy=stage.toy, book=stage.skin.toy!
    let parts=(toy.boosted ? book.encore : book.ordinary)[toy.sample]
    var body,prop:CGPoint?
    var shadow=0
    for y in stride(from:-127,through:203,by:3) {
        for x in stride(from:-47,through:221,by:3) {
            var hasBody=false,hasObject=false,hasShadow=false
            for p in parts where book.bank.hit(p.id,x-p.x,y-p.y) {
                if p.name.lowercased().contains("shadow") { hasShadow=true }
                else if p.name.hasPrefix("prop_") { hasObject=true }
                else if p.name.hasPrefix(stage.actor.characterID) { hasBody=true }
            }
            let column=stage.state.facingLeft ? Int(4*Placement.pivot)-1-x : x
            let location=CGPoint(x:(CGFloat(column)+0.5)/2,y:(CGFloat(y)+0.5)/2)
            let hit=stage.hit(location)
            check(hit == (hasBody || hasObject),"\(stage.actor.name) frame \(toy.sample) left=\(stage.state.facingLeft) at \(location), hit=\(hit)")
            if hasBody && !hasObject && body==nil { body=location }
            if hasObject && !hasBody && prop==nil { prop=location }
            if hasShadow && !hit { shadow+=1 }
        }
    }
    check(body != nil && shadow>0,"\(stage.actor.name) missing isolated body or foot shadow")
    return (body!,prop)
}

private func verifyTiming(_ book:ToyBook,_ id:String) {
    func same(_ a:[Piece],_ b:[Piece])->Bool {
        a.count==b.count && zip(a,b).allSatisfy {
            $0.name==$1.name && $0.id==$1.id && $0.x==$1.x && $0.y==$1.y && $0.z==$1.z
        }
    }
    for i in 0...book.timing.branch {
        check(same(book.ordinary[i],book.encore[i]),"\(id) diverges before boost cut at \(i)")
    }
    let peak=book.timing.peak
    check(!same(book.ordinary[peak],book.encore[peak]),"\(id) missing encore")
}

private func wardrobe(_ c:Clock,_ id:String) {
    let s=c.stage
    guard s.actor.skin("night") != nil else { return }
    for skin in ["night","classic"] {
        let sample=s.toy.sample
        check(s.wear(skin),"missing \(skin)")
        c.advance()
        check(s.skin.skinID==skin && s.toy.boosted && s.toy.sample==sample+1,"wardrobe rewound toy")
        let b=s.skin.toy!
        let body=b.encore[s.toy.sample].first(where:{ $0.name==id })!
        let sprite=s.toy.childNode(withName:id) as? SKSpriteNode
        check(sprite?.texture === b.bank[body.id],"wrong body after changing to \(skin)")
        _=checkInk(s)
    }
}

private func rapidClicks(_ cast:Cast,_ id:String) {
    let c=Clock(cast,id)
    let s=c.stage, p=CGPoint(x:40,y:32)
    c.click(p)
    c.advance(4)
    check(s.state.motion == .tapHead,"\(id) missing first tap")
    c.click(p,double:true)
    for _ in 0..<50 where !s.toy.playing { c.advance() }
    check(s.toy.playing && !s.toy.boosted,"\(id) double click while reacting")
    c.seek(8)
    c.press(p)
    s.release(at:p,cancel:true)
    check(!s.toy.boosted,"cancelled press boosted \(id)")
    s.pause(true)
    c.advance(30)
    check(s.toy.sample==8,"paused toy moved")
    s.pause(false)
    c.advance(2)
    check(s.toy.sample==9,"paused toy skipped poses")
    s.resetForRest()
    c.advance(70)
    check(!s.toy.playing && s.toy.isHidden && !s.dream.available,"\(id) stale performance after rest")
    c.click(p)
    c.advance(3)
    c.click(p,double:true)
    c.press(p)
    s.drag(by:8)
    c.advance(35)
    s.release(at:p)
    c.advance(70)
    check(!s.toy.playing && !s.pressed && !s.state.dragging,"\(id) queued double click replayed after drag")
}

private enum Drop { case held, quick, paused }

// The recovered character is the sole interactive layer during the takeover.
// Compare the local mask with the stage's reflected desktop hit coordinates.
private func recovery(_ s:Stage,_ age:Int,_ label:String,_ stop:Int,_ boost:Bool) {
    let t=s.toy
    check(!t.playing && t.recovering==(age<9),"\(label) recovery clock \(age)")
    let book=s.skin.toy!
    let bank=age==0 ? book.bank : book.poses
    let parts:[Piece]
    if age==0 {
        parts=(boost ? book.encore : book.ordinary)[stop].filter { $0.name.hasPrefix(s.actor.characterID) }
    } else if age<9 {
        parts=(boost ? book.extraRelease : book.release)[stop].steps[age-1].parts
    } else { parts=[] }
    for p in parts {
        let node=t.childNode(withName:p.name) as? SKSpriteNode
        check(!t.isHidden && node?.isHidden==false && node?.position==CGPoint(x:p.x,y:204-p.y),
              "\(label) lost \(p.name) layer at \(age)")
    }
    var hits=0
    for y in stride(from:-124,to:204,by:8) {
        for x in stride(from:-44,to:224,by:8) {
            check(!t.hit(x,y),"\(label) stale toy target at \(age): \(x),\(y)")
            let body=t.bodyHit(x,y)
            let expected=parts.contains { bank.hit($0.id,x-$0.x,y-$0.y) }
            check(body==expected,"\(label) source mask discrepancy at \(age): \(x),\(y)")
            if body { hits+=1 }
            if age<9 {
                let col=s.state.facingLeft ? Int(4*Placement.pivot)-1-x : x
                let p=CGPoint(x:(CGFloat(col)+0.5)/2,y:(CGFloat(y)+0.5)/2)
                check(s.hit(p)==body,"\(label) wrong body mask at \(age): \(p)")
            }
        }
    }
    check(age<9 ? hits>100 : hits==0,"\(label) body pixels \(hits) at \(age)")
    check(s.hit(CGPoint(x:40,y:18)) && !s.hit(away),"\(label) missing worker at \(age)")
}

private func interrupt(_ cast:Cast,_ id:String,_ left:Bool,_ skin:String,_ stop:Int,
                       boost:Bool,drop:Drop = .held) {
    let c=Clock(cast,id,left)
    let s=c.stage, t=s.toy
    let label="\(id)/\(skin) left=\(left) i=\(stop) \(drop)"
    check(s.wear(skin) && s.skin.skinID==skin,"\(label) outfit")
    let book=s.skin.toy!
    s.perform()
    if boost {
        c.seek(min(stop-1,book.timing.branch-1))
        c.click(checkInk(s).body)
        check(t.boosted,"\(label) missed boost")
    }
    c.seek(stop)
    let ink=checkInk(s)
    let point=ink.prop ?? ink.body
    let pieces=(boost ? book.encore : book.ordinary)[stop]
    let track=(boost ? book.extraRelease : book.release)[stop]
    let props=pieces.filter { $0.name.hasPrefix("prop_") && !$0.name.lowercased().contains("shadow") }
    let parent=t.parent!
    let before=Set(parent.children.map(ObjectIdentifier.init))
    c.press(point)
    s.drag(by:left ? -14 : 14)
    let tools=parent.children.filter { !before.contains(ObjectIdentifier($0)) }.compactMap { $0 as? SKSpriteNode }
    let centres=tools.map(\.position)
    check(tools.count==props.count,"\(label) \(tools.count) loose props, expected \(props.count)")
    if drop == .quick { s.release(at:point) }
    for n in 0...11 {
        if n>0 { c.advance() }
        recovery(s,n,label,stop,boost)
        if n==4 && drop == .paused {
            let pose=s.state.index
            s.pause(true)
            c.advance(13)
            check(s.state.index==pose && s.pressed && s.state.dragging,"\(label) paused pickup drift")
            recovery(s,n,label,stop,boost)
            s.release(at:point)
            c.advance(12)
            check(s.state.index==pose && !s.pressed && !s.state.dragging,"\(label) release during pause")
            recovery(s,n,label,stop,boost)
            s.pause(false)
            c.advance() // First display callback after resume establishes the clock.
            recovery(s,n,label,stop,boost)
        }
        let u=CGFloat(n)/10
        for (j,tool) in tools.enumerated() {
            if n<10 {
                check(tool.parent===parent && abs(tool.xScale-(1-u*u))<0.001 &&
                      abs(tool.alpha-(1-u*u*(3-2*u)))<0.001,"\(label) tool fade \(n)")
            } else {
                check(tool.parent==nil || (n==10 && tool.alpha<0.001),"\(label) lingering tool \(n)")
            }
            // Held tools must follow the moving wrist, including the
            // foreground hammer and the star on the open far palm.
            let lamp=props[j].name=="prop_firefly" && (52...176).contains(stop)
            if (1...8).contains(n) && (props[j].name=="prop_mallet" || (props[j].name=="prop_star" && stop==151) || lamp) {
                let hand=props[j].name=="prop_mallet" ? 0 : 2
                let dx=centres[j].x-CGFloat(track.start[hand])
                let dy=centres[j].y-204+CGFloat(track.start[hand+1])
                let wrist=track.steps[n-1].hands
                let x=tool.position.x-dx*tool.xScale
                let y=204-tool.position.y+dy*tool.yScale
                check(hypot(x-CGFloat(wrist[hand]),y-CGFloat(wrist[hand+1]))<0.1,"\(label) tool detached at \(n)")
            }
        }
    }
    var landed=false
    for n in 12...88 {
        c.advance()
        check(!t.playing && !t.recovering && !s.state.motion.rawValue.hasPrefix("tap"),"\(label) restarted at \(n)")
        if s.state.motion == .land { landed=true }
        if drop == .held && n==28 {
            check(s.state.dragging && s.state.motion == .swing,"\(label) missed swing")
            s.release(at:point)
        }
    }
    check(landed && !s.state.dragging && !s.pressed && s.state.canPlay,"\(label) did not settle")
}

private func toys(_ cast:Cast) {
    for id in trio+["xiaoman"] {
        guard let book=actor(cast,id).standard.toy else { fatalError("Missing toy for \(id)") }
        verifyTiming(book,id)
        rapidClicks(cast,id)
        let branch=book.timing.branch,peak=book.timing.peak,last=book.ordinary.count-1
        for left in [false,true] {
            for boost in [true,false] {
                autoreleasepool {
                    let c=Clock(cast,id,left)
                    let s=c.stage
                    if boost { c.click(CGPoint(x:40,y:32),double:true) }
                    else { s.perform() }
                    check(s.toy.playing && !s.toy.boosted,"\(id) toy failed to start")
                    c.seek(branch+(boost ? 0 : 1))
                    check(s.toy.open==boost,"\(id) last eligible tick")
                    let ink=checkInk(s)
                    c.click(ink.prop ?? ink.body)
                    check(s.toy.playing && s.toy.boosted==boost,"\(id) wrong boost result at \(s.toy.sample)")
                    c.seek(peak)
                    let peakInk=checkInk(s)
                    if !boost { check(peakInk.prop != nil,"\(id) no independent prop at ordinary peak") }
                    if boost { wardrobe(c,id) }
                    c.seek(last)
                    c.advance()
                    check(!s.toy.playing && s.toy.isHidden && !s.pressed,"\(id) did not clear at end")
                    c.advance(20)
                    check(!s.toy.playing,"\(id) replay after click outside window")
                }
            }
            for skin in actor(cast,id).skins.map(\.skinID) {
                for stop in [3,peak,last-1] {
                    autoreleasepool { interrupt(cast,id,left,skin,stop,boost:stop==peak) }
                }
                if id=="dali" {
                    for stop in [102,151] {
                        autoreleasepool { interrupt(cast,id,left,skin,stop,boost:true) }
                    }
                }
                if id=="xiaoman" {
                    for stop in [51,52,78,105,176,177] {
                        autoreleasepool { interrupt(cast,id,left,skin,stop,boost:stop>100) }
                    }
                }
                let middle=id=="dali" ? 85 : id=="aliu" ? 99 : 110
                for drop in [Drop.quick,.paused] {
                    autoreleasepool { interrupt(cast,id,left,skin,middle,boost:true,drop:drop) }
                }
            }
        }
        print("PASS",id,"both directions, body/prop hits and transparent pixels, boost on",branch,"closed on",branch+1,"drag interruptions",[3,peak,last-1])
    }
    print("PASS all costumes, wrist, lamp and hammer interruptions, quick and paused releases. Body masks 0...8, pickup at 9, tools retired at 10.")
    print("PASS double clicks during first-tap reactions, cancelled presses, paused poses, rest and drag cancellation")
    let guest=Clock(cast,"xiaoman")
    for look in guest.stage.actor.skins {
        let s=guest.stage
        check(s.wear(look.skinID),"guest skin missing")
        check(look.toy?.ordinary.count==264 && look.toy?.timing.branch==112 &&
              look.atlas !== actor(cast,"dali").skin(look.skinID)?.atlas,"borrowed costume or toy")
        s.sleep()
        guest.advance(200)
        check(s.state.sleeping && s.dream.available && s.dream.theme=="xiaoman","missing firefly dream")
        s.wake()
        guest.advance(75)
    }
    print("PASS night and classic keep active toy phase. The firefly dream is present in both outfits.")
}

private func dreamPoint(_ s:Stage)->CGPoint {
    let dream=s.dream
    check(dream.available,"\(s.actor.name) dream unavailable")
    check(!dream.hit(CGPoint(x:Placement.extensionWidth+40,y:35)) && !dream.hit(away),"dream captures body or blank space")
    for y in stride(from:-68,through:-1,by:2) {
        for x in stride(from:-25,through:110,by:2) {
            let p=CGPoint(x:x,y:y)
            if dream.hit(CGPoint(x:Placement.extensionWidth+p.x,y:p.y)) {
                check(!s.hit(p),"dream and actor both captured \(p)")
                return p
            }
        }
    }
    fatalError("No visible dream for \(s.actor.name)")
}

private func dreams(_ cast:Cast) {
    let clocks=trio.enumerated().map { Clock(cast,$0.element,$0.offset==1) }
    let stages=clocks.map(\.stage)
    func step(_ count:Int) { for c in clocks { c.advance(count) } }
    func themes()->[String] { stages.map { $0.dream.theme } }
    func flight(_ i:Int,_ j:Int)->DreamFlight {
        _=dreamPoint(stages[i])
        _=dreamPoint(stages[j])
        let points=[CGPoint(x:90,y:80),CGPoint(x:900,y:120),CGPoint(x:450,y:50)]
        return DreamFlight(source:stages[i].dream,target:stages[j].dream,
                           from:points[i],to:points[j],ceiling:200)
    }
    for s in stages { s.sleep() }
    step(145)
    check(stages.allSatisfy { $0.state.sleeping && !$0.dream.available },"premature dream input")
    step(44)
    check(themes()==trio,"wrong first dream")
    let paused=flight(0,2)
    paused.advance(4)
    stages[2].pause(true)
    check(!stages[2].dream.available,"paused bubble took input")
    paused.advance(1)
    stages[2].pause(false)
    paused.advance(160)
    check(paused.finished && !paused.delivered && themes()==trio,"flight replayed after pause")
    let swap=flight(0,1)
    for _ in 1..<swap.duration {
        swap.advance(1)
        check(!swap.finished && themes()==trio && swap.point.y<=182,"early delivery or flight crossing ceiling")
    }
    swap.advance(1)
    check(swap.delivered && swap.finished && themes()==["aliu","dali","laojiao"],"dream swap")
    check(!stages[0].dream.available && !stages[1].dream.available && stages[2].dream.available,"cooldown leaked")
    step(32)
    let solo=flight(2,2)
    solo.advance(Double(solo.duration)/2)
    check(!solo.delivered && solo.point.y>solo.from.y,"missing solo loop")
    solo.advance(Double(solo.duration)/2)
    check(solo.delivered && themes()==["aliu","dali","xiaoman"],"single dream did not alternate")
    check(stages.allSatisfy { $0.state.sleeping },"dream click woke someone")
    step(36)
    let stale=flight(1,0)
    stale.advance(5)
    clocks[0].click(CGPoint(x:40,y:43))
    step(72)
    check(!stages[0].state.sleeping && stages[0].dream.isHidden && stages[1].state.sleeping && stages[2].state.sleeping,"press isolation")
    stages[0].sleep()
    step(200)
    let current=themes()
    check(stages[0].dream.available && current[0]=="dali","new nap did not reset theme")
    stale.advance(150)
    check(stale.finished && !stale.delivered && themes()==current,"interrupted exchange delivered into next nap")
    let cancelled=flight(1,2)
    cancelled.advance(4)
    cancelled.cancel()
    cancelled.advance(400)
    check(cancelled.finished && !cancelled.delivered && themes()==current,"cancelled flight replayed")
    let closing=flight(1,2)
    closing.advance(1)
    let dragClock=clocks[1],drag=dragClock.stage
    let p=CGPoint(x:40,y:43)
    dragClock.press(p)
    drag.drag(by:-11)
    step(37)
    closing.advance(150)
    check(closing.finished && !closing.delivered,"drag did not cancel exchange")
    check(drag.state.motion == .swing && drag.dream.isHidden && stages[0].state.sleeping && stages[2].state.sleeping,"sleep/drag isolation")
    drag.release(at:p)
    stages[2].wake()
    step(88)
    check(!stages[2].state.sleeping && stages[2].dream.isHidden && stages[0].state.sleeping,"manual wake isolation")
    print("PASS independent dream hits, swap, solo change, cooldown, interrupted and cancelled flights, manual sleep/wake and local press/drag")
}

private func edgeAndGather(_ cast:Cast) {
    let screen=CGRect(x:-1600,y:37,width:1512,height:850)
    let area=Placement.playArea(screen)
    var samples=0
    for id in trio+["xiaoman"] {
        for skin in actor(cast,id).skins {
            guard let toy=skin.toy else { check(false,"absent toy");return }
            for clip in [toy.ordinary,toy.encore] {
                for frame in clip {
                    for p in frame {
                        let size=toy.bank[p.id].size()
                        for left in [false,true] {
                            let x=left ? 80-CGFloat(p.x)/2-size.width/2 : CGFloat(p.x)/2
                            let y=102-CGFloat(p.y)/2-size.height/2
                            let tile=CGRect(x:x,y:y,width:size.width/2,height:size.height/2)
                            check(tile.minX >= -32 && tile.maxX <= 112,"beyond station spacing")
                            for corner in [[0.0,0.0],[0,1],[1,0],[1,1]] {
                                let origin=Placement(saved:corner).restore(in:area,wide:false,left:left)
                                check(screen.contains(tile.offsetBy(dx:origin.x,dy:origin.y)),"edge clip \(id) \(tile)")
                                samples+=1
                            }
                        }
                    }
                }
            }
        }
    }
    check(Placement.spacing>=144,"default neighbours overlap")
    print("PASS",samples,"layer rectangles, four corners, both directions and costumes, negative origin and 144 pt spacing")
    let stage=trio.map { Stage(actor:actor(cast,$0),props:cast.props,choose:lower) }
    var t=100.0
    func step(_ n:Int) {
        for _ in 0..<n {
            t+=1/60
            for s in stage { s.update(t) }
        }
    }
    step(1)
    stage[0].perform()
    step(68)
    stage[1].sleep()
    stage[2].pause(true)
    step(80)
    check(stage[0].toy.playing && stage[1].state.sleeping,"preparing gather")
    for s in stage { s.prepareToGather() }
    stage[1].sleep()
    stage[1].perform()
    step(125)
    check(stage.allSatisfy { $0.state.atHome && !$0.toy.playing && !$0.state.sleeping && $0.state.motion != .wake },"gather deadlock")
    check(stage[2].playbackPaused,"idle pause lost")
    stage.forEach { $0.endGather() }
    check(stage[2].playbackPaused,"pause lost after exit")
    stage[1].perform()
    step(50)
    stage[1].pause(true)
    stage[1].prepareToGather()
    step(210)
    check(!stage[1].toy.playing,"stuck paused")
    stage[1].endGather()
    check(stage[1].playbackPaused,"pause not restored")
    print("PASS gather while acting, sleep and replay during gather refused, idle and interrupted pauses restored")

    let auto=trio.map { Stage(actor:actor(cast,$0),props:cast.props,choose:lower) }
    var seen=Set<String>()
    var sleeping=Set<String>()
    for tick in 0...4040 {
        for s in auto {
            s.update(200+Double(tick)/60)
            if s.toy.playing { seen.insert(s.actor.characterID) }
            if s.state.sleeping { sleeping.insert(s.actor.characterID) }
        }
    }
    check(seen==Set(trio) && sleeping==seen && auto.allSatisfy { $0.state.sleeping },"autonomous highlights \(seen) / \(sleeping)")
    print("PASS each independent actor performs a personal trick and falls asleep unprompted")
}

@main struct DreamChecks {
    static func main() throws {
        let cast=try Cast(resources:URL(fileURLWithPath:CommandLine.arguments[1]))
        longSleep(cast)
        autoreleasepool { edgeAndGather(cast) }
        autoreleasepool { toys(cast) }
        autoreleasepool { dreams(cast) }
    }
}
