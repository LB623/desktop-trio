import SpriteKit

private func check(_ ok:Bool,_ text:@autoclosure ()->String,line:Int = #line) {
    guard !ok else {return}
    fflush(stdout)
    FileHandle.standardError.write(Data("FAIL desk:\(line) \(text())\n".utf8))
    exit(1)
}

private func signals() {
    var r=DeskRhythm()
    r.random={ $0.upperBound }
    var now=0.0
    var v=Reading(keys:30,activity:500,media:false,supply:.battery,percent:39,charging:false,full:false,heat:0)
    @discardableResult func next(_ t:Double=1,_ free:Bool=true)->Response {
        now+=t
        return r.read(v,now:now,free:free)
    }
    check(next().strikes==0,"startup count")
    v.keys=31
    check(next(0.0625).strikes==1,"single key")
    v.keys=34
    check(next(0.0625).cue == .typing,"first burst")
    v.keys=900
    check(next(9).strikes==0,"long suspension")
    v.keys=0
    check(next().strikes==0,"counter reset")
    v.keys=nil;v.activity=nil
    check(next().cue==nil,"disabled keyboard")
    v.keys=4567
    check(next().strikes==0,"fresh baseline")
    v.percent=20
    check(next().cue == .low,"low")
    for x in [21,22,19,24,20] { v.percent=x;check(next().cue==nil,"threshold chatter") }
    v.percent=25;next()
    v.percent=17;check(next().cue == .low,"rearm")
    v.supply = .external;v.charging=true
    check(next().cue == .plug,"power")
    for _ in 0..<8 { check(next().cue==nil,"power spam") }
    v.full=true;v.charging=false
    check(next().cue == .full,"charged")
    v.heat=1
    check(next(1,false).cue==nil,"hold until free")
    check(next().cue == .hot,"thermal")
    for x in [2,3,2,1,0] {v.heat=x;check(next().cue==nil,"heat chatter")}
    v.heat=1;next(1,false);v.heat=nil
    check(next().cue==nil,"expired when disabled")
    v.supply = .battery;v.percent=10;v.heat=3;v.keys=4568
    let simultaneous=next()
    check(simultaneous.cue == .low && simultaneous.strikes==1,"power priority, independent key")
    r.reset();v=Reading(media:false)
    for _ in 0..<15 { check(next().cue==nil,"browser without output") }
    v.media=true
    for _ in 0..<5 { check(next().cue==nil,"brief media") }
    v.media=nil;next();v.media=true
    for _ in 0..<6 { check(next().cue==nil,"reset media") }
    check(next().cue == .watch,"output for six seconds")
    for _ in 0..<75 { check(next().cue==nil,"watch cooldown") }
    r.reset();v=Reading(activity:0)
    for i in 0..<49 { v.activity=UInt32(i);check(next().cue != .work,"work early") }
    v.activity=49;check(next().cue == .work,"sustained work")
    v.activity=nil
    for _ in 0..<14 { check(next().cue==nil,"disabled") }
    r.reset();v=Reading()
    for _ in 0..<41 {check(next().cue==nil,"first surprise early")}
    check(next().cue == .surprise,"spontaneous")
    for _ in 0..<47 {check(next().cue==nil,"surprise cooldown")}
    print("PASS keys / missing / reset / long gap / activity / watch / charging / full / low hysteresis / heat / simultaneous / surprise")
    var choices=Set<String>(),partners=Set<String>()
    for seed in 1...30 {
        var random=UInt64(seed)
        var cast=Casting()
        cast.pick={n in random=random &* 6364136223846793005 &+ 1;return Int((random>>32)%UInt64(n))}
        var prev:Act?
        for _ in 0..<12 {
            let acts=cast.choose(.surprise,among:Theatre.company)
            if acts.count==1 {
                let pair=acts.first!
                check(prev != pair.value,"consecutive identical act")
                choices.insert("\(pair.value.key)-\(pair.value.twist)")
                partners.insert(pair.key)
                prev=pair.value
            } else { prev=nil }
        }
        let one=cast.choose(.low,among:["only"])
        check(one==["only":Act(.cell)],"solo fallback")
    }
    check(choices.count>=5 && partners.count==3,"variety")
    print("PASS 30 seeds, 360 draws, \(choices.count) solo surprise variants, \(partners.count) leads")
}

