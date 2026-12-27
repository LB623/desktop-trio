import SpriteKit

struct Piece: Decodable, Hashable {
    let name:String
    private let number:UInt32
    private let left,top:Int16
    let z:CGFloat
    var id:Int { Int(number) }
    var x:Int { Int(left) }
    var y:Int { Int(top) }
    init(_ name:String,_ id:UInt16,_ x:Int16,_ y:Int16,_ level:Int16) {
        self.name=name
        number=UInt32(id)
        left=x
        top=y
        z=CGFloat(level)
    }
    private enum CodingKeys:String,CodingKey {
        case name,number="id",left="x",top="y",z
    }
}

private struct Tracks {
    let bank:Frames
    let clips:[String:[[Piece]]]
    init(_ dir:URL, _ key:String, _ copies:ToyTrackCache, role who:String, linked:Bool=false, hatch:Bool=false) throws {
        let path=dir.appendingPathComponent(key)
        clips=try ToyTrackCache.read(path,&copies.ordinary)
        let loop=linked || hatch ? nil:clips["deal"]?.flatMap { frame in
            frame.map { (name:$0.name,id:$0.id,x:$0.x,y:$0.y) }
        }
        bank=try Frames(path,loop:loop)
        var lengths=["open":32,"deal":180,"caught":156,"work":120,"peek":44,"resume":48,"close":32]
        if who=="aliu" { lengths.merge(["yawn":121,"tea":45,"wait":72,"ride":169]) { _,n in n } }
        if ["dali","laojiao"].contains(who) { lengths["brace"]=169 }
        if who=="laojiao" { lengths["watch"]=115 }
        if linked {
            lengths=RehearsalClock.durations
            if who=="props" { lengths["park"]=1 }
        }
        if hatch {
            lengths=Dictionary(uniqueKeysWithValues:Theatre.company.map { ($0,RehearsalClock.hatchLength) })
        }
        let available=bank.order.indices
        for (name,n) in lengths {
            guard let track=clips[name], track.count==n,
                  track.allSatisfy({$0.allSatisfy {available.contains($0.id)}})
            else { throw CocoaError(.fileReadCorruptFile) }
        }
    }
}

// The script names its participants. Other registered actors keep their own
// panels and clocks, and can join or leave without rebuilding this scene.
final class Theatre: SKScene {
    static let company=["dali","aliu","laojiao"]
    // The extra 116 pt to the left are transparent except during the tool run.
    static let wing:CGFloat=116
    static let points=CGSize(width:306+wing,height:202)
    private(set) var dreams=[DreamBubble]()
    private let skins:[String:ActorPackage]
    private let art:[String:Tracks]
    private let crate,shade,iris:SKTexture
    private var sprites=[String:SKSpriteNode]()
    private var stack=[(z:CGFloat,owner:String?,contains:(Int,Int)->Bool)]()
    private var glints=[String:(CGPoint,Int)]()
    private var last:TimeInterval?
    private var fromErrand=false
    private var fromCart=false
    private var pivots=[String:CGPoint]()
    let echoes=KeyEcho()
    let locator=Locator()
    private(set) var players=[String:SoloToy]()
    private var program=[String:Act]()
    private let seats=["dali":61,"aliu":153,"laojiao":245]
    private var spacing=92
    private(set) var hatchParent=company[0]
    private var nextParent=0
    private var choiceAt:Int?
    var choosingGlow:Bool { clock.beat == .hatch && choiceAt != nil && clock.frame<177 }
    private var returnHop:Int?
    private var echoOwner="dali"
    private(set) var automaticNap=false
    func footOrigin(_ id:String)->CGPoint { pivots[id] ?? .zero }
    func onStage(_ id:String)->Bool {
        guard clock.beat != .free,trace[id] != nil else { return false }
        if id=="dali" && clock.beat == .errand { return (sprites[id+"_solo"]?.alpha ?? 0)>0.15 }
        return true
    }

