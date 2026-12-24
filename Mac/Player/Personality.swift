import Foundation

struct Timing: Decodable {
    let range: ClosedRange<Double>
    init(from decoder: Decoder) throws {
        let values=try [Double](from:decoder)
        guard values.count==2, values[0]>0, values[0]<=values[1] else {
            throw CocoaError(.fileReadCorruptFile)
        }
        range=values[0]...values[1]
    }
}

struct Behavior: Decodable {
    let firstHabit, firstNap, blink, napLength, napInterval: Timing
    let firstChoices, habits, touches: [Motion]
    var valid: Bool {
        let gestures: Set<Motion> = [.yawn,.watch,.warm,.toe,.helmet,.pat,.nuzzle,.thumb]
        return !firstChoices.isEmpty && Set(habits).count>=2 && !touches.isEmpty
            && Set(firstChoices+habits+touches).isSubset(of:gestures)
    }
}

/// Personal timing and memory belong to this actor. One bit survives relaunch.
struct Personality {
    let behavior: Behavior
    private let choose: (ClosedRange<Double>) -> Double
    private var nextHabit: Double
    private var nextNap: Double
    private var lastHabit: Motion?
    private var lastTouch = -Double.infinity
    private var greetPartner: Bool
    private var lifted = false
    private var thankPartner = false
    private(set) var touches = 0
    private(set) var knowsPartner: Bool
    private(set) var napLength = 0.0

    init(behavior: Behavior, knowsPartner: Bool, choose: @escaping (ClosedRange<Double>) -> Double) {
        self.behavior=behavior
        self.choose=choose
        self.knowsPartner=knowsPartner
        greetPartner=knowsPartner
        nextHabit=choose(behavior.firstHabit.range)
        nextNap=choose(behavior.firstNap.range)
    }

    func blinkDelay() -> Double { choose(behavior.blink.range) }

    mutating func observe(time: Double, busy: Bool) {
        if time-lastTouch > 6 { touches=0 }
        if busy {
            nextHabit=max(nextHabit,time+4)
            nextNap=max(nextNap,time+30)
        }
    }

    // Every hit already belongs to the worker. Position only chooses the response.
    func reaction(at point: CGPoint) -> Motion {
        if point.y < 51 { return .tapHead }
        if point.y < 82 || !(14...62).contains(point.x) { return .tapBody }
        // In the resting pose the foreground boot overlaps the far heel up to x=40.
        return point.x < 40 ? .tapBoot : .tapFarBoot
    }

    mutating func touch(at time: Double) -> Motion {
        lastTouch=time
        touches=touches%behavior.touches.count+1
        let response=behavior.touches[touches-1]
        if response == .helmet { lastHabit = response }
        return response
    }

    mutating func idle(at time: Double, faceTime: Double) -> Motion? {
        if greetPartner && faceTime >= 0.42 {
            greetPartner=false
            return .thumb
        }
        if time >= nextNap {
            napLength=choose(behavior.napLength.range)
            nextNap=time+choose(behavior.napInterval.range)
            nextHabit=time+napLength+choose(8...16)
            return .nap
        }
        guard time >= nextHabit else { return nil }
        let pool = lastHabit == nil ? behavior.firstChoices : behavior.habits
        let choices=pool.filter { $0 != lastHabit }
        let index=min(choices.count-1,Int(choose(0...Double(choices.count))))
        nextHabit=time+(lastHabit == nil ? choose(8...12) : choose(13...24))
        lastHabit=choices[index]
        return choices[index]
    }

    mutating func leaveForCrate() {
        greetPartner=false
        lifted=false
        thankPartner=false
        touches=0
    }

    mutating func carry(pixels: Int, held: Bool) {
        // Require 3 pt under joint control. Handle jitter cannot earn a greeting.
        if held && pixels >= 6 { lifted=true }
    }

    mutating func landed() {
        guard lifted else { return }
        lifted=false
        knowsPartner=true
        thankPartner=true
    }

    mutating func returnedHome() -> Motion {
        defer { thankPartner=false }
        return thankPartner ? .thumb : .home
    }
}
