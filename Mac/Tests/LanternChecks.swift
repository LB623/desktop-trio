import SpriteKit

// The visit is launched by just two workers. No NSEvents, system clocks,
// USB device or original preference domain are consulted.
private final class PairCheck {
    let visits:Visits
    var team=[VisitActor]()
    var tick=0
    var release=0,land=0,returned=false
    var sending:Stage { team.first { $0.id=="xiaoman" }!.stage }
    var receiving:Stage { team.first { $0.id=="dali" }!.stage }
    let screen=CGRect(x:-710,y:14,width:1440,height:810)
    var screenState:PocketScene
    init(_ cast:Cast,_ visit:Visits,mirror:Bool=false,look:Int=0,slow:Int=0,extras:Int=0) {
        visits=visit
        visits.stop()
        visits.automatic=false
        screenState=PocketScene(cast)
        let names=["xiaoman","dali","aliu","laojiao"].prefix(2+extras)
        for (i,id) in names.enumerated() {
            let s=Stage(actor:cast.actors.first { $0.characterID==id }!,props:cast.props,
                        skinID:look&(1<<i)>0 ? "night":"classic",facingLeft:mirror != (i==1),choose:{$0.upperBound})
            s.state.slow=slow==i+1
            s.update(500)
            team.append(VisitActor(stage:s,origin:CGPoint(x:(mirror ? -1:1)*[-214,123,370,-460][i],y:46)))
        }
        require(visits.request([.firefly]),"lamp request")
    }
    func step(_ strict:Bool=true) {
        let before=visits.air.showing
        tick+=1
        for a in team { a.stage.update(500+Double(tick)/60) }
        visits.step(team,screen:screen)
        if visits.returning { returned=true }
        if !before && visits.air.showing {
            release+=1
            if strict {
                require(visits.route!.start==visits.air.point && visits.age==0,"release alignment")
            }
        }
        if before && !visits.air.showing && visits.landed && visits.playing == .firefly {
            land+=1
            let target=visits.returning ? sending:receiving
            require(target.toy.hasLantern && target.toy.sample==visits.route!.into.cue,"missing catch")
        }
        let carriers=team.indices.filter { team[$0].stage.toy.hasLantern }
        require(carriers.count+(visits.air.showing ? 1:0)<=1,"duplicate bug \(tick)")
        if strict {
            let lamp=screenState.snapshot(table:nil,solos:team.map(\.stage),visits:visits)
            require((lamp.prop == .star)==(!carriers.isEmpty || visits.air.showing),"LCD missed light at \(tick)")
            require(lamp.owners==(carriers.first.map { 1<<$0 } ?? 0),"LCD holder \(tick)")
            if lamp.prop == .star {
                let focus=lamp.actors.first { $0.role == .xiaoman } ?? lamp.actors.first { $0.role == .dali }
                require(lamp.focus==focus?.id && (3...124).contains(lamp.x) && (3...29).contains(lamp.y),"LCD bounds")
            }
            if let age=visits.age,let path=visits.route,age>=0 && age<Double(path.ticks) {
                require(visits.air.showing && carriers.isEmpty,"prop ownership \(tick)")
            }
        }
    }
    func reach(_ cut:Int) {
        for _ in 0..<800 {
            step()
            let a=sending.toy,b=receiving.toy
            switch cut {
            case 0: if a.role == .sender && a.sample==40 { return }
            case 1: if !visits.returning && visits.air.showing && visits.age==0 { return }
            case 2: if !visits.returning && visits.age==19 { return }
            case 3: if b.role == .receiver && b.sample==33 { return }
            case 4: if b.role == .receiver && b.sample==43 { return }
            case 5: if b.role == .retort && b.sample==100 { return }
            case 6: if visits.returning && visits.age==0 { return }
            case 7: if visits.returning && visits.age==15 { return }
            case 8: if a.role == .reply && a.sample==32 { return }
            case 9: if a.role == .reply && a.sample==79 { return }
            default: break
            }
        }
        require(false,"could not reach cut \(cut), released \(release), landed \(land)")
    }
    func finish(_ strict:Bool=false) {
        for _ in 0..<1300 {
            if !visits.engaged && team.allSatisfy({$0.stage.toy.role==nil && !$0.stage.toy.recovering}) { break }
            step(strict)
        }
        require(!visits.engaged && !visits.air.showing,"hung flight")
        for a in team {
            require(!a.stage.state.expectingPartner && a.stage.toy.role==nil && !a.stage.toy.hasLantern &&
                    !a.stage.toy.recovering && !a.stage.state.dragging,"busy after \(tick) \(a.id)")
        }
    }
}

