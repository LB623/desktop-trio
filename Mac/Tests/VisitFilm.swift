import Foundation
import SpriteKit
import Metal

private let w=1280,h=552
private func require(_ condition:Bool,_ why:String) {
    if !condition { FileHandle.standardError.write(Data("FAIL \(why)\n".utf8));exit(1) }
}
private final class Surface {
    let renderer:SKRenderer
    let pass=MTLRenderPassDescriptor()
    let texture:MTLTexture
    let rect:CGRect
    init(_ scene:SKScene,_ device:MTLDevice) {
        rect=CGRect(origin:.zero,size:scene.size)
        renderer=SKRenderer(device:device)
        renderer.scene=scene
        let desc=MTLTextureDescriptor.texture2DDescriptor(pixelFormat:.bgra8Unorm,width:Int(scene.size.width),height:Int(scene.size.height),mipmapped:false)
        desc.storageMode = .shared
        desc.usage=[.renderTarget,.shaderRead]
        texture=device.makeTexture(descriptor:desc)!
        pass.colorAttachments[0].texture=texture
        pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .store
        pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,0,0)
    }
    func draw(_ cmd:MTLCommandBuffer) {
        renderer.render(withViewport:rect,commandBuffer:cmd,renderPassDescriptor:pass)
    }
    func read(_ memory:UnsafeMutableRawPointer) {
        texture.getBytes(memory,bytesPerRow:texture.width*4,from:MTLRegionMake2D(0,0,texture.width,texture.height),mipmapLevel:0)
    }
    // Composite real premultiplied BGRA readbacks without resampling them.
    func place(_ raw:UnsafeRawPointer,_ dst:UnsafeMutableRawPointer,x:Int,y:Int)->Int {
        let src=raw.assumingMemoryBound(to:UInt32.self)
        let out=dst.assumingMemoryBound(to:UInt32.self)
        let m=texture.width,n=texture.height
        var ink=0
        for j in 0..<n {
            let r=h-n-y+j
            for i in 0..<m {
                let v=src[j*m+i]
                if v==0 { continue }
                require(r>0 && r<h-1 && x+i>0 && x+i<w-1 && i>0 && i<m-1 && j>0 && j<n-1,"clipped ink")
                ink+=1
                let k=r*w+x+i
                let alpha=255-(v>>24)
                if alpha==0 || out[k]==0 { out[k]=v;continue }
                let old=out[k]
                var u:UInt32=0
                for c in stride(from:0,to:32,by:8) {
                    u |= min(255,((v>>c)&255)+((((old>>c)&255)*alpha+127)/255))<<c
                }
                out[k]=u
            }
        }
        return ink
    }
}