    private var fraction=0.0
    private(set) var clock:RehearsalClock
    private(set) var events:DesktopEvents
    var progress:(Int)->Void = { _ in }
    var uptime:()->Double = { ProcessInfo.processInfo.systemUptime }
    var changed: (Int)->Void = { _ in }
    var finished: ()->Void = {}
    var point=CGPoint(x:-500,y:-500)
    private var looks=[String:Skin]()
    // The original Dali control remains independent of the other seats.
    var night:Bool {
        get { outfit("dali").skinID=="night" }
        set { wear("dali",newValue ? "night":"classic") }
    }
    var slow=false
    var interactive=true
    var trace=[String:String]()
    var signals=[String]()
    var feedback:Bool { !glints.isEmpty }

    init(resources:URL, cast:Cast, caught:Int=0, delay:Int=21, completed:Int=0) throws {
        let dir=resources.appendingPathComponent("Show")
        var castList=[String:ActorPackage]()
        var books=[String:Tracks]()
        let copies=ToyTrackCache()
        func load(_ key:String,role:String) throws {
            let table=try Tracks(dir,key,copies,role:role)
            let linked=try Tracks(resources.appendingPathComponent("Events"),key,copies,role:role,linked:true)
            let hatch=try Tracks(resources.appendingPathComponent("Hatch"),key,copies,role:role,hatch:true)
            books[key]=table
            books[key+"-linked"]=linked
            books[key+"-hatch"]=hatch
        }
        for who in Self.company {
            guard let actor=cast.actors.first(where:{$0.characterID==who}) else { throw CocoaError(.fileReadCorruptFile) }
            castList[who]=actor
            try load(actor.standard.art,role:who)
            for look in actor.skins.dropFirst() where look.rig==actor.standard.rig &&
                    look.atlas.anchors==actor.standard.atlas.anchors {
                // Install all three books together or keep the standard outfit.
                do { try load(look.art,role:who) }
                catch { fputs("忽略缺少小剧场动作的外观 \(look.title)\n",stderr) }
            }
        }
        try load("props",role:"props")
        events=DesktopEvents(completed:completed)
        let heights=try JSONDecoder().decode([Int].self,from:Data(contentsOf:dir.appendingPathComponent("aliu/height.json")))
        guard heights.count==169, heights.allSatisfy({(0...28).contains($0)}),
              let image=NSImage(contentsOf:resources.appendingPathComponent("Props/teamCrate.png")) else {
            throw CocoaError(.fileReadCorruptFile)
        }
        skins=castList
        art=books
        clock=RehearsalClock(heights:heights,caught:caught,delay:delay)
        crate=FrameSource.texture(image:image)
        crate.filteringMode = .nearest
        shade=cast.props.shade
        iris=cast.props.eye
        super.init(size:CGSize(width:Self.points.width*2,height:404))
        anchorPoint=CGPoint(x:Self.wing/Self.points.width,y:0)
        backgroundColor = .clear
        scaleMode = .aspectFit
        addChild(echoes)
        addChild(locator)
        focus("dali")
        for id in Self.company {
            let node=SoloToy()
            let left=id=="laojiao"
            node.position.x=CGFloat(2*(seats[id]!+(left ? 40 : -40)))
            node.xScale=left ? -1 : 1
            node.zPosition=12
            players[id]=node
            addChild(node)
            let cloud=DreamBubble(id,book:cast.props.dreams)
            dreams.append(cloud)
            addChild(cloud)
        }
        drawPose()
    }
    required init?(coder:NSCoder) { fatalError() }

    // A restored animal-only selection never passes through the usual
    // order-out transition. Pause the hidden table on the very first frame.
    @MainActor func install(in view:SKView,solo:Bool,friendsOnly:Bool) {
        if solo { rest(detached:true) }
        view.presentScene(self)
        view.isPaused=solo || friendsOnly
    }

    private func sprite(_ key:String) -> SKSpriteNode {
        if let node=sprites[key] { return node }
        let node=SKSpriteNode()
        node.name=key
        node.anchorPoint=CGPoint(x:0,y:1)
        addChild(node)
        sprites[key]=node
        return node
    }

