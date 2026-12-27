// Offscreen Stage, production textures and a synthetic 60 Hz clock.
// A half-speed recording renders every logical pose twice.
import Foundation
import Metal
import SpriteKit

private let actors=["dali","aliu","laojiao"]
private let width=1064, height=348
private let away=CGPoint(x:-800,y:-800)
// In a separate RESULTS directory use DALI_PULL_FRAME=102 (downswing)
// or DALI_PULL_FRAME=151 (catch). The default remains the raised hammer.
private let daliPullFrame=Int(ProcessInfo.processInfo.environment["DALI_PULL_FRAME"] ?? "85")

private func check(_ ok:Bool,_ message:@autoclosure ()->String,line:UInt = #line) {
    if !ok {
        FileHandle.standardError.write(Data("FAIL DreamFilm:\(line) \(message())\n".utf8))
        exit(1)
    }
}

private final class PlayerRig {
    let index:Int
    let cropWidth:Int
    var cropX:Int { (width-cropWidth)/2 }
    let stage:Stage
    let renderer:SKRenderer
    let pass=MTLRenderPassDescriptor()
    let courier=SKSpriteNode()
    var point=away
    var ink=0
    var samples=Set<Int>()
    var pullFrame:Int { [daliPullFrame!,99,110][index] }
    var offset=CGPoint.zero
    var tools=[SKSpriteNode]()
    var motions=Set<Motion>()
    var swings=Set<Int>()
    var id:String { actors[index] }
    init(_ cast:Cast,_ device:MTLDevice,_ j:Int,night:Bool,cropWidth:Int) {
        index=j
        self.cropWidth=cropWidth
        let package=cast.actors.first { $0.characterID==actors[j] }!
        stage=Stage(actor:package,props:cast.props,skinID:night && j==0 ? "night" : "classic",
                    facingLeft:(j==2) != night,choose:{ $0.upperBound })
        check(stage.skin.skinID==(night && j==0 ? "night" : "classic"),"outfit")
        check(stage.size==CGSize(width:width,height:height),"stage size \(stage.size)")
        let descriptor=MTLTextureDescriptor.texture2DDescriptor(pixelFormat:.bgra8Unorm,width:width,height:height,mipmapped:false)
        descriptor.storageMode = .shared
        descriptor.usage=[.renderTarget,.shaderRead]
        pass.colorAttachments[0].texture=device.makeTexture(descriptor:descriptor)!
        pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .store
        pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,0,0)
        renderer=SKRenderer(device:device)
        renderer.scene=stage
        stage.pointer={ [weak self] in self?.point ?? away }
        courier.isHidden=true
        courier.anchorPoint=CGPoint(x:0.69,y:0.5)
        courier.zPosition=100
        stage.addChild(courier)
    }

    // Convert the bubble centre to desktop points with y increasing upwards.
    var centre:CGPoint {
        let p=stage.dream.convert(.zero,to:stage)
        return CGPoint(x:(p.x+CGFloat(index*cropWidth-cropX))/2,y:p.y/2)
    }
    func click()->String {
        defer { point=away }
        for y in stride(from:32,through:92,by:2) {
            for x in 25...55 {
                let p=CGPoint(x:x,y:y)
                if stage.hit(p) {
                    point=p
                    check(stage.press(at:p),"\(id) failed press at \(p)")
                    stage.release(at:p)
                    return "\(id)@\(x)x\(y)"
                }
            }
        }
        check(false,"\(id) has no clickable pixels")
        return ""
    }

    // A virtual panel moves in the crop. Keep the captured point fixed in
    // actor space, and feed the very same horizontal delta to the pendulum.
    func pull(_ cue:Int,_ events:inout [String]) {
        let n=cue-pullFrame
        guard n >= -1 else { return }
        let toy=stage.toy
        if n == -1 {
            point=CGPoint(x:40,y:18)
            check(stage.press(at:point),"\(id) missed helmet")
            events.append("hold-"+id)
            return
        }
        if n==0 {
            check(toy.playing && toy.boosted && toy.sample==pullFrame,"\(id) missed interruption")
            let cast=toy.parent!
            let existing=Set(cast.children.map(ObjectIdentifier.init))
            let props=stage.skin.toy!.encore[cue].filter {
                $0.name.hasPrefix("prop_") && !$0.name.lowercased().contains("shadow")
            }
            stage.drag(by:3)
            offset.x=3
            tools=cast.children.filter { !existing.contains(ObjectIdentifier($0)) }.compactMap { $0 as? SKSpriteNode }
            check(!props.isEmpty && props.count==tools.count,"\(id) released props \(tools.count)/\(props.count)")
            events.append("pull-\(id)-i\(cue)-"+props.map(\.name).joined(separator:"_"))
        } else if n<82 {
            let phase=CGFloat(n)/81
            let arc=sin(.pi*phase)
            let direction:CGFloat=index==1 ? -1 : 1
            let x=(3+direction*21*arc*sin(phase*4.3 * .pi)).rounded()
            let y=(min(1,arc*1.94)*(21+4*sin(phase*3 * .pi))).rounded()
            stage.drag(by:x-offset.x)
            offset=CGPoint(x:x,y:y)
        } else if n==82 {
            stage.release(at:point)
            point=away
            events.append("release-"+id)
        }
        check(!toy.playing && !toy.hit(80,36),"\(id) stale toy hit")
        check(toy.recovering==(n<9),"\(id) wrong transition duration at \(n)")
        if n<9 {
            check(toy.bodyHit(80,36) && stage.hit(CGPoint(x:40,y:18)),"\(id) lost helmet at \(n)")
        } else if n==9 {
            check(!toy.bodyHit(80,36) && stage.hit(CGPoint(x:40,y:18)),"\(id) missing pickup handoff")
            events.append("pickup-visible-"+id)
        }
        let live=tools.filter { $0.parent != nil }
        if n<10 {
            let u=CGFloat(n)/10
            check(live.count==tools.count && live.allSatisfy {
                abs($0.xScale-(1-u*u))<0.001 && abs($0.alpha-(1-u*u*(3-2*u)))<0.001
            },"\(id) tool fade at \(n)")
        } else {
            check(live.allSatisfy { $0.alpha<0.001 && n==10 },"\(id) lingering tool at \(n)")
            if n==10 { events.append("tools-gone-"+id) }
        }
        let motion=stage.state.motion
        if motions.insert(motion).inserted { events.append(id+"-"+motion.rawValue) }
        if motion == .swing { swings.insert(stage.state.index) }
    }
    var pullSnapshot:String {
        let visible=tools.filter { $0.parent != nil && $0.alpha>0.001 }
        return ",\(offset.x),\(offset.y),\(visible.count),\(visible.first?.xScale ?? 0),\(visible.first?.alpha ?? 0),\(stage.toy.recovering)"
    }

    // Draw one spark in the same desktop coordinates across all three
    // viewports. Each renderer contributes only its own intersecting pixels.
    func route(_ path:DreamFlight?) {
        guard let path,!path.finished else { courier.isHidden=true;return }
        let t=path.texture
        courier.texture=t
        courier.size=t.size()
        courier.position=CGPoint(x:2*path.point.x+CGFloat(cropX-index*cropWidth),y:2*path.point.y)
        courier.xScale=path.right ? 1 : -1
        courier.alpha=path.opacity
        courier.isHidden=false
    }
    var snapshot:String {
        let s=stage.state,t=stage.toy,b=stage.dream
        let sample=t.playing ? t.sample : -1
        return "\(stage.skin.skinID),\(s.facingLeft),\(s.motion.rawValue),\(s.index),\(sample),\(t.boosted),\(s.sleeping),\(s.dreamAge),\(b.isHidden ? "-" : b.theme),\(b.available),\(b.generation),\(ink)"
    }
}