@main private enum Film {
    static func main() throws {
        let args=CommandLine.arguments
        let res=URL(fileURLWithPath:args[1])
        let mode=args[2]
        let half=mode.hasSuffix("half"),factor=half ? 2 : 1
        let take=half ? String(mode.dropLast(4)) : mode
        let night=take.hasPrefix("night-")
        let name=night ? String(take.dropFirst(6)) : take=="locate" ? "intercept":take
        let cast=try Cast(resources:res)
        let v=try Visits(resources:res)
        let device=MTLCreateSystemDefaultDevice()!,queue=device.makeCommandQueue()!
        let reverse=name=="reverse" || name=="mirror",dodge=name=="dodge",auto=name=="auto"
        let battle=["retort","intercept","cheer","slip","mirror","stackback","upback","far","auto"].contains(name)
        let steal=["intercept","mirror","cheer"].contains(name)
        let ending:PlaneEnding=name=="cheer" || !battle ? .pocket :
            (steal || name=="slip" || name=="far" ? .intercept : .retort)
        v.automatic=auto
        let screen=CGRect(x:0,y:0,width:w/2,height:h/2)
        let ids=["dali","aliu","laojiao"]
        var origins=reverse ? [CGPoint(x:515,y:12),CGPoint(x:280,y:14),CGPoint(x:45,y:75)] :
            (name=="relay" ? [CGPoint(x:63,y:14),CGPoint(x:279,y:14),CGPoint(x:495,y:14)] :
            [CGPoint(x:136,y:14),CGPoint(x:280,y:14),CGPoint(x:424,y:14)])
        let stacked=name.hasPrefix("stack") || name.hasPrefix("up")
        if stacked { origins=[CGPoint(x:140,y:12),CGPoint(x:464,y:14),CGPoint(x:131,y:128)] }
        if name.hasPrefix("up") { origins.swapAt(0,2) }
        if ["retort","intercept","cheer","slip"].contains(name) {
            origins=[CGPoint(x:63,y:14),CGPoint(x:279,y:14),CGPoint(x:495,y:14)]
        }
        if name=="mirror" { origins[0].y=28;origins[2].y=18 }
        if name=="far" { origins[1].x=52;origins[0].x=214;origins[2].x=510 }
        let stages=ids.enumerated().map { i,id in
            Stage(actor:cast.actors.first{$0.characterID==id}!,props:cast.props,skinID:night || reverse && i==0 ? "night":"classic",
                  facingLeft:i==2,choose:{$0.upperBound})
        }
        let surfaces=stages.map { Surface($0,device) }+[Surface(v.air,device)]
        for s in stages { s.joinVisit={ v.join($0) } }
        var buffers=surfaces.map { Data(count:$0.texture.width*$0.texture.height*4) }
        let start=12
        var csv="frame,tick,elapsedMS,blendMS,scene,age,duration,air,airInk,x,y,angle,landed,event"
        for id in ids { csv+=","+["motion","role","pose","left","skin","ink","x","y"].map{id+"_"+$0}.joined(separator:",") }
        csv+="\n"
        var clicked=false,launched=[Visit](),arrivals=[Visit](),last:Visit?,lastAir=false
        var dragAt:Int?
        var total=0,lastFinish=0
        let limit=(name=="relay" || reverse ? 1550:1100)*factor
        var turned=false,stolen=false,taps=0
        for f in 0..<limit {
            let n=f/factor
            autoreleasepool {
                let t0=DispatchTime.now().uptimeNanoseconds
                var events=[String]()
                if f%factor==0 {
                    if night,[44,66,107,123,248,262].contains(n) {
                        let i=n<100 ? 2:n<200 ? 0:1
                        let s=stages[i],sample=s.toy.sample,pose=s.state.index
                        require(s.wear(s.skin.skinID=="night" ? "classic":"night"),"outfit")
                        require(s.toy.sample==sample && s.state.index==pose,"outfit reset")
                        events.append("wear-"+ids[i])
                    }
                    if take=="locate",let i=[28:2,157:0,302:1][n] {
                        for s in stages { s.dismissLocator() }
                        stages[i].locate()
                    }
                    for s in surfaces { s.renderer.update(atTime:100+Double(n)/60) }
                    if take=="locate" {
                        let markers=stages.filter { $0.locator.target != nil }
                        require(markers.count<=1 && (n<410 || markers.isEmpty),"locator did not retire")
                    }
                    if n==start && !auto {
                        require(v.request(dodge || stacked || battle ? [.plane] : Visit.trio,ending:ending),"request")
                        events.append("request")
                    }
                    if let path=v.route,v.air.showing,let age=v.age {
                        if !battle && !clicked && age>=9 {
                            let index=ids.firstIndex(where:{$0 != path.kind.sender && $0 != path.kind.receiver})!
                            let target=stages[index],p=CGPoint(x:40,y:28)
                            require(target.press(at:p),"independent tap")
                            target.release(at:p)
                            events.append("tap-"+ids[index])
                            clicked=true
                        }
                        if dodge && dragAt==nil && age>=Double(path.ticks-18) {
                            let d=stages[0]
                            require(d.press(at:CGPoint(x:40,y:22)),"dodge press")
                            d.drag(by:-3);origins[0].x-=3
                            dragAt=n
                            events.append("dodge")
                        }
                    }
                    if name=="cheer",taps<2 {
                        if (taps==0 && v.landed && stages[0].toy.sample==58) ||
                           (taps==1 && v.returning && stages[0].toy.sample==159) {
                            let s=stages[taps],pt=CGPoint(x:40,y:32)
                            require(s.press(at:pt),"tap \(ids[taps])")
                            s.release(at:pt)
                            events.append("cheer-"+ids[taps])
                            taps+=1
                        }
                    }
                    if name=="slip",dragAt==nil,stages[1].toy.role == .reply,stages[1].toy.sample>=18 {
                        let s=stages[1]
                        require(s.press(at:CGPoint(x:40,y:18)),"leap interruption")
                        s.drag(by:-3);origins[1].x-=3
                        dragAt=n
                        events.append("pull-aliu")
                    }
                    if let frame=dragAt {
                        let age=n-frame
                        let i=dodge ? 0:1
                        if age>0 && age<=60 {
                            let x=(dodge ? 133.0 : 276.0)-65*sin(Double(age)*Double.pi/120)
                            stages[i].drag(by:x-origins[i].x)
                            origins[i].x=x.rounded()
                            origins[i].y=(14+(dodge ? 32.0 : 6.0)*sin(Double(age)*Double.pi/60)).rounded()
                        }
                        if age==61 {
                            stages[i].release(at:CGPoint(x:40,y:22))
                            events.append("release")
                        }
                    }
                    if !auto || v.engaged || n%6==5 {
                        let group=zip(stages,origins).map { VisitActor(stage:$0.0,origin:$0.1) }
                        v.step(group,screen:screen,idleTicks:6)
                    }
                    if last != v.playing {
                        if let k=v.playing { events.append("invite-"+k.art);clicked=false }
                        else { events.append("finish");lastFinish=n }
                        last=v.playing
                    }
                    if v.returning && !turned { turned=true;events.append("retort") }
                    if v.stolen && !stolen { stolen=true;events.append("intercept") }
                    if v.air.showing && !lastAir {
                        let kind=v.playing!
                        require(v.age==0 && v.air.point==v.route!.start,"first flight frame")
                        launched.append(kind)
                        events.append(v.returning ? "throw-back" : "launch-"+kind.art)
                    }
                    if !v.air.showing && lastAir && !dodge {
                        guard let path=v.route else { require(false,"lost flight at tick \(n)");return }
                        let b=v.returning ? stages[v.stolen ? 1:2] : stages[ids.firstIndex(of:path.kind.receiver)!]
                        require(v.landed && b.toy.sample==path.into.cue && b.toy.role == (v.returning ? .reply : .receiver),"first contact")
                        if v.stolen {
                            let p=b.skin.visits!.reply!.socket.point(origins[1],b.state.facingLeft)
                            require(path.point(Double(path.crossing!)/Double(path.ticks))==p,"intercept point")
                        }
                        arrivals.append(path.kind)
                        events.append(v.returning ? "land-"+b.actor.characterID : "land-"+path.kind.art)
                    }
                    lastAir=v.air.showing
                }
                if let path=v.route,let age=v.age {
                    let a=stages[ids.firstIndex(of:path.kind.sender)!],b=stages[ids.firstIndex(of:path.kind.receiver)!]
                    if a.toy.role == .sender { require(a.toy.sample==Int(age)+path.out.cue,"sender clock \(n)") }
                    if b.toy.role == .receiver { require(b.toy.sample==Int(age)-path.ticks+path.into.cue,"catch clock \(n)") }
                    if v.returning {
                        if b.toy.role == .retort { require(b.toy.sample==Int(age)+path.out.cue,"return clock") }
                        if a.toy.role == .reply { require(a.toy.sample==Int(age)-path.ticks+path.into.cue,"nose clock") }
                        if stages[1].toy.role == .reply {
                            require(stages[1].toy.sample==Int(age)-path.crossing!+30,"palm clock")
                        }
                    }
                    require(v.air.showing==(age>=0 && age<Double(v.stolen ? path.crossing! : path.ticks)),"one flight \(n)")
                }
                let count=v.air.showing ? 4:3
                let cmd=queue.makeCommandBuffer()!
                for index in 0..<count { surfaces[index].draw(cmd) }
                cmd.commit();cmd.waitUntilCompleted()
                require(cmd.status == .completed,"Metal command")
                for index in 0..<count {
                    buffers[index].withUnsafeMutableBytes { surfaces[index].read($0.baseAddress!) }
                }
                let t1=DispatchTime.now().uptimeNanoseconds
                var dst=Data(count:w*h*4)
                var pixels=[0,0,0,0]
                dst.withUnsafeMutableBytes { dest in
                    for index in 0..<count {
                        let x=index<3 ? origins[index].x-Placement.extensionWidth : v.air.point.x.rounded()-AirScene.side/2
                        let y=index<3 ? origins[index].y : v.air.point.y.rounded()-AirScene.side/2
                        pixels[index]=buffers[index].withUnsafeBytes {
                            surfaces[index].place($0.baseAddress!,dest.baseAddress!,x:Int(x*2),y:Int(y*2))
                        }
                        require(pixels[index]>0,"empty surface \(index) at \(n)")
                    }
                }
                let ms=Double(t1-t0)*1e-6,blend=Double(DispatchTime.now().uptimeNanoseconds-t1)*1e-6
                let pos=v.air.showing ? v.air.point : .zero
                let angle=v.route.map { $0.angle(min(1,max(0,(v.age ?? 0)/Double($0.ticks)))) } ?? 0
                csv+="\(f),\(n),\(ms),\(blend),\(v.playing?.art ?? "-"),\(v.age ?? -1),\(v.route?.ticks ?? 0),\(v.air.showing),\(pixels[3]),\(pos.x),\(pos.y),\(angle),\(v.landed),\(events.joined(separator:"+"))"
                for (i,s) in stages.enumerated() {
                    let role=s.toy.role.map{String(describing:$0)} ?? (s.toy.playing ? "solo" : "-")
                    csv+=",\(s.state.motion.rawValue),\(role),\(s.toy.playing ? s.toy.sample : s.state.index),\(s.state.facingLeft),\(s.skin.skinID),\(pixels[i]),\(origins[i].x),\(origins[i].y)"
                }
                csv+="\n"
                total+=1
                FileHandle.standardOutput.write(dst)
            }
            if f%factor==factor-1 && !v.engaged && lastFinish>0 && n>=lastFinish+(dodge ? 120:42) { break }
        }
        require(!v.engaged,"not finished \(mode)")
        require(dodge ? (dragAt != nil && arrivals.isEmpty) : arrivals==launched,"arrival")
        require(launched==(battle ? [.plane,.plane] : (dodge || stacked) ? [.plane] : Visit.trio),"launched \(launched)")
        require(battle==turned && steal==stolen,"return \(turned) steal \(stolen) in \(name)")
        require(name != "cheer" || taps==2,"cheer gestures")
        require(name != "slip" || dragAt != nil,"failed to interrupt jump")
        require(stages.allSatisfy{ !$0.state.expectingPartner },"actor left waiting")
        try csv.write(toFile:args[3],atomically:true,encoding:.utf8)
        FileHandle.standardError.write(Data("PASS \(total) frames \(launched.count) launches \(arrivals.count) landings\n".utf8))
    }
}
