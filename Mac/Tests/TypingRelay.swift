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

// The Metal readback above uses the same viewport and premultiplied blending
// as VisitFilm. No NSApplication, windows, media probes, or system events.
// The poll clock and animation clock share a 240 Hz timeline. Each 15th
// tick increments a synthetic count. Each 4th tick draws a real scene frame.
@main private enum TypingRelay {
    static func main() throws {
        let args=CommandLine.arguments
        let cast=try Cast(resources:URL(fileURLWithPath:args[1]))
        let ids=Theatre.company
        let stages=ids.enumerated().map { i,id in
            Stage(actor:cast.actors.first{$0.characterID==id}!,props:cast.props,
                  facingLeft:i==2,choose:{$0.upperBound})
        }
        let origins=[CGPoint(x:63,y:14),CGPoint(x:279,y:14),CGPoint(x:495,y:14)]
        let device=MTLCreateSystemDefaultDevice()!,queue=device.makeCommandQueue()!
        let surfaces=stages.map{Surface($0,device)}
        var buffers=surfaces.map { Data(count:$0.texture.width*$0.texture.height*4) }
        let show=DeskShow()
        var seed:UInt64=26
        show.casting.pick={ n in
            seed=seed &* 6364136223846793005 &+ 1
            return Int((seed>>32)%UInt64(n))
        }
        show.rhythm.random={ $0.lowerBound }
        let start=100.0
        for s in surfaces { s.renderer.update(atTime:start) }
        show.sample(Reading(keys:0),now:start,table:nil,solos:stages)
        var calls="poll,seconds,frame,rateHz,count,delta,response,pace,cue,recipient,visibleAtCallback,visibleAtDraw,inkAtDraw\n"
        var csv="frame,tick,seconds,elapsedMS,blendMS,event,poll,total,recipient,visible,litPixels"
        for id in ids { csv+=",\(id)_pose,\(id)_strikes,\(id)_visible,\(id)_ink" }
        csv+="\n"
        var cumulative=0,first:Int?,published=0,lit=0,pulses=0
        var roster=[String](),since=0,handover=0,ended=0
        var recipient="-",lastName="-",lastFrame=0,loops=0
        let typing=18*60,total=23*60
        for n in 1...total {
            autoreleasepool {
                let frame=n-1
                let t0=DispatchTime.now().uptimeNanoseconds
                var events=[String](),poll="",callback=""
                let prev=(n-1)*4/15
                let current=n*4/15
                if current != prev {
                    let seconds=Double(current)/16
                    let t=min(18,seconds)
                    // Integral of 6+t/3 keystrokes per second, exactly 162 keys.
                    let count=Int((6*t+t*t/6).rounded(.down))
                    let delta=count-cumulative
                    cumulative=count
                    let before=stages.map{$0.echoes.strikes}
                    let result=show.sample(Reading(keys:UInt32(count)),now:start+seconds,table:nil,solos:stages)
                    let increments=stages.indices.map{stages[$0].echoes.strikes-before[$0]}
                    require(increments.reduce(0,+)==delta && result.strikes==delta,"count at poll \(current)")
                    published+=delta
                    poll=String(current)
                    if delta>0 {
                        let i=increments.firstIndex(of:delta)!
                        require(stages[i].echoes.visible,"missed callback \(current)")
                        if first==nil { first=frame;events.append("first-key") }
                        if ids[i] != recipient {
                            events.append("echo-"+ids[i])
                            recipient=ids[i]
                        }
                        pulses+=1
                    }
                    let cue=result.cue.map{String(describing:$0)} ?? "-"
                    let live=stages.contains{$0.echoes.visible}
                    if first != nil && n<=typing {require(live,"dark poll \(current)")}
                    callback="\(current),\(seconds),\(frame),\(t<18 ? 6+t/3 : (seconds==18 ? 12:0)),\(count),\(delta),\(result.strikes),\(result.rate),\(cue),\(delta>0 ? recipient : "-"),\(live)"
                }
                if n==typing { events.append("last-key") }
                for s in surfaces { s.renderer.update(atTime:start+Double(n)/60) }
                let live=stages.contains{$0.echoes.visible}
                let players=stages.indices.filter{stages[$0].toy.moment == .type}
                require(players.count<=1,"duplicate keyboards \(n)")
                if let i=players.first {
                    let id=ids[i],sample=stages[i].toy.sample
                    if id != lastName {
                        require(roster.last != id,"same actor reclaimed keyboard")
                        roster.append(id)
                        since=frame
                        if roster.count==2 { handover=frame }
                        events.append("begin-"+id)
                    } else if sample<lastFrame {
                        require((42...43).contains(sample) && lastFrame>=89,"bad seam \(frame)")
                        loops+=1
                        events.append("loop")
                    }
                    if frame==since+660 { events.append("11-second-limit") }
                    if sample==90 { events.append("closing-"+id) }
                    lastName=id
                    lastFrame=sample
                } else if lastName != "-" {
                    ended=frame
                    events.append("end-"+lastName)
                    lastName="-"
                }
                let cmd=queue.makeCommandBuffer()!
                for s in surfaces { s.draw(cmd) }
                cmd.commit();cmd.waitUntilCompleted()
                require(cmd.status == .completed,"Metal")
                for i in surfaces.indices {
                    buffers[i].withUnsafeMutableBytes { surfaces[i].read($0.baseAddress!) }
                }
                let t1=DispatchTime.now().uptimeNanoseconds
                var dst=Data(count:w*h*4),pixels=0,ink=[0,0,0]
                dst.withUnsafeMutableBytes { dest in
                    for i in surfaces.indices {
                        let x=Int((origins[i].x-Placement.extensionWidth)*2)
                        let y=Int(origins[i].y*2)
                        ink[i]=buffers[i].withUnsafeBytes {
                            surfaces[i].place($0.baseAddress!,dest.baseAddress!,x:x,y:y)
                        }
                        require(ink[i]>0,"empty \(ids[i])")
                        // Sample the actual rendered glyph centre as well as node visibility.
                        let data=dest.bindMemory(to:UInt32.self)
                        for node in stages[i].echoes.children where !node.isHidden {
                            let pos=node.convert(.zero,to:stages[i])
                            let u=x+Int(pos.x),v=h-y-Int(pos.y)
                            for row in (v-1)...(v+1) {
                                for col in (u-1)...(u+1) where data[row*w+col]>>24>0 {pixels+=1}
                            }
                        }
                    }
                }
                if let first,frame>=first,n<=typing {
                    require(live && pixels>0,"dark rendered frame \(frame)")
                    lit+=1
                }
                if !callback.isEmpty { calls+="\(callback),\(live),\(pixels)\n" }
                let ms=Double(t1-t0)*1e-6,blend=Double(DispatchTime.now().uptimeNanoseconds-t1)*1e-6
                csv+="\(frame),\(n),\(Double(n)/60),\(ms),\(blend),\(events.joined(separator:"+")),\(poll),\(cumulative),\(recipient),\(live),\(pixels)"
                for (i,s) in stages.enumerated() {
                    let pose=s.toy.playing ? "\(s.toy.moment?.rawValue ?? "solo"):\(s.toy.sample)" : "\(s.state.motion.rawValue):\(s.state.index)"
                    csv+=",\(pose),\(s.echoes.strikes),\(s.echoes.visible),\(ink[i])"
                }
                csv+="\n"
                FileHandle.standardOutput.write(dst)
            }
        }
        try csv.write(toFile:args[2],atomically:true,encoding:.utf8)
        try calls.write(toFile:args[3],atomically:true,encoding:.utf8)
        require(published==162 && cumulative==162 && lit==typing-first!,"lost keys or highlights")
        require(roster.count==2 && handover>=660 && handover<typing,"handover \(roster)")
        require(ended>=typing && ended<total && stages.allSatisfy{!$0.echoes.active && !$0.echoes.visible && $0.toy.moment != .type},"did not stop")
        let result="PASS \(total) frames seed 26. \(pulses) key callbacks / 368 polls. \(published) delivered. \(lit)/\(typing-first!) lit frames after first key. \(loops) wrist loops. \(roster) handover \(handover) stopped \(ended).\n"
        FileHandle.standardError.write(Data(result.utf8))
    }
}
