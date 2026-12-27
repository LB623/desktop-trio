import Foundation
import CoreGraphics

enum Motion: String, CaseIterable, Decodable {
    case tapHead, tapBody, tapBoot, tapFarBoot
    case pickup, swing, land, turn, hopForward, hopBack
    case yawn, watch, warm, toe, helmet, nap, wake, nuzzle, thumb
    case home, blink, pat, approach, brake, ready, hold, lift, release, back, regrip
}

// Input coordinates share the right-facing origin. The left-hand prop may
// have a negative X. Watch maps both orientations to the same pose space.
struct Interaction {
    let clips: [String:[Int]]
    private(set) var personality: Personality
    var slow = false
    private var crate: Crate
    var boxEnabled: Bool { crate.enabled }
    var liftPixels: Int { crate.pixels }
    var grabbed: Bool { crate.grabbed }
    private(set) var facingLeft: Bool
    private(set) var requestedLeft: Bool
    var turning: Bool { facingLeft != requestedLeft || motion == .turn }

    mutating func face(left: Bool) {
        requestedLeft=left
        guard turning else { return }
        // A job is never mirrored in hand. Stop taking input from the old
        // handle, lower the crate and return to the standing mark first.
        summoned=false
        overBox=false
        boxTime=0
        hatTime=0
        faceTime=0
        crate.letGo()
        leftFor=1
    }

    var relocating=false
    var hopping: Bool { motion == .hopForward || motion == .hopBack }
    var flight: Double { min(1,max(0,Double(sample-6)/16)) }

    mutating func startHop(forward: Bool) {
        enter(forward ? .hopForward : .hopBack)
    }

    private(set) var dragging = false
    private var droppedAt: CGPoint?
    private var swing = 0.0
    private var angularSpeed = 0.0
    private var travel = 0.0
    private var releaseSwing: Double?
    private var releaseStep = 0.0

    // Disable the hot zone immediately. Hands must clear the left bar before
    // hiding it, even when a hide request arrives halfway through the lift.
    var needsCrate: Bool {
        if boxEnabled && !(turning && atHome) { return true }
        switch motion {
        case .approach: return step>=171
        case .regrip,.ready,.hold,.lift: return true
        case .release: return step<15
        default: return false
        }
    }
    var needsSpace: Bool { boxEnabled || !atHome }

    private var faceTime = 0.0
    private var nearby = false
    private var lastPoint=CGPoint(x:-900,y:-900)
    private(set) var sleepRequested=false
    var expectingPartner=false
    var paperSight:CGPoint?
    var watchingPlane:Bool { paperSight != nil }
    private var nodAt=0.0
    var sleeping:Bool { motion == .nap && wakeFrom==nil }
    var dreamAge:Double { sleeping ? max(0,step-135) : 0 }
    var canPlay:Bool { isIdle && !dragging && !turning && !relocating && !wantsBox && !sleepRequested }
    mutating func requestSleep(delay:Int=0) {
        guard !sleeping else { return }
        nodAt=time+Double(delay)/60
        sleepRequested=true
        summoned=false
        crate.letGo()
        leftFor=1
    }
    mutating func wake() {
        sleepRequested=false
        personality.observe(time:time,busy:true)
        if sleeping {
            wakeFrom=sleepDepth
            startled=sleepDepth>15
            wakeStep=0
        }
    }
    private var sleepDepth = 0.0
    private var wakeFrom: Double?
    private var wakeStep = 0.0
    private var startled = false
    private var hurry = 0.0
    private var finishing = false
    var snore: Double? {
        guard motion == .nap && step >= 128 && sleepDepth > 34 else { return nil }
        return (step-128)/127
    }
    private(set) var motion: Motion = .home
    private var step: Double = 0
    private(set) var time: Double = 0
    private(set) var startedAt: Double = 0
    private var blinkAt = 2.6
    private var overBox = false
    private var boxTime = 0.0
    private var leftFor = 0.0
    private var hatTime = 0.0
    private var offHat = 0.0
    private var canPat = true
    private(set) var gaze = CGPoint(x: 4.15, y: -0.7)
    private(set) var cue = 0.0
    private(set) var bob = 0.0
    private(set) var looking = false
    private(set) var pointerEnabled = true
    private var summoned = false
    private var standTime = 0.0
    private var isIdle: Bool { motion == .home || motion == .blink }
    var atHome: Bool {
        switch motion {
        case .yawn,.watch,.tapHead,.tapBody,.tapBoot,.tapFarBoot,.home,.blink,.pat,.nuzzle,.helmet,.toe,.warm,.nap,.wake,.thumb,.pickup,.swing,.land,.turn,.hopForward,.hopBack: return true
        default: return false
        }
    }
    private var wantsPat: Bool { canPat && hatTime >= 0.12 }
    private var wantsBox: Bool { boxEnabled && !turning && !relocating && !hopping && (summoned || (overBox && boxTime >= 0.13)) }
    private var length: Int { clips[motion.rawValue]![1] }
    private var sample: Int {
        switch motion {
        case .home:
            return Self.breath(time,step)
        case .nap: return Int(sleepDepth.rounded())
        case .swing: return Int(((swing+1)*0.5*Double(length-1)).rounded())
        case .hold: return 10 + Int((9*sin(2.78*step/60)).rounded())
        case .lift: return liftPixels
        default: return min(Int(step),length-1)
        }
    }
    private static func breath(_ time:Double,_ step:Double)->Int {
        let wave=0.78*sin(time*2.43) + 0.21*sin(time*3.59)
        return 12 + Int((12*wave*min(1,step/20)).rounded())
    }
    var index: Int { clips[motion.rawValue]![0] + sample }

