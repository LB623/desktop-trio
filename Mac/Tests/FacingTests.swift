// Offline only. Both the stage clock and the physical coordinates come from this test.
import Foundation
import SpriteKit

private func check(_ ok: Bool, _ message: @autoclosure () -> String, line: UInt = #line) {
    guard ok else {
        fputs("FacingTests line \(line): \(message())\n", stderr)
        exit(1)
    }
}

struct FacingTests {
    private static func placement() {
        let areas = [CGRect(x:-1712, y:32, width:1512, height:947),
                     CGRect(x:64, y:-928, width:1024, height:756)]
        check(Placement.size == CGSize(width:306,height:102), "stage size changed")
        var corners = 0
        for area in areas {
            for current in [false,true] {
                for dx: CGFloat in [-18.25,-18,-2,0,12,18,18.25] {
                    let o = CGPoint(x:area.midX-40+dx, y:area.midY)
                    let expected = abs(dx) <= 18 ? current : dx > 0
                    check(Facing.auto.looksLeft(at:o,in:area,current:current) == expected,
                          "foot at midpoint + \(dx), previous left=\(current)")
                    check(Facing.left.looksLeft(at:o,in:area,current:current), "forced left")
                    check(!Facing.right.looksLeft(at:o,in:area,current:current), "forced right")
                }
            }

            for left in [false,true] {
                for wide in [false,true] {
                    let minX = area.minX + (left ? (wide ? 226 : 32) : 0)
                    let maxX = area.maxX - (left ? 80 : (wide ? 306 : 112))
                    for dx: CGFloat in [-5000,5000] {
                        for dy: CGFloat in [-5000,5000] {
                            var place = Placement()
                            let origin = place.restore(in:area,wide:wide,left:left)
                            let start = CGPoint(x:origin.x+40,y:origin.y+37)
                            let end = CGPoint(x:start.x+dx,y:start.y+dy)
                            let corner = CGPoint(x:dx < 0 ? minX : maxX,
                                                 y:dy < 0 ? area.minY : area.maxY-102)
                            place.press(at:start,origin:origin)
                            check(Placement.fit(end,in:area,wide:wide,left:left) == corner, "wrong fit")
                            check(place.move(to:end,in:area,wide:wide,left:left) == corner, "wrong drag bound")
                            place.finish(at:corner,in:area)
                            let saved = Placement(saved:place.saved)
                            check(saved.restore(in:area,wide:wide,left:left) == corner,
                                  "round trip failed for \(corner), wide=\(wide), left=\(left)")
                            corners += 1
                        }
                    }
                }
            }
        }
        for left in [true,false] {
            for wide in [true,false] {
                let area=CGRect(x:0,y:0,width:1440,height:830)
                var placement=Placement()
                let start=placement.restore(in:area,wide:wide,left:left)
                placement.press(at:start,origin:start)
                let target=CGPoint(x:left ? -10 : 1500,y:60)
                let limited=placement.move(to:target,in:area,wide:wide,left:left,automatic:true)!
                placement.finish(at:limited,in:area)
                let desired=placement.restore(in:area,wide:wide,left:!left)
                check(desired.x == (left ? 0 : 1360), "lost release position across screen")
                check(abs(limited.x-desired.x) == (wide ? 226 : 32), "wrong trailing margin")
            }
        }
        let area=CGRect(x:0,y:0,width:1440,height:830)
        let migrated=Placement(previous:[1,0.5],in:area)
        check(migrated.restore(in:area,wide:false,left:true)==CGPoint(x:1328,y:364), "old position drift")
        print("PASS old position migration, cross-screen drops recover both prop margins")
        print("PASS",corners,"corner round trips, forced facing and ±18 pt auto hysteresis")
    }

