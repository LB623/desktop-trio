// Offscreen only. Inputs are sent directly to Theatre in stage coordinates.
import SpriteKit
import Metal

@main struct GroupNap {
    static let width=844, height=404
    static let away=CGPoint(x:500,y:-130)
    static let centers=["dali":61,"aliu":153,"laojiao":245]

    static func check(_ value:Bool,_ note:@autoclosure ()->String,line:UInt = #line) {
        if !value {
            FileHandle.standardError.write(Data("FAIL GroupNap.swift:\(line) \(note())\n".utf8))
            exit(1)
        }
    }
    static func body(_ t:Theatre,_ id:String)->CGPoint {
        // Search the actual body masks near the face, never hardcode a
        // clickable rectangle or substitute a menu action for the wake-up.
        for y in 28...77 {
            let p=CGPoint(x:centers[id]!,y:y)
            if t.hit(p)==id && t.cloud(at:p)==nil { return p }
        }
        fatalError("no body contact at \(t.clock.beat):\(t.clock.frame) \(id)")
    }
    static func cloudPoint(_ cloud:DreamBubble)->CGPoint {
        CGPoint(x:cloud.position.x/2,y:102-cloud.position.y/2)
    }
    static func transfer(_ a:DreamBubble,_ b:DreamBubble)->DreamFlight {
        // Theatre uses 2x pixel coordinates. The route expects points.
        let source=CGPoint(x:a.position.x/2,y:a.position.y/2)
        let target=CGPoint(x:b.position.x/2,y:b.position.y/2)
        return DreamFlight(source:a,target:b,from:source,to:target,ceiling:Theatre.points.height)
    }
    static func checkScene(_ t:Theatre) {
        var tick=0
        var now:Double { 500+Double(tick)/60 }
        t.uptime={ now }
        func advance(_ n:Int=1) {
            for _ in 0..<n { tick+=1; t.update(now) }
        }
        func wait(_ beat:RehearsalClock.Beat,_ i:Int=0) {
            for _ in 0..<900 {
                if t.clock.beat==beat && t.clock.frame==i { return }
                advance()
            }
            check(false,"expected \(beat):\(i), got \(t.clock.beat):\(t.clock.frame)")
        }
        func reset() {
            t.rest(detached:false)
            t.point=away
            t.update(now)
            check(t.clock.beat == .open && t.dreams.allSatisfy(\.isHidden),"stale state after rest")
        }
        func nap(_ i:Int) {
            reset()
            t.ask(.nap)
            wait(.nap,i)
        }
        reset()
        wait(.deal)
        advance(3599)
        check(t.clock.job == .cards && t.clock.beat == .deal,"early auto sleep")
        advance()
        check(t.clock.job == .nap && t.clock.beat == .fold,"missed quiet threshold")
        wait(.nap)
        var nodded=[String:Int](), cloudOnset=[String:Int]()
        for i in 0...282 {
            check(t.clock.frame==i && t.clock.beat == .nap,"unexpected wake at \(i)")
            for cloud in t.dreams {
                let id=cloud.owner
                if t.trace[id] != "nap:0" && nodded[id]==nil { nodded[id]=i }
                if !cloud.isHidden && cloudOnset[id]==nil { cloudOnset[id]=i }
            }
            t.point=CGPoint(x:i%306,y:31)
            advance()
        }
        check(nodded.count==3 && nodded["dali"]! - nodded["aliu"]! == 37 &&
              nodded["laojiao"]! - nodded["aliu"]! == 78,"nod offsets \(nodded)")
        check(cloudOnset==["aliu":136,"dali":173,"laojiao":214],"cloud offsets \(cloudOnset)")
        print("PASS 3599+1 quiet deal ticks, fold, staggered nod \(nodded), dreams \(cloudOnset)")

        // A half-hour of virtual time. Only the clock is needed for this
        // long run. The checked transitions below use full scene assets.
        var clock=t.clock
        let first=clock.frame
        for i in 0..<108000 {
            clock.sense(CGPoint(x:i%306,y:i%90))
            clock.advance()
            check(clock.beat == .nap && clock.frame==first+i+1,"long nap replay at \(i)")
        }
        tick+=108000
        t.update(now)
        check(t.clock.frame==first+1 && t.clock.beat == .nap,"resume catch-up")
        check(t.dreams.allSatisfy(\.available),"not all dreams selectable")
        for cloud in t.dreams {
            let p=cloudPoint(cloud)
            check(t.cloud(at:p) === cloud && t.hit(p)==nil && t.press(p)==nil,"cloud routed to body")
            check(t.cloud(at:CGPoint(x:p.x-42,y:p.y-24))==nil,"cloud transparent margin")
        }
        let a=t.dreams[0], b=t.dreams[1]
        let flight=transfer(a,b)
        for _ in 0..<flight.duration { advance();flight.advance(1) }
        check(flight.delivered && a.theme==b.owner && b.theme==a.owner,"cloud exchange failed")
        check(t.clock.job == .nap && !t.feedback && !a.available,"exchange woke actor")
        advance(25)
        check(a.available,"cloud stayed locked")
        t.interactive=false
        check(t.cloud(at:cloudPoint(a))==nil && t.press(CGPoint(x:61,y:42))==nil,"click-through blocked")
        t.interactive=true
        print("PASS 108000 nap ticks, no replay after time gap, separate dream and body masks, exchange, click-through")
        for (i,id) in [(4,"aliu"),(64,"dali"),(175,"laojiao"),(318,"aliu")] {
            nap(i)
            let p=body(t,id)
            check(t.press(p)==id && t.feedback && t.clock.job == .cards,"missed wake \(id)")
            t.point=away
            advance()
            check(t.clock.beat == .rise && t.dreams.allSatisfy(\.isHidden),"cloud not cleared on rise")
            advance(33)
            check(t.clock.beat == .rise && t.trace.values.allSatisfy{$0=="nap:0"},"not upright")
            advance()
            check(t.clock.beat == .open && !t.feedback,"missed table reopen")
            wait(.deal)
        }
        // Both the hidden table and the visible card hand can be put to bed.
        reset()
        t.point=CGPoint(x:153,y:63)
        wait(.work)
        t.ask(.nap)
        wait(.close)
        wait(.nap)
        t.point=away
        advance(242)
        check(t.clock.beat == .nap,"hover woke a worker")
        print("PASS menu from open and work, press each actor early or asleep, 34 rising frames, table restored")
        for job in [RehearsalClock.Job.hammer,.fan,.parcel] {
            nap(282)
            t.input(now:now,keys:0,supply:.battery)
            advance(10)
            if job == .parcel { t.arrive(.parcel) }
            t.input(now:now,keys:job == .hammer ? 12 : 0,supply:job == .fan ? .external : .battery)
            check(t.events.started==job && t.clock.job==job,"\(job) didn't request wake")
            wait(.rise)
            check(t.dreams.allSatisfy(\.isHidden),"unclosed cloud")
            wait(RehearsalClock.Beat(rawValue:job.rawValue)!)
            wait(.deal)
            check(t.events.started==nil && t.events.pending==nil,"unfinished event")
            tick+=60*181
        }
        print("PASS simulated key count, power change and cargo each wake before performing")
        nap(287)
        let interrupted=transfer(t.dreams[0],t.dreams[2])
        interrupted.advance(8)
        t.ask(.cards)
        wait(.rise)
        interrupted.advance(1)
        check(interrupted.finished && !interrupted.delivered,"wake left a live dream path")
        wait(.deal,45)
        t.ask(.nap)
        advance(3)
        check(t.clock.beat == .deal,"tore through a thrown card")
        wait(.nap)
        t.ask(.delivery)
        wait(.ride,63)
        t.ask(.nap)
        wait(.lower)
        check(!t.clock.seated && t.clock.twoHands,"premature dismount")
        wait(.nap)
        check(t.clock.deliveries==0 && t.clock.height==0,"interrupted cargo counted")
        print("PASS cancelled dream exchange and safe menu sleep during dealing and lift")
        var separated=0
        t.finished={ separated+=1 }
        nap(266)
        t.ask(.free)
        wait(.rise)
        wait(.free)
        check(separated==1 && t.dreams.allSatisfy(\.isHidden),"menu free hand-off")
        t.ask(.nap)
        check(t.clock.beat == .nap,"menu nap from free")
        advance(277)
        t.detach()
        check(separated==2 && t.clock.beat == .free && t.dreams.allSatisfy(\.isHidden),"direct detach")
        for age in [1,79,145,182,282] {
            nap(age)
            t.arrive(.large)
            t.rest(detached:false)
            check(t.events.pending==nil && t.events.started==nil && t.dreams.allSatisfy(\.isHidden),"stale event or cloud on rest")
            advance(60)
            check(t.clock.beat == .deal && t.clock.job == .cards,"replay after rest")
        }
        nap(260)
        t.ask(.cards)
        wait(.rise,12)
        t.rest(detached:true)
        check(t.clock.beat == .free && !t.feedback && t.dreams.allSatisfy(\.isHidden),"detached during rise")
        print("PASS free via menu or drag, rest on descent, in light and deep sleep and during rise")
    }

