import CryptoKit
import Metal
import SpriteKit

// Replay the same gestures in a previous build and with effects off and on.
// 'enabled' changes only the drawing, never the stage clock or input schedule.
@main private enum SparkFilm {
    static func main() throws {
        let root=URL(fileURLWithPath:CommandLine.arguments[1])
        let out=URL(fileURLWithPath:CommandLine.arguments[2])
        let mode=CommandLine.arguments[3]
        let cast=try Cast(resources:root)
        #if SPARKS
        if mode=="check" { sparkChecks(cast);return }
        #endif
        let device=MTLCreateSystemDefaultDevice()!,queue=device.makeCommandQueue()!
        let film=mode != "previous" && mode != "timing"
        let active=mode=="on" || mode=="timing"
        let screen=[("caps",258),("drop",251),("night",321),("rescue",290),
                    ("edge",241),("rim",179),("single",255)]
        var csv="i,take,n,ms,digest,wire,hits,poses,origins,fx\n"
        var seq:UInt32=0
        let display=PocketScene(cast)
        func now()->Double { Double(DispatchTime.now().uptimeNanoseconds)/1e6 }
        for (take,count) in screen {
            let stages=cast.actors.enumerated().compactMap { i,actor ->Stage? in
                if take=="single" && actor.characterID != "xiaoman" { return nil }
                let night=["night","rescue","single"].contains(take) || (take=="rim" && i%2==1)
                let left=["rescue","edge","rim"].contains(take) ? i<2:i>=2
                let s=Stage(actor:actor,props:cast.props,skinID:night ? "night":"classic",
                            facingLeft:left,choose:{$0.upperBound})
                s.state.slow=take=="night" || take=="single"
                #if SPARKS
                s.sparks.enabled=active
                #endif
                return s
            }
            let views=stages.map { Surface($0,device) }
            let start=stages.indices.map { stages.count==1 ? 560:80+$0*320 }
            var xs=start,ys=stages.map { _ in 28 }
            var fingers=stages.map { _ in CGPoint.zero }
            let size=views[0].texture
            var raw=Data(count:size.width*size.height*4)
            for n in 0..<count {
                try autoreleasepool {
                    let begin=now()
                    for (i,s) in stages.enumerated() {
                        func local(_ x:Int,_ y:Int)->CGPoint {
                            let column=s.state.facingLeft ? 159-x:x
                            return CGPoint(x:Double(column)/2+0.25,y:Double(y)/2+0.25)
                        }
                        func press(_ p:CGPoint) {
                            require(s.press(at:p),"press \(take) \(n) \(i) \(p) \(s.state.motion)")
                            fingers[i]=p
                        }
                        func tap(_ at:Int,_ x:Int=80,_ y:Int=27) {
                            if n==at { press(local(x,y)) }
                            if n==at+2 { s.release(at:fingers[i]) }
                        }
                        func pull(_ at:Int,_ length:Int,_ dx:Int,_ dy:Int) {
                            if n==at {
                                let p=(0..<80).compactMap { step ->CGPoint? in
                                    let v=local(76,90+step)
                                    return s.hit(v) ? v:nil
                                }.first!
                                press(p)
                            }
                            if n>at && n<=at+length {
                                let u=Double(n-at)/Double(length)
                                let r=u*u*(3-2*u)
                                let x=start[i]+Int((Double(dx)*r).rounded())
                                s.drag(by:CGFloat(x-xs[i])/2)
                                xs[i]=x
                                ys[i]=28+Int((Double(dy)*sin(.pi*u)).rounded())
                                if n==at+length { s.release(at:fingers[i]) }
                            }
                        }
                        switch take {
                        case "caps":
                            // Tap before Xiaoman starts adjusting her own hat.
                            tap(20+40*i)
                            tap(218,92,23)
                        case "drop":
                            pull(21+42*i,i==0 ? 4:41,i%2==0 ? 62:-68,i==0 ? 12:102)
                        case "night":
                            tap(18+21*i)
                            pull(145+9*i,60,i%2==0 ? -56:53,94)
                        case "rescue":
                            if n==10+i*6 { s.perform() }
                            pull(88+21*i,68,i%2==0 ? 56:-57,115)
                        case "edge":
                            if i==0 || i==3 {
                                let direction=i==0 ? 1:-1
                                // Placement.playArea keeps a 24 pt transparent margin.
                                pull(17,52,-direction*32,112)
                                if n==69 {
                                    s.makeRoom(from:CGPoint(x:Double(xs[i])/2,y:14),
                                               to:CGPoint(x:Double(start[i])/2,y:14))
                                }
                                if let p=s.adjustedOrigin { xs[i]=Int(2*p.x) }
                            } else if n==19 {
                                require(s.react(Act(i==1 ? .coffee:.type,true)),"background")
                            }
                        case "rim":
                            // A low rear brim, centre, outer tip, then a face or fringe.
                            tap(19,30,72)
                            tap(58,85,20)
                            tap(97,143,44)
                            if n==136 && i==3 {
                                let eye=s.clip.eyes[s.state.index]
                                press(local(Int(eye[0])+45,Int(eye[1])-33))
                            } else if i != 3 { tap(136,83,70) }
                            if n==138 && i==3 { s.release(at:fingers[i]) }
                        default:
                            tap(16)
                            pull(94,70,102,140)
                        }
                    }
                    for v in views { v.renderer.update(atTime:100+Double(n)/60) }
                    let cmd=queue.makeCommandBuffer()!
                    for v in views { v.draw(cmd) }
                    cmd.commit()
                    cmd.waitUntilCompleted()
                    require(cmd.status == .completed,"renderer")
                    var frame=Data(count:w*h*4)
                    frame.withUnsafeMutableBytes { dst in
                        raw.withUnsafeMutableBytes { src in
                            for (i,v) in views.enumerated() {
                                v.read(src.baseAddress!)
                                let ink=v.place(src.baseAddress!,dst.baseAddress!,
                                                x:xs[i]-2*Int(Placement.extensionWidth),y:ys[i])
                                require(ink>0,"empty actor")
                            }
                        }
                    }
                    let elapsed=now()-begin
                    let pose=display.snapshot(table:nil,solos:stages)
                    let packet=Pocket.packet(pose,challenge:65,session:2,sequence:seq+1,tick:seq+1)
                    var probes=Data()
                    for s in stages {
                        for y in stride(from:-54,through:204,by:6) {
                            for x in stride(from:0,through:160,by:4) {
                                let p=CGPoint(x:Double(x)/2+0.25,y:Double(y)/2+0.25)
                                probes.append(s.hit(p) ? 1:0)
                            }
                        }
                    }
                    let poses=stages.map { s in
                        let frame=s.state.index-s.state.clips[s.state.motion.rawValue]![0]
                        return "\(s.state.motion.rawValue).\(frame).\(s.toy.sample).\(s.state.facingLeft ? 1:0)"
                    }.joined(separator:"|")
                    let origins=zip(xs,ys).map { "\($0).\($1)" }.joined(separator:"|")
                    #if SPARKS
                    let effects=stages.map { $0.sparks.isHidden ? "0":"1" }.joined()
                    #else
                    let effects=String(repeating:"0",count:stages.count)
                    #endif
                    func hash(_ data:Data)->String { Data(SHA256.hash(data:data)).base64EncodedString() }
                    csv+="\(seq),\(take),\(n),\(elapsed),\(hash(frame)),\(hash(Data(packet))),\(hash(probes)),\(poses),\(origins),\(effects)\n"
                    if film { try FileHandle.standardOutput.write(contentsOf:frame) }
                    seq+=1
                }
            }
            fputs("PASS \(take) \(count)\n",stderr)
        }
        try csv.write(to:out.appendingPathComponent(mode+".csv"),atomically:true,encoding:.utf8)
    }
}
