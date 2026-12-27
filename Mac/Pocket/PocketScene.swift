import SpriteKit

// Project the current performance into the board's own 128×32 coordinates.
// No desktop origin, event counter, path or cursor position is an input.
struct PocketScene {
    private let roster:[ActorPackage]
    private let ids:[String:UInt8]
    private var lastSolo:String?
    private var lastFriend:String?
    private weak var keeper:Stage?
    private let pages=CompanionPages()
    private final class CompanionPages {
        private var roster=[UInt8]()
        private var elapsed=0.0
        private var previous:Double?
        func reset() { roster=[];previous=nil;elapsed=0 }
        func current(_ actors:[Pocket.Actor],now:Double,holding:Bool)->Int {
            let ids=actors.map(\.id)
            if roster != ids { reset();roster=ids }
            if let previous,!holding,!actors.allSatisfy(\.paused) {
                elapsed+=max(0,now-previous)
            }
            previous=now
            return Int(elapsed/8)
        }
    }

    init(_ cast:Cast) {
        roster=cast.actors
        // Keep the top five IDs for window companions on legacy displays.
        ids=Dictionary(uniqueKeysWithValues:cast.actors.prefix(250).enumerated().map {
            ($0.element.actorID,UInt8($0.offset+1))
        })
    }

    mutating func press(table:Theatre?,solos:[Stage],friends:[FriendStage]=[],
                        visits:Visits?=nil,light:Pocket.LightInput?=nil) {
        if let table {
            if table.clock.choosing { table.nextHelmet() }
            else if table.canReact { table.ask(.hatch) }
            return
        }
        if solos.isEmpty {
            let awake=friends.filter { $0.active && !$0.sleeping && !$0.playbackPaused && !$0.dragging }
            guard !awake.isEmpty else { return }
            let i=awake.firstIndex { $0.book.id==lastFriend } ?? -1
            let next=awake[(i+1)%awake.count]
            next.play(.trick)
            lastFriend=next.book.id
            return
        }
        if let playing=solos.first(where:{ $0.actor.actorID==lastSolo && $0.toy.open &&
                !$0.toy.boosted && !$0.playbackPaused }) {
            playing.perform()
            return
        }
        let canOffer=light != nil && keeper?.palm==nil && visits?.engaged==false
        let ready=solos.filter { ($0.availableForMoment && $0.skin.toy != nil) || (canOffer && $0.canLight) }
        guard !ready.isEmpty else { return }
        let i=ready.firstIndex { $0.actor.actorID==lastSolo } ?? -1
        let next=ready[(i+1)%ready.count]
        if canOffer,next.canLight,let visits,let id=ids[next.actor.actorID],id>0,
           solos.prefix(Pocket.capacity).contains(where:{$0===next}) {
            next.releaseLight(visits.air)
            keeper=next
        } else { next.perform() }
        lastSolo=next.actor.actorID
    }

    func disconnect() { keeper?.stopLight();pages.reset() }

    private func actor(_ a:ActorPackage)->Pocket.Actor? {
        guard let id=ids[a.actorID] else { return nil }
        let roles:[String:Pocket.Role]=["dali":.dali,"aliu":.aliu,"laojiao":.laojiao,"xiaoman":.xiaoman]
        return Pocket.Actor(id:id,role:roles[a.characterID] ?? .guest)
    }

    private func performance(_ toy:SoloToy,_ a:inout Pocket.Actor) {
        a.encore=toy.boosted
        a.frame=toy.sample
        a.duration=toy.length
        if let role=toy.role {
            a.move=(role == .sender || role == .retort) ? .launch : .receive
        } else if let moment=toy.moment {
            switch moment {
            case .type: a.move = .type
            case .cinema: a.move = .cinema
            case .coffee: a.move = .coffee
            case .heat: a.move = .heat
            case .cell: a.move = .cell
            }
        } else {
            switch a.role {
            case .dali: a.move = .forge
            case .aliu: a.move = .gum
            case .laojiao: a.move = .plane
            case .xiaoman: a.move = .firefly
            case .guest,.bunny,.seal: a.move = .cheer
            }
        }
    }

