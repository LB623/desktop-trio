// In-memory tests. Use a deterministic scene clock and feed points directly
// to the production Stage input methods, never through an event or window.
import Foundation
import Metal
import SpriteKit

private func require(_ ok: Bool,_ why: @autoclosure () -> String, line: UInt = #line) {
    if !ok {
        FileHandle.standardError.write(Data("FAIL PersonalChecks.swift:\(line) \(why())\n".utf8))
        exit(1)
    }
}

private let away=CGPoint(x:-800,y:-800)
private let trio=["dali","aliu","laojiao"]

private final class Rig {
    let stage: Stage
    let id: String
    var pointer=away
    var t=0
    init(_ cast:Cast,_ id:String,left:Bool=false) {
        self.id=id
        let actor=cast.actors.first { $0.characterID==id }!
        stage=Stage(actor:actor,props:cast.props,facingLeft:left,
                    choose:{ id=="aliu" ? $0.upperBound : $0.lowerBound })
        stage.pointer={ [weak self] in self?.pointer ?? away }
    }
    func local(_ x:Double,_ y:Double)->CGPoint {
        CGPoint(x:stage.state.facingLeft ? 2*Placement.pivot-x : x,y:y)
    }
    func click(_ x:Double,_ y:Double) {
        let p=local(x,y)
        require(stage.press(at:p),"\(id) missed \(p) on \(stage.state.index)")
        stage.release(at:p)
    }
    func advance(_ count:Int=1) {
        for _ in 0..<count {
            t+=1
            stage.update(200+Double(t)/60)
            let span=stage.clip.clips[stage.state.motion.rawValue]!
            require((span[0]..<span[0]+span[1]).contains(stage.state.index),"\(id) index")
        }
    }
    var snapshot:String {
        let s=stage.state
        return "\(s.motion.rawValue),\(s.index),\(s.facingLeft),\(s.dragging),\(stage.playbackPaused),\(stage.skin.skinID),\(s.liftPixels),\(stage.feedbackVisible)"
    }
}

private func actions(_ cast:Cast) {
    let points:[(Double,Double,Motion)]=[(42,14,.tapHead),(43,31,.tapHead),(62,30,.tapHead),
          (54,39,.tapHead),(15,74,.tapBody),(67,75,.tapBody),(41,62,.tapBody),
          (43,78,.tapBody),(26,94,.tapBoot),(49,93,.tapFarBoot)]
    for id in trio {
        for left in [false,true] {
            let rig=Rig(cast,id,left:left)
            let stage=rig.stage
            rig.advance()
            require(!stage.hit(rig.local(0,0)) && !stage.hit(rig.local(43,100)),"empty margin or shadow")
            for (x,y,expected) in points {
                rig.click(x,y)
                rig.advance()
                require(stage.state.motion==expected && stage.feedbackVisible,"\(id) tap \(x),\(y) left=\(left)")
                // Same-frame down/up still gets its own pressed glint.
                // An active physical response keeps its clock through a burst.
                for _ in 0..<4 {
                    let previous=stage.state.index
                    rig.click(41,62)
                    rig.advance()
                    require(stage.feedbackVisible && stage.state.motion==expected &&
                            stage.state.index>previous,"\(id) restarted response")
                }
                rig.advance(32)
                require(stage.state.motion == .home && !stage.feedbackVisible && !stage.pressed,"\(id) queued a tap")
            }
            for releaseWhilePaused in [false,true] {
                var placement=Placement()
                let area=CGRect(x:0,y:0,width:1280,height:800)
                let origin=CGPoint(x:400,y:60)
                let point=rig.local(41,66)
                let start=CGPoint(x:origin.x+point.x,y:origin.y+102-point.y)
                placement.press(at:start,origin:origin)
                require(stage.press(at:point),"drag capture")
                require(placement.move(to:CGPoint(x:start.x+2,y:start.y+2),in:area,wide:false,left:left)==nil,"jitter")
                let target=placement.move(to:CGPoint(x:start.x+3,y:start.y),in:area,wide:false,left:left)!
                require(target.x==origin.x+3,"3pt drag")
                stage.drag(by:target.x-origin.x)
                rig.advance(17)
                require(stage.state.dragging && stage.state.motion == .swing,"\(id) pickup")
                stage.drag(by:left ? -13 : 13)
                rig.advance(4)
                stage.pause(true)
                let index=stage.state.index
                if releaseWhilePaused { stage.release(at:point) }
                rig.advance(15)
                require(stage.state.index==index && stage.pressed != releaseWhilePaused,"paused drift")
                stage.pause(false)
                if !releaseWhilePaused { stage.release(at:point) }
                placement.finish(at:target,in:area)
                var landed=false
                for _ in 0..<62 {
                    rig.advance()
                    if stage.state.motion == .land { landed=true }
                    require(!stage.state.motion.rawValue.hasPrefix("tap"),"drag became tap")
                }
                require(landed && stage.state.motion == .home && !stage.state.dragging,"\(id) missing landing")
            }
            print("PASS",id,"left",left,"10 regions x 5 rapid presses, 2pt jitter and 3pt drag, release during/after pause")
        }
    }
}