    // Iterate physical Retina texel centers against the unmirrored 1-bit
    // tile. BankChecks verifies every underlying byte against the master.
    private static func checkMask(_ stage: Stage, _ mask: HitMap) {
        let left = stage.state.facingLeft
        let frame = stage.state.index
        let origin = Int(stage.clip.x[frame])
        var hits = 0
        for row in 0..<204 {
            for column in 0..<612 {
                let tx = column-origin
                let bit = (frame*204+row)*256+tx
                let expected = (0..<256).contains(tx) && (mask[bit/8] & (1 << (bit%8))) != 0
                let x = (CGFloat(column)+0.5)/2
                let point = CGPoint(x:left ? 80-x : x, y:(CGFloat(row)+0.5)/2)
                check(stage.hit(point) == expected,
                      "mask mismatch at \(point) frame \(frame), left=\(left), expected=\(expected)")
                if expected { hits += 1 }
            }
        }
        check(hits > 10000, "empty actor silhouette at \(frame)")
        print("PASS 124848 mask probes, frame",frame,"left",left,"actor texels",hits)
    }

    static func run(_ res: URL) throws {
        placement()
        let stage = try Stage(resources:res,showBox:true,facingLeft:true,choose:{ $0.upperBound })
        let mask = try HitMap(res.appendingPathComponent("Characters/dali/Skins/classic/hit.bin"),
                              count:stage.clip.x.count*stage.clip.w*stage.clip.h/8)
        let away = CGPoint(x:100,y:-250)
        var point = away
        var now = 10.0
        var memories = 0
        var history: [Motion] = []
        stage.pointer = { point }
        stage.rememberPartner = { memories += 1 }

        func advance(_ frames:Int = 1) {
            for _ in 0..<frames {
                now += 1.0/60
                stage.update(now)
                let s = stage.state
                if history.last != s.motion { history.append(s.motion) }
                check(stage.clip.x.indices.contains(s.index), "out of range on \(s.motion)")
                check((0...28).contains(s.liftPixels), "invalid lift \(s.liftPixels)")
            }
        }
        func wait(_ motion:Motion, left:Bool, limit:Int = 240, line:UInt = #line) {
            for _ in 0..<limit {
                if stage.state.motion == motion && stage.state.facingLeft == left { return }
                advance()
            }
            check(false, "timeout for \(motion), left=\(left), got \(history)", line:line)
        }

        advance()
        check(stage.state.facingLeft, "wrong initial facing")
        checkMask(stage,mask)
        point = CGPoint(x:235,y:76)
        advance(24)
        check(stage.state.motion == .home, "old box hotspot still active on the right")
        point = CGPoint(x:-155,y:76)
        wait(.hold,left:true,limit:360)
        checkMask(stage,mask)
        point = CGPoint(x:-216,y:81)
        advance(8)
        check(stage.state.grabbed, "left handle did not engage")
        point = CGPoint(x:-216,y:51)
        advance(45)
        check(stage.state.liftPixels == 28 && memories == 0, "left lift or premature memory")
        checkMask(stage,mask)

        // Keep the simulated hand raised. The request itself must end the carry safely.
        history.removeAll()
        stage.face(left:false)
        var previous = 28
        var intermediate = false
        for _ in 0..<600 {
            advance()
            let s = stage.state
            check(s.liftPixels <= previous, "crate bounced back up while turning")
            if s.liftPixels > 0 {
                check(s.facingLeft && s.motion == .lift && stage.boxOpacity > 0, "turned before landing")
                if s.liftPixels < 28 { intermediate = true }
            }
            previous = s.liftPixels
            if !s.facingLeft && s.motion == .home { break }
        }
        check(intermediate && previous == 0 && memories == 1, "unsafe landing or duplicate memory")
        check(!stage.state.facingLeft && history.contains(.turn), "turn never completed after carrying")
        checkMask(stage,mask)
        print("PASS mirrored box and grip, controlled landing, one partner memory")

        point = away
        stage.setBox(false)
        advance(18)
        stage.pause(true)
        stage.face(left:true)
        let frozen = stage.state.index
        advance(55)
        check(stage.playbackPaused && stage.state.index == frozen, "turn silently unpaused scene")
        stage.pause(false)
        wait(.home,left:true)
        history.removeAll()
        for left in [false,true,false,true,false] {
            stage.face(left:left)
            advance(3)
        }
        wait(.home,left:false)
        advance(50)
        check(history.contains(.turn) && !stage.state.facingLeft && stage.state.motion != .turn,
              "rapid facing requests missed the final direction")
        print("PASS pause preserved and last requested direction won")

        for left in [false,true] {
            point = CGPoint(x:28,y:39)
            wait(.home,left:left)
            check(stage.press(at:point),"missed grip")
            stage.drag(by:0)
            wait(.swing,left:left)
            let center = stage.state.index
            stage.face(left:!left)
            for _ in 0..<42 {
                stage.state.dragBy(7)
                advance()
                check(stage.state.dragging && stage.state.facingLeft == left && stage.state.motion == .swing,
                      "direction changed in midair")
            }
            check(left ? stage.state.index > center : stage.state.index < center,
                  "boots should trail the same rightward motion on either side")
            history.removeAll()
            stage.release(at:point)
            wait(.home,left:!left)
            check(history.filter { $0 == .land || $0 == .turn } == [.land,.turn],
                  "expected boots down before turn, got \(history)")
            check(!stage.state.dragging && memories == 1, "unfinished drag or duplicate memory")
            checkMask(stage,mask)
            advance(4)
            check(!stage.state.looking, "unmoved pointer reactivated hover after a turn")
            let old=CGPoint(x:53,y:21), new=CGPoint(x:67,y:21)
            stage.state.movedOrigin(from:old,to:new)
            point.x -= 14
            advance(2)
            check(!stage.state.looking, "moving the panel reactivated stationary hover")
            point.x += 8
            advance(2)
            check(stage.state.looking, "fresh physical movement did not restore hover")
        }
        print("PASS both mid-drag turns deferred, swing follows physical motion, hover rearmed")

        point=away
        stage.face(left:true)
        advance(15)
        check(stage.state.motion == .turn, "turn never started")
        check(stage.press(at:CGPoint(x:39,y:19)),"missed helmet")
        stage.drag(by:0)
        wait(.swing,left:false)
        stage.release(at:point)
        wait(.home,left:true)
        stage.setBox(true)
        stage.makeRoom(from:CGPoint(x:46,y:0),to:CGPoint(x:226,y:0))
        advance(14)
        check(stage.state.hopping && stage.state.flight==0.5, "re-grab must occur at the apex")
        check(stage.hit(CGPoint(x:39,y:19)), "cannot grab the helmet in midair")
        checkMask(stage,mask)
        check(!stage.dragWide && stage.boxOpacity==0, "early jump to the crate limit")
        check(stage.press(at:CGPoint(x:39,y:19)),"missed helmet")
        stage.drag(by:0)
        advance(48)
        check(!stage.dragWide && stage.boxOpacity==0, "crate appeared off the edge during drag")
        stage.release(at:point)
        stage.makeRoom(from:CGPoint(x:65,y:0),to:CGPoint(x:226,y:0))
        var last:CGFloat=65
        var moves=0
        for _ in 0..<136 {
            advance()
            if let x=stage.adjustedOrigin?.x, x != last {
                check(stage.state.hopping && stage.state.flight>0, "moved with planted feet")
                check(0 < x-last && x-last<=6 && stage.boxOpacity==0, "overshoot or premature box")
                if moves==4 {
                    stage.pause(true)
                    advance(30)
                    check(stage.adjustedOrigin?.x==x, "pause changed airborne position")
                    stage.pause(false)
                }
                moves+=1
                last=x
            }
        }
        check(last==226 && moves==32, "incomplete two-hop relocation")
        check(stage.dragWide && stage.boxOpacity==1, "crate did not reappear")
        print("PASS pickup during turn, midair re-grab, paused hop and two landings before crate reveal")
    }
}
