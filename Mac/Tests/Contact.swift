import SpriteKit

@main struct Contact {
    static func main() throws {
        let url=URL(fileURLWithPath:CommandLine.arguments[1])
        let cast=try Cast(resources:url)
        let jobs:[RehearsalClock.Job:[Int]]=[.hammer:[45,55,162,181],.fan:[39,90,123,155,204],
            .parcel:[35,70,105],.evict:[85,132,169,263],.cart:[100,190,280,341],.haul:[90,219,345],
            .stow:[149,206,264,345]]
        for job in jobs.keys.sorted(by: { $0.rawValue<$1.rawValue }) {
            let t=try Theatre(resources:url,cast:cast)
            t.preview(job)
            var remaining=jobs[job]!
            var total=0
            for tick in 0..<560 {
                try autoreleasepool {
                    t.point=CGPoint(x:-500,y:-500)
                    t.update(1000+Double(tick)/60)
                    let c=t.clock
                    guard c.beat.rawValue==job.rawValue else { return }
                    if c.frame==30 || c.frame==171 { t.night.toggle() }
                    guard remaining.first==c.frame else { return }
                    remaining.removeFirst()
                    var contacts=[String:[CGPoint]]()
                    for y in stride(from:-84,to:101,by:5) {
                        for x in stride(from:-111,to:306,by:5) {
                            let p=CGPoint(x:x,y:y)
                            if let id=t.hit(p) { contacts[id,default:[]].append(p) }
                        }
                    }
                    for id in Theatre.company {
                        guard let pts=contacts[id],!pts.isEmpty else {
                            print("No exposed ink",job.rawValue,c.frame,id)
                            throw CocoaError(.fileReadCorruptFile)
                        }
                        for p in [pts[0],pts[pts.count/2],pts.last!] {
                            precondition(t.press(p)==id && t.feedback)
                            precondition(t.childNode(withName:id+"_spark1")?.isHidden==false)
                            precondition(t.clock.frame==c.frame && t.clock.beat==c.beat)
                            total+=1
                        }
                    }
                    if job == .hammer && c.frame==162 {
                        precondition(contacts["laojiao"]![0].y < -16)
                    }
                    t.interactive=false
                    precondition(contacts.values.allSatisfy { t.hit($0[0])==nil })
                    t.interactive=true
                }
            }
            precondition(remaining.isEmpty && t.clock.beat == .deal)
            print("PASS",job.rawValue,total,"visible hits at upper, middle and lower ink, same-frame feedback, passthrough mode, wardrobe change and recovery")
        }
        for actor in cast.actors {
            let p=Stage(actor:actor,props:cast.props,showBox:actor.hasCrate,facingLeft:true,knowsPartner:true)
            p.state.slow=true
            p.state.beginDrag()
            p.state.dragBy(45)
            p.state.setPointer(false)
            p.resetForRest()
            precondition(p.state.atHome && p.state.slow && !p.state.dragging && !p.pressed && p.state.facingLeft)
            precondition(!p.state.pointerEnabled && p.state.boxEnabled==actor.hasCrate && p.state.personality.knowsPartner)
        }
        print("PASS all solo stages reset interrupted drag on rest and preserve settings")
    }
}
