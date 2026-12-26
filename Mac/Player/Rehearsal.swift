import Foundation

// One set of cues for this particular sketch. Personal clocks continue during
// the errand. The arrival of a fourth player does not participate in these cues.
struct RehearsalClock {
    enum Job:String {
        case cards, errand, delivery, free, nap, interlude, hatch
        case hammer, fan, parcel, evict, cart, haul, stow
        var isLarge:Bool { self == .delivery || self == .evict || self == .cart || self == .haul || self == .stow }
    }
    static let durations=["hammer":234,"fan":288,"parcel":180,"evict":354,"cart":402,"haul":402,"stow":402]
    enum Beat: String {
        case open,deal,caught,work,peek,resume,close,fold,nap,rise,interlude,hatch
        case errand,reach,raise,ride,lower,release,free,hammer,fan,parcel,evict,cart,haul,stow
        var landing:Int? {
            switch self {
            case .evict:return 298
            case .cart:return 348
            case .haul,.stow:return 345
            default:return nil
            }
        }
    }
    struct Solo {
        let duration: Int
        private(set) var frame: Int?
        private(set) var clock=0
        mutating func begin() { if frame == nil { frame=0 } }
        mutating func advance() {
            clock+=1
            if let i=frame { frame=i+1<duration ? i+1 : nil }
        }
    }
    private(set) var beat=Beat.open
    private(set) var frame=0
    private(set) var job=Job.cards
    private(set) var count: Int
    private(set) var deliveries=0
    private(set) var bonus=false
    private(set) var height=0
    private(set) var alarms=0
    private(set) var yawn=Solo(duration:121)
    private(set) var watch=Solo(duration:115)
    private(set) var returnAt=686
    private(set) var tableFace="deal"
    private var clear=0
    private var suspected=false
    private var arrivalHeight=28
    private var aborted=false
    private(set) var reverse=false
    private var leaving=false
    private var idleLap=0
    private var quiet=0
    private(set) var wakeAt=0
    private var stroke=0.0
    var pace=1.0
    static let hatchLength=396, lastChoice=156
    var choosing:Bool { beat == .hatch && frame<=Self.lastChoice }
    var performing:Bool { inTransit || beat == .interlude || beat == .hatch || Self.durations[beat.rawValue] != nil }
    var accepting:Bool {
        (job == .cards && [.deal,.work,.caught,.peek,.resume].contains(beat)) || (job == .nap && beat == .nap)
    }

    // Breathing, glances and blinks drift independently between hands of
    // cards. The card on the felt shares its timing with the dealer.
    func pose(for id:String) -> Int {
        guard beat == .deal || beat == .work else { return frame }
        if id=="aliu" || id=="props" { return frame }
        let period=beat == .work ? 120 : 180
        let t=Double(frame)/Double(period-1)
        let phase=Double(idleLap)*(id=="dali" ? 2.4 : -1.6)
        let drift=0.06*Double(period)*sin(phase)*sin(.pi*t)
        return frame+Int(drift.rounded())
    }
    let delay:Int
    let rideHeights:[Int]

    init(heights:[Int], caught:Int, delay:Int=21) {
        count=caught
        self.delay=delay
        rideHeights=heights
    }
    var twoHands:Bool { [.raise,.ride,.lower].contains(beat) || beat == .reach && frame>=69+delay }
    var seated:Bool { beat == .ride && (40..<116).contains(frame) }
    var walkingOut:Bool { beat == .errand && frame<returnAt }
    var inTransit:Bool { [.reach,.raise,.ride,.lower,.release].contains(beat) }

    mutating func ask(_ next: Job) {
        quiet=0
        if inTransit { aborted=next != .delivery }
        if beat.landing != nil { aborted=next.rawValue != beat.rawValue }
        job=next
        if beat == .free { dispatch() }
        if beat == .errand && next != .errand && frame<returnAt {
            returnAt=max(206,frame+1)
        }
    }

    mutating func detach() {
        // Safe to separate immediately during a hand of cards. A rotating
        // board, a loose card or a load in the air must first settle.
        leaving=true
        if [.deal,.work,.open,.peek,.errand,.nap,.interlude,.hatch].contains(beat) ||
            (beat == .caught && (frame<12 || frame>=48)) ||
            (beat == .resume && frame>=22) {
            job = .free
            cue(.free)
        } else { ask(.free) }
    }

    mutating func gesture(_ id:String) {
        guard beat == .errand else { return }
        if id == "aliu" { yawn.begin() }
        if id == "laojiao" { watch.begin() }
    }
    private mutating func cue(_ b:Beat, _ i:Int=0) {
        if b == .free { leaving=false }
        if b == .deal || b == .work { idleLap=0 }
        beat=b
        frame=i
        clear=0
        reverse=false
        if b == .deal { suspected=false; bonus=false }
        if b == .caught {
            bonus=(count%3==2)
            alarms+=1
        }
        if b == .fold || b == .free { tableFace="deal" }
        if b == .close { tableFace="work" }
        if b == .reach || b.landing != nil { aborted=false }
        if b == .hammer { stroke=0 }
        if b == .lower { arrivalHeight=height }
        if b == .errand {
            returnAt=686
        }
    }
    private mutating func dispatch() {
        switch job {
        case .cards: cue(.open)
        case .interlude: cue(.interlude)
        case .hatch: cue(.hatch)
        case .nap: cue(.nap)
        case .free: cue(.free)
        case .delivery: cue(.reach)
        case .errand: cue(.errand)
        case .hammer: cue(.hammer)
        case .fan: cue(.fan)
        case .parcel: cue(.parcel)
        case .evict: cue(.evict)
        case .cart: cue(.cart)
        case .haul: cue(.haul)
        case .stow: cue(.stow)
        }
    }

