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

// Render the intact scene first. Between ticks, temporarily isolate each
// actor in the same renderer to measure the real transparent clearance,
// including the moving props. No world time advances during these passes.
private struct Outline {
    let lo,hi:[Int]
    let foot,heel,toe:Int
    init(_ surface:Surface,_ queue:MTLCommandQueue) {
        let cmd=queue.makeCommandBuffer()!
        surface.draw(cmd)
        cmd.commit()
        cmd.waitUntilCompleted()
        require(cmd.status == .completed,"mask Metal")
        let m=surface.texture.width,n=surface.texture.height
        var buffer=Data(count:m*n*4)
        var left=[Int](repeating:m,count:n),right=[Int](repeating:-1,count:n)
        var bottom=0,l=m,r=0
        buffer.withUnsafeMutableBytes { bytes in
            surface.read(bytes.baseAddress!)
            let pixels=bytes.bindMemory(to:UInt32.self)
            for y in 0..<n {
                for x in 0..<m {
                    let a=pixels[y*m+x]>>24
                    if a<16 {continue}
                    if a>=180 {bottom=y}
                    left[y]=min(left[y],x)
                    right[y]=max(right[y],x)
                }
            }
            require(bottom>10,"empty isolated actor")
            for y in (bottom-6)...bottom {
                for x in 0..<m where pixels[y*m+x]>>24>=180 {
                    l=min(l,x)
                    r=max(r,x)
                }
            }
        }
        lo=left;hi=right;foot=bottom;heel=l;toe=r
    }
    func gap(_ other:Outline)->Int {
        var result=Int.max
        for y in lo.indices where hi[y]>=0 && other.hi[y]>=0 {
            result=min(result,other.lo[y]-hi[y]-1)
        }
        return result
    }
}

private func measure(_ play:Theatre,_ surface:Surface,_ queue:MTLCommandQueue)->[Outline] {
    let shown=play.children.filter{!$0.isHidden}
    var effects=[SKNode]()
    for node in play.players.values {
        effects+=node.children.filter{
            let name=$0.name ?? ""
            return !$0.isHidden && (name.hasPrefix("fx_") || name.lowercased().contains("shadow"))
        }
    }
    defer {
        for child in shown+effects {child.isHidden=false}
    }
    for child in effects {child.isHidden=true}
    return Theatre.company.map { id in
        for child in shown {
            child.isHidden = !(child === play.players[id] || (child.name ?? "").hasPrefix(id))
        }
        return Outline(surface,queue)
    }
}

@main private enum FanCheck {
    static func main() throws {
        let args=CommandLine.arguments
        let res=URL(fileURLWithPath:args[1])
        let mode=args[2]
        let cast=try Cast(resources:res)
        let play=try Theatre(resources:res,cast:cast)
        let acts:[String:Act]
        switch mode {
        case "double":acts=["aliu":Act(.heat),"laojiao":Act(.heat,true)]
        case "right":acts=["laojiao":Act(.heat)]
        case "left":acts=["dali":Act(.heat,true),"aliu":Act(.heat)]
        case "snack":acts=["aliu":Act(.cinema,true),"laojiao":Act(.heat)]
        case "compact":acts=["aliu":Act(.cinema,true),"laojiao":Act(.coffee,true)]
        case "cups":acts=["aliu":Act(.coffee,true),"laojiao":Act(.coffee,true)]
        default:fatalError(mode)
        }
        let device=MTLCreateSystemDefaultDevice()!,queue=device.makeCommandQueue()!
        let surface=Surface(play,device)
        var raw=Data(count:surface.texture.width*surface.texture.height*4)
        var now=100.0
        play.uptime={now}
        var csv="frame,tick,elapsedMS,blendMS,maskMS,event,beat,age,ink,gap01,gap12"
        for id in Theatre.company {csv+=",\(id)_pose,\(id)_pivot,\(id)_heel,\(id)_toe,\(id)_bottom"}
        csv+="\n"
        var previous=play.clock.beat
        var interlude=0,back=0,total=0
        var active=[String:Int]()
        var gap=Int.max
        for n in 0..<720 {
            autoreleasepool {
                let t0=DispatchTime.now().uptimeNanoseconds
                now=100+Double(n)/60
                var events=[String]()
                surface.renderer.update(atTime:now)
                if n==61 {
                    require(play.clock.beat == .deal && play.react(acts),"start "+mode)
                    events.append("request")
                }
                let beat=play.clock.beat
                if beat != previous {
                    events.append(beat.rawValue)
                    previous=beat
                }
                if beat == .interlude {
                    interlude+=1
                    for (id,act) in acts {
                        if let node=play.players[id],node.moment==act.key {
                            let count=active[id,default:0]
                            require(node.sample==count,"motion skipped \(id) \(n) \(count) \(node.sample)")
                            if node.sample==0 {events.append(id+"-begin")}
                            let clip=cast.actors.first{$0.characterID==id}!.standard.moments[act.key]!
                            if node.sample==clip.timing.peak { events.append(id+"-peak") }
                            if node.sample+1==clip.ordinary.count { events.append(id+"-done") }
                            active[id]=count+1
                        }
                    }
                }
                if interlude>0 && beat == .deal {back+=1}
                let cmd=queue.makeCommandBuffer()!
                surface.draw(cmd)
                cmd.commit();cmd.waitUntilCompleted()
                require(cmd.status == .completed,"scene Metal")
                raw.withUnsafeMutableBytes { surface.read($0.baseAddress!) }
                let t1=DispatchTime.now().uptimeNanoseconds
                var dst=Data(count:w*h*4)
                let pixels=dst.withUnsafeMutableBytes { dest in
                    raw.withUnsafeBytes {
                        surface.place($0.baseAddress!,dest.baseAddress!,x:Int(2*(167-Theatre.wing)),y:28)
                    }
                }
                require(pixels>0,"empty scene \(n)")
                let t2=DispatchTime.now().uptimeNanoseconds
                let shape=beat == .interlude ? measure(play,surface,queue):[]
                let ms=Double(t1-t0)*1e-6,blend=Double(t2-t1)*1e-6
                let mask=Double(DispatchTime.now().uptimeNanoseconds-t2)*1e-6
                csv+="\(n),\(n),\(ms),\(blend),\(mask),\(events.joined(separator:"+")),\(beat.rawValue),\(play.clock.frame),\(pixels)"
                if shape.isEmpty {csv+=",,"}
                else {
                    let a=shape[0].gap(shape[1]),b=shape[1].gap(shape[2])
                    gap=min(gap,a,b)
                    csv+=",\(a),\(b)"
                }
                for (i,id) in Theatre.company.enumerated() {
                    csv+=",\(play.trace[id] ?? "-"),\(play.footOrigin(id).x)"
                    if shape.isEmpty {csv+=",,,"}
                    else {csv+=",\(shape[i].heel),\(shape[i].toe),\(shape[i].foot)"}
                }
                csv+="\n"
                FileHandle.standardOutput.write(dst)
                total+=1
            }
            if back>=30 {break}
        }
        try csv.write(toFile:args[3],atomically:true,encoding:.utf8)
        require(back==30,"did not return to table")
        for (id,act) in acts {
            let book=cast.actors.first{$0.characterID==id}!.standard.moments[act.key]!
            require(active[id]==book.ordinary.count,"incomplete action "+id)
        }
        let status=gap>0 ? "PASS":"CHECK"
        FileHandle.standardError.write(Data("\(status) \(mode) frames=\(total) interlude=\(interlude) gap=\(gap) px actions=\(active)\n".utf8))
    }
}
