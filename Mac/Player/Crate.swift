import Foundation

// Only the actor assigned the prop in the roster can enable it. Both the
// animation and the free handle sample this one displacement in asset pixels.
struct Crate {
    var enabled: Bool
    private var liftStart: CGFloat?
    private var height = 0.0
    private var speed = 0.0
    private(set) var pixels = 0
    var grabbed: Bool { liftStart != nil }

    mutating func letGo() { liftStart=nil }

    mutating func watch(_ point: CGPoint, ready: Bool) {
        let onHandle = (281...309).contains(point.x) && (69...94).contains(point.y)
        if enabled && ready && onHandle {
            liftStart=max(liftStart ?? point.y,min(point.y,84))
        }
        if !(265...330).contains(point.x) || !(-38...101).contains(point.y) { letGo() }
    }

    func target(at y: CGFloat) -> Double { min(28,max(0,((liftStart ?? y)-y-1)*1.6)) }

    // Critically damped spring. A rounded height of zero alone is not a landing.
    mutating func settle(towards target: Double, delta: Double) -> Bool {
        let omega = grabbed ? 26.0 : 19.0
        let error = height-target
        let part = speed+omega*error
        let falloff = exp(-omega*delta)
        height = target+(error+delta*part)*falloff
        speed = (speed-omega*delta*part)*falloff
        pixels=min(28,max(0,Int(height.rounded())))
        if target == 0 && height<0.18 && abs(speed)<4 {
            height=0
            speed=0
            pixels=0
            return true
        }
        return false
    }

    init(enabled: Bool) { self.enabled=enabled }
}