    private func place(_ key:String,_ tex:SKTexture,_ x:Int,_ y:Int,_ z:CGFloat,
                       left:Bool=false,alpha:CGFloat=1,owner:String?=nil) {
        let node=sprite(key)
        if node.texture !== tex { node.texture=tex; node.size=tex.size() }
        node.position=CGPoint(x:x,y:204-y)
        node.xScale=left ? -1 : 1
        node.zPosition=z
        node.isHidden=false
        node.alpha=alpha
        let age=owner.flatMap{glints[$0]?.1} ?? 16
        node.color = .white
        node.colorBlendFactor=0.28*max(0,1-Double(age)/8)
    }

    private func play(_ who:String,_ animation:String,_ i:Int,tableOnly:Bool=false,fade:CGFloat=1,prepare:Bool=false) {
        let id=who=="props" ? who : outfit(who).art
        let linked=RehearsalClock.durations[animation] != nil || animation=="park"
        let hatch=animation=="hatch"
        let book=art[hatch ? id+"-hatch" : linked ? id+"-linked" : id]!
        let clip=book.clips[hatch ? hatchParent : animation]!
        let items=clip[i]
        if prepare {
            book.bank.prepare(items.map(\.id))
            return
        }
        if animation != "park" { trace[who]=(hatch ? "hatch-"+hatchParent : animation)+":\(i)" }
        for p in items {
            let table=p.name=="prop_legs" || p.name=="prop_board"
            if tableOnly && !table { continue }
            if !tableOnly && table && ((clock.job == .errand && [.fold,.close].contains(clock.beat)) ||
                (fromErrand && clock.beat == .open)) { continue }
            if p.name.hasPrefix("bonus_") && !clock.bonus || p.name.hasPrefix("normal_") && clock.bonus { continue }
            let person = Self.company.first { p.name.hasPrefix($0) || p.name=="prop_"+$0+"Helmet" }
            let tile=book.bank.tile(p.id)
            if p.name==who {
                let center:CGFloat=who=="dali" ? 61 : who=="aliu" ? 153 : 245
                let raised=animation=="ride" || linked ? max(0,3-CGFloat(p.y)/2) : 0
                let mid=linked ? (CGFloat(p.x)+tile.texture.size().width/2)/2 : center
                pivots[who]=CGPoint(x:mid-40,y:raised)
            }
            place(p.name,tile.texture,p.x,p.y,p.z,alpha:fade,owner:person)
            if !p.name.lowercased().contains("shadow"), !p.name.hasPrefix("prop_fx_"), p.name != "prop_aliuSeat",
               fade>0.15,let mask=tile.mask {
                stack.append((p.z,person,{ x,y in mask.contains(x-p.x,y-p.y) }))
            }
            if person == nil && !p.name.lowercased().contains("shadow") { signals.append(p.name) }
        }
        if i+1<clip.count && !tableOnly && clock.beat != .free { book.bank.prepare(clip[i+1].map(\.id)) }
    }

