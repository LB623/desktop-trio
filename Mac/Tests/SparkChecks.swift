import SpriteKit

// The desktop forwards these same events. Test a complete press before the
// first tick too, and never send an event to a real window or pointer.
func sparkChecks(_ cast:Cast) {
    require(Sparks.enabled(nil,reduceMotion:false) && !Sparks.enabled(nil,reduceMotion:true)
            && !Sparks.enabled(false,reduceMotion:false) && Sparks.enabled(true,reduceMotion:true),"motion defaults")
    var bursts=0,drops=0,stops=0
    let cap=CGPoint(x:40,y:13),face=CGPoint(x:40,y:34),bib=CGPoint(x:36,y:57)
    for actor in cast.actors {
        for skin in actor.skins {
            for left in [false,true] {
                let s=Stage(actor:actor,props:cast.props,skinID:skin.skinID,facingLeft:left,choose:{$0.upperBound})
                s.sparks.enabled=true
                var n=0
                func tick(_ frames:Int=1)->Int {
                    var count=0
                    for _ in 0..<frames {
                        n+=1
                        s.update(Double(n)/60)
                        if !s.sparks.isHidden { count+=1 }
                    }
                    return count
                }
                func fresh() {
                    s.state.setPointer(true)
                    s.sparks.enabled=true
                    s.pause(false)
                    s.resetForRest()
                    require(tick()==0,"reset")
                }
                func touch(_ p:CGPoint,cancel:Bool=false,double:Bool=false) {
                    require(s.press(at:p),"press \(actor.actorID) \(p) \(left)")
                    s.release(at:p,cancel:cancel,double:double)
                }
                for p in [face,bib] {
                    fresh()
                    touch(p)
                    require(tick(32)==0,"face or bib")
                }
                fresh()
                require(!s.press(at:CGPoint(x:1,y:1)),"transparent padding")
                touch(cap,cancel:true)
                require(tick(30)==0,"cancelled cap")
                fresh()
                s.joinVisit={ _ in true }
                touch(cap)
                require(tick(30)==0,"visit")
                s.joinVisit={ _ in false }
                fresh()
                touch(cap)
                require(tick(4)==0,"too early")
                touch(cap,double:true)
                require(tick(50)==0 && s.toy.playing,"double click")
                fresh()
                s.perform()
                _=tick(12)
                touch(cap)
                require(tick(28)==0,"toy tap")
                fresh()
                require(s.press(at:cap),"cancel drag")
                s.drag(by:8)
                _=tick(25)
                s.release(at:cap,cancel:true)
                require(tick(45)==0,"cancelled drop")
                for slow in [false,true] {
                    for duration in [2,36] {
                        fresh()
                        s.state.slow=slow
                        require(s.press(at:bib),"drag bib")
                        for i in 0..<duration {
                            s.drag(by:i<duration/2 ? 13:-19)
                            require(tick()==0,"lifted")
                        }
                        s.release(at:bib)
                        var lit=0
                        for _ in 0..<100 {
                            let visible=tick()>0
                            let frame=s.state.index-s.clip.clips["land"]![0]
                            if visible {
                                require(s.state.motion == .land && (4...22).contains(frame),"floating dust")
                                require(!s.sparks.children[2].isHidden || frame>=16,"far shoe")
                                require(s.sparks.children[0].isHidden == (frame<7 || frame>=19),"near shoe")
                                lit+=1
                            }
                        }
                        require(lit==(slow ? 38:19),"landing duration \(lit)")
                        drops+=1
                    }
                }
                s.state.slow=false
                for stop in 0..<7 {
                    fresh()
                    touch(cap)
                    require(tick(10)>0 && !s.sparks.isHidden,"spark start")
                    switch stop {
                    case 0: s.pause(true)
                    case 1: s.sleep()
                    case 2: s.prepareToGather()
                    case 3: s.resetForRest()
                    case 4: s.sparks.enabled=false
                    case 5: s.state.setPointer(false);_=tick()
                    default: s.clearSparks()
                    }
                    require(s.sparks.isHidden && tick(35)==0,"residual \(stop)")
                    require(s.displayRate==(stop==0 ? 10:60),"display rate")
                    stops+=1
                }
                fresh()
                s.sparks.enabled=false
                touch(cap)
                require(tick(30)==0,"switch")
                fresh()
                let ids=s.sparks.children.map(ObjectIdentifier.init)
                var textures=Set<ObjectIdentifier>()
                for _ in 0..<100 {
                    touch(cap)
                    require(tick(28)==16,"repeated light")
                    require(s.sparks.children.map(ObjectIdentifier.init)==ids && ids.count==4,"growing node pool")
                    for case let node as SKSpriteNode in s.sparks.children {
                        textures.insert(ObjectIdentifier(node.texture!))
                    }
                    require(textures.count==1,"unbounded textures")
                    bursts+=1
                }
            }
        }
    }
    require(bursts>=1600 && drops>=64 && stops>=112,"interaction coverage")
    fputs("PASS \(bursts) taps, \(drops) landings, \(stops) interruptions, double click, cancel, toy, visits, pause, fixed node and texture counts\n",stderr)
}
