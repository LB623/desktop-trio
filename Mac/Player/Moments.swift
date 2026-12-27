import SpriteKit

enum Moment:String,CaseIterable { case type,cinema,coffee,cell,heat }
enum Prompt:Int,CaseIterable {
    case typing,work,watch,plug,low,full,hot,surprise
    var prop:Moment {
        switch self {
        case .typing:return .type
        case .hot:return .heat
        case .watch:return .cinema
        case .plug,.low,.full:return .cell
        case .surprise,.work:return .coffee
        }
    }
    var title:String {
        switch self {
        case .typing:return "跟我打字"
        case .work:return "工作久了，来杯咖啡"
        case .watch:return "一起看视频"
        case .plug:return "接上充电器"
        case .low:return "电量告急"
        case .full:return "充满了"
        case .hot:return "电脑发热"
        case .surprise:return "随机来一出"
        }
    }
}

// Decoded from counts and coarse states only. No key event or audio sample
// ever passes through the scene. The simulation drives this same interface.
struct Reading {
    var keys:UInt32?
    var activity:UInt32?
    var media:Bool?
    var supply:Supply?
    var percent:Int?
    var charging:Bool?
    var full:Bool?
    var heat:Int?
}
struct Response {
    var strikes=0
    var rate=0.0
    var cue:Prompt?
}
struct DeskRhythm {
    private var previous:Reading?
    private var last=0.0
    private var lastKey = -100.0, lastActive = -100.0
    private var workStart=0.0
    private var watching:Double?
    private var nextWatch=0.0,nextWork=0.0,nextKeys=0.0,nextIdle=0.0
    private var low=false, warm=false
    private var rate=0.0, count=0
    private var lastSupplyChange = -100.0
    private var pending:(Prompt,Double)?
    var random:(ClosedRange<Double>)->Double={ Double.random(in:$0) }
    mutating func reset() {
        let f=random
        self=Self()
        random=f
    }
    mutating func read(_ fresh:Reading,now:Double,free:Bool=true)->Response {
        defer { previous=fresh;last=now }
        guard let old=previous,now>=last,now-last<2.5 else {
            reset()
            nextIdle=now+random(18...41)
            if fresh.media==true { watching=now }
            return Response()
        }
        func diff(_ a:UInt32?,_ b:UInt32?)->Int {
            guard let a,let b,a>=b else {return 0}
            return min(80,Int(a-b))
        }
        let dk=diff(fresh.keys,old.keys)
        let active=dk>0 || diff(fresh.activity,old.activity)>0
        rate*=exp(-(now-last)*2.6)
        rate+=Double(dk)*2.6
        if dk>0 {
            if now-lastKey>1.35 { count=0 }
            count+=dk;lastKey=now
        } else if fresh.keys==nil { rate=0;count=0 }
        if fresh.keys==nil && fresh.activity==nil {
            lastActive = -100
            lastKey = -100
        }
        if active {
            if now-lastActive>15 { workStart=now }
            lastActive=now
        }
        if fresh.media==true {
            if watching==nil { watching=now }
        } else { watching=nil }
        // One pending scene at most. Never replay a stale signal after a
        // switch, a nap, going offline, or a newer battery transition.
        if let (cue,deadline)=pending {
            let valid:Bool
            switch cue {
            case .low:valid=fresh.supply == .battery && (fresh.percent ?? 101)<=20
            case .plug:valid=fresh.supply == .external
            case .full:valid=fresh.full==true && fresh.supply == .external
            case .hot:valid=(fresh.heat ?? 0)>=1
            default:valid=false
            }
            if deadline<now || !valid { pending=nil }
        }
        if let value=fresh.percent, fresh.supply == .battery {
            if value>24 {low=false}
            if value<=20 && !low { low=true;pending=(.low,now+22) }
        } else if fresh.supply == .external { low=false }
        if fresh.supply == .external && now-lastSupplyChange>=6 {
            if old.supply == .battery || (fresh.charging==true && old.charging==false) {
                pending=(.plug,now+22);lastSupplyChange=now
            } else if fresh.full==true && old.full==false {
                pending=(.full,now+22);lastSupplyChange=now
            }
        }
        if let thermal=fresh.heat {
            if thermal==0 { warm=false }
            if !warm && thermal>=1 {
                warm=true
                if pending==nil { pending=(.hot,now+22) }
            }
        }
        var result=Response(strikes:dk,rate:min(1,rate/12))
        guard free else { return result }
        if let (cue,_)=pending {
            result.cue=cue;pending=nil
        } else if let watching, now-watching>=6,now>=nextWatch,now-lastKey>2 {
            result.cue = .watch;nextWatch=now+random(85...165)
        } else if now-lastActive<12 && now-workStart>=48 && now>=nextWork {
            result.cue = .work;nextWork=now+random(95...185)
        } else if count>=4 && dk>0 && now>=nextKeys {
            result.cue = .typing
            nextKeys=now+1.5
        } else if now>=nextIdle && now-lastKey>8 && fresh.media != true {
            result.cue = .surprise
        }
        if result.cue != nil { nextIdle=now+random(48...98) }
        return result
    }
}