    // Use the same single-person poses, contact maps and animated pupils in
    // both modes. The transform mirrors the path, not just an isolated cel.
    private func actor(_ who:String,_ motion:Motion,_ step:Int,offset:Int,left:Bool=false,
                       depth:CGFloat=11,alpha:CGFloat=1) {
        let atlas=outfit(who).atlas
        let r=atlas.clip.clips[motion.rawValue]!
        let frame=r[0]+max(0,min(r[1]-1,step))
        let x=offset+(left ? -1 : 1)*Int(atlas.clip.x[frame])
        let layer=who+"_solo"
        place(layer,atlas.frames[frame],x,0,depth,left:left,alpha:alpha,owner:who)
        let next=motion == .nap ? nod(for:who,ahead:1).depth:step+1
        if next != step && next<r[1] { atlas.frames.prepareFrame(r[0]+next) }
        let feet=atlas.anchors[frame]
        let heel=(feet[0][0]+feet[1][0])/2+9
        pivots[who]=CGPoint(x:(CGFloat(offset)+(left ? -heel : heel))/2-40,y:0)
        trace[who]="\(motion.rawValue):\(step)"
        if alpha>0.15 {
            stack.append((depth,who,{ a,b in
                let px=left ? x-a-1 : a-x
                guard (0..<256).contains(px), (0..<204).contains(b) else { return false }
                let bit=(frame*204+b)*256+px
                return atlas.masks[bit/8] & (1 << (bit%8)) != 0
            }))
        }
        if frame<atlas.clip.eyes.count {
            let eye=atlas.clip.eyes[frame]
            for k in 0...1 {
                let w:CGFloat=k==0 ? 1 : 0.8
                let h=eye[4]
                let dx=(eye[k*2]+8*w).rounded()
                let dy=(eye[k*2+1]-h).rounded()
                let key=who+"_iris\(k)"
                place(key,iris,offset+Int((left ? -dx : dx)-5*w),Int(dy-5*h),depth+0.1,alpha:alpha,owner:who)
                sprite(key).size=CGSize(width:10*w,height:10*h)
            }
        }
    }

    private func independent(_ f:Int) {
        let companions=[("aliu","yawn",clock.yawn),("laojiao","watch",clock.watch)]
        func idle(_ who:String,_ tick:Int)->(Motion,Int) {
            let t=tick+(who=="laojiao" ? 57 : 0)
            let blink=t%177
            return blink<11 ? (.blink,blink):(.home,12+Int(10*sin(Double(t)*0.047)))
        }
        if f==0 {
            // Let the seated actors resolve in parallel with the first turn.
            for (who,_,cue) in companions where cue.frame==nil {
                let (motion,step)=idle(who,cue.clock)
                let atlas=outfit(who).atlas
                atlas.frames.prepareFrame(atlas.clip.clips[motion.rawValue]![0]+step)
            }
        }
        let at=f-clock.returnAt
        if f<35 { actor("dali",.turn,f,offset:42) }
        else if f<206 {
            actor("dali",.approach,f-35,offset:202,left:true,alpha:min(1,max(0,Double(186-f)/45)))
        } else if at>=0 {
            if at<172 { actor("dali",.approach,at,offset:-189,alpha:min(1,Double(at)/55)) }
            else if at<189 { actor("dali",.brake,at-172,offset:-189) }
            else { actor("dali",.home,12,offset:42) }
        }
        for (who,action,cue) in companions {
            if let i=cue.frame { play(who,action,i) }
            else {
                let left=who=="laojiao"
                let (motion,step)=idle(who,cue.clock)
                actor(who,motion,step,offset:left ? 570 : 226,left:left,depth:4)
            }
        }
        let fade=clock.tableFace=="work" || clock.job != .errand ? min(1,Double(max(0,189-at))/14) : 1
        play("props",clock.tableFace,0,tableOnly:true,fade:fade)
    }

    private func deliver(_ f:Int) {
        let height=clock.height
        let fade=clock.beat == .reach ? min(1,Double(f+1)/13) :
                  clock.beat == .release ? min(1,Double(60-f)/18) : 1
        place("crateShade",shade,166,0,1,alpha:fade*(1-Double(height)*0.017))
        place("crate",crate,162,-height,10,alpha:fade)
        signals.append("crate")
        stack.append((10,nil,{x,y in (213...400).contains(x) && (120...196).contains(y+height)}))
        switch clock.beat {
        case .reach where f<45: play("aliu","tea",f)
        case .reach,.raise:
            let elapsed=(clock.beat == .reach ? f : 70+clock.delay+f)-45
            play("aliu","wait",min(71,elapsed*72/(74+clock.delay)))
        case .ride: play("aliu","ride",f)
        case .lower: play("aliu","tea",max(0,44-f))
        case .release: play("aliu","tea",max(0,6-f))
        default: play("aliu","tea",44)
        }
        for who in ["dali","laojiao"] {
            let left=who=="laojiao"
            if clock.beat == .ride {
                play(who,"brace",f)
                continue
            }
            let start=f-(left ? clock.delay : 0)
            let motion:Motion, sample:Int
            switch clock.beat {
            case .reach:
                if start<=0 { motion = .brake; sample=16 }
                else if start<17 { motion = .brake; sample=16-start }
                else if start<70 { motion = .approach; sample=171+start-16 }
                else { motion = .hold; sample=10 }
            case .release: motion = .release; sample=min(f,48)
            default: motion = .lift; sample=height
            }
            actor(who,motion,sample,offset:left ? 801 : -189,left:left,depth:left ? 12 : 11)
        }
    }