    mutating func endInterlude() {
        guard beat == .interlude else { return }
        if job == .interlude { job = .cards }
        dispatch()
    }

    // Leave through a wider
    // boundary and stay clear for 700ms before looking up from the drawing.
    mutating func sense(_ point:CGPoint) {
        let edge=CGRect(x:21,y:1,width:264,height:98)
        let near=edge.insetBy(dx:-16,dy:-16).contains(point)
        if beat == .deal && near { suspected=true }
        if [.work,.peek,.resume].contains(beat) {
            if edge.insetBy(dx:-32,dy:-32).contains(point) {
                clear=0
                if near && (beat == .peek || beat == .resume) { reverse=true }
            } else { clear+=1 }
        }
    }

    mutating func advance() {
        // Vary the swing cadence, never the hammer impact, falling hat or
        // landing physics. No authored contact frame is skipped.
        if beat == .hammer && (28..<137).contains(frame) {
            stroke+=pace
            guard stroke>=1 else { return }
            stroke-=1
        }
        // Auto-nap only at a stable table. A roaming cursor or an old
        // system event cannot wake sleepers. New jobs use the rise pose.
        if job == .cards && (beat == .deal || beat == .work) { quiet+=1 }
        else { quiet=0 }
        if quiet>=3600 { ask(.nap) }
        frame+=1
        switch beat {
        case .nap:
            if job != .nap { wakeAt=frame; cue(.rise) }
        case .rise:
            if frame>=34 { dispatch() }
        case .open:
            if frame>=32 { cue(.deal) }
        case .deal:
            if frame>=180 { frame=0; idleLap+=1 }
            if suspected || job != .cards {
                // Let the already released card hit the felt before clearing it.
                if (38..<63).contains(frame) { frame=min(63,frame+2); return }
                if suspected { cue(.caught) }
                else { cue(.fold) }
            }
        case .caught:
            if leaving && frame>=48 { cue(.free); return }
            if frame==142 { count+=1 }
            if frame>=156 { cue(.work) }
        case .work:
            if frame>=120 { frame=0; idleLap+=1 }
            if job != .cards { cue(.close) }
            else if clear>=42 { cue(.peek) }
        case .peek:
            if reverse {
                frame-=2
                if frame<=0 { cue(.work) }
            } else if frame>=44 { cue(.resume) }
        case .resume:
            if leaving && frame>=22 { cue(.free); return }
            if reverse {
                frame-=2
                if frame<=0 { cue(.peek,43); reverse=true }
            } else if frame>=48 { cue(.deal) }
        case .close,.fold:
            if frame>=32 { dispatch() }
        case .errand:
            yawn.advance()
            watch.advance()
            if frame<returnAt && (frame==224 || frame==624) { yawn.begin() }
            if frame<returnAt && (frame==305 || frame==676) { watch.begin() }
            if frame>=returnAt+189 && yawn.frame==nil && watch.frame==nil {
                if job == .errand { job = .cards }
                dispatch()
            }
        case .reach:
            if frame>=70+delay {
                if aborted { cue(.lower) } else { cue(.raise) }
            }
        case .raise:
            let t=min(1,Double(frame)/34)
            height=Int((28*t*t*(3-2*t)).rounded())
            if aborted { cue(.lower) }
            else if frame>=49 { cue(.ride) }
        case .ride:
            // An interruption before take-off can cancel the jump. A passenger
            // already on board must dismount and plant both feet first.
            if frame>=169 || (aborted && frame<=2) { cue(.lower) }
            else { height=rideHeights[frame] }
        case .lower:
            let t=min(1,Double(frame)/32)
            height=Int((Double(arrivalHeight)*(1-t*t*(3-2*t))).rounded())
            if frame>=38 {
                if !aborted { deliveries+=1 }
                cue(.release)
            }
        case .release:
            if frame>=60 {
                if job == .delivery { job = .cards }
                dispatch()
            }
        case .hammer,.fan,.parcel,.evict,.cart,.haul,.stow:
            if !aborted && beat.landing==frame {
                deliveries+=1
            }
            if frame>=Self.durations[beat.rawValue]! {
                if job.rawValue==beat.rawValue { job = .cards }
                dispatch()
            }
        case .hatch:
            if frame>=Self.hatchLength {
                if job == .hatch { job = .cards }
                dispatch()
            }
        case .free,.interlude: break
        }
    }
}
