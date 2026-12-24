import Foundation

struct Sheet: Decodable { let clips:[String:[Int]] }

struct Rehearsal {
    static func run(_ resources: URL) throws {
        let actor=resources.appendingPathComponent("Characters/dali")
        let manifest=actor.appendingPathComponent("Skins/classic/scene.json")
        let behavior=try JSONDecoder().decode(Behavior.self,from:Data(contentsOf:actor.appendingPathComponent("behavior.json")))
        let c=try JSONDecoder().decode(Sheet.self,from:Data(contentsOf:manifest))
        let away=CGPoint(x:150,y:-140), hat=CGPoint(x:45,y:11), face=CGPoint(x:56,y:40)
        let box=CGPoint(x:230,y:85), handle=CGPoint(x:296,y:81), up=CGPoint(x:290,y:48)
        let fixed: (ClosedRange<Double>) -> Double = { $0.lowerBound+0.38*($0.upperBound-$0.lowerBound) }
        var state=Interaction(clips:c.clips,behavior:behavior,showBox:true,choose:fixed)
        var transitions:[Motion]=[]
        func hover(_ p: CGPoint,_ frames: Int,dt: Double = 1/60) {
            for _ in 0..<frames {
                let old=state.motion
                state.tick(point:p,interval:dt,hz:60)
                if old != state.motion { transitions.append(state.motion) }
                precondition((0...28).contains(state.liftPixels))
                precondition(state.motion == .lift || state.liftPixels == 0)
                precondition((0..<c.clips[state.motion.rawValue]![1]).contains(state.index-c.clips[state.motion.rawValue]![0]))
            }
        }
        func reset(known:Bool=false) {
            state=Interaction(clips:c.clips,behavior:behavior,showBox:true,knowsPartner:known,choose:fixed)
            transitions=[]
        }
        func count(_ name: Motion) -> Int {transitions.filter{$0==name}.count}
        func wait(_ motion: Motion,at p:CGPoint,max steps:Int=2600,line:UInt=#line) {
            for _ in 0..<steps {
                if state.motion==motion {return}
                hover(p,1)
            }
            preconditionFailure("line \(line): waiting for \(motion), got \(transitions)")
        }
        hover(away,60*180)
        let gestures=transitions.filter { [.toe,.helmet,.warm].contains($0) }
        precondition(Set(gestures).count>=2 && count(.nap)==1 && count(.wake)==0 && state.sleeping)
        precondition(count(.approach)==0 && count(.pat)==0 && count(.blink)>0 && count(.thumb)==0)
        print("PASS 180 s idle, uninterrupted sleep, no solo lift or unsolicited greetings")
        reset()
        wait(.nap,at:away)
        hover(away,185)
        precondition(state.snore != nil)
        hover(face,120)
        precondition(state.sleeping)
        state.contact(at:face)
        wait(.wake,at:face,max:20)
        wait(.home,at:face,max:50)
        hover(CGPoint(x:10,y:40),40)
        precondition(state.gaze.x < -3)
        hover(hat,150)
        for _ in 0..<20 {
            hover(CGPoint(x:45,y:28),2)
            hover(hat,2)
        }
        precondition(count(.pat)==1 && count(.nuzzle)==0 && state.personality.touches==1)
        hover(away,18)
        hover(hat,80)
        precondition(count(.nuzzle)==1 && state.personality.touches==2)
        hover(away,18)
        hover(hat,105)
        precondition(transitions.last == .home && state.personality.touches==3 && count(.helmet)>=1)
        hover(face,370)
        precondition(state.personality.touches==0 && count(.thumb)==0)
        hover(hat,70)
        precondition(count(.pat)==2 && state.personality.touches==1)
        hover(away,30)
        hover(box,4)
        hover(away,20)
        precondition(count(.approach)==0)
        print("PASS nap interrupted, gaze, sustained hover, edge jitter, three strokes, timeout")
        reset()
        hover(box,640)
        precondition(count(.approach)==1 && state.motion == .hold && state.liftPixels==0)
        hover(handle,1)
        precondition(state.grabbed)
        hover(up,40)
        precondition(state.grabbed && state.liftPixels==28 && !state.personality.knowsPartner)
        hover(handle,40)
        precondition(state.liftPixels==0 && state.personality.knowsPartner)
        hover(up,29)
        hover(away,55)
        precondition(state.motion == .release && state.liftPixels==0)
        hover(box,185)
        precondition(state.motion == .hold && count(.regrip)==1)
        wait(.thumb,at:away,max:330)
        wait(.home,at:away,max:80)
        precondition(count(.thumb)==1)
        hover(box,44)
        hover(away,480)
        precondition(count(.brake)==1 && count(.back)==2 && count(.ready)==2 && count(.thumb)==1)
        reset(known:state.personality.knowsPartner)
        hover(face,600)
        precondition(count(.thumb)==1 && state.personality.touches==0)
        print("PASS 14 pt lift, settle before memory, one thanks after repeated lifts and regrip, brake, partner greeting")
        reset()
        state.slow=true
        hover(box,600)
        precondition(state.motion == .hold)
        hover(handle,30)
        hover(CGPoint(x:296,y:78),70)
        precondition(state.liftPixels>0 && state.liftPixels<6)
        state.setPointer(false)
        wait(.home,at:box,max:700)
        precondition(!state.personality.knowsPartner && count(.thumb)==0)
        state.call(true)
        hover(away,600)
        precondition(state.motion == .hold)
        state.call(false)
        wait(.home,at:away,max:640)
        state.setPointer(true)
        for _ in 0..<60 {hover(hat,2);hover(box,3)}
        precondition(count(.approach)==2 && count(.pat)==0 && count(.thumb)==0)
        print("PASS half speed, handle jitter, pointer disabled, manual call/release, fast crossings")
        reset()
        wait(.warm,at:away)
        hover(box,18)
        hover(away,160)
        precondition(count(.approach)==0)
        wait(.toe,at:away)
        hover(hat,28)
        wait(.approach,at:box,max:90)
        precondition(count(.pat)==0)
        let old=state.index
        hover(box,1,dt:0.5)
        precondition(state.index==old+1)
        wait(.hold,at:box)
        hover(handle,24)
        hover(up,33)
        state.setPointer(false)
        wait(.release,at:hat,max:70)
        precondition(state.liftPixels==0 && state.personality.knowsPartner)
        print("PASS stale requests cancelled, late frame, safe landing on pointer disable")
        state=Interaction(clips:c.clips,behavior:behavior,choose:fixed)
        transitions=[]
        hover(box,230)
        state.call(true)
        hover(box,90)
        precondition(!state.needsCrate && !state.called && !state.canCall && count(.approach)==0)
        state.setBox(true)
        wait(.hold,at:box)
        hover(handle,4)
        hover(up,40)
        precondition(state.liftPixels==28)
        state.setBox(false)
        precondition(state.needsCrate && !state.grabbed)
        while state.motion != .release {
            precondition(state.needsCrate)
            hover(handle,1)
        }
        precondition(state.liftPixels==0 && state.needsCrate)
        hover(handle,17)
        precondition(!state.needsCrate)
        wait(.home,at:box)
        hover(box,80)
        precondition(count(.approach)==1 && !state.needsSpace)
        for enabled in [true,false,true,false,true] { state.setBox(enabled); hover(box,3) }
        wait(.hold,at:box)
        precondition(count(.approach)==2)
        print("PASS hidden hit zone, safe landing, release before hide, rapid toggles and re-use")

        for i in [40,175,220,242,280,400] {
            reset()
            hover(box,i)
            let before=state.index
            state.beginDrag()
            hover(hat,42)
            precondition(state.index==before)
            state.endDrag(at:hat)
            state.setBox(false)
            wait(.home,at:hat,max:600)
            precondition(!state.needsSpace && count(.pat)==0)
        }
        reset()
        state.beginDrag()
        hover(hat,16)
        precondition(state.motion == .swing)
        func pull(_ x: CGFloat) {
            for _ in 0..<18 { state.dragBy(x);hover(hat,1) }
        }
        pull(14)
        precondition(state.index < c.clips["swing"]![0]+8)
        pull(-14)
        precondition(state.index > c.clips["swing"]![0]+32)
        state.endDrag(at:hat)
        hover(hat,2)
        state.beginDrag()
        hover(hat,10)
        state.endDrag(at:hat)
        hover(hat,90)
        precondition(count(.land)==1 && count(.pat)==0 && !state.dragging)
        hover(away,16)
        hover(hat,18)
        precondition(state.motion == .pat)
        print("PASS approach / brace / hold drag, no queued touch, swing direction, re-grab and landing")

        let area=CGRect(x:-1552,y:42,width:1512,height:905)
        let other=CGRect(x:64,y:0,width:1032,height:768)
        for wide in [false,true] {
            let width=wide ? Placement.size.width : Placement.soloWidth
            for grab in [CGPoint(x:42,y:87),CGPoint(x:16,y:33),CGPoint(x:50,y:9)] {
                for x in [-4000.0,4000.0] {
                    for y in [-4000.0,4000.0] {
                        var place=Placement()
                        let origin=place.restore(in:area,wide:wide)
                        let p=CGPoint(x:origin.x+grab.x,y:origin.y+grab.y)
                        place.press(at:p,origin:origin)
                        precondition(place.move(to:CGPoint(x:p.x+2,y:p.y+1),in:area,wide:wide)==nil)
                        let moved=place.move(to:CGPoint(x:p.x+110,y:p.y+120),in:area,wide:wide)!
                        precondition(moved.x-origin.x==110 && moved.y-origin.y==120)
                        let drop=place.move(to:CGPoint(x:x,y:y),in:area,wide:wide)!
                        precondition(drop.x==(x<0 ? area.minX : area.maxX-width))
                        precondition(drop.y==(y<0 ? area.minY : area.maxY-102))
                        place.finish(at:drop,in:area)
                        let restored=Placement(saved:place.saved)
                        precondition(restored.restore(in:area,wide:wide)==drop)
                        let visible=CGRect(origin:restored.restore(in:other,wide:true),size:Placement.size)
                        precondition(other.contains(visible))
                    }
                }
            }
        }
        print("PASS 3 anchors x 4 corners x 2 widths, jitter, negative origins, preference round-trip and resize")

        var sequences=Set<[Motion]>()
        for _ in 0..<40 {
            state=Interaction(clips:c.clips,behavior:behavior,showBox:true)
            transitions=[]
            hover(away,60*100)
            let sequence=transitions.filter { [.toe,.helmet,.warm].contains($0) }
            precondition(sequence.count>=2 && zip(sequence,sequence.dropFirst()).allSatisfy { $0 != $1 })
            precondition(count(.nap)>0 && count(.approach)==0 && count(.thumb)==0)
            sequences.insert(sequence)
        }
        precondition(sequences.count>1)
        print("PASS randomized idle, 40 x 100 s, distinct habit sequences",sequences.count)
    }
}