    func nod(for id:String,ahead:Int=0)->(depth:Int,age:Double) {
        let delay=id=="aliu" ? 0 : id=="dali" ? 37 : 78
        let waking=clock.beat == .rise
        let now=waking ? clock.wakeAt : clock.frame+ahead
        let age=Double(max(0,now-delay))
        let u=waking ? min(1,Double(max(0,clock.frame+ahead-delay/9))/24) : 0
        let d=age>0 ? Interaction.nod(age)*(1-u*u*(3-2*u)) : 0
        return (Int(d.rounded()),age)
    }

    private func sleepPose() {
        for cloud in dreams {
            let id=cloud.owner
            let center=id=="dali" ? 61 : id=="aliu" ? 153 : 245
            let pose=nod(for:id)
            let left=id=="laojiao"
            let offset=2*(center+(left ? 40 : -40))
            actor(id,.nap,pose.depth,offset:offset,left:left)
            if clock.beat == .rise { cloud.clear() }
            else { cloud.show(age:pose.age-135,x:CGFloat(center)) }
        }
    }

    func cloud(at p:CGPoint)->DreamBubble? {
        guard interactive else { return nil }
        return dreams.first { $0.hit(p) }
    }

    func hasSeat(_ person:ActorPackage)->Bool {
        skins[person.characterID]?.actorID==person.actorID
    }
    func outfit(_ id:String)->Skin {
        looks[id] ?? skins[id]!.standard
    }

    func canWear(_ id:String,_ skinID:String)->Bool {
        guard let look=skins[id]?.skin(skinID) else { return false }
        return art[look.art] != nil
    }

    @discardableResult func wear(_ id:String,_ skinID:String)->Bool {
        guard canWear(id,skinID),let next=skins[id]?.skin(skinID) else { return false }
        guard next.skinID != outfit(id).skinID else { return true }
        looks[id]=next
        if let node=players[id],node.playing { node.advance(0,skin:next) }
        drawPose()
        return true
    }
    func focus(_ id:String) {
        echoOwner=id
        let x=CGFloat(2*(seats[id] ?? 61))
        if echoes.position.x != x { echoes.clear() }
        echoes.position=CGPoint(x:x,y:215)
    }
    var canReact:Bool { clock.job == .cards && !clock.performing && clock.beat != .rise }
    @discardableResult func react(_ acts:[String:Act])->Bool {
        guard canReact,!acts.isEmpty,acts.allSatisfy({ players[$0.key] != nil && outfit($0.key).moments[$0.value.key] != nil }) else {return false}
        program=acts
        // Use the existing transparent wing. Only spread the closer seats
        // when a fan opens or the two inward-facing actors both reach out.
        spacing=acts.values.contains(where:{$0.key == .heat}) ? 144 :
            (acts["aliu"] != nil && acts["laojiao"] != nil ? 108 : 92)
        if let who=acts.first(where:{$0.value.key == .type})?.key { focus(who) }
        ask(.interlude)
        return true
    }
    private func clearProgram() {
        program.removeAll()
        spacing=92
        returnHop=nil
        echoes.position.x=CGFloat(2*seats[echoOwner]!)
        for node in players.values { node.end() }
    }
    private func stepProgram() {
        let f=clock.frame
        let duration=spacing>92 ? 31 : 0
        if let returnHop {
            if f-returnHop>=duration { clearProgram();clock.endInterlude() }
            return
        }
        if f<duration { return }
        for (id,act) in program {
            guard let node=players[id] else { continue }
            let look=outfit(id)
            if f==duration,let book=look.moments[act.key] {
                node.begin(book,moment:act.key)
                if act.twist { node.boost() }
            } else {
                node.advance(1,skin:look,echo:clock.job == .interlude ? echoes : nil)
            }
        }
        if !players.values.contains(where:{$0.playing}) {
            if duration>0 { returnHop=f }
            else { clearProgram();clock.endInterlude() }
        }
    }

