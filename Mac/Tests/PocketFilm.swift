import Foundation
import SpriteKit
import Metal

// A recording of real, independent scenes and the snapshots sent by the app.
// No NSApplication, POSIX port, desktop events or screen contents are used.
@main private enum PocketFilm {
    @MainActor static func main() throws {
        let res=URL(fileURLWithPath:CommandLine.arguments[1])
        let out=URL(fileURLWithPath:CommandLine.arguments[2])
        let cast=try Cast(resources:res)
#if TRIO_WORK_FILM
        require(SceneCanvas.prepare(resources:res),"geometry sampling")
#endif
        if CommandLine.arguments.last=="--projection" {
            try checkProjection(res,cast,out)
            return
        }
        var projector=PocketScene(cast)
        let device=MTLCreateSystemDefaultDevice()!,queue=device.makeCommandQueue()!
        let takes:[(String,RehearsalClock.Job?,Int)]=[
            ("cards",.cards,480),("delivery",.delivery,444),("away",.errand,900),
            ("hatch",.cards,510),("guest",nil,300),("plane",nil,450),
            ("cart",.cart,435),("pause",.cards,340)
        ]
        var frames=0,changed=false
        var log="frame,take,n,renderMS,scene,pose,count,prop,owners,focus,seated,hidden,signal,roles,moves,event\n"
        var messages=Data()
        for (name,job,length) in takes {
            let table=job != nil ? try Theatre(resources:res,cast:cast,caught:name=="cards" ? 2:0) : nil
            if let job,job != .cards { table!.rest(detached:true);table!.ask(job) }
            let ids=job==nil ? Theatre.company+["xiaoman"] : name=="hatch" ? ["xiaoman"] : []
            let solo=ids.map { id in
                Stage(actor:cast.actors.first{ $0.characterID==id }!,props:cast.props,
                      skinID:id=="xiaoman" ? "night":"classic",
                      facingLeft:id=="laojiao" || id=="xiaoman",choose:{ $0.upperBound })
            }
            let visits=name=="plane" ? try Visits(resources:res) : nil
            visits?.automatic=false
            let screen=CGRect(x:0,y:0,width:640,height:276)
            let members=solo.enumerated().map { i,s in
                VisitActor(stage:s,origin:CGPoint(x:job != nil ? 450:41+i*157,y:14))
            }
            var origins=[CGPoint]()
            var surfaces=[Surface]()
            if let table {
                surfaces.append(Surface(table,device))
                origins.append(CGPoint(x:(solo.isEmpty ? 167:77)-Theatre.wing,y:14))
            }
            for a in members {
                surfaces.append(Surface(a.stage,device))
                origins.append(CGPoint(x:a.origin.x-Placement.extensionWidth,y:a.origin.y))
            }
            if let visits {
                surfaces.append(Surface(visits.air,device))
                origins.append(.zero)
            }
            var buffers=surfaces.map { Data(count:$0.texture.width*$0.texture.height*4) }
#if TRIO_WORK_FILM
            let comparison=WorkFilm(surfaces)
            defer { comparison.finish(name) }
#endif
            var absent=0,seated=0,thrown=0,switched=false
            for n in 0..<length {
                try autoreleasepool {
                    let begin=DispatchTime.now().uptimeNanoseconds
                    var event=""
                    if name=="cards" {
                        table!.point=(113..<273).contains(n) ? CGPoint(x:153,y:33) : CGPoint(x:-500,y:-500)
                    }
                    for surface in surfaces { surface.renderer.update(atTime:100+Double(n)/60) }
                    if name=="hatch",let table {
                        if n==44 {
                            projector.press(table:table,solos:solo)
                            event="button"
                        } else if table.clock.choosing && table.clock.frame==79 {
                            projector.press(table:table,solos:solo)
                            require(table.hatchParent=="aliu","button missed helmet")
                            switched=true
                            event="change"
                        } else if table.clock.beat == .hatch && table.clock.frame==198 {
                            projector.press(table:table,solos:solo)
                            require(table.hatchParent=="aliu","late choice moved egg")
                            event="locked"
                        }
                    }
                    if let visits {
                        if n==6 { require(visits.request([.plane]),"plane invite") }
                        if visits.engaged { visits.step(members,screen:screen) }
                        if visits.air.showing {
                            origins[surfaces.count-1]=CGPoint(x:visits.air.point.x-AirScene.side/2,
                                                             y:visits.air.point.y-AirScene.side/2)
                        }
                    }
                    if name=="guest" {
                        if n==16 || n==96 {
                            projector.press(table:nil,solos:solo)
                            event=n==16 ? "start":"encore"
                        }
                        if (4...12).contains(n) && n%4==0 {
                            let i=n/4-1
                            require(solo[i].react([Act(.coffee),Act(.type),Act(.cinema,true)][i]),"moment")
                        }
                        if n==99 { require(solo[3].toy.boosted,"button missed firefly") }
                    }
                    let interruption=name=="pause" && (52..<187).contains(n)
                    let stopped=name=="pause" && (240..<287).contains(n)
                    if name=="pause" && n==187 { changed=true;event="reconnect" }
                    let s=projector.snapshot(table:table,solos:solo,visits:visits,stopped:stopped)
                    require(s.hidden==stopped && (!stopped || s.actors.isEmpty),"privacy pause")
                    if let table,!stopped {
                        require(s.frame==table.clock.frame,"time offset")
                        if table.clock.twoHands {
                            require(s.owners==5 && s.prop == .crate,"two hands")
                        }
                        if table.clock.seated { seated+=1; require(s.seated && s.y<30,"falling through crate") }
                        if s.scene == .errand && (206..<table.clock.returnAt).contains(s.frame) {
                            require(s.actors.map(\.role)==[.aliu,.laojiao] && s.actors[0].x==64,"seat changed")
                            absent+=1
                        }
                    }
                    if s.prop == .plane && visits?.air.showing==true { thrown+=1 }
                    let cb=queue.makeCommandBuffer()!
                    for v in surfaces { v.draw(cb) }
                    cb.commit()
                    cb.waitUntilCompleted()
                    require(cb.status == .completed,"Metal")
#if TRIO_WORK_FILM
                    comparison.read(surfaces,&buffers,name,n)
#else
                    for i in surfaces.indices { buffers[i].withUnsafeMutableBytes { surfaces[i].read($0.baseAddress!) } }
#endif
                    let elapsed=Double(DispatchTime.now().uptimeNanoseconds-begin)/1e6
                    var data=Data(count:w*h*4)
                    if !stopped {
                        data.withUnsafeMutableBytes { dst in
                            for i in surfaces.indices {
                                let p=origins[i]
                                let ink=buffers[i].withUnsafeBytes {
                                    surfaces[i].place($0.baseAddress!,dst.baseAddress!,
                                                      x:Int((p.x*2).rounded()),y:Int((p.y*2).rounded()))
                                }
                                require(ink>0 || (visits != nil && i==surfaces.count-1),"lost actor")
                            }
                        }
                    }
                    let roles=s.actors.map{String($0.role.rawValue)}.joined(separator:"|")
                    let moves=s.actors.map{String($0.move.rawValue)}.joined(separator:"|")
                    log+="\(frames),\(name),\(n),\(elapsed),\(s.scene.rawValue),\(s.frame),\(s.actors.count),"
                    log+="\(s.prop.rawValue),\(s.owners),\(s.focus),\(s.seated),\(s.hidden),\(!interruption),\(roles),\(moves),\(event)\n"
                    if interruption { messages.append(contentsOf:[45,10]) }
                    else {
                        messages.append(contentsOf:Pocket.packet(s,challenge:changed ? 702:701,session:changed ? 29:23,
                                                                 sequence:UInt32(frames+1),tick:UInt32(frames)))
                    }
                    try FileHandle.standardOutput.write(contentsOf:data)
                    frames+=1
                }
            }
            if name=="delivery" { require(seated==76 && table!.clock.deliveries==1,"ride") }
            if name=="away" { require(absent==480,"errand") }
            if name=="hatch" { require(switched && table!.clock.beat == .deal,"hatch") }
            if name=="plane" { require(thrown>30 && visits!.playing==nil,"missed flight") }
        }
        try messages.write(to:out.appendingPathComponent("packets.txt"))
        try log.write(to:out.appendingPathComponent("stage.csv"),atomically:true,encoding:.utf8)
    }
}