    // Sample continuous tracks without advancing state, choosing a new
    // behaviour, waking a worker or touching the live pointer.
    var nextPose:Int {
        let start=clips[motion.rawValue]![0], dt=slow ? 0.5:1
        switch motion {
        case .home: return start+Self.breath(time+dt/60,step+dt)
        case .nap:
            let depth=wakeFrom.map { rising(from:$0,at:wakeStep+dt).depth } ?? Self.nod(step+dt)
            return start+Int(depth.rounded())
        default: return start+min(length-1,sample+1)
        }
    }
    var canCall: Bool { !turning && boxEnabled && (atHome || motion == .back || motion == .release) }
    var called: Bool { summoned }

    init(clips: [String:[Int]], behavior: Behavior, showBox: Bool = false, facingLeft: Bool = false, knowsPartner: Bool = false,
         choose: @escaping (ClosedRange<Double>) -> Double = { Double.random(in: $0) }) {
        self.clips=clips
        crate=Crate(enabled:showBox)
        self.facingLeft=facingLeft
        requestedLeft=facingLeft
        self.personality=Personality(behavior:behavior,knowsPartner:knowsPartner,choose:choose)
    }

    mutating func setPointer(_ enabled: Bool) {
        pointerEnabled=enabled
        droppedAt=nil
        crate.letGo()
        summoned=false
        hatTime=0
        faceTime=0
        overBox=false
        boxTime=0
        leftFor=1
    }

    mutating func setBox(_ visible: Bool) {
        crate.enabled=visible
        if !visible {
            summoned=false
            overBox=false
            boxTime=0
            crate.letGo()
            leftFor=1
        }
    }

    mutating func contact(at point: CGPoint) {
        // A click and a drag start on the same silhouette. Neither is a hover.
        droppedAt=point
        hatTime=0
        faceTime=0
        offHat=0
        canPat=false
        boxTime=0
        overBox=false
        wake()
    }

    var canTap: Bool { pointerEnabled && !dragging && !turning && !relocating && isIdle }

    mutating func tap(at point: CGPoint) {
        // The local response has already played on press. Don't tear a hand
        // from the crate or enqueue a belated gesture after a different action.
        guard canTap else { return }
        let x=facingLeft ? 2*Placement.pivot-point.x : point.x
        enter(personality.reaction(at:CGPoint(x:x,y:point.y)))
    }

    mutating func gesture(_ gesture:Motion) {
        if isIdle && !turning && !dragging && clips[gesture.rawValue] != nil {
            enter(gesture)
        }
    }

    mutating func beginDrag() {
        sleepRequested=false
        dragging=true
        hatTime=0
        faceTime=0
        boxTime=0
        overBox=false
        crate.letGo()
        travel=0
        releaseSwing=nil
        if motion == .home { enter(.pickup) }
    }

    mutating func dragBy(_ dx: CGFloat) {
        if dragging && motion == .swing { travel += facingLeft ? -dx : dx }
    }

    mutating func endDrag(at point: CGPoint) {
        guard dragging else { return }
        dragging=false
        droppedAt=point
        travel=0
        offHat=0
        canPat=false
        if motion == .swing {
            releaseSwing=swing
            releaseStep=0
        }
    }

    // An automatic landing correction moves the local coordinate system,
    // even if the user has left the pointer where the drag ended.
    mutating func movedOrigin(from old: CGPoint, to new: CGPoint) {
        guard let q=droppedAt else { return }
        droppedAt=CGPoint(x:q.x+old.x-new.x,y:q.y+new.y-old.y)
    }