    private func drawProgram(_ f:Int) {
        let phase=returnHop.map { f-$0 } ?? f
        let u=min(1,max(0,Double(phase-6)/16))
        let distance=Double(spacing-92)*(returnHop==nil ? u : 1-u)
        for id in Self.company {
            let node=players[id]!
            let left=node.xScale<0
            let delta=Double((245-seats[id]!)/92)*distance
            let mid=2*seats[id]!-Int((2*delta).rounded())
            let x=mid+(left ? 80 : -80)
            node.position.x=CGFloat(x)
            if echoOwner==id { echoes.position.x=CGFloat(mid) }
            if spacing>92 && !left && phase<31 {
                actor(id,returnHop==nil ? .hopBack : .hopForward,phase,offset:x)
            } else if node.playing {
                pivots[id]=CGPoint(x:CGFloat(mid)/2-40,y:0)
                trace[id]="\(node.moment!.rawValue):\(node.sample)"
                stack.append((12,id,{a,b in node.hit(left ? x-a-1 : a-x,b)}))
            } else {
                let t=f+seats[id]!
                let blink=t%177
                actor(id,blink<11 ? .blink : .home,blink<11 ? blink : 12+Int(9*sin(Double(t)*0.047)),
                      offset:x,left:left,depth:4)
            }
        }
    }

    // A pair of glints marks the last helmet selected. Both disappear
    // before the egg settles and neither is part of pointer hit testing.
    private func drawChoice(_ frame:Int) {
        guard let at=choiceAt,let x=seats[hatchParent],frame<177 else { return }
        let age=frame-at
        let fade=min(1,Double(177-frame)/14,Double(age+2)/5)
        for side in [-1,1] {
            let wave=sin(Double(age)*0.17+Double(side))
            let radius=8+Int((wave+3*max(0,1-Double(age)/10)).rounded())
            let node=sprite("picked-\(side)")
            node.texture=KeyEcho.glint
            node.size=CGSize(width:2*radius,height:2*radius)
            node.position=CGPoint(x:2*x+side*79-radius,y:163+Int((6*wave).rounded())+radius)
            node.zPosition=32
            node.alpha=fade
            node.isHidden=false
        }
    }

    // The optional desk button is a second input for the same choice. It
    // never simulates a pointer press, takes a drag, or changes a late shot.
    func nextHelmet() {
        guard clock.choosing,let i=Self.company.firstIndex(of:hatchParent) else { return }
        hatchParent=Self.company[(i+1)%Self.company.count]
        choiceAt=clock.frame
        drawPose()
    }