    private func solo(_ s:Stage)->Pocket.Actor? {
        guard var a=actor(s.actor) else { return nil }
        let state=s.state
        a.left=state.facingLeft
        a.night=s.skin.skinID=="night"
        if s.toy.playing {
            performance(s.toy,&a)
        } else {
            let motion=state.motion
            if let clip=state.clips[motion.rawValue] {
                a.frame=state.index-clip[0]
                a.duration=clip[1]
            }
            switch motion {
            case .home,.toe: a.move = .rest
            case .blink: a.move = .blink
            case .approach,.brake,.back: a.move = .walk
            case .turn: a.move = .turn
            case .hopForward,.hopBack: a.move = .hop
            case .tapHead,.tapBody,.tapBoot,.tapFarBoot,.pat,.nuzzle,.helmet: a.move = .pat
            case .yawn: a.move = .yawn
            case .watch: a.move = .watch
            case .nap:
                // The Mac indexes 61 postures by eyelid closure and head
                // depth, both on the way down and back up. Never extrapolate.
                a.move = .nap
                a.duration=0
            case .wake: a.move = .wake
            case .pickup,.swing: a.move = .grab
            case .land: a.move = .drop
            case .ready,.hold,.regrip: a.move = .hold
            case .lift,.release: a.move = .lift
            case .thumb,.warm: a.move = .cheer
            }
        }
        a.paused=s.playbackPaused
        a.slow=state.slow
        return a
    }

    private func visitor(_ s:FriendStage)->Pocket.Actor? {
        guard s.active else { return nil }
        var a:Pocket.Actor
        let profile=s.book.gift
        if s.book.portrait != nil {
            a=Pocket.Actor(id:251,role:.bunny)
        } else { switch profile?.projection ?? s.book.id {
        case "puff","bunny": a=Pocket.Actor(id:profile?.wireID ?? 254,role:.bunny)
        case "pip","seal": a=Pocket.Actor(id:profile?.wireID ?? 255,role:.seal)
        default: return nil
        } }
        a.left=s.facingLeft
        a.frame=s.sample
        a.duration=s.count
        a.slow=s.slow
        a.paused=s.playbackPaused
        switch s.motion {
        case .idle: a.move = .rest
        case .look: a.move = .watch
        case .tap: a.move = .pat
        case .trick: a.move = .cheer
        case .lift:
            a.move = .lift
            a.frame+=1
            a.duration+=2
        case .carry: a.move = .grab
        case .land: a.move = .drop
        case .doze: a.move = .yawn
        case .sleep: a.move = .nap
        case .wake: a.move = .wake
        }
        return a
    }

    // A group's seats stay fixed throughout an errand. Omit the off-stage
    // worker without moving the table or renumbering his two co-workers.
    private func member(_ id:String,_ table:Theatre,x:Int)->Pocket.Actor? {
        guard let entry=roster.first(where:{ $0.characterID==id }),var a=actor(entry) else { return nil }
        let c=table.clock
        a.x=x
        a.left=id=="laojiao"
        a.night=table.outfit(id).skinID=="night"
        a.slow=table.slow
        a.frame=c.pose(for:id)
        if c.beat == .nap || c.beat == .rise {
            a.move = .nap
            a.frame=table.nod(for:id).depth
        } else if c.beat == .errand {
            if id=="dali" {
                let after=c.frame-c.returnAt
                if c.frame<35 {
                    a.move = .turn
                    a.duration=35
                } else if c.frame<186 || after>0 {
                    a.left=after<0
                    a.frame=a.left ? c.frame-35 : after
                    a.duration=a.left ? 151:189
                    a.move = .walk
                    let part=min(1,Double(a.frame)/Double(a.duration))
                    a.x=Int((Double(x)*(a.left ? 1-part:part)).rounded())
                } else { return nil }
            } else if id=="aliu",let f=c.yawn.frame {
                a.move = .yawn; a.frame=f; a.duration=c.yawn.duration
            } else if id=="laojiao",let f=c.watch.frame {
                a.move = .watch; a.frame=f; a.duration=c.watch.duration
            }
        } else if c.beat == .interlude,let toy=table.players[id],toy.playing {
            performance(toy,&a)
        }
        return a
    }

    private func cargo(_ table:Theatre,_ s:inout Pocket.Show) {
        let scene=s.scene
        let key=scene == .parcel ? "prop_parcel":"prop_freight"
        guard let box=table.childNode(withName:key) as? SKSpriteNode,!box.isHidden else { return }
        s.prop = .crate
        let bottom=box.frame.minY
        s.y=30-max(0,min(9,Int(((bottom-6)/7).rounded())))
        if scene == .parcel {
            let left=s.actors.first { $0.role == .dali }?.x ?? 30
            s.x=left+min(15,max(4,Int((box.frame.midX-122)/8)))
            if s.y<30 { s.owners=1 }
        } else if scene != .evict {
            // Leave a lane on the right for non-participants. Use the
            // actual freight trajectory so the wheels and hands never lag.
            let extent:CGFloat=scene == .cart ? 160:106
            let progress=max(0,min(1,(box.frame.midX-(scene == .cart ? 90:78))/extent))
            let n=s.actors.count
            let travel=n==6 ? 3 : n==5 ? 6 : n>3 ? 10:27
            s.x=(n>=5 ? 25:34)+Int((progress*CGFloat(travel)).rounded())
        }
    }

