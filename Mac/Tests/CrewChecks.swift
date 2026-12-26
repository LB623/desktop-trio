import SpriteKit
import ImageIO

func missingOutfit(_ cast:Cast,_ out:URL) throws {
    let copy=out.appendingPathComponent("table")
    let table=try Theatre(resources:copy,cast:cast)
    let stages=cast.actors.map { Stage(actor:$0,props:cast.props,skinID:"night") }
    Workwear.restore(stages,at:table)
    for s in stages {
        let id=s.actor.characterID
        require(s.skin.skinID=="night","changed solo preference")
        if id=="aliu" || id=="laojiao" {
            require(!table.wear(id,"night") && table.outfit(id).skinID=="classic","partial costume")
            require(Workwear(s,active:false,table:table)==nil,"missing table choice")
            require(Workwear(s,active:true,table:nil) != nil,"lost solo choice")
        }
    }
    require(table.night && table.wear("dali","classic"),"healthy outfit")
    print("PASS missing hatch and event recordings fall back independently, solo choices intact")
}

// Exercise the menu model with the bundled roster, without creating a
// window, opening an NSMenu or touching the user's preferences.
func crewChecks(_ cast:Cast,_ resources:URL,_ out:URL) throws {
    let stages=cast.actors.enumerated().map { i,a in
        Stage(actor:a,props:cast.props,facingLeft:i%2==1,choose:{$0.upperBound})
    }
    var looks=0
    for s in stages {
        let id=s.actor.actorID
        for skin in s.actor.skins {
            require(s.wear(skin.skinID),"wear \(id)")
            let badge=CrewMember(s,active:true,table:nil,stopped:false)
            require(badge.title==s.actor.name+" · "+skin.title && badge.canLocate && badge.key==id &&
                    badge.skin==skin.skinID && badge.individual,"label \(id)")
            require(badge.locateTitle=="找一下"+s.actor.name && badge.toggleTitle=="让"+s.actor.name+"休息","actions")
            guard let face=CrewMember.portrait(skin) else { fatalError("missing portrait") }
            require(face.width==156 && face.height==132,"portrait crop")
            let file=out.appendingPathComponent("\(id)-\(skin.skinID).png")
            let dest=CGImageDestinationCreateWithURL(file as CFURL,"public.png" as CFString,1,nil)!
            CGImageDestinationAddImage(dest,face,nil)
            require(CGImageDestinationFinalize(dest),"portrait file")
            looks+=1
            for left in [true,false] {
                let sample=Stage(actor:s.actor,props:cast.props,skinID:skin.skinID,
                                 facingLeft:!left,choose:{$0.upperBound})
                sample.locate()
                sample.face(left:left)
                for n in 0..<72 {
                    sample.update(55+Double(n)/60)
                    require(sample.locator.position.x==2*(Placement.extensionWidth+Placement.pivot),"turn \(id) \(n)")
                }
                require(sample.state.facingLeft==left && !sample.state.turning,"missing turn")
            }
        }
        s.pause(true)
        let t=s.state.time,index=s.state.index
        let paused=CrewMember(s,active:true,table:nil,stopped:false)
        require(paused.title.hasSuffix("已暂停") && s.displayRate==10 && paused.canLocate,"pause")
        s.locate()
        for n in 0..<140 {
            s.update(60+Double(n)/60)
            require(s.state.time==t && s.state.index==index && s.playbackPaused,"pause clock")
            if n<105 { require(s.locator.target==id && s.displayRate==60,"animation rate") }
            if n>107 { require(s.locator.target==nil && s.displayRate==10,"idle rate") }
        }
        s.locate()
        s.dismissLocator()
        require(s.displayRate==10 && s.locator.isHidden,"cancel")
        s.locate()
        s.resetForRest()
        let stopped=CrewMember(s,active:true,table:nil,stopped:true)
        require(!stopped.onDuty && !stopped.canLocate && s.locator.target==nil && s.displayRate==10,"rest")
        s.pause(false)
        for area in [CGRect(x:-1920,y:22,width:1920,height:1058),CGRect(x:0,y:-882,width:1408,height:846)] {
            let bounds=Placement.playArea(area)
            for scale:CGFloat in [1,2] {
                for v:Double in [0,0.52,1] {
                    let placement=Placement(saved:[v,v])
                    let origin=placement.restore(in:bounds,wide:false,left:s.state.facingLeft)
                    s.locate()
                    for n in 0..<110 {
                        s.update(200+Double(n)/60)
                        if s.locator.isHidden { continue }
                        let p=s.locator.position
                        let marker=CGPoint(x:origin.x-Placement.extensionWidth+p.x/2,y:origin.y+p.y/2)
                        require(area.insetBy(dx:21,dy:15).contains(marker),"marker escaped \(area) \(marker)")
                        require(abs(((marker.x*scale).rounded()/scale)-marker.x)<=0.5,"placement")
                    }
                    require(placement.saved==[v,v],"placement changed")
                }
            }
        }
    }
    for n in 0...stages.count {
        let rows=stages.enumerated().map { i,s in CrewMember(s,active:i<n,table:nil,stopped:false) }
        require(rows.filter(\.onDuty).count==n && rows.filter(\.canLocate).count==n,"count \(n)")
        require(rows.map(\.key)==cast.actors.map(\.actorID),"reordered")
        for row in rows.dropFirst(n) {
            require(row.title.hasSuffix("休息中") && row.toggleTitle=="叫"+row.name+"上场","inactive row")
        }
    }
    let ids=cast.actors.map(\.actorID)
    let members=Set(cast.actors.filter { Theatre.company.contains($0.characterID) }.map(\.actorID))
    let fresh=CrewPlan(cast.actors,independent:false) { _ in nil }
    require(!fresh.solo && fresh.returning.isEmpty,"first launch")
    for mask in 0..<(1<<ids.count) {
        let pick=Set(ids.indices.filter { mask & (1<<$0) != 0 }.map { ids[$0] })
        for solo in [true,false] {
            let plan=CrewPlan(cast.actors,independent:solo) { pick.contains($0.actorID) }
            require(plan.solo==(solo && !pick.isEmpty),"empty startup")
            require(plan.returning==(solo ? pick:pick.subtracting(members)),"role selection")
        }
    }
    let restored=CrewPlan(cast.actors,independent:true) { members.contains($0.actorID) ? true:false }
    require(restored.returning==members,"return to table then split")
    let play=try Theatre(resources:resources,cast:cast)
    checkWorkwear(cast,play)
    play.night=true
    let lead=stages.first { $0.actor.characterID=="dali" }!
    require(CrewMember(lead,active:false,table:play,stopped:false).skin=="night","table outfit")
    require(CrewMember.canSplit(play),"open split")
    play.locator.show("dali")
    play.detach()
    require(play.locator.target==nil && play.clock.beat == .free,"detach marker")
    play.rest(detached:false)
    play.ask(.errand)
    var away=0,together=0
    for n in 0..<1100 {
        if play.clock.beat == .errand && play.clock.frame==242 {
            play.gesture("aliu");play.gesture("laojiao")
        }
        play.update(400+Double(n)/60)
        if play.clock.beat == .errand {
            if play.clock.frame==1 { play.locator.show("dali") }
            if (2...35).contains(play.clock.frame) { require(play.locator.position.x==122,"seat to errand") }
            let d=CrewMember(lead,active:false,table:play,stopped:false)
            require(!CrewMember.canSplit(play),"errand split")
            if !d.canLocate {
                away+=1
                require(d.onDuty && d.locateTitle=="大力出门拿工具了","away status")
                require(play.onStage("aliu") && play.onStage("laojiao"),"others went missing")
                if play.clock.yawn.frame != nil && play.clock.watch.frame != nil { together+=1 }
            }
        }
    }
    require(away>240 && together>=100,"independent gestures \(away) \(together)")
    let text="PASS \(stages.count) actor IDs, \(looks) portraits, pause rate, simulated screens, \(away) away frames, \(together) concurrent reactions"
    FileHandle.standardError.write(Data((text+"\n").utf8))
}