    private func drawPose(resuming:Bool=false) {
        for sprite in sprites.values { sprite.isHidden=true }
        defer {
            for sprite in sprites.values where sprite.isHidden && sprite.texture != nil { sprite.texture=nil }
        }
        stack.removeAll(keepingCapacity:true)
        trace.removeAll(keepingCapacity:true)
        signals.removeAll(keepingCapacity:true)
        let f=clock.frame
        if clock.beat != .nap && clock.beat != .rise {
            for cloud in dreams { cloud.clear();cloud.discardFade() }
        }
        switch clock.beat {
        case .interlude: drawProgram(f)
        case .hatch:
            for who in Self.company+["props"] { play(who,"hatch",f) }
            drawChoice(f)
        case .nap,.rise: sleepPose()
        case .errand: independent(f)
        case .reach,.raise,.ride,.lower,.release: deliver(f)
        case .free:
            glints.removeAll()
            point=CGPoint(x:-500,y:-500)
            // A hand-off frame covers the display cycle before AppKit swaps
            // the shared panel for independent ones.
            for id in Self.company { play(id,"open",0,prepare:true) }
            for id in Self.company { play(id,"open",0) }
            Frames.clearCycle()
            return
        default:
            if clock.job == .errand && [.fold,.close].contains(clock.beat) {
                play("props",clock.tableFace,0,tableOnly:true)
            } else if fromErrand && clock.beat == .open {
                play("props","deal",0,tableOnly:true)
            }
            let reverse=clock.beat == .fold
            func table(_ prepare:Bool) {
                for who in Self.company+["props"] {
                    play(who,reverse ? "open" : clock.beat.rawValue,reverse ? 31-f : clock.pose(for:who),prepare:prepare)
                }
            }
            // The first frame may use a different bank. Resolve its layers
            // together on entry instead of pinning every outfit at launch.
            if resuming || f==0 { table(true) }
            table(false)
        }
        if events.parked && [.open,.deal,.caught,.work,.peek,.resume,.fold,.close].contains(clock.beat) {
            let fade:CGFloat=clock.beat == .open && !fromCart ? min(1,Double(f+1)/14) :
                ([.fold,.close].contains(clock.beat) && ![.haul,.stow].contains(clock.job) ? min(1,Double(32-f)/14) : 1)
            play("props","park",0,fade:fade)
        }
        stack.sort { $0.z>$1.z }
        for (id,(p,age)) in glints {
            for i in 0..<4 {
                let key=id+"_spark\(i)"
                let node=sprite(key)
                let r=CGFloat(7+age)
                let a=Double(i)*Double.pi/2
                node.color = i%2==0 ? .white : .systemYellow
                node.size=CGSize(width:i%2==0 ? 6 : 3,height:i%2==0 ? 3 : 6)
                node.position=CGPoint(x:(p.x*2+r*cos(a)).rounded()-2,y:(204-p.y*2+r*sin(a)).rounded()+2)
                node.zPosition=40
                node.isHidden=false
                node.alpha=min(1,Double(13-age)/7)
            }
        }
    }

    func hit(_ p:CGPoint) -> String? {
        guard interactive else { return nil }
        return stack.first { $0.contains(Int(floor(p.x*2)),Int(floor(p.y*2))) }?.owner
    }

    @discardableResult func press(_ p:CGPoint) -> String? {
        guard let id=hit(p) else { return nil }
        glints[id]=(p,0)
        point=p
        if clock.choosing { hatchParent=id; choiceAt=clock.frame }
        if clock.beat == .interlude { players[id]?.boost() }
        if clock.beat == .nap && clock.job == .nap { clock.ask(.cards) }
        clock.sense(p)
        clock.gesture(id)
        drawPose()
        return id
    }

    func detach() {
        locator.clear()
        echoes.clear()
        clearProgram()
        if !clock.performing { events.withdraw(keepCargo:true) }
        clock.detach()
        if clock.beat == .free { drawPose(); finished() }
    }

    func gesture(_ id:String) { clock.gesture(id) }
    func tempo(_ pace:Double) { clock.pace=0.62+0.38*pace }

    func input(now:Double, keys:UInt32?, supply:Supply?, available:Bool=true) {
        let selected=events.sample(now:now,total:keys,supply:supply,available:available && clock.accepting)
        if selected == .hammer || (events.started == .hammer && clock.beat == .hammer) {
            clock.pace=max(selected == .hammer ? 0 : clock.pace,events.pace)
        }
        if let selected { clock.ask(selected) }
    }
    func arrive(_ batch:Freight) { events.shipmentArrived(batch) }
    func forgetFolder() {
        events.forgetFolder()
        if let job=events.started,job.isLarge || job == .parcel { disable(job) }
    }
    func disable(_ job:RehearsalClock.Job) {
        guard !clock.performing,events.started==job else { return }
        events.withdraw(keepCargo:false)
        clock.ask(.cards)
    }