private final class Trial {
    let actors:[Stage]
    let table:Theatre?
    let show=DeskShow()
    var n=0
    var now:Double { 100+Double(n)/240 }
    var value:UInt32=100
    var echoes:[KeyEcho] { if let table {return [table.echoes]}; return actors.map(\.echoes) }
    var playing:[SoloToy] { if let table {return Array(table.players.values)};return actors.map(\.toy) }
    var strikes:Int { echoes.reduce(0){$0+$1.strikes} }
    var jobs=[Prompt:Int]()
    var first=0,longest=0,gap=0,visible=0,inputs=0,keys=0,keyboard=0,mallet=0
    init(_ cast:Cast,_ res:URL,_ count:Int) throws {
        actors=cast.actors.prefix(count).map { Stage(actor:$0,props:cast.props,facingLeft:$0.characterID=="laojiao",choose:{$0.lowerBound}) }
        table=count==0 ? try Theatre(resources:res,cast:cast) : nil
        show.rhythm.random={ $0.lowerBound }
        var rand:UInt64=27
        show.casting.pick={ x in rand=rand &* 6364136223846793005 &+ 1;return Int((rand>>32)%UInt64(x))}
        table?.uptime={ [weak self] in self?.now ?? 100 }
        table?.update(now)
        for a in actors { a.update(now) }
        show.sample(Reading(keys:value),now:now,table:table,solos:actors)
    }
    func step(_ count:Int,expect:Bool=false) {
        n+=1
        if n%15==0 {
            let old=strikes
            value+=UInt32(count)
            table?.input(now:now,keys:nil,supply:nil,available:true)
            let r=show.sample(Reading(keys:value),now:now,table:table,solos:actors)
            if let cue=r.cue { jobs[cue,default:0]+=1 }
            if count>0 {
                inputs+=1;keys+=count
                check(r.strikes==count,"lost delta \(n)")
                if expect {
                    check(strikes-old==count,"lost \(n) \(actors.map{$0.state.motion}) \(String(describing:table?.clock.job))")
                    check(echoes.contains(where:\.visible),"invisible pulse \(n)")
                }
            }
        }
        if n%4==0 {
            for a in actors { a.update(now) }
            table?.update(now)
            if echoes.contains(where:\.visible) { visible+=1 }
            if playing.contains(where:{$0.moment == .type}) {
                keyboard+=1
                if first==0 { first=n/4 }
                gap=0
            } else {
                if table?.clock.beat == .hammer { mallet+=1 }
                gap+=1; longest=max(longest,gap)
            }
        }
    }
    func run(_ ticks:Int,active:(Int)->Int,expect:Bool) {
        for i in 1...ticks { autoreleasepool { step(active(i),expect:expect) } }
    }
    func long(_ label:String) {
        let seconds=210
        run(seconds*240,active:{ i in
            switch (i/240/15)%3 {
            case 0:return (i/15)%2==0 ? 1:0
            case 1:return 1
            default:return (i/15)%4==0 ? 2:1
            }
        },expect:true)
        print("\(label) \(seconds)s total \(keys) keys in \(inputs) polls, \(strikes) delivered, \(visible)/\(seconds*60) frames with sparks, keyboard present \(keyboard), hammer \(mallet) frames, first keyboard \(first), max gap \(longest) frames \(jobs)")
        check(keys==strikes && visible==seconds*60-7,"\(label) visual gap")
        check(keyboard>seconds*30 && (jobs[.typing] ?? 0)>5,"\(label) typing cannot monopolize hands forever")
        check((jobs[.work] ?? 0)>=1,"\(label) no break")
        run(6*240,active:{_ in 0},expect:false)
        check(!echoes.contains(where:\.active) && !playing.contains(where:{$0.moment == .type}),"keyboard failed to settle")
        print("PASS \(label) stop")
    }
}