    private func scene(_ table:Theatre,_ s:inout Pocket.Show) {
        let c=table.clock
        s.frame=c.frame
        s.slow=table.slow
        s.bonus=c.bonus
        s.seated=c.seated
        s.reverse=c.reverse
        s.duration=RehearsalClock.durations[c.beat.rawValue] ?? 0
        switch c.beat {
        case .free: return
        case .open: s.scene = .open; s.duration=32
        case .deal: s.scene = .deal; s.duration=180
        case .caught: s.scene = .caught; s.duration=156
        case .work: s.scene = .work; s.duration=120
        case .peek: s.scene = .peek; s.duration=44
        case .resume: s.scene = .resume; s.duration=48
        case .fold: s.scene = .fold; s.duration=32
        case .close: s.scene = .close; s.duration=32
        case .nap: s.scene = .nap
        case .rise: s.scene = .rise; s.duration=34
        case .interlude: s.scene = .interlude
        case .errand: s.scene = .errand
        case .reach: s.scene = .reach; s.duration=70+c.delay
        case .raise: s.scene = .raise; s.duration=49
        case .ride: s.scene = .ride; s.duration=c.rideHeights.count
        case .lower: s.scene = .lower; s.duration=38
        case .release: s.scene = .release; s.duration=60
        case .hammer: s.scene = .hammer
        case .fan: s.scene = .fan
        case .parcel: s.scene = .parcel
        case .evict: s.scene = .evict
        case .cart: s.scene = .cart
        case .haul: s.scene = .haul
        case .stow: s.scene = .stow
        case .hatch: s.scene = .hatch; s.duration=RehearsalClock.hatchLength
        }
        switch c.beat {
        case .open,.deal,.caught,.fold: s.prop = .table
        case .work,.peek,.resume,.close: s.prop = .plans
        case .errand: s.prop=c.tableFace=="work" ? .plans:.table
        case .hammer,.fan: s.prop = .table
        case .reach,.raise,.ride,.lower,.release:
            s.prop = .crate
            s.y=30-Int((Double(c.height)/7).rounded())
            s.owners=c.twoHands ? 0b101:0
        case .parcel,.evict,.cart,.haul,.stow: cargo(table,&s)
        case .hatch:
            s.prop = .egg
            s.focus=roster.first { $0.characterID==table.hatchParent }.flatMap { ids[$0.actorID] } ?? 0
        default: break
        }
    }

    private func flight(_ visits:Visits,_ solos:[Stage],_ s:inout Pocket.Show) {
        guard let kind=visits.playing,kind != .firefly,let path=visits.route,let age=visits.age else { return }
        let from=visits.returning ? kind.receiver : kind.sender
        let to=visits.stolen ? "aliu" : visits.returning ? kind.sender : kind.receiver
        func slot(_ key:String)->Int? {
            guard let member=solos.first(where:{ $0.actor.characterID==key }) else { return nil }
            return s.actors.firstIndex { $0.id==ids[member.actor.actorID] }
        }
        guard let a=slot(from),let b=slot(to) else { return }
        let start=s.actors[a].x,end=s.actors[b].x
        let d=start<end ? 1:-1
        let t=min(1,max(0,age/Double(path.ticks)))
        guard age >= -15 && (age<0 || (visits.landed ? age<=Double(path.ticks)+14 : visits.air.showing))
            else { return }
        s.owners=age<0 ? 1<<a : visits.landed ? 1<<b : 0
        switch kind {
        case .star: s.prop = .star
        case .bubble: s.prop = .bubble
        case .plane: s.prop = .plane
        case .firefly: return
        }
        s.flightLeft=d<0
        let grip=abs(start-end)<26 ? 7:10
        s.x=start+grip*d+Int((Double(end-start-2*grip*d)*t).rounded())
        s.y=14-Int((10*sin(.pi*t)).rounded())
    }