struct Act:Equatable {
    let key:Moment
    let twist:Bool
    init(_ key:Moment,_ twist:Bool=false) { self.key=key;self.twist=twist }
}

// Prefer a different lead and partner on the next occurrence of the same cue.
struct Casting {
    private var last=[Prompt:String]()
    private var previous:Act?
    var pick:(Int)->Int={ Int.random(in:0..<$0) }
    mutating func choose(_ cue:Prompt,among ids:[String],preview:Bool=false)->[String:Act] {
        guard !ids.isEmpty else { return [:] }
        var options:[Act]
        switch cue {
        case .typing:options=[Act(.type)]
        case .work:options=[Act(.coffee),Act(.coffee,true)]
        case .watch:options=[Act(.cinema),Act(.cinema,true)]
        case .low:options=[Act(.cell)]
        case .plug,.full:options=[Act(.cell,true)]
        case .hot:options=[Act(.heat),Act(.heat,true)]
        case .surprise:options=[Act(.coffee),Act(.coffee,true),Act(.heat,true),Act(.cinema,true),Act(.type,true)]
        }
        let preferred=cue == .watch ? "aliu" : cue == .work || cue == .low ? "laojiao" : "dali"
        let pool=ids.filter { $0 != last[cue] }
        let eligible=pool.isEmpty ? ids : pool
        let lead=preview && cue != .surprise && eligible.contains(preferred) ? preferred : eligible[pick(eligible.count)]
        var act=options[0]
        if !preview || cue == .surprise {
            if let previous,options.count>1 { options.removeAll { $0==previous } }
            act=options[pick(options.count)]
        }
        previous=act;last[cue]=lead
        var cast=[lead:act]
        let partners=ids.filter { $0 != lead }
        if !partners.isEmpty && (cue == .full || (!preview && pick(3)==0)) {
            let partner=partners[pick(partners.count)]
            switch cue {
            case .full:cast[partner]=Act(.coffee,true)
            case .watch:cast[partner]=Act(.coffee)
            case .work:cast[partner]=Act(.coffee,!act.twist)
            case .typing:cast[partner]=Act(.coffee,pick(2)==0)
            case .hot:cast[partner]=Act(.heat,!act.twist)
            case .surprise:cast[partner]=act.key == .cinema ? Act(.coffee) : Act(.cinema)
            default:break
            }
        }
        return cast
    }
}

// Keep receiving keystrokes independently of any gesture, even when the
// worker is finishing a skit. All glyphs are invented, never the typed key.
final class KeyEcho:SKNode {
    static var glint:SKTexture { artwork[0] }
    private static let artwork:[SKTexture]=[
        ["...11...","..1221..","..1221..","11233211","12333321","11233211","..1221..","...11..."],
        ["..111...","..1231..",".1231...","123331..","111231..","..121...","..11....","..1....."],
        ["........","..1111..",".122331.","12333321","12333321",".122221.","..1111..","........"]
    ].map { rows in
        let colors:[[UInt8]]=[[0,0,0,0],[47,33,62,255],[255,169,47,255],[255,251,188,255]]
        let data=Data(rows.joined().flatMap { colors[$0.wholeNumberValue ?? 0] })
        let t=FrameSource.texture(data:data,size:CGSize(width:8,height:8))
        t.filteringMode = .nearest
        return t
    }
    private var ages=[Double](repeating:100,count:12)
    private var slots=[SKSpriteNode]()
    private var index=0
    private(set) var remaining=0.0
    private(set) var pace=0.0
    private(set) var strikes=0
    var active:Bool { remaining>0 }
    var visible:Bool { slots.contains { !$0.isHidden } }
    override init() {
        super.init()
        zPosition=90
        for i in ages.indices {
            let node=SKSpriteNode(texture:Self.artwork[i%3])
            node.isHidden=true
            slots.append(node);addChild(node)
        }
    }
    required init?(coder:NSCoder) { fatalError() }
    func strike(_ count:Int,rate:Double) {
        guard count>0 else { return }
        remaining=69
        pace=rate
        strikes+=count
        for _ in 0..<min(count,slots.count) {
            ages[index]=0
            show(index,0)
            index=(index+1)%slots.count
        }
    }
    private func show(_ i:Int,_ t:Double) {
        let node=slots[i]
        node.isHidden=false
        let side:Double=i%2==0 ? -1:1
        node.position=CGPoint(x:(side*(39+t*Double(13+i%4*6))).rounded(),y:(-6+32*t+16*sin(.pi*t)+Double(i%3*4)).rounded())
        node.setScale((1.63-0.63*t)*(0.85+0.4*pace))
        node.alpha=min(1,2.5*(1-t))
    }
    func advance(_ ticks:Double) {
        remaining=max(0,remaining-ticks)
        for i in ages.indices where ages[i]<21 {
            ages[i]+=ticks
            if ages[i]>=21 { slots[i].isHidden=true }
            else { show(i,ages[i]/21) }
        }
    }
    func clear() {
        remaining=0
        for i in ages.indices { ages[i]=100;slots[i].isHidden=true }
    }
}