    private mutating func swingFeet(_ frames: Double, _ dt: Double) {
        if let start=releaseSwing {
            // Return to the neutral suspended pose before the boots touch down.
            releaseStep+=frames
            let u=min(1,releaseStep/(2+7*abs(start)))
            swing=start*(1-u*u*(3-2*u))
            if u>=1 { enter(.land) }
            return
        }
        let target=max(-1,min(1,-travel/max(1,dt*870)))
        travel=0
        // Damped pendulum, integrated in short steps even on a late callback.
        let n=max(1,Int(ceil(frames*3)))
        let h=frames/(60*Double(n))
        for _ in 0..<n {
            angularSpeed+=((target-swing)*310-angularSpeed*21)*h
            swing=max(-1,min(1,swing+angularSpeed*h))
        }
    }

    mutating func call(_ active: Bool) {
        if active { wake() }
        summoned=active && boxEnabled
        if !active { crate.letGo(); leftFor=1 }
    }

    private mutating func enter(_ next: Motion) {
        motion=next
        startedAt=time
        step=0
        hurry=0
        finishing=false
        if next == .pickup {
            swing=0
            angularSpeed=0
            travel=0
        }
        if next == .home { blinkAt = time+personality.blinkDelay() }
        if next == .approach { personality.leaveForCrate() }
        if next == .nap {
            sleepRequested=false
            sleepDepth=0
            wakeFrom=nil
            wakeStep=0
        }
        if next == .release || next == .brake {
            standTime=0
        }
    }

    private mutating func watch(_ p: CGPoint, _ dt: Double) {
        if let q=droppedAt, hypot(p.x-q.x,p.y-q.y)>6 {
            droppedAt=nil
        }
        let local=CGPoint(x:facingLeft ? 2*Placement.pivot-p.x : p.x,y:p.y)
        let point = pointerEnabled && !dragging && !turning && !relocating && !hopping && droppedAt == nil ? local : CGPoint(x:-900,y:-900)
        // Fixed hit zones prevent the moving helmet or the reaching arm from triggering again.
        let onHat = !sleeping && (12...75).contains(point.x) && (2...26).contains(point.y)
        let face=(17...77).contains(point.x) && (27...55).contains(point.y)
        faceTime = face && isIdle ? faceTime+dt : 0
        if droppedAt != nil {
            canPat=false
            offHat=0
        } else if onHat && atHome {
            offHat=0
            hatTime += dt
        } else {
            hatTime=0
            if !(5...82).contains(point.x) || !(-5...32).contains(point.y) {
                offHat += dt
                if offHat > 0.14 { canPat=true }
            } else { offHat=0 }
        }

        let boxZone = overBox ? CGRect(x:172,y:49,width:141,height:53)
                              : CGRect(x:179,y:57,width:125,height:42)
        overBox = !sleepRequested && !sleeping && boxEnabled && boxZone.contains(point)
        boxTime = overBox ? boxTime+dt : 0
        if overBox { summoned=false }  // the hand-off from the menu to the pointer
        crate.watch(point,ready:motion == .hold)
        leftFor = overBox || summoned || grabbed ? 0 : leftFor+dt

        var dx=point.x-52, dy=point.y-31
        nearby = hypot(dx,dy)<123 && point.y<102 && point != lastPoint
        lastPoint=point
        looking = isIdle && hypot(dx,dy)<156 && point.y<102
        // The glider can draw his eyes but never count as a real hover
        // over his face, helmet, or the handle of a crate.
        if !looking,isIdle,let flight=paperSight {
            dx=(facingLeft ? 2*Placement.pivot-flight.x : flight.x)-52
            dy=flight.y-31
            looking=true
        }
        let amount = max(14,hypot(dx,dy))
        let sx = looking ? 4.35*dx/amount : 4.15
        let sy = looking ? max(-1.58,2.58*dy/amount) : -0.7
        let k=1-exp(-dt*18)
        gaze.x += (sx-gaze.x)*k
        gaze.y += (sy-gaze.y)*k
    }

    private mutating func respond() {
        if dragging { enter(.pickup) }
        else if turning { enter(.turn) }
        else if wantsBox { enter(.approach) }
        else if wantsPat {
            canPat=false
            let reaction=personality.touch(at:time)
            enter(reaction)
        } else { enter(.home) }
    }

    static func nod(_ frame:Double)->Double {
        func rise(_ t:Double)->Double {
            let v=min(1,max(0,t))
            return v*v*(3-2*v)
        }
        let u=frame-154
        return 28*rise(frame/63)-14*rise((frame-63)/23)+41*rise((frame-86)/68)
            + (3.6*sin(u*0.046)+1.2*sin(u*0.067))*rise((frame-115)/39)
    }

    private func rising(from depth:Double,at frame:Double)->(depth:Double,duration:Double) {
        let duration = dragging ? 7 : startled ? 9+depth*0.113 : 10+depth*0.51
        let v=min(1,max(0,frame/duration))
        return (depth*(1-v*v*(3-2*v)),duration)
    }