private func film(_ cast:Cast,_ mode:String,to url:URL) throws {
#if TRIO_LIFT_FILM
    let projection=PocketScene(cast)
    var packets=Data()
#endif
    let factor=mode.hasSuffix("half") ? 2 : 1
    let name=factor==2 ? String(mode.dropLast(4)) : mode
    check(["basic","night","boost","dream","pull"].contains(name),"unknown mode \(mode)")
    let sleeping=name=="dream",pulling=name=="pull"
    if pulling { check(daliPullFrame != nil,"DALI_PULL_FRAME must be an integer") }
    let encore=name=="night" || name=="boost" || pulling
    let device=MTLCreateSystemDefaultDevice()!
    let queue=device.makeCommandQueue()!
    // Leave an additional 24 pt on each side for panel travel in pull.
    let cropWidth=pulling ? 384 : 288
    let total=actors.count*cropWidth
    let group=actors.indices.map { PlayerRig(cast,device,$0,night:name=="night",cropWidth:cropWidth) }
    let cropX=group[0].cropX
    let rect=CGRect(x:0,y:0,width:width,height:height)
    let crop=MTLRegionMake2D(cropX,0,cropWidth,height)
    var raw=Data(count:total*height*4)
    var keys=["skin","left","motion","index","sample","boost","sleep","age","theme","available","generation","ink"]
    if pulling { keys += ["offsetX","offsetY","tools","toolScale","toolAlpha","recovering"] }
    var csv="frame,logical,seconds,elapsedMS,edgeInk,event,flight,flightAge,sparkX,sparkY,opacity," +
            actors.flatMap { id in keys.map { id+"_"+$0 } }.joined(separator:",")+"\n"
    var path:DreamFlight?
    var delivered=0
    for i in 0..<(factor*(sleeping ? 636 : 348)) {
        try autoreleasepool {
            let tick=i/factor
            let begin=DispatchTime.now().uptimeNanoseconds
            var events=[String]()
            if i%factor==0 {
                for r in group { r.renderer.update(atTime:200+Double(tick)/60) }
                if sleeping {
                    for r in group where tick==25+30*r.index {
                        r.stage.sleep()
                        events.append("sleep-"+r.id)
                    }
                    if let active=path {
                        active.advance(1)
                        if active.finished {
                            check(active.delivered,"cancelled transfer at \(tick)")
                            events.append("delivered-"+active.target.owner)
                            delivered+=1
                            path=nil
                        }
                    }
                    if tick==320 || tick==420 {
                        check(group.allSatisfy({$0.stage.dream.available}) && path==nil,"bubbles unavailable at \(tick)")
                        let j=tick==320 ? 0 : 1
                        let a=group[j],b=group[j+1]
                        path=DreamFlight(source:a.stage.dream,target:b.stage.dream,from:a.centre,to:b.centre,
                                         ceiling:CGFloat(height)/2)
                        events.append("send-"+a.id+"-to-"+b.id)
                    }
                    if tick==540 {
                        check(group.map({$0.stage.dream.theme})==["aliu","laojiao","dali"],"transfer order")
                        events.append("wake-"+group[1].click())
                    }
                    if (320..<540).contains(tick) {
                        check(group.allSatisfy({$0.stage.state.sleeping}),"transfer woke an actor at \(tick)")
                    }
                    if tick>=540 {
                        check(group[0].stage.state.sleeping && group[2].stage.state.sleeping,"partner woke at \(tick)")
                    }
                    for rig in group { rig.route(path) }
                } else {
                    for r in group {
                        let t=r.stage.toy
                        let cue=tick-24-30*r.index
                        if cue==0 {
                            r.stage.perform()
                            check(t.playing,"\(r.id) did not start")
                            events.append("start-"+r.id)
                        }
                        if cue==60 && encore {
                            check(t.open && t.playing,"\(r.id) early close")
                            events.append("boost-"+r.click())
                            check(t.boosted,"\(r.id) boost ignored")
                        }
                        if t.playing {
                            check(t.sample==cue,"\(r.id) frame \(t.sample) expected \(cue)")
                            check(t.boosted==(encore && cue>=60),"\(r.id) branch")
                            r.samples.insert(t.sample)
                        }
                        if pulling { r.pull(cue,&events) }
                    }
                }
            }
            let command=queue.makeCommandBuffer()!
            for r in group {
                r.renderer.render(withViewport:rect,commandBuffer:command,renderPassDescriptor:r.pass)
            }
            command.commit()
            command.waitUntilCompleted()
            if let error=command.error { throw error }
            raw.withUnsafeMutableBytes { (dst:UnsafeMutableRawBufferPointer) in
                if pulling { dst.initializeMemory(as:UInt8.self,repeating:0) }
                for r in group {
                    let up=Int(2*r.offset.y),dx=Int(2*r.offset.x)
                    let area=pulling ? MTLRegionMake2D(cropX-dx,up,cropWidth,height-up) : crop
                    r.pass.colorAttachments[0].texture!.getBytes(dst.baseAddress!.advanced(by:r.index*cropWidth*4),
                                       bytesPerRow:total*4,from:area,mipmapLevel:0)
                }
            }
            let elapsed=Double(DispatchTime.now().uptimeNanoseconds-begin)/1e6
            var edge=0
            raw.withUnsafeBytes { bytes in
                let pixels=bytes.bindMemory(to:UInt8.self)
                for r in group {
                    var ink=0,sole=0
                    for y in 0..<height {
                        let offset=(y*total+r.index*cropWidth)*4+3
                        for x in 0..<cropWidth {
                            let a=pixels[offset+x*4]
                            if a>=128 { ink+=1; if y>=height-16 { sole+=1 } }
                            if a==0 { continue }
                            let horizontal=x==0 || x==cropWidth-1
                            let outer=(x==0 && r.index==0) || (x==cropWidth-1 && r.index==group.count-1)
                            if y==0 || y==height-1 || outer || (horizontal && path==nil) { edge+=1 }
                        }
                    }
                    r.ink=ink
                    let lifted=pulling && [.pickup,.swing,.land].contains(r.stage.state.motion)
                    check(ink>10000 && (lifted || sole>20),"\(mode) \(tick) \(r.id) blank \(ink)")
                    if pulling && r.stage.toy.recovering {
                        // Compare the mask with actual Metal output after the crop,
                        // stage reflection and panel translation, at 2x resolution.
                        var hits=0
                        for y in stride(from:4,to:196,by:8) {
                            for x in stride(from:-44,to:220,by:8) where r.stage.toy.bodyHit(x,y) {
                                let column=r.stage.state.facingLeft ? 159-x : x
                                let px=r.index*cropWidth+(cropWidth-160)/2+Int(2*r.offset.x)+column
                                let py=height-204-Int(2*r.offset.y)+y
                                check(pixels[(py*total+px)*4+3]>0,"\(r.id) invisible body hit \(x),\(y) at \(tick)")
                                hits+=1
                            }
                        }
                        check(hits>100,"\(r.id) empty recovery mask at \(tick)")
                    }
                }
            }
            if pulling && edge>0 {
                for r in group {
                    var source=Data(count:width*height*4)
                    source.withUnsafeMutableBytes { (dst:UnsafeMutableRawBufferPointer) in
                        r.pass.colorAttachments[0].texture!.getBytes(dst.baseAddress!,bytesPerRow:width*4,
                                                from:MTLRegionMake2D(0,0,width,height),mipmapLevel:0)
                    }
                    let file="\(mode)-\(tick)-\(r.id)-x\(cropX-Int(2*r.offset.x))-y\(Int(2*r.offset.y)).bgra"
                    try source.write(to:url.deletingLastPathComponent().appendingPathComponent(file))
                }
            }
            check(edge==0,"\(mode) clipped at \(tick) edge=\(edge)")
            var route="-,0,0,0,0"
            if let p=path { route="\(p.source.owner)-\(p.target.owner),\(p.time),\(p.point.x),\(p.point.y),\(p.opacity)" }
            let cue=events.joined(separator:"+")
            csv+="\(i),\(tick),\(Double(i)/60),\(elapsed),\(edge),\(cue),\(route),"
            csv+=group.map { $0.snapshot + (pulling ? $0.pullSnapshot : "") }.joined(separator:",")+"\n"
#if TRIO_LIFT_FILM
            let show=projection.snapshot(table:nil,solos:group.map { $0.stage },pageTime:Double(i)/60)
            check(show.actors.count==group.count,"lost an actor on the pocket display")
            packets.append(contentsOf:Pocket.packet(show,challenge:701,session:23,
                                                    sequence:UInt32(i+1),tick:UInt32(i)))
#endif
            FileHandle.standardOutput.write(raw)
        }
    }
    if sleeping {
        check(delivered==2 && !group[1].stage.state.sleeping && group[1].stage.dream.isHidden,"wake or delivery")
    } else if pulling {
        for r in group {
            check(r.samples==Set(0...r.pullFrame) && r.swings.count>=5,"\(r.id) incomplete interruption")
            check(Set<Motion>([.pickup,.swing,.land,.home]).isSubset(of:r.motions) &&
                  !r.stage.pressed && !r.stage.state.dragging,"\(r.id) missing landing")
        }
    } else {
        for r in group {
            check(r.samples==Set(r.stage.skin.toy!.ordinary.indices) && !r.stage.toy.playing,"\(r.id) missing frames")
        }
    }
#if TRIO_LIFT_FILM
    try packets.write(to:url.deletingPathExtension().appendingPathExtension("packets"))
#endif
    try csv.write(to:url,atomically:true,encoding:.utf8)
}

@main struct DreamFilm {
    static func main() throws {
        let args=CommandLine.arguments
        let cast=try Cast(resources:URL(fileURLWithPath:args[1]))
        try film(cast,args[2],to:URL(fileURLWithPath:args[3]))
    }
}