    static func film(_ t:Theatre,_ scale:Int,_ csv:String) throws {
        let device=MTLCreateSystemDefaultDevice()!
        let renderer=SKRenderer(device:device)
        let queue=device.makeCommandQueue()!
        let desc=MTLTextureDescriptor.texture2DDescriptor(pixelFormat:.bgra8Unorm,width:width,height:height,mipmapped:false)
        desc.storageMode = .shared
        desc.usage=[.renderTarget,.shaderRead]
        let texture=device.makeTexture(descriptor:desc)!
        let pass=MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture=texture
        pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .store
        pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,0,0)
        let viewport=CGRect(x:0,y:0,width:width,height:height)
        let region=MTLRegionMake2D(0,0,width,height)
        var pixels=Data(count:width*height*4)
        var log="frame,beat,i,dali,aliu,laojiao,clouds,hit,ms\n"
        t.slow=scale==2
        t.ask(.nap)
        let spark=SKSpriteNode()
        spark.anchorPoint=CGPoint(x:0.69,y:0.5)
        spark.zPosition=46
        spark.isHidden=true
        t.addChild(spark)
        var path:DreamFlight?
        renderer.scene=t
        for frame in 0..<(546*scale) {
            try autoreleasepool {
                let start=DispatchTime.now().uptimeNanoseconds
                var hit=""
                if frame==343*scale {
                    let a=t.dreams[1]
                    let p=cloudPoint(a)
                    check(t.cloud(at:p) === a && t.hit(p)==nil,"film cloud contact")
                    path=transfer(a,t.dreams[2])
                    hit="dream"
                }
                if let path,!path.finished {
                    if frame>343*scale { path.advance(1/Double(scale)) }
                    spark.isHidden=path.finished
                    if !path.finished {
                        spark.texture=path.texture
                        spark.size=path.texture.size()
                        spark.xScale=path.right ? 1 : -1
                        spark.position=CGPoint(x:path.point.x*2,y:path.point.y*2)
                        spark.alpha=path.opacity
                    }
                }
                if frame==412*scale {
                    check(path?.delivered==true && t.dreams[2].theme=="aliu" && t.clock.beat == .nap,"delivery woke a worker")
                    let p=body(t,"aliu")
                    check(t.press(p)=="aliu" && t.feedback,"film body contact")
                    hit="aliu"
                }
                if frame==415*scale { t.point=away }
                renderer.update(atTime:1000+Double(frame)/60)
                let cb=queue.makeCommandBuffer()!
                renderer.render(withViewport:viewport,commandBuffer:cb,renderPassDescriptor:pass)
                cb.commit()
                cb.waitUntilCompleted()
                if let error=cb.error { throw error }
                let ms=Double(DispatchTime.now().uptimeNanoseconds-start)/1e6
                let poses=Theatre.company.map { t.trace[$0] ?? "-" }.joined(separator:",")
                let clouds=t.dreams.map { $0.isHidden ? "-" : $0.theme }.joined(separator:"|")
                log+="\(frame),\(t.clock.beat.rawValue),\(t.clock.frame),\(poses),\(clouds),\(hit),\(ms)\n"
                pixels.withUnsafeMutableBytes { texture.getBytes($0.baseAddress!,bytesPerRow:width*4,from:region,mipmapLevel:0) }
                let valid=pixels.withUnsafeBytes { raw -> Bool in
                    let buf=raw.bindMemory(to:UInt32.self)
                    for x in 0..<width where buf[x] != 0 || buf[(height-1)*width+x] != 0 { return false }
                    for y in 0..<height where buf[y*width] != 0 || buf[(y+1)*width-1] != 0 { return false }
                    return stride(from:0,to:buf.count,by:83).contains { buf[$0] != 0 }
                }
                check(valid,"blank or clipped film frame \(frame)")
                try FileHandle.standardOutput.write(contentsOf:pixels)
            }
        }
        check(t.clock.beat == .deal && t.dreams.allSatisfy(\.isHidden),"film didn't return to cards")
        try log.write(toFile:csv,atomically:true,encoding:.utf8)
    }

    static func main() throws {
        let args=CommandLine.arguments
        let url=URL(fileURLWithPath:args[1])
        let cast=try Cast(resources:url)
        let stage=try Theatre(resources:url,cast:cast)
        if args.count==2 { checkScene(stage) }
        else { try film(stage,Int(args[2])!,args[3]) }
    }
}