// Frames 42 and 90 are identical at all four costumes. Complete a wrist
// cycle before closing the keyboard or handing it on to another actor.
struct Typist {
    private var duration=0.0
    mutating func advance(_ amount:Double,from frame:Double,echo:KeyEcho,finish:Bool)->Double {
        duration+=amount
        guard !finish,echo.active,duration<660,frame>=42,frame<90 else {return frame+amount}
        let t=frame+amount*(0.59+0.41*echo.pace)
        return t>=90-0.00001 ? max(42,t-48) : t
    }
}

// Continual key feedback has its own clock. A long sketch may take the
// hands, but it cannot consume a key pulse or restart the desktop cooldown.
final class DeskShow {
    var rhythm=DeskRhythm()
    var casting=Casting()
    var surprises=true
    private var lastKeyboard:String?
    private var hammerAfter=0.0
    private var connected=false
    private var afterWake:Prompt?
    func reset() {
        rhythm.reset()
        lastKeyboard=nil
        hammerAfter=0
        connected=false
        afterWake=nil
    }

    private func start(_ cue:Prompt,table:Theatre?,solos:[Stage],preview:Bool)->Bool {
        if let table,!table.canReact { return false }
        let ready=solos.filter { $0.availableForMoment && $0.fits(cue.prop) }
        let ids=table == nil ? ready.map{$0.actor.actorID} : Theatre.company
        let acts=casting.choose(cue,among:ids,preview:preview)
        if let table { return table.react(acts) }
        var started=false
        for actor in ready {
            guard let act=acts[actor.actor.actorID] else {continue}
            if actor.react(act) { started=true }
            else if cue == .surprise && actor.react(Act(.coffee,true)) { started=true }
        }
        return started
    }
    @discardableResult func preview(_ cue:Prompt,table:Theatre?,solos:[Stage])->Bool {
        afterWake=nil
        return start(cue,table:table,solos:solos,preview:true)
    }

    @discardableResult func sample(_ reading:Reading,now:Double,table:Theatre?,solos:[Stage],free:Bool=true)->Response {
        let sleeper=solos.first { $0.state.sleeping && !$0.manualNap && !$0.playbackPaused &&
                                  !$0.gathering && !$0.skin.moments.isEmpty }
        let canWake=table?.automaticNap ?? (sleeper != nil && !solos.contains(where:\.hearsKeys))
        let ready=free && (table?.canReact ?? solos.contains(where:\.availableForMoment))
        var result=rhythm.read(reading,now:now,free:(ready || free && canWake) && afterWake==nil)
        if afterWake == .watch && reading.media != true { afterWake=nil }
        if ready,let cue=afterWake { result.cue=cue;afterWake=nil }
        if free && canWake {
            if result.cue == .watch || result.cue == .work { afterWake=result.cue }
            if result.strikes>0 || afterWake != nil {
                table?.ask(.cards)
                sleeper?.wake()
            }
            result.cue=nil
        }
        if let table {
            if table.clock.beat == .hammer && result.strikes>0 { table.tempo(result.rate) }
        }
        if let cue=result.cue {
            if (cue == .typing && solos.contains(where:{$0.toy.moment == .type && $0.hearsKeys})) ||
                (cue == .surprise && !surprises) {
                result.cue=nil
            } else if let table,cue == .surprise,table.canReact,rhythm.random(0...1)<0.25 {
                table.ask(.hatch)
            } else if let table,cue == .typing,hammerAfter>0,now>=hammerAfter {
                table.tempo(result.rate)
                table.focus("dali")
                table.ask(.hammer)
                hammerAfter=now+rhythm.random(55...85)
            } else if let table,cue == .plug,connected {
                connected=false
                table.ask(.fan)
            } else {
                if cue == .typing && hammerAfter==0 { hammerAfter=now+rhythm.random(40...60) }
                if cue == .plug { connected=true }
                if !start(cue,table:table,solos:solos,preview:false) { result.cue=nil }
            }
        }
        guard result.strikes>0 else { return result }
        if let table {
            if table.clock.job != .nap && table.clock.job != .free {
                table.echoes.strike(result.strikes,rate:result.rate)
            }
        } else {
            let listeners=solos.filter(\.hearsKeys)
            let target=listeners.first { $0.toy.moment == .type } ??
                listeners.first { $0.actor.actorID==lastKeyboard } ?? listeners.first
            lastKeyboard=target?.actor.actorID
            target?.echoes.strike(result.strikes,rate:result.rate)
        }
        return result
    }
}