    // A focused star in a solo scene
    // marks the lamp. Keep actor IDs stable even when the roster is reordered.
    private func lantern(_ visits:Visits?,_ solos:[Stage],_ s:inout Pocket.Show) {
        let child=s.actors.firstIndex { $0.role == .xiaoman }
        let partner=s.actors.firstIndex { $0.role == .dali }
        guard let focus=child ?? partner else { return }
        // An actor can leave after releasing the lamp. The rest of the cast
        // is recentered, so reserve a virtual launching spot on the open side.
        let d:Int
        if let child,let partner { d=child<partner ? 1:-1 }
        else { d=(s.actors[focus].x<64) == (child != nil) ? 1:-1 }
        for i in [child,partner].compactMap({$0}) {
            if s.actors[i].move == .launch || s.actors[i].move == .receive {
                s.actors[i].left = i==child ? d<0 : d>0
            }
        }
        if let v=visits,v.playing == .firefly,v.air.showing,let path=v.route,let age=v.age {
            let t=min(1,max(0,age/Double(path.ticks)))
            let a=(child.map { s.actors[$0].x } ?? s.actors[focus].x-d*34)+d*11
            let b=(partner.map { s.actors[$0].x } ?? s.actors[focus].x+d*34)-d*(v.returning ? 11:8)
            let start=v.returning ? b:a,end=v.returning ? a:b
            s.x=start+Int((Double(end-start)*t).rounded())
            let y=12-(v.returning ? 0:8*t)
            s.y=max(3,Int((y-9*sin(.pi*t)+sin(4 * .pi*t)).rounded()))
            s.flightLeft=end<start
        } else if let owner=solos.first(where:{$0.toy.hasLantern}),
                  let i=s.actors.firstIndex(where:{$0.id==ids[owner.actor.actorID]}) {
            let actor=s.actors[i],f=owner.toy.sample
            let side=actor.left ? -1:1
            s.owners=1<<i
            s.x=actor.x+side*11
            s.y=12
            if actor.role == .dali && f<84 {
                // Stop on the brim, bounce once, and drop into the palm.
                let u=max(0,Double(f-64)/20)
                s.x=actor.x+side*(8+Int((3*u+2*sin(.pi*u)).rounded()))
                s.y=max(3,Int((4+8*u*u-3*sin(.pi*u)).rounded())+(f==38 ? 1:0))
            }
        } else { return }
        s.prop = .star
        s.focus=s.actors[focus].id
    }

    // In a crowd the carrier gets a smaller parcel. Turning to the opposite
    // handle never swaps two other actors' seats.
    private func soloCrate(_ stage:Stage,_ s:inout Pocket.Show,visitors:Int) {
        let others=s.actors.count-1
        guard let carrier=s.actors.firstIndex(where:{ $0.id==ids[stage.actor.actorID] }) else { return }
        let left=s.actors[carrier].left
        let compact=others>=4
        let mark=compact ? (left ? 24:9) : others==0 ? 64 : left ? 48:11
        let reach=compact ? 15:28
        let t=min(1,Double(stage.boxOpacity)/0.75)
        if t==1 {
            s.prop = .crate
            s.x=mark+(left ? -reach:reach)
            s.y=30-stage.state.liftPixels/7
            if stage.state.grabbed || stage.state.liftPixels>0 { s.owners=1<<carrier }
        }
        var place=0
        for i in s.actors.indices {
            let from=s.actors[i].x
            let first=compact ? 43:70, last=compact ? 118:114
            var to=i==carrier ? mark : others==1 ? 92 : first+place*(last-first)/(others-1)
            if compact && visitors>=3 && i != carrier {
                to = i>=s.actors.count-visitors ? from : 42+place*18
            }
            s.actors[i].x=from+Int((Double(to-from)*t*t*(3-2*t)).rounded())
            if i != carrier { place+=1 }
        }
    }

    private func projectLight(_ stage:Stage,_ palm:PalmLight,_ s:inout Pocket.Show) {
        guard let i=s.actors.firstIndex(where:{$0.id==ids[stage.actor.actorID]}) else { return }
        let actor=s.actors[i]
        let d=actor.left ? -1:1
        if let rgb=palm.light {
            s.setLight(Pocket.RGB(r:rgb.0,g:rgb.1,b:rgb.2))
            if palm.phase == .search,actor.move == .rest {
                s.actors[i].move = .watch
                s.actors[i].frame=Int(palm.age)%96
                s.actors[i].duration=96
            }
            return
        }
        if palm.phase == .hand {
            guard stage.toy.hasLantern else { return }
            s.owners=1<<i
            s.x=actor.x+11*d
            s.y=12
        } else {
            let u=palm.progress
            if palm.phase == .up {
                s.x=actor.x+d*Int((11-4*u+4*sin(.pi*u*2)).rounded())
                s.y=12-Int((10*u).rounded())
            } else {
                s.x=actor.x+d*Int((7+6*sin(.pi*u)*(1-u)).rounded())
                s.y=2+Int((3*u).rounded())
                if palm.phase == .brim { s.owners=1<<i }
            }
        }
        s.x=max(3,min(124,s.x))
        s.flightLeft=actor.left
        s.prop = .star
        s.focus=actor.id
    }