private func independence(_ cast:Cast,_ out:URL) throws {
    let group=trio.map { Rig(cast,$0) }
    let more=(trio+["xiaoman"]).map { Rig(cast,$0) }
    var overlap=0
    var seen=Set<Motion>()
    var rows="frame,soloAction,runnerAction,bossAction,guestAction,liftPixels,opacity,skin,match\n"
    for tick in 0..<900 {
        autoreleasepool {
            for set in [group,more] {
                let lead=set[0].stage
                switch tick {
                case 90: lead.setBox(true); lead.state.call(true)
                case 218: require(lead.wear("night"),"night outfit")
                case 360: set[0].pointer=CGPoint(x:296,y:81)
                case 373: set[0].pointer=CGPoint(x:296,y:45)
                case 418:
                    require(lead.state.liftPixels==28 && lead.state.grabbed,"full lift")
                    let frame=lead.state.index
                    require(lead.wear("classic") && lead.state.index==frame && lead.state.liftPixels==28,"swap while lifting")
                case 438: lead.setBox(false); set[0].pointer=away
                default: break
                }
            }
            let guest=more[3]
            if tick==112 { guest.stage.pause(true) }
            if tick==212 { guest.stage.pause(false) }
            if tick==360 { guest.stage.face(left:true) }
            if tick==590 { require(guest.stage.wear("night"),"guest change") }
            if tick==650 { guest.click(42,15) }
            for r in group+more { r.advance() }
            for i in trio.indices {
                let a=group[i],b=more[i]
                require(a.snapshot==b.snapshot && a.stage.state.time==b.stage.state.time &&
                        a.stage.boxOpacity==b.stage.boxOpacity && a.stage.state.gaze==b.stage.state.gaze,
                        "guest changed \(a.id) at \(tick)")
            }
            let lead=group[0].stage
            let motions=more.map { $0.stage.state.motion }
            if motions[0] == .approach && motions[1] == .yawn && motions[2] == .watch { overlap+=1 }
            seen.insert(motions[0])
            if lead.state.liftPixels>0 { require(lead.boxOpacity==1,"early hide") }
            rows+="\(tick),"+motions.map(\.rawValue).joined(separator:",")+",\(lead.state.liftPixels),\(lead.boxOpacity),\(lead.skin.skinID),true\n"
        }
    }
    require(overlap>30,"no simultaneous independent acts")
    require(Set<Motion>([.approach,.hold,.lift,.release,.back]).isSubset(of:seen),"crate sequence")
    require(!group[0].stage.wide && group[0].stage.boxOpacity==0 && group[0].stage.skin.skinID=="classic","crate not stored")
    try rows.write(to:out.appendingPathComponent("independent.csv"),atomically:true,encoding:.utf8)
    print("PASS 900 frames with vs without a fourth guest. Simultaneous walk, autonomous yawn and lookout",overlap,
          "frames. Outfit swaps while walking and lifting, safe set-down and hide.")
}

