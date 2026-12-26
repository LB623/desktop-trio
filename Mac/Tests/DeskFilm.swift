import Foundation
import SpriteKit
import Metal

let w=1280,h=552
func require(_ condition:Bool,_ why:String) {
    if !condition { FileHandle.standardError.write(Data("FAIL \(why)\n".utf8));exit(1) }
}
final class Surface {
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

// The Metal readback above uses the same viewport and premultiplied blending
// as VisitFilm. No NSApplication, windows, media probes, or system events.
@main private enum DeskFilm {
    static func main() throws {
        let args=CommandLine.arguments
        let res=URL(fileURLWithPath:args[1])
        let name=args[2]
        let table=name=="table"
        let cast=try Cast(resources:res)
        if name=="guest" {
            try guestFilm(cast,res,log:args[3])
            return
        }
        let ids=Theatre.company
        let plan:[Act]
        switch name {
        case "typing":plan=[Act(.type),Act(.type),Act(.coffee)]
        case "cinema":plan=[Act(.cinema),Act(.cinema),Act(.coffee,true)]
        case "power":plan=[Act(.cell,true),Act(.coffee),Act(.cell)]
        case "heat":plan=[Act(.heat),Act(.heat,true),Act(.coffee,true)]
        case "drag":plan=[Act(.type),Act(.cinema),Act(.coffee)]
        case "table":plan=[Act(.type),Act(.cinema,true),Act(.coffee,true)]
        default:fatalError("unknown scene")
        }
        let play=table ? try Theatre(resources:res,cast:cast) : nil
        let stages=table ? [] : ids.enumerated().map { i,id in
            Stage(actor:cast.actors.first{$0.characterID==id}!,props:cast.props,
                  skinID:(name=="heat" || name=="drag") && i==0 ? "night":"classic",
                  facingLeft:i==2,choose:{$0.upperBound})
        }
        let device=MTLCreateSystemDefaultDevice()!,queue=device.makeCommandQueue()!
        let surfaces=play.map{[Surface($0,device)]} ?? stages.map{Surface($0,device)}
        var origins=[CGPoint(x:63,y:14),CGPoint(x:279,y:14),CGPoint(x:495,y:14)]
        let height=14
        var buffers=surfaces.map { Data(count:$0.texture.width*$0.texture.height*4) }
        var csv="frame,tick,elapsedMS,blendMS,event,table,echo,ink"
        for id in ids { csv+=","+["pose","twist","feedback","x","y"].map{id+"_"+$0}.joined(separator:",") }
        csv+="\n"
        var pressed=false,loops=0,interlude=0,back=0
        var maxPose=[0,0,0],peak=[false,false,false]
        var now=200.0,total=0
        var strikes=0,active=0
        play?.uptime={now}
        let limit=name=="typing" ? 742 : (table ? 850:272)
        for n in 0..<limit {
            autoreleasepool {
                let t0=DispatchTime.now().uptimeNanoseconds
                now=200+Double(n)/60
                var events=[String]()
                let previous=stages.first?.toy.sample
                for s in surfaces { s.renderer.update(atTime:now) }
                if let play {
                    if n==61 {
                        require(play.clock.beat == .deal,"before fold")
                        require(play.react(Dictionary(uniqueKeysWithValues:zip(ids,plan))),"table response")
                        events.append("request")
                    }
                    if play.clock.beat == .interlude {
                        interlude+=1
                        if interlude==1 { events.append("interlude") }
                        if interlude<=208 && interlude%7==1 {
                            play.echoes.strike(1,rate:0.9)
                            strikes+=1
                            events.append("key")
                        }
                        if play.echoes.visible { active+=1 }
                        for (i,id) in ids.enumerated() {
                            let key=plan[i].key
                            guard let text=play.trace[id],text.hasPrefix(key.rawValue+":"),
                                  let pose=Int(text.split(separator:":").last!) else { continue }
                            let book=cast.actors.first{$0.characterID==id}!.standard.moments[key]!
                            if pose==book.timing.peak && !peak[i] {
                                events.append("peak-"+id)
                                peak[i]=true
                            }
                            maxPose[i]=max(maxPose[i],pose)
                        }
                    }
                    if interlude>0 && play.clock.beat == .deal {
                        if back==0 { events.append("back") }
                        back+=1
                    }
                } else {
                    for (i,s) in stages.enumerated() {
                        if n==8+7*i {
                            require(s.react(plan[i]),"begin "+ids[i])
                            events.append(ids[i]+"-"+plan[i].key.rawValue)
                        }
                        if let key=s.toy.moment, let clip=s.skin.moments[key] {
                            let index=s.toy.sample
                            if index==clip.timing.peak && !peak[i] {
                                events.append("peak-"+ids[i])
                                peak[i]=true
                            }
                            maxPose[i]=max(maxPose[i],index)
                        }
                    }
                    let leader=stages[0]
                    if name=="typing" {
                        if (8..<428).contains(n) {
                            if (n-8)%7==0 {
                                leader.echoes.strike(1,rate:0.7)
                                strikes+=1
                                events.append("key")
                            }
                            require(leader.echoes.visible && leader.toy.moment == .type,"live input")
                            active+=1
                            if n>60 {require((42..<90).contains(leader.toy.sample),"escaped loop")}
                        } else if n==428 { events.append("quiet") }
                        if let before=previous,before>=89 && (42...43).contains(leader.toy.sample) {
                            loops+=1
                            events.append("loop")
                        }
                    }
                    if ["typing","cinema","drag"].contains(name) && n==81 {
                        let s=stages[1]
                        let key=name=="typing"
                        let pt=key ? CGPoint(x:43,y:78):CGPoint(x:42,y:31)
                        if key {
                            let book=s.skin.moments[.type]!
                            let p=book.ordinary[s.toy.sample].first{$0.name=="prop_keyboard"}!
                            require(book.bank.hit(p.id,Int(pt.x)*2-p.x,Int(pt.y)*2-p.y),"key cap mask")
                        }
                        require(s.press(at:pt),"independent touch")
                        s.release(at:pt)
                        require(s.toy.boosted,"tap did not choose encore")
                        pressed=true
                        events.append(key ? "tap-keyboard":"tap-face")
                    }
                    if pressed && n==82 { require(stages[1].feedbackVisible,"missing touch response") }
                    if name=="drag" {
                        let p=CGPoint(x:40,y:27)
                        let age=n-99
                        if age==0 {
                            require(leader.press(at:p),"pick up")
                            leader.drag(by:2)
                            origins[0].x+=2
                            require(leader.toy.recovering,"missing wrist transition")
                            events.append("grab")
                        } else if (1...66).contains(age) {
                            let phase=Double(age)/66
                            let x=(65+79*(1-cos(.pi*phase))/2).rounded()
                            leader.drag(by:x-origins[0].x)
                            origins[0].x=x
                            origins[0].y=(14+67*sin(.pi*phase)).rounded()
                            require(stages[1].toy.sample==n-15 && stages[2].toy.sample==n-22,"partners stalled")
                        } else if age==67 {
                            leader.release(at:p)
                            events.append("drop")
                        }
                    }
                }

                let cmd=queue.makeCommandBuffer()!
                for surface in surfaces { surface.draw(cmd) }
                cmd.commit();cmd.waitUntilCompleted()
                require(cmd.status == .completed,"Metal")
                for i in surfaces.indices {
                    buffers[i].withUnsafeMutableBytes { surfaces[i].read($0.baseAddress!) }
                }
                let t1=DispatchTime.now().uptimeNanoseconds
                var dst=Data(count:w*h*4),totalInk=0
                dst.withUnsafeMutableBytes { dest in
                    for i in surfaces.indices {
                        let x=table ? 167-Theatre.wing : origins[i].x-Placement.extensionWidth
                        let y=table ? CGFloat(height):origins[i].y
                        let ink=buffers[i].withUnsafeBytes {
                            surfaces[i].place($0.baseAddress!,dest.baseAddress!,x:Int(x*2),y:Int(y*2))
                        }
                        require(ink>0,"empty at \(name) \(n)")
                        totalInk+=ink
                    }
                }
                let ms=Double(t1-t0)*1e-6,blend=Double(DispatchTime.now().uptimeNanoseconds-t1)*1e-6
                let beat=play.map{"\($0.clock.beat):\($0.clock.frame)"} ?? "-"
                let echo=play?.echoes.visible ?? stages[0].echoes.visible
                csv+="\(n),\(n),\(ms),\(blend),\(events.joined(separator:"+")),\(beat),\(echo),\(totalInk)"
                for (i,id) in ids.enumerated() {
                    if let play {
                        let a=play.footOrigin(id)
                        csv+=",\(play.trace[id] ?? "-"),\(plan[i].twist),\(play.feedback),\(a.x),\(a.y)"
                    } else {
                        let s=stages[i]
                        let pose=s.toy.moment.map{"\($0.rawValue):\(s.toy.sample)"} ?? "\(s.state.motion.rawValue):\(s.state.index)"
                        csv+=",\(pose),\(s.toy.boosted),\(s.feedbackVisible),\(origins[i].x),\(origins[i].y)"
                    }
                }
                csv+="\n"
                FileHandle.standardOutput.write(dst)
                total+=1
            }
            if table && back>=30 {break}
            if name=="typing" && n>580 && peak[0] && !stages[0].toy.playing {break}
        }
        try csv.write(toFile:args[3],atomically:true,encoding:.utf8)
        if table {
            require(peak.allSatisfy{$0},"lost table role")
            require(interlude>205 && back>=30 && active>196,"table completion \(interlude) \(back) \(active)")
        } else {
            require(stages.allSatisfy{ !$0.toy.recovering && !$0.state.dragging },"stuck drag")
            for i in ids.indices where !(name=="drag" && i==0) {
                require(peak[i],"missing \(ids[i]) peak at \(maxPose[i])")
            }
            if name=="typing" {
                require(loops>=6 && strikes==60 && active==420,"typing loop")
                require(!stages[0].toy.playing && !stages[0].echoes.active,"keys never stopped")
            }
        }
        FileHandle.standardError.write(Data("PASS \(name) frames=\(total) peaks=\(maxPose) loops=\(loops) strikes=\(strikes) reactiveTicks=\(active) tableTicks=\(interlude)\n".utf8))
    }
}
