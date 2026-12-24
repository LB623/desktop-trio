// Run offscreen with the bundle’s Contents/Resources directory.
import Foundation
import SpriteKit

private func check(_ ok: Bool, _ reason: @autoclosure () -> String, line: UInt = #line) {
    guard ok else {
        fputs("TapTests line \(line): \(reason())\n",stderr)
        exit(1)
    }
}

struct TapTests {
    static func run(_ resources: URL) throws {
        let stage=try Stage(resources:resources,choose:{ $0.upperBound })
        let away=CGPoint(x:-700,y:-700)
        var point=away
        var time=0.0
        var history:[Motion]=[]
        var memories=0
        stage.pointer={ point }
        stage.rememberPartner={ memories+=1 }
        let taps:[Motion]=[.tapHead,.tapBody,.tapBoot,.tapFarBoot]

        func advance(_ frames:Int=1) {
            for _ in 0..<frames {
                time+=1/stage.clip.fps
                stage.update(time)
                let s=stage.state
                if history.last != s.motion { history.append(s.motion) }
                let clip=stage.clip.clips[s.motion.rawValue]!
                check((clip[0]..<clip[0]+clip[1]).contains(s.index),"invalid \(s.motion) frame \(s.index)")
                check((0...28).contains(s.liftPixels),"invalid lift")
                if s.liftPixels>0 {
                    check(s.motion == .lift && stage.boxOpacity>0,"lost the raised crate")
                }
            }
        }
        func wait(_ motion:Motion,limit:Int=180,line:UInt=#line) {
            for _ in 0..<limit {
                if stage.state.motion == motion { return }
                advance()
            }
            check(false,"waiting for \(motion), saw \(history)",line:line)
        }
        func down(_ p:CGPoint,line:UInt=#line) {
            point=p
            check(stage.press(at:p) && stage.pressed,"missed \(p) on \(stage.state.motion)",line:line)
        }
        func click(_ p:CGPoint,line:UInt=#line) {
            down(p,line:line)
            stage.release(at:p)
            check(!stage.pressed,"press stuck",line:line)
            advance()
            check(stage.feedbackVisible,"same-frame click lost its local response at \(p)",line:line)
        }
        // Pick a point from the current moving silhouette, independent of its
        // atlas offset, facing, gait and the location of the crate.
        func onWorker() -> CGPoint {
            let row=(0..<stage.clip.w).compactMap { col -> CGPoint? in
                let x=(stage.clip.x[stage.state.index]+CGFloat(col)+0.5)/2
                let p=CGPoint(x:stage.state.facingLeft ? 80-x : x,y:41.25)
                return stage.hit(p) ? p : nil
            }
            check(!row.isEmpty,"no worker on frame \(stage.state.index)")
            return row[row.count/2]
        }
        func noTap(line:UInt=#line) {
            check(!history.contains(where:taps.contains),"unexpected queued tap in \(history)",line:line)
        }

        // Real texel centers on the antialiased edges, in nearby clear space,
        // and on the floor shadow of the initial standing pose.
        advance()
        check(stage.hit(CGPoint(x:36.25,y:3.25)),"lost the semitransparent brim")
        check(stage.hit(CGPoint(x:6.25,y:56.25)),"lost the semitransparent sleeve")
        for p in [CGPoint(x:5.25,y:7.25),CGPoint(x:40.25,y:99.25),CGPoint(x:99,y:15)] {
            check(!stage.press(at:p) && !stage.pressed,"intercepted clear space or shadow at \(p)")
        }
        advance()
        check(!stage.feedbackVisible,"background caused feedback")

        let samples:[(CGFloat,CGFloat,Motion)]=[
            (32.25,11.75,.tapHead),(64.75,18.25,.tapHead),
            (51.25,38.75,.tapHead),(19.75,40.25,.tapHead),(44.25,50.75,.tapHead),
            (41.75,51,.tapBody),(42.25,62.75,.tapBody),
            (11.25,72.75,.tapBody),(67.75,71.25,.tapBody),(31.75,81.75,.tapBody),
            (31.25,82,.tapBoot),(26.75,85.25,.tapBoot),(53.25,85.75,.tapFarBoot),
            (24.75,94.25,.tapBoot),(55.25,93.75,.tapFarBoot)
        ]
        for left in [false,true] {
            if left {
                point=away
                stage.face(left:true)
                wait(.turn)
                advance(stage.clip.clips["turn"]![1]/3)
                let before=stage.state.index
                history=[]
                click(onWorker())
                check(stage.state.motion == .turn && stage.state.index>before,"click restarted the turn")
                // A second press starts mid-turn and outlasts the turn. Returning
                // to idle should not convert that old contact into another action.
                down(onWorker())
                wait(.home)
                stage.release(at:point)
                advance()
                noTap()
            }
            for (x,y,expected) in samples {
                check(stage.state.facingLeft == left,"wrong facing")
                history=[]
                click(CGPoint(x:left ? 80-x : x,y:y))
                check(stage.state.motion == expected,"\(point): expected \(expected), got \(stage.state.motion)")
                wait(.home)
                check(history == [expected,.home],"unexpected follow-up \(history)")
            }
        }
        print("PASS \(2*samples.count) taps across both silhouettes, region boundaries, rim, shadow and turn")

        let hat=CGPoint(x:38,y:15), torso=CGPoint(x:42,y:62)
        history=[]
        click(hat)
        for _ in 0..<4 {
            let before=stage.state.index
            click(torso)
            check(stage.state.motion == .tapHead && stage.state.index>before,"rapid click restarted a tap")
        }
        wait(.home)
        advance(30)
        check(history == [.tapHead,.home] && !stage.feedbackVisible,"tap queued or feedback stuck")
        history=[]
        down(hat)
        advance()
        check(stage.feedbackVisible,"no first-frame feedback on press")
        var poses=Set<Int>()
        for _ in 0..<65 {
            advance()
            poses.insert(stage.state.index)
            check(stage.pressed && !stage.state.dragging,"stationary press became drag")
        }
        check(poses.count>1 && history == [.home],"long press froze breathing or triggered hover")
        stage.release(at:hat)
        advance()
        wait(.home)
        advance(45)
        check(history == [.home,.tapHead,.home] && stage.state.personality.touches==0,"hover fired after tap")
        point=away
        advance(15)
        point=hat
        wait(.pat)
        point=away
        wait(.home)
        print("PASS rapid taps, uninterrupted long press, hover suppression and rearming")

        history=[]
        down(torso)
        stage.release(at:torso,cancel:true)
        advance(30)
        check(!stage.pressed && !stage.state.dragging,"cancel retained capture")
        noTap()
        stage.state.setPointer(false)
        check(!stage.hit(torso) && !stage.press(at:torso) && !stage.pressed,"disabled input received click")
        advance()
        check(!stage.feedbackVisible,"disabled click drew feedback")
        stage.state.setPointer(true)
        stage.pause(true)
        let frozen=stage.state.index
        down(torso)
        advance(10)
        stage.release(at:torso)
        advance(10)
        check(stage.playbackPaused && stage.state.index==frozen && !stage.pressed,"paused tap animated")
        stage.pause(false)
        advance(30)
        noTap()
        print("PASS cancel, disabled input, pause and resume")

        let area=CGRect(x:0,y:0,width:1280,height:800)
        let origin=CGPoint(x:420,y:40)
        let start=CGPoint(x:origin.x+torso.x,y:origin.y+102-torso.y)
        var place=Placement()
        for drag in [false,true] {
            history=[]
            down(torso)
            place.press(at:start,origin:origin)
            let jitter=CGPoint(x:start.x+2,y:start.y+2)
            check(place.move(to:jitter,in:area,wide:false,left:true)==nil,"jitter crossed threshold")
            var destination=origin
            if drag {
                let end=CGPoint(x:start.x+3,y:start.y)
                guard let moved=place.move(to:end,in:area,wide:false,left:true) else {
                    check(false,"3 pt did not start dragging")
                    return
                }
                destination=moved
                stage.drag(by:moved.x-origin.x)
                check(stage.pressed && stage.state.dragging,"drag was not captured")
                wait(.swing)
            } else { point=CGPoint(x:torso.x+2,y:torso.y-2) }
            stage.release(at:point)
            place.finish(at:destination,in:area)
            advance()
            wait(.home)
            check(!stage.pressed && !stage.state.dragging,"release retained drag")
            if drag {
                check(history.contains(.land),"no landing")
                noTap()
            } else { check(history == [.tapBody,.home],"jitter lost tap") }
        }
        print("PASS sub-threshold jitter and exact 3 pt drag with no extra tap")

        history=[]
        point=away
        wait(.nap,limit:3600)
        for _ in 0..<240 where stage.state.snore == nil { advance() }
        check(stage.state.snore != nil,"never reached deep sleep")
        click(onWorker())
        wait(.wake)
        wait(.home)
        noTap()
        stage.setBox(true)
        point=CGPoint(x:80-235,y:76)
        advance(10)
        check(!stage.press(at:point) && !stage.pressed,"crate intercepted a tap")
        wait(.approach)
        advance(stage.clip.clips["approach"]![1]/3)
        let walking=stage.state.index
        down(onWorker())
        advance(4)
        check(stage.feedbackVisible && stage.state.index>walking,"worker froze while approaching")
        stage.release(at:point)
        check(stage.state.motion == .approach,"tap interrupted the approach")
        point=CGPoint(x:80-235,y:76)
        wait(.hold,limit:340)
        point=CGPoint(x:80-296,y:81)
        advance(5)
        check(stage.state.grabbed,"handle not engaged")
        point.y-=30
        for _ in 0..<40 where stage.state.liftPixels<7 { advance() }
        let height=stage.state.liftPixels
        check((7..<28).contains(height),"expected mid-lift")
        click(onWorker())
        check(stage.state.motion == .lift && abs(stage.state.liftPixels-height)<10,"tap dropped the crate")
        point=away
        wait(.hold)
        check(stage.state.liftPixels==0 && memories==1,"unsafe landing or lost cooperation")
        wait(.back,limit:240)
        // The returning boots cross here. Two stacked cast shadows reach
        // alpha 187, but the sole itself ends above row 194.
        advance(132)
        check(stage.state.index==stage.clip.clips["back"]![0]+132, "wrong shadow sample")
        let shadowX=(stage.clip.x[stage.state.index]+100.5)/2
        check(!stage.press(at:CGPoint(x:80-shadowX,y:97.25)), "overlapping shadows accepted press")
        wait(.home,limit:450)
        check(memories==1 && history.contains(.back),"premature reset or duplicate memory")
        noTap()
        print("PASS deep sleep, walking, rising crate, safe landing, return and overlapping shadows")
    }
}
