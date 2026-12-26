import SpriteKit

// Exercise the actual invitation, turn and trajectory code on three screen
// rectangles. Coordinates are synthetic. No live display is consulted.
@main enum AirBounds {
    static func main() throws {
        let res=URL(fileURLWithPath:CommandLine.arguments[1])
        let cast=try Cast(resources:res)
        let visits=try Visits(resources:res)
        let frames=[CGRect(x:-720,y:-360,width:720,height:445),
                    CGRect(x:0,y:52,width:1512,height:812),
                    CGRect(x:-3600,y:640,width:3024,height:1800)]
        for frame in frames {
            let xs=[frame.minX+60,frame.minX+155,frame.minX+168,frame.minX+174,frame.minX+175,frame.minX+204,frame.midX-40,frame.maxX-140]
            let points=xs.flatMap { x in [frame.minY+2,frame.midY-52,frame.maxY-175].map { CGPoint(x:x,y:$0) } }
            for pass in ["plane","star","bubble","firefly","return","intercept"] {
                let k=Visit.allCases.first { $0.art==pass } ?? .plane
                var steps=0,paths=0,maxAngle=0.0,peak=0.0,closest=Double.infinity
                var worst="",worstAim="",maxSlip=0.0
                func actor(_ id:String)->Stage {
                    Stage(actor:cast.actors.first{$0.characterID==id}!,props:cast.props,choose:{$0.upperBound})
                }
                let a=actor(k.sender),b=actor(k.receiver)
                for p in points {
                    for q in points where Visits.haveRoom(p,q) {
                        let duo=[VisitActor(stage:a,origin:p),VisitActor(stage:b,origin:q)]
                        visits.stop()
                        a.resetForRest();b.resetForRest()
                        precondition(visits.request([k]))
                        for t in 0..<90 {
                            if visits.route != nil { break }
                            a.update(100+Double(t)/60)
                            b.update(100+Double(t)/60)
                            visits.step(duo,screen:frame)
                        }
                        guard var flight=visits.route else { fatalError("No flight for \(p) to \(q)") }
                        var flights=[flight]
                        if k == .firefly { flights.append(AirPath(k,from:duo[1],to:duo[0],screen:frame,returning:true)) }
                        if pass=="return" {
                            flights=[AirPath(.plane,from:duo[1],to:duo[0],screen:frame,returning:true)]
                        }
                        if pass=="intercept" {
                            flights=[]
                            let direction:CGFloat=p.x>q.x ? 1:-1
                            let jump=cast.actors.first { $0.characterID=="aliu" }!.standard.visits!.reply!.socket
                            for x in [q.x+direction*118,q.x+direction*144,(q.x+p.x)/2,p.x-direction*112] {
                                for y in [q.y,q.y+16,q.y-16] where y>=frame.minY && y<=frame.maxY-174 {
                                    let pos=CGPoint(x:x,y:y)
                                    if !Visits.canReach(pos,from:q,to:p) { continue }
                                    let hand=jump.point(pos,a.state.facingLeft)
                                    let path=AirPath(.plane,from:duo[1],to:duo[0],screen:frame,returning:true,via:hand)
                                    let t=Double(path.crossing!)/Double(path.ticks)
                                    let at=path.point(t)
                                    precondition(hypot(at.x-hand.x,at.y-hand.y)<1e-5 && abs(path.angle(t)-(180-jump.angle))<0.01)
                                    flights.append(path)
                                }
                            }
                        }
                        for trial in flights {
                        flight=trial
                        precondition(flight.start==flight.point(0) && flight.end==flight.point(1))
                        let rad=CGFloat(k == .plane ? 22 : k == .firefly ? 20:17)
                        var last=flight.start,angle=flight.angle(0)
                        for i in 0...flight.ticks {
                            let u=Double(i)/Double(flight.ticks)
                            let center=flight.point(u)
                            precondition(frame.insetBy(dx:rad,dy:rad).contains(center),"clipped \(center) at \(p) to \(q)")
                            closest=min(closest,center.x-frame.minX,frame.maxX-center.x,center.y-frame.minY,frame.maxY-center.y)
                            peak=max(peak,hypot(center.x-last.x,center.y-last.y))
                            let delta=abs(flight.angle(u)-angle).truncatingRemainder(dividingBy:360)
                            if min(delta,360-delta)>maxAngle {
                                maxAngle=min(delta,360-delta)
                                worst="\(p)→\(q) frame \(i)/\(flight.ticks)"
                            }
                            if k == .plane && i>0 {
                                let track=atan2(last.y-center.y,(flight.left ? -1.0 : 1.0)*(center.x-last.x))*180 / Double.pi
                                let slip=abs((flight.angle(u)-track).remainder(dividingBy:360))
                                if slip>maxSlip {
                                    maxSlip=slip
                                    worstAim="\(p)→\(q) \(i)/\(flight.ticks) track \(track) angle \(flight.angle(u))"
                                }
                            }
                            last=center
                            angle=flight.angle(u)
                            steps+=1
                        }
                        paths+=1
                        }
                    }
                }
                if k == .plane { print("slip",maxSlip,worstAim) }
                print(Int(frame.width),pass,paths,"paths",steps,"samples edge",closest,"max speed",peak,"max angle step",maxAngle,worst)
                fflush(stdout)
                precondition(peak<12.01 && maxAngle<10 && maxSlip<45,"abrupt flight")
                print("PASS",pass)
            }
        }
    }
}
