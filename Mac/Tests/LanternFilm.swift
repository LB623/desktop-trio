import Metal
import SpriteKit

@main private enum LanternFilm {
    static func main() throws {
        let url=URL(fileURLWithPath:CommandLine.arguments[1])
        let out=URL(fileURLWithPath:CommandLine.arguments[2])
        let cast=try Cast(resources:url)
        if CommandLine.arguments.contains("--check") {
            try lanternChecks(cast,url)
            return
        }
        let device=MTLCreateSystemDefaultDevice()!,queue=device.makeCommandQueue()!
        let screen=CGRect(x:0,y:0,width:w/2,height:h/2)
        var report="frame,take,n,elapsedMS,blendMS,age,ticks,back,air,x,y,who,owners,focus,mx,my,prop,count,light,ink,guest,lead,look,event\n"
        var messages=Data(),loopback=Data(),frame=0
        let pocket=PocketScene(cast)
        for take in ["pair","mirrored","close","crowd","stack","miss","catch","pull","locate"] {
            let v=try Visits(resources:url)
            v.automatic=false
            let mirrored=take=="mirrored",stacked=take=="stack",close=take=="close"
            let friends=["crowd","miss","pull"].contains(take)
            var marks=[("xiaoman",115,14),("dali",445,14)]
            if mirrored { marks=[("dali",51,14),("aliu",270,14),("xiaoman",505,78)] }
            if friends { marks=[("dali",38,14),("aliu",197,14),("laojiao",355,14),("xiaoman",512,14)] }
            if take=="pull" { marks=[("dali",512,14),("aliu",197,14),("laojiao",355,14),("xiaoman",38,14)] }
            if stacked { marks=[("dali",160,131),("xiaoman",145,14),("laojiao",461,14)] }
            if close { marks=[("dali",225,14),("xiaoman",337,14)] }
            let night=mirrored || stacked || take=="miss" || take=="locate"
            let stages=marks.map { id,x,_ in
                Stage(actor:cast.actors.first { $0.characterID==id }!,props:cast.props,
                      skinID:night ? "night":"classic",facingLeft:x>270,choose:{$0.upperBound})
            }
            var origins=marks.map{ CGPoint(x:$0.1,y:$0.2) }
            let girl=stages.firstIndex { $0.actor.characterID=="xiaoman" }!
            let boy=stages.firstIndex { $0.actor.characterID=="dali" }!
            let a=stages[girl],b=stages[boy]
            let surfaces=stages.map { Surface($0,device) }+[Surface(v.air,device)]
            var buffers=surfaces.map { Data(count:$0.texture.width*$0.texture.height*4) }
            let contact=CGPoint(x:40,y:32)
            var idle=0,flights=0,landings=0,hadLight=false
            var grabbed:Int?,pullStart=0,carried=0
            var from=CGPoint.zero
            for n in 0..<1050 {
                try autoreleasepool {
                    let t0=DispatchTime.now().uptimeNanoseconds
                    var event=""
                    for view in surfaces { view.renderer.update(atTime:500+Double(n)/60) }
                    if n==14 { require(v.request([.firefly]),"no invitation");event="invite" }
                    if friends {
                        if n==26 { require(stages[1].react(Act(.type)),"keyboard") }
                        if n==62 { require(stages[2].react(Act(.coffee)),"coffee") }
                        if n==315 { stages[1].state.gesture(.yawn) }
                        if n==347 { stages[2].state.gesture(.watch) }
                    }
                    if take=="crowd" {
                        if a.toy.role == .sender && a.toy.sample==51 { a.wear("night");event="guest-night" }
                        if b.toy.role == .receiver && b.toy.sample==41 { b.wear("night");event="lead-night" }
                    }
                    if take=="locate" {
                        if n==50 { a.locate() }
                        if n==166 { b.locate() }
                        if n==322 { a.locate() }
                    }
                    if grabbed==nil && carried==0 {
                        if take=="miss" && !v.returning && v.air.showing && v.age==10 { grabbed=girl }
                        if take=="catch" && b.toy.role == .receiver && b.toy.sample==50 { grabbed=boy }
                        if take=="pull" && a.toy.role == .reply && a.toy.sample==55 { grabbed=girl }
                        if let i=grabbed {
                            require(stages[i].press(at:contact),"pickup \(take)")
                            from=origins[i]
                            pullStart=n
                            event="pickup"
                        }
                    }
                    if let i=grabbed {
                        let age=n-pullStart
                        let u=min(1,Double(age)/93)
                        let d:CGFloat=from.x>270 ? -1:1
                        let dest=CGPoint(x:from.x+d*(4+round(32*(1-cos(.pi*u)))),y:from.y+round(111*sin(.pi*u)))
                        stages[i].drag(by:dest.x-origins[i].x)
                        origins[i]=dest
                        carried+=1
                        if age==93 {
                            stages[i].release(at:contact)
                            grabbed=nil
                            event="drop"
                        }
                    }
                    let actors=zip(stages,origins).map { VisitActor(stage:$0.0,origin:$0.1) }
                    let previous=v.air.showing
                    v.step(actors,screen:screen)
                    if v.air.showing && !previous { flights+=1;event=v.returning ? "send-back":"release" }
                    if previous && !v.air.showing && v.landed { landings+=1;event=v.returning ? "palm":"helmet" }
                    let local=stages.filter { $0.toy.hasLantern }
                    let lights=local.count+(v.air.showing ? 1:0)
                    require(lights<=1,"duplicate light")
                    if lights==1 { hadLight=true }
                    if n>14 && !v.engaged && grabbed==nil { idle+=1 } else { idle=0 }
                    let s=pocket.snapshot(table:nil,solos:stages,visits:v)
                    if lights==1 { require(s.prop == .star && s.focus==s.actors[girl].id,"dropped lamp projection") }
                    let step=UInt32(frame+1)
                    let packet=Pocket.packet(s,challenge:701,session:23,sequence:step,tick:step)
                    messages.append(contentsOf:packet)
                    loopback.append(contentsOf:packet)
                    let visible=stages.count+(v.air.showing ? 1:0)
                    let cmd=queue.makeCommandBuffer()!
                    for surface in surfaces.prefix(visible) { surface.draw(cmd) }
                    cmd.commit()
                    cmd.waitUntilCompleted()
                    require(cmd.status == .completed,"Metal")
                    for i in 0..<visible { buffers[i].withUnsafeMutableBytes { surfaces[i].read($0.baseAddress!) } }
                    let t1=DispatchTime.now().uptimeNanoseconds
                    var data=Data(count:w*h*4),ink=0
                    data.withUnsafeMutableBytes { dest in
                        for i in 0..<visible {
                            let air=i==stages.count
                            let x=air ? v.air.point.x.rounded()-AirScene.side/2:origins[i].x-Placement.extensionWidth
                            let y=air ? v.air.point.y.rounded()-AirScene.side/2:origins[i].y
                            let pixels=buffers[i].withUnsafeBytes {
                                surfaces[i].place($0.baseAddress!,dest.baseAddress!,x:Int(x*2),y:Int(y*2))
                            }
                            require(pixels>0,"empty scene \(take) \(n) \(i)")
                            ink+=pixels
                        }
                    }
                    let ms=Double(t1-t0)/1e6,blend=Double(DispatchTime.now().uptimeNanoseconds-t1)/1e6
                    let owner=local.first?.actor.characterID ?? "-"
                    let p=v.air.showing ? v.air.point:.zero
                    let guest=a.toy.playing ? a.toy.sample:-1,lead=b.toy.playing ? b.toy.sample:-1
                    let look=a.skin.skinID+"-"+b.skin.skinID
                    report+="\(frame),\(take),\(n),\(ms),\(blend),\(v.age ?? -1),\(v.route?.ticks ?? 0),\(v.returning),\(v.air.showing),\(p.x),\(p.y),\(owner),\(s.owners),\(s.focus),\(s.x),\(s.y),\(s.prop.rawValue),\(s.actors.count),\(lights),\(ink),\(guest),\(lead),\(look),\(event)\n"
                    try FileHandle.standardOutput.write(contentsOf:data)
                    frame+=1
                }
                if idle>=96 && carried != 0 || idle>=37 && carried==0 { break }
            }
            let expected=["miss","catch"].contains(take) ? 1:2
            require(!v.engaged && hadLight && flights==expected && landings==expected,"\(take) \(flights) \(landings) \(idle)")
            if ["miss","pull","catch"].contains(take) { require(carried==94,"missing pull") }
            FileHandle.standardError.write(Data("PASS \(take) \(landings) contacts, through frame \(frame)\n".utf8))
        }
        // The preview ends before this extra timeout and reconnect test.
        for _ in 0..<115 { loopback.append(contentsOf:[45,10]) }
        for n in 1...60 {
            let ready=Pocket.Show(actors:[Pocket.Actor(id:4,role:.xiaoman)])
            loopback.append(contentsOf:Pocket.packet(ready,challenge:702,session:29,sequence:UInt32(n),tick:UInt32(n)))
        }
        try report.write(to:out.appendingPathComponent("light.csv"),atomically:true,encoding:.utf8)
        try messages.write(to:out.appendingPathComponent("packets.txt"))
        try loopback.write(to:out.appendingPathComponent("wire.txt"))
    }
}