private func routing(_ cast:Cast,_ res:URL) throws {
    for count in [0,3] {
        for cue in Prompt.allCases {
            let t=try Trial(cast,res,count)
            check(t.show.preview(cue,table:t.table,solos:t.actors),"manual \(cue) \(count)")
            t.run(540,active:{_ in 0},expect:false)
            let keys=t.playing.compactMap(\.moment)
            switch cue {
            case .typing: check(keys.contains(.type),"preview typing")
            case .watch: check(keys.contains(.cinema),"preview cinema")
            case .work: check(keys.contains(.coffee),"preview work")
            case .hot: check(keys.contains(.heat),"preview heat")
            case .plug,.low,.full:
                check(t.playing.contains{$0.moment == .cell && $0.boosted == (cue != .low)},"power branch")
                if cue == .full {check(keys.contains(.coffee),"charged partner")}
            case .surprise:check(!keys.isEmpty,"surprise")
            }
        }
        let quiet=try Trial(cast,res,count)
        quiet.show.surprises=false
        quiet.run(85*240,active:{_ in 0},expect:false)
        check(quiet.jobs.isEmpty,"disabled surprises")
        check(quiet.table?.automaticNap ?? quiet.actors.allSatisfy{$0.state.sleeping},"auto nap")
        quiet.run(4*240,active:{i in i%30==0 ? 1:0},expect:true)
        check(quiet.playing.contains{$0.moment == .type},"auto wake and type")
        print("PASS \(count) all manual previews, idle, auto nap and wake to keyboard")
    }
    let t=try Trial(cast,res,3)
    let visits=try Visits(resources:res)
    let participants=t.actors.enumerated().map { VisitActor(stage:$0.element,origin:CGPoint(x:166+144*$0.offset,y:45)) }
    let frame=CGRect(x:0,y:40,width:1440,height:840)
    check(visits.request([.plane],ending:.intercept),"invite")
    var flight=0,handed=false
    for tick in 0..<720 {
        visits.step(participants,screen:frame,idleTicks:1)
        if visits.air.showing { flight+=1 }
        if visits.landed { handed=true }
        t.run(4,active:{_ in t.n%30==29 ? 1:0},expect:true)
        check(!t.actors.contains{$0.toy.moment != nil && $0.toy.role != nil},"role overlap")
        if tick==420 { visits.automatic=false }
    }
    check(flight>0 && handed && !visits.engaged && t.strikes==96,"flight, input and end \(flight) \(handed) \(t.strikes)")
    print("PASS flight during typing, \(flight) airborne frames, \(t.strikes) key responses, automatic visits off during show")
    let other=try Trial(cast,res,1)
    let actor=other.actors[0]
    actor.neighborGap={91}
    check(!actor.react(Act(.type)) && !actor.react(Act(.coffee,true)),"crowded")
    actor.neighborGap={110}
    check(!actor.react(Act(.heat)) && actor.fits(.coffee),"fan clearance")
    actor.neighborGap={144}
    check(actor.fits(.heat),"default spacing")
    print("PASS no fan in a tight gap, smaller prop accepted, full fan at default spacing")
    check(actor.react(Act(.type)),"wear")
    other.run(2*240,active:{_ in 1},expect:true)
    let old=actor.toy.time
    check(actor.wear("night") && actor.toy.time==old && actor.skin.skinID=="night","night loop")
    actor.face(left:true)
    check(actor.toy.moment == .type && !actor.state.facingLeft,"do not flip in hand")
    other.run(6*240,active:{_ in 0},expect:false)
    check(actor.state.facingLeft && !actor.toy.playing,"finish turn")
    print("PASS switch to night during loop, safe turn after putting down keyboard")
}

@main private enum Checks {
    static func main() throws {
        signals()
        let res=URL(fileURLWithPath:CommandLine.arguments[1])
        let cast=try Cast(resources:res)
        check(cast.actors.flatMap(\.skins).allSatisfy{$0.moments.count==Moment.allCases.count},"skins")
        try routing(cast,res)
        for (count,name) in [(0,"table"),(3,"separate"),(1,"alone"),(4,"guest")] {
            let trial=try Trial(cast,res,count)
            trial.long(name)
        }
        for count in [0,1,3,4] {
            let t=try Trial(cast,res,count)
            t.run(2400,active:{i in i<=120 ? 1 : (i%375==0 || i%375==120 ? 1:0)},expect:true)
            check(t.playing.contains(where:{$0.moment == .type}),"0.5–1.0625s pauses lost keyboard")
            print("PASS \(count) intermittent, \(t.strikes) pulses")
            t.actors.forEach { $0.sleep() }
            t.table?.ask(.nap)
            t.run(8*240,active:{_ in 0},expect:false)
            let before=t.strikes
            t.run(3*240,active:{_ in 1},expect:false)
            check(t.table?.clock.beat == .nap || (!t.actors.isEmpty && t.actors.allSatisfy{$0.state.sleeping}),"manual nap")
            check(t.strikes==before,"do not wake on manual sleep")
            t.table?.rest(detached:false);t.actors.forEach{$0.resetForRest()}
            t.show.reset()
            let state=t.show.sample(Reading(keys:88090),now:t.now,table:t.table,solos:t.actors)
            check(state.strikes==0 && !t.echoes.contains(where:\.active),"resume without catch-up")
            print("PASS \(count) manual nap and reset")
        }
        let table=try Theatre(resources:res,cast:cast)
        table.update(0)
        check(table.react(["laojiao":Act(.cinema),"dali":Act(.coffee),"aliu":Act(.type)]),"interlude")
        for i in 1...125 { table.update(Double(i)/60) }
        for who in Theatre.company {
            let p=CGPoint(x:table.footOrigin(who).x+40,y:32)
            guard let id=table.press(p) else { check(false,"body hit \(who)");return }
            check(id==who && table.players[id]!.boosted && table.feedback,"body click \(who)")
        }
        check(table.hit(CGPoint(x:305,y:-64))==nil,"transparent")
        table.detach()
        check(table.clock.beat == .free && !table.players.values.contains(where:\.playing),"split mid-action")
        print("PASS table hit, mirrored hit, transparency, boosted branches and clean detach")
    }
}