private func checkWorkwear(_ cast:Cast,_ table:Theatre) {
    let castIDs=cast.actors.map(\.actorID)
    let daily=cast.actors.map { Stage(actor:$0,props:cast.props) }
    var saved=[String:String]()
    for (id,stage) in zip(castIDs,daily) {
        stage.onSkinChange={ saved[id]=$0 }
        require(stage.skin.skinID=="classic" && stage.actor.skin("night") != nil,"both outfits \(id)")
    }
    let crew=daily.compactMap { Workwear($0,active:true,table:table) }
    require(crew.count==castIDs.count,"unavailable night outfit")
    let maskCount=1<<castIDs.count
    for mask in 0..<maskCount {
        let before=table.trace,beat=table.clock.beat,frame=table.clock.frame
        let looks=castIDs.indices.map { (mask & (1<<$0))==0 ? "classic":"night" }
        for i in crew.indices {
            let others=daily.map { $0.skin.skinID }
            for _ in 0..<2 { crew[i].change(to:looks[i]) }
            require(crew[i].atNight==(looks[i]=="night") && crew[i].next.skinID != looks[i],"shift state")
            require(daily.indices.allSatisfy { daily[$0].skin.skinID==($0==i ? looks[i]:others[$0]) },"changed neighbor")
        }
        require(Workwear.nextShift(crew)==(mask+1==maskCount ? "classic":"night"),"all night")
        require(table.trace==before && table.clock.beat==beat && table.clock.frame==frame,"reset table clock")
        let resumed=cast.actors.map { Stage(actor:$0,props:cast.props,skinID:saved[$0.actorID]) }
        require(resumed.map { $0.skin.skinID }==looks,"saved choices \(mask)")
        for id in Theatre.company { table.wear(id,"classic") }
        Workwear.restore(resumed,at:table)
        let seated=resumed.map { CrewMember($0,active:true,table:table,stopped:false).skin }
        require(seated==looks,"reunion \(mask)")
        let present=resumed.enumerated().compactMap { i,s in Workwear(s,active:mask & (1<<i) != 0,table:nil) }
        require(present.count==mask.nonzeroBitCount,"off duty")
        for person in present { person.change(to:"classic") }
        require(resumed.allSatisfy { $0.skin.skinID=="classic" },"shift did not end")
    }
    for i in crew.indices {
        let people=daily.enumerated().compactMap { j,s in Workwear(s,active:j != i,table:nil) }
        for person in people { person.change(to:"classic") }
        require(daily[i].skin.skinID=="night","changed off-duty worker")
        for person in people { person.change(to:"night") }
    }
    table.night=false
    require(Theatre.company.allSatisfy { table.outfit($0).skinID==($0=="dali" ? "classic":"night") },"legacy control")
    for person in crew { person.change(to:"classic") }
    require(!table.wear("aliu","missing") && !table.wear("unknown","night"),"unknown choice")
    FileHandle.standardError.write(Data("PASS \(maskCount) independent outfits, repeated switches, restore, rest and reunion\n".utf8))
}
