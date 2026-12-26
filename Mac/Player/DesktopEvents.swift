import Foundation

enum Supply { case battery, external }
enum Freight: Int { case parcel, large }

struct WorkBreak {
    enum Cause { case manual, sleep, display, session, fullScreen, friendsOnly }
    private(set) var causes=Set<Cause>()
    var stopped: Bool { !causes.isEmpty }
    var friendsStopped:Bool { causes.contains { $0 != .friendsOnly } }
    @discardableResult mutating func set(_ reason:Cause,_ enabled:Bool) -> Bool {
        let old=stopped
        if enabled { causes.insert(reason) } else { causes.remove(reason) }
        return stopped != old
    }
}

// Only a monotonically increasing total enters this detector. No event,
// key code, character, target application or input history is requested.
struct TypingBurst {
    private var last:UInt32?
    private var previous:Double?
    private var lastChange:Double?
    private var samples:[(time:Double,n:Int)]=[]
    private var armed=true
    private(set) var pace=1.0

    mutating func sample(_ value:UInt32?, at now:Double) -> Bool {
        guard let value else { self=Self(); return false }
        defer { last=value; previous=now }
        guard let old=last,let previous,now>=previous,now-previous<=2.1,value>=old else {
            self=Self()
            return false
        }
        if let lastChange, now-lastChange>=15 { armed=true }
        samples.removeAll { now-$0.time>2 }
        let delta=Int(value-old)
        guard delta>0 else { return false }
        lastChange=now
        samples.append((now,delta))
        let keys=samples.reduce(0) { $0+$1.n }
        let rate=Double(keys)/max(0.25,now-samples[0].time+min(0.25,now-previous))
        pace=min(1,max(0.62,0.62+(rate-4)*0.0475))
        guard armed,keys>=8 else { return false }
        armed=false
        return true
    }
}

// An entry's identity is local to the selected directory. A new name is
// irrelevant unless it denotes a new file or a completed temporary download.
struct Arrivals {
    struct ID:Hashable {
        let inode:UInt64
        let birth:Int64
    }
    struct Info:Equatable {
        let bytes:Int64
        let modified:Int64
    }
    typealias Listing=[ID:Info]
    private var known:Set<ID>?
    private var checking:Listing=[:]
    private var batch:Freight?
    private var lastReady:Double?
    var needsFollowUp:Bool { !checking.isEmpty || batch != nil }

    static func accepted(_ name:String) -> Bool {
        let n=name.lowercased()
        return !n.hasPrefix(".") && !n.hasPrefix("~") && !n.hasSuffix("~") &&
            ![".crdownload",".part",".partial",".download",".tmp",".temp",".filepart",".aria2",".opdownload",".icloud",".swp"].contains(where:n.hasSuffix)
    }

    mutating func observe(_ files:Listing, at now:Double) -> Freight? {
        let live=Set(files.keys)
        guard var seen=known else { known=live; return nil }
        seen.formIntersection(live)
        var next=Listing()
        for (id,info) in files where !seen.contains(id) {
            if checking[id]==info {
                batch=(batch != nil || info.bytes>=100_000_000) ? .large : .parcel
                lastReady=now
                seen.insert(id)
            } else { next[id]=info }
        }
        checking=next
        known=seen
        if let ready=lastReady,now-ready>=0.95 {
            let result=batch
            lastReady=nil
            batch=nil
            return result
        }
        return nil
    }
}

// An automatic cue can wait for the current card trick to finish. Only cargo
// is retained across the quiet interval, coalesced to a single batch.
struct DesktopEvents {
    typealias Job=RehearsalClock.Job
    private var typing=TypingBurst()
    private var power:Supply?
    private(set) var pending:Freight?
    private(set) var allowedAt=0.0
    private(set) var started:Job?
    private(set) var completed:Int
    private(set) var previewTrips=0
    private(set) var preview:Job?
    var pace:Double { typing.pace }
    var parked:Bool { completed>=3 || previewTrips>=3 }
    init(completed:Int=0) { self.completed=max(0,completed) }

    static func shipment(_ stage:Int) -> Job {
        switch stage {
        case 0:return .delivery
        case 1:return .evict
        case 2:return .cart
        default:return stage%4==0 ? .stow : .haul
        }
    }
    static let trials:[Job]=[.delivery,.evict,.cart,.haul,.stow]
    var nextTrial:Job { Self.trials[previewTrips%Self.trials.count] }
    mutating func previewing(_ job:Job) { preview=job }
    mutating func forgetFolder() { pending=nil }
    // A reserved sketch can still be waiting for the loose cards to settle.
    // Releasing that reservation costs no idle interval.
    mutating func withdraw(keepCargo:Bool) {
        if keepCargo,let job=started {
            if job.isLarge { shipmentArrived(.large) }
            if job == .parcel { shipmentArrived(.parcel) }
        }
        started=nil
        preview=nil
    }
    mutating func suspend() {
        typing=TypingBurst()
        power=nil
        pending=nil
        started=nil
        preview=nil
    }
    mutating func shipmentArrived(_ freight:Freight) {
        pending=pending == nil ? freight : .large
    }
    mutating func sample(now:Double, total:UInt32?, supply:Supply?, available:Bool) -> Job? {
        let hit=typing.sample(total,at:now)
        let connected=power == .battery && supply == .external
        power=supply
        guard available,now>=allowedAt,started==nil,preview==nil else { return nil }
        if connected { started = .fan }
        else if let load=pending {
            started=load == .parcel ? .parcel : Self.shipment(completed)
            pending=nil
        } else if hit { started = .hammer }
        return started
    }
    mutating func landed() {
        if started?.isLarge == true && completed<Int.max { completed+=1 }
        if preview?.isLarge == true { previewTrips+=1 }
    }
    mutating func finish(now:Double) {
        if started != nil { allowedAt=now+180 }
        started=nil
        preview=nil
    }
}