private func film(_ cast:Cast,_ out:URL,_ rate:String) throws {
    let factor=rate=="half" ? 2 : 1
    let group=trio.map { Rig(cast,$0,left:$0=="laojiao") }
    let device=MTLCreateSystemDefaultDevice()!
    let queue=device.makeCommandQueue()!
    let width=Int(2*Placement.panelSize.width),height=204
    let descriptor=MTLTextureDescriptor.texture2DDescriptor(pixelFormat:.bgra8Unorm,width:width,height:348,mipmapped:false)
    descriptor.storageMode = .shared
    descriptor.usage=[.renderTarget,.shaderRead]
    let passes=group.map { _ -> MTLRenderPassDescriptor in
        let pass=MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture=device.makeTexture(descriptor:descriptor)!
        pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .store
        pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,0,0)
        return pass
    }
    let renderers=group.map { rig -> SKRenderer in
        rig.stage.state.slow=factor==2
        let renderer=SKRenderer(device:device)
        renderer.scene=rig.stage
        return renderer
    }
    let rect=CGRect(x:0,y:0,width:width,height:348)
    let crop=MTLRegionMake2D((width-256)/2,144,256,height)
    var raw=Data(count:768*204*4)
    let keys=["motion","index","left","dragging","paused","skin","lift","glint"]
    var csv="frame,seconds,elapsedMS,minInk,edgeInk,"+trio.flatMap { id in keys.map { id+"_"+$0 } }.joined(separator:",")+"\n"
    var seen=Set<Motion>()
    for frame in 0..<(660*factor) {
        try autoreleasepool {
            let cue=frame/factor
            let lead=group[0]
            if frame%factor==0 {
                switch cue {
                case 24: lead.click(43,31)
                case 76: lead.click(41,64)
                case 78,81: lead.click(43,37)
                case 130: lead.click(27,94)
                case 175: require(lead.stage.wear("night"),"movie outfit")
                case 185: require(lead.stage.press(at:lead.local(41,64)),"movie press"); lead.stage.drag(by:3)
                case 212: lead.stage.pause(true)
                case 225: lead.stage.pause(false)
                case 318: lead.stage.release(at:lead.local(41,64))
                case 379: require(lead.stage.wear("classic"),"movie restore")
                case 410: for rig in group { rig.stage.face(left:!rig.stage.state.facingLeft) }
                default: break
                }
                if (232..<318).contains(cue) { lead.stage.drag(by:7.5*sin(Double(cue-232)*0.127)) }
                for (j,rig) in group.enumerated() {
                    switch cue-5*j {
                    case 472: rig.click(43,14)
                    case 519: rig.click(41,63)
                    case 564: rig.click(26,93)
                    case 610: rig.click(48,93)
                    default: break
                    }
                }
            }
            let start=DispatchTime.now().uptimeNanoseconds
            let command=queue.makeCommandBuffer()!
            for i in group.indices {
                renderers[i].update(atTime:200+Double(frame)/60)
                renderers[i].render(withViewport:rect,commandBuffer:command,renderPassDescriptor:passes[i])
                seen.insert(group[i].stage.state.motion)
            }
            command.commit()
            command.waitUntilCompleted()
            if let error=command.error { throw error }
            raw.withUnsafeMutableBytes { (dst:UnsafeMutableRawBufferPointer) in
                for i in group.indices {
                    passes[i].colorAttachments[0].texture!.getBytes(dst.baseAddress!.advanced(by:i*256*4),
                                                bytesPerRow:768*4,from:crop,mipmapLevel:0)
                }
            }
            let elapsed=Double(DispatchTime.now().uptimeNanoseconds-start)/1e6
            var minimum=height*256,edge=0
            raw.withUnsafeBytes { bytes in
                let pixels=bytes.bindMemory(to:UInt8.self)
                for i in group.indices {
                    var ink=0
                    for y in 0..<height {
                        let start=(y*768+i*256)*4+3
                        for x in 0..<256 {
                            let alpha=pixels[start+4*x]
                            if alpha>=128 { ink+=1 }
                            if alpha>0 && (x==0 || x==255 || y==0 || y==height-1) { edge+=1 }
                        }
                    }
                    minimum=min(ink,minimum)
                }
            }
            require(minimum>10000 && edge==0,"blank or clipped frame \(frame) ink \(minimum) edge \(edge)")
            csv+="\(frame),\(Double(frame)/60),\(elapsed),\(minimum),\(edge),"+group.map(\.snapshot).joined(separator:",")+"\n"
            FileHandle.standardOutput.write(raw)
        }
    }
    let required:Set<Motion>=[.pickup,.swing,.land,.turn,.tapHead,.tapBody,.tapBoot,.tapFarBoot,.watch,.yawn]
    require(required.isSubset(of:seen),"missing film gestures \(required.subtracting(seen))")
    try csv.write(to:out.appendingPathComponent(rate+".csv"),atomically:true,encoding:.utf8)
}

@main struct PersonalChecks {
    static func main() throws {
        let args=CommandLine.arguments
        let folder=URL(fileURLWithPath:args[1])
        let out=URL(fileURLWithPath:args[2])
        let cast=try Cast(resources:folder)
        if args.count==4 {
            try film(cast,out,args[3])
        } else {
            let start=DispatchTime.now().uptimeNanoseconds
            try Rehearsal.run(folder)
            try TapTests.run(folder)
            try Paused.run(folder)
            try FacingTests.run(folder)
            actions(cast)
            try independence(cast,out)
            print("PASS offscreen regression in",Double(DispatchTime.now().uptimeNanoseconds-start)/1e9,"seconds")
        }
    }
}