func lanternChecks(_ cast:Cast,_ url:URL) throws {
    let v=try Visits(resources:url)
    var ticks=0,matrix=0,interruptions=0
    for mirror in [false,true] {
        for look in 0..<4 {
            for slow in 0...2 {
                let c=PairCheck(cast,v,mirror:mirror,look:look,slow:slow,extras:(look+slow)%3)
                c.finish(true)
                require(c.release==2 && c.land==2 && c.returned,"incomplete round-trip \(mirror) \(look) \(slow)")
                ticks+=c.tick
                matrix+=1
            }
        }
    }
    for count in 2...4 {
        let c=PairCheck(cast,v,extras:count-2)
        c.team.sort { $0.stage.actor.actorID=="guest" ? false : $1.stage.actor.actorID=="guest" }
        let display=c.screenState.snapshot(table:nil,solos:c.team.map(\.stage))
        require(display.actors.map(\.id)==Array([1,2,3].prefix(count-1))+[4],"roster order")
        c.finish(true)
        require(c.release==2 && c.land==2,"roster contact")
        ticks+=c.tick
        matrix+=1
    }
    for cut in 0..<10 {
        for role in 0...2 {
            let c=PairCheck(cast,v,mirror:cut%2==0,look:cut%4,extras:2)
            c.reach(cut)
            let person=c.team[role].stage
            let hand=CGPoint(x:40,y:32)
            require(person.press(at:hand),"missed press \(cut)/\(role)")
            person.drag(by:5)
            for _ in 0..<16 { c.step(false) }
            person.release(at:hand)
            c.finish()
            if role==2 { require(c.land==2 && c.release==2,"bystander cancelled the flight") }
            interruptions+=1
        }
        for action in ["change","rest","nap","gather","remove","pause"] {
            let c=PairCheck(cast,v,mirror:cut%2==1,look:cut%4,extras:1)
            c.reach(cut)
            switch action {
            case "change":
                for a in c.team.prefix(2) {
                    let time=a.stage.toy.time,carrying=a.stage.toy.hasLantern
                    require(a.stage.wear(a.stage.skin.skinID=="classic" ? "night":"classic"),"change")
                    require(time==a.stage.toy.time && a.stage.toy.hasLantern==carrying,"lost lamp during change")
                }
                c.finish(true)
                require(c.release==2 && c.land==2,"costume interrupted lamp")
            case "rest":
                v.stop()
                for a in c.team { a.stage.resetForRest() }
                c.finish()
            case "nap":
                v.stop()
                for a in c.team { a.stage.sleep() }
                for _ in 0..<450 { c.step(false) }
                require(c.team.allSatisfy { $0.stage.state.sleeping },"nap blocked \(cut)")
                c.finish()
            case "gather":
                v.stop()
                for a in c.team { a.stage.prepareToGather() }
                c.finish()
                for a in c.team { a.stage.endGather() }
            case "remove":
                let outgoing=c.team.remove(at:0)
                c.finish((1...4).contains(cut))
                require(!outgoing.stage.state.expectingPartner,"forgot off-duty actor")
                if (1...4).contains(cut) { require(c.land==1 && !c.returned,"return after removal \(cut) \(c.land)") }
            default:
                let p=cut%2==0 ? c.sending:c.receiving
                p.pause(true)
                for _ in 0..<24 { c.step(false) }
                p.pause(false)
                c.finish()
            }
            interruptions+=1
        }
    }
    for count in 2...4 {
        let c=PairCheck(cast,v,extras:count-2)
        c.reach(7)
        let outgoing=c.team.remove(at:1)
        c.finish(true)
        require(!outgoing.stage.state.expectingPartner && c.land==2,"lost return light")
        interruptions+=1
    }
    let relay=PairCheck(cast,v,extras:2)
    v.stop()
    require(v.request(Visit.allCases),"all four")
    var seen=[Visit]()
    for _ in 0..<2400 {
        relay.step(false)
        if let k=v.playing,seen.last != k { seen.append(k) }
        if !v.engaged { break }
    }
    require(!v.engaged && seen==Visit.allCases,"full relay \(seen)")
    let without=PairCheck(cast,v)
    without.team.removeLast()
    without.step(false)
    require(!v.engaged,"missing partner")
    print("PASS",matrix,"lighting and speed routes",ticks,"frames",interruptions,"interruptions, relay, missing partner")
}