    private mutating func nap(_ frames: Double) {
        // Drift off, catch the first nod, then sink a little deeper with each breath.
        let notice=wantsBox || dragging || turning || relocating
        if wakeFrom == nil && notice {
            wakeFrom=sleepDepth
            startled=notice && !dragging && !turning && sleepDepth>15
        }
        if let depth=wakeFrom {
            wakeStep+=frames
            let rise=rising(from:depth,at:wakeStep)
            sleepDepth=rise.depth
            if wakeStep >= rise.duration {
                if startled && !dragging { enter(.wake) }
                else { respond() }
            }
        } else {
            sleepDepth=Self.nod(step)
        }
    }

    mutating func tick(point: CGPoint, interval: Double, hz: Double) {
        // A working pose is anchored to the crate. While moving that worksite
        // keep the entire contact pose intact and resume at the new origin.
        if dragging && !atHome { return }
        let dt=min(0.09,max(0,interval))
        let hzTicks = dt*hz
        // Preserve contact frames if a display callback arrives late. Hover dwell
        // still follows real time, but the performance never fast-forwards on resume.
        let ticks = hzTicks >= 0.75 ? 1 : hzTicks
        let frames = ticks * (slow ? 0.5 : 1)
        time+=frames/hz
        // When picked up mid-pivot, retrace to the planted feet before lifting.
        let reverse = motion == .turn && (dragging || requestedLeft == facingLeft)
        step += reverse ? -frames : frames
        watch(point,dt)
        personality.observe(time:time,busy:relocating || turning || dragging || nearby || !atHome || wantsBox)
        switch motion {
        case .home, .blink:
            if sleepRequested && time>=nodAt && !dragging && !turning && !relocating { enter(.nap) }
            else if wantsBox || (wantsPat && !expectingPartner) || ((turning || dragging) && motion == .home) { respond() }
            else if motion == .blink {
                if step >= Double(length) { respond() }
            } else if !expectingPartner && !watchingPlane,let habit=personality.idle(at:time,faceTime:faceTime) {
                enter(habit)
            } else if !expectingPartner && !watchingPlane && time >= blinkAt && abs(sin(time*2.43)) < 0.2 {
                enter(.blink)
            }
        case .turn:
            if reverse && step<=0 {
                enter(dragging ? .pickup : .home)
            } else if step>=Double(length) {
                facingLeft=requestedLeft
                enter(.home)
            }
        case .pickup:
            if step>=Double(length) { enter(dragging ? .swing : .land) }
        case .swing:
            swingFeet(frames,dt)
        case .tapHead,.tapBody,.tapBoot,.tapFarBoot:
            if dragging && step < Double(length)/2 {
                step=max(0,step-3*frames)
                if step==0 { enter(.pickup) }
            } else {
                if dragging { step+=frames }
                if step>=Double(length) { respond() }
            }
        case .land,.hopForward,.hopBack:
            if step>=Double(length) { respond() }
        case .nap:
            nap(frames)
        case .yawn,.watch,.warm,.toe,.helmet,.pat,.nuzzle,.wake,.thumb:
            // Finish the physical gesture at a planted pose. Recheck current intent
            // at the hand-off so a passing visitor never queues a later action.
            if wantsBox || wantsPat || dragging || turning || relocating { finishing=true }
            if finishing {
                hurry=min(0.34,hurry+frames*0.044)
                step+=hurry*frames
            }
            if step >= Double(length) { respond() }
        case .approach:
            if step >= 171 && step-frames < 171 && (leftFor>0.28 || !boxEnabled) {
                enter(.brake)
            } else if step >= Double(length) { enter(.ready) }
        case .regrip:
            if step >= Double(length) { enter(.ready) }
        case .ready:
            if step >= Double(length) { enter(.hold) }
        case .hold, .lift:
            // The right grip is the second support. A damped lift maintains the same
            // vertical displacement for both hands and the independent prop.
            let target=crate.target(at:point.y)
            if motion == .lift || target>0 {
                if motion != .lift { enter(.lift) }
                let landed=crate.settle(towards:target,delta:frames/hz)
                personality.carry(pixels:liftPixels,held:grabbed)
                if landed {
                    personality.landed()
                    enter(.hold)
                }
            }
            if motion == .hold && leftFor>0.64 && step>5 {
                crate.letGo()
                enter(.release)
            }
        case .brake, .release:
            if step >= Double(length) {
                if wantsBox { enter(.regrip) }
                else {
                    standTime+=dt
                    if standTime>0.27 { enter(.back) }
                }
            }
        case .back:
            if step >= Double(length) {
                let arrival=personality.returnedHome()
                enter(wantsBox ? .approach : arrival)
            }
        }
        let signal = boxEnabled && (motion == .hold || motion == .lift)
        cue += ((signal ? 1 : 0)-cue)*(1-exp(-dt*22))
        bob = (grabbed ? 1.25 : 2.15)*sin(time*5.25)
    }
}