    func rest(detached:Bool) {
        locator.clear()
        echoes.clear()
        clearProgram()
        automaticNap=false
        events.suspend()
        let fresh=RehearsalClock(heights:clock.rideHeights,caught:clock.count,delay:clock.delay)
        clock=fresh
        if detached { clock.detach() }
        fromErrand=false
        fromCart=false
        glints.removeAll()
        point=CGPoint(x:-500,y:-500)
        resetTime()
        drawPose()
        if !detached { Frames.clearCycle() }
    }

    func preview(_ job:RehearsalClock.Job,pace:Double=1) {
        guard !clock.performing else { return }
        events.withdraw(keepCargo:true)
        events.previewing(job)
        clock.pace=pace
        ask(job)
    }

    func ask(_ job:RehearsalClock.Job) {
        if job == .hatch && clock.job != .hatch {
            choiceAt=nil
            hatchParent=Self.company[nextParent]
        }
        if job == .nap || job == .free { echoes.clear();automaticNap=false }
        if clock.beat != .interlude && job != .interlude && !program.isEmpty { clearProgram() }
        if !clock.performing && (events.preview ?? events.started) != job {
            events.withdraw(keepCargo:true)
        }
        let entering=clock.beat == .free
        clock.ask(job)
        if entering { fromErrand=false; drawPose() }
    }

    func resetTime() { last=nil; fraction=0 }

    override func update(_ time:TimeInterval) {
        defer {
            if let id=locator.target {
                let feet=footOrigin(id)
                let sleeping=clock.beat == .nap
                let top:CGFloat=sleeping ? 198 : clock.beat == .hatch ? 342 : clock.beat == .interlude ? 282:237
                let turning=id=="dali" && clock.beat == .errand && clock.frame<35
                let x=turning ? CGFloat(2*seats[id]!) : max(-2*Self.wing+50,min(562,2*(feet.x+40)))
                let point=CGPoint(x:x,y:min(342-top,2*feet.y))
                locator.update(time,at:onStage(id) ? point:nil,offset:CGPoint(x:sleeping ? -43:0,y:top))
                if clock.beat == .errand && id=="dali" { locator.alpha*=sprites["dali_solo"]?.alpha ?? 0 }
            }
        }
        let dt=max(0,time-(last ?? time))
        last=time
        let frames=dt*60
        echoes.advance(frames)
        let elapsed=frames>=0.75 ? 1 : frames
        fraction+=elapsed*(slow ? 0.5 : 1)
        guard fraction>=0.99999 else { return }
        fraction=max(0,fraction-1)
        let was=clock.beat
        let old=clock.count
        let deliveries=clock.deliveries
        let running=clock.performing
        clock.sense(interactive ? point : CGPoint(x:-500,y:-500))
        let resting=clock.job == .nap
        clock.advance()
        if !resting && clock.job == .nap { automaticNap=true }
        if clock.job != .nap { automaticNap=false }
        if clock.beat == .interlude { stepProgram() }
        if clock.beat == .rise {
            for cloud in dreams {
                if was == .nap { cloud.dismiss() }
                else { cloud.releaseFrame(1) }
            }
        }
        if was != clock.beat {
            if was == .hatch,let index=Self.company.firstIndex(of:hatchParent) {
                nextParent=(index+1)%Self.company.count
            }
            fromErrand=was == .errand && clock.tableFace=="deal" && clock.beat == .open
            fromCart=[.cart,.haul,.stow].contains(was) && clock.beat == .open
        }
        if clock.count != old { changed(clock.count) }
        if clock.deliveries != deliveries {
            let value=events.completed
            events.landed()
            if value != events.completed { progress(events.completed) }
        }
        if running && !clock.performing { events.finish(now:uptime()) }
        // A hidden theatre can outlive the shared tile cache. Ask every
        // participant for this beat together after a gap in display ticks.
        drawPose(resuming:frames>=3)
        glints=glints.compactMapValues { $0.1<12 ? ($0.0,$0.1+1) : nil }
        if was != .free && clock.beat == .free { finished() }
    }
}