    func snapshot(table:Theatre?,solos:[Stage],visits:Visits?=nil,friends:[FriendStage]=[],
                  stopped:Bool=false,light:Pocket.LightInput?=nil,pageTime:Double?=nil)->Pocket.Show {
        if let keeper,let palm=keeper.palm {
            if !stopped,table==nil,let light,solos.prefix(Pocket.capacity).contains(where:{$0===keeper}) {
                if !keeper.playbackPaused { palm.sense(light.canSense && light.covered) }
            } else { disconnect() }
        }
        if stopped { pages.reset();return Pocket.Show(hidden:true) }
        var s=Pocket.Show()
        let cast=table==nil ? [] : Theatre.company
        let extra=solos.filter { !cast.contains($0.actor.characterID) }.prefix(Pocket.capacity-cast.count)
        let room=Pocket.capacity-cast.count-extra.count
        var guests=friends.compactMap(visitor)
        // Desktop positions can differ from invitation order. Keep both
        // partners together, looking inward, until the handoff finishes.
        let pair=friends.filter(\.exchanging).compactMap(visitor).sorted { !$0.left && $1.left }
        if room>0 && guests.count>room {
            // A moving page must not move the endpoints of a flight.
            let count=(guests.count+room-1)/room
            let index=pages.current(guests,now:pageTime ?? ProcessInfo.processInfo.systemUptime,
                                    holding:pair.count==2)
            if pair.count==2 && room>=2 {
                guests=pair+guests.filter { $0.id != pair[0].id && $0.id != pair[1].id }.prefix(room-2)
            } else {
                let start=min((index%count)*room,guests.count-room)
                guests=Array(guests[start..<(start+room)])
            }
        } else {
            pages.reset()
            if room==0 { guests=[] }
            else if pair.count==2,let slot=guests.firstIndex(where:{ $0.id==pair[0].id || $0.id==pair[1].id }) {
                guests.removeAll { $0.id==pair[0].id || $0.id==pair[1].id }
                guests.insert(contentsOf:pair,at:min(slot,guests.count))
            }
        }
        let n=cast.count+extra.count+guests.count
        if n==0 { return Pocket.Show(hidden:true) }
        let gap=min(34,120/n)
        func slot(_ i:Int)->Int {
            let crew=cast.count+extra.count
            if guests.count>=3 && crew>0 && i>=crew {
                if crew==1 { return 52+(i-1)*(66/(n-2)) }
                if n==6 { return 118-18*(n-1-i) }
            }
            if n==6 { return [10,31,52,79,99,118][i] }
            // Leave clear pixels past the last card in the foreman's hand.
            let margin=n==5 && table != nil && i>=3 ? 3:0
            return 64+(2*i-n+1)*gap/2+margin
        }
        if let table {
            s.x=slot(cast.count/2)
            for (i,id) in cast.enumerated() {
                if let a=member(id,table,x:slot(i)) { s.actors.append(a) }
            }
        }
        for (i,stage) in extra.enumerated() {
            guard var a=solo(stage) else { continue }
            a.x=slot(cast.count+i)
            s.actors.append(a)
        }
        for (i,var a) in guests.enumerated() {
            a.x=slot(cast.count+extra.count+i)
            s.actors.append(a)
        }
        if guests.contains(where:{ $0.id==251 }) {
            s.setPortrait(friends.first(where:{ $0.active && $0.book.portrait != nil })?.book.portrait)
        }
        if let table { scene(table,&s) }
        else {
            s.slow=s.actors.allSatisfy(\.slow)
            if let keeper,let palm=keeper.palm {
                projectLight(keeper,palm,&s)
            } else if visits?.playing == .firefly || extra.contains(where:{$0.toy.hasLantern}) {
                lantern(visits,solos,&s)
            } else if let visits { flight(visits,solos,&s) }
            if s.prop == .none,let carrier=extra.first(where:{ $0.actor.hasCrate && $0.boxOpacity>0 }) {
                soloCrate(carrier,&s,visitors:guests.count)
            }
        }
        // The original protocol has one prop slot. A table, a crate or a
        // worker's flight keeps it. Older screens use a spark for a gift.
        if s.prop == .none,let f=friends.compactMap(\.flight).first,
           let a=s.actors.first(where:{ $0.id==f.from }),let b=s.actors.first(where:{ $0.id==f.to }) {
            s.prop = .star
            s.x=a.x+Int((Double(b.x-a.x)*f.progress).rounded())
            s.y=9-Int((6*sin(.pi*f.progress)).rounded())
        }
        return s
    }
}
