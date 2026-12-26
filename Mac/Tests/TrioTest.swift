import SpriteKit
import Metal

@main struct TrioTest {
    static let away=CGPoint(x:500,y:-130), here=CGPoint(x:153,y:63)
    static let w=844, h=404
    static func check(_ condition:Bool,_ note:String) {
        if !condition { FileHandle.standardError.write(Data(("FAIL "+note+"\n").utf8)); exit(1) }
    }
    static func scenarios(_ url:URL, _ cast:Cast) throws {
        let t=try Theatre(resources:url,cast:cast)
        var tick=0
        func step(_ n:Int=1) {
            for _ in 0..<n {
                t.update(200+Double(tick)/60); tick+=1
                check(t.clock.height==0 || t.clock.twoHands,"lift without both hands")
                if t.clock.seated { check(t.clock.height>0,"seated on ground") }
            }
        }
        func wait(_ beat:RehearsalClock.Beat) {
            for _ in 0..<1200 {
                if t.clock.beat==beat { return }
                step()
            }
            check(false,"missing \(beat) at \(t.clock.beat)")
        }
        wait(.deal)
        check(t.hit(here)==nil && t.hit(.zero)==nil,"table or margin intercept")
        for (id,x) in [("dali",61),("aliu",153),("laojiao",245)] {
            for y in [16,34] {
                let point=CGPoint(x:x,y:y)
                check(t.press(point)==id && t.feedback,"instant contact on \(id)")
            }
        }
        wait(.caught)
        step(32)
        t.ask(.delivery)
        step(78)
        check(t.clock.beat == .caught && t.clock.count==0,"delivery tore through board")
        wait(.reach)
        check(t.clock.count==1,"premature or duplicate deal count")
        step(78)
        check(!t.clock.twoHands && t.clock.height==0,"delayed right hand")
        wait(.raise)
        step(16)
        check(t.clock.height>0,"lift missing")
        t.detach()
        wait(.free)
        check(t.clock.height==0 && t.clock.deliveries==0,"cancelled lift counted")
        t.ask(.delivery)
        wait(.ride)
        step(56)
        check(t.clock.seated,"passenger missing")
        t.detach()
        step(40)
        check(t.clock.seated && t.clock.beat == .ride,"passenger dropped")
        wait(.lower)
        check(t.clock.height==28 && !t.clock.seated,"must dismount before descent")
        wait(.free)
        check(t.clock.height==0 && t.clock.deliveries==0,"unsafe exit")
        t.ask(.cards); t.point=away
        wait(.deal)
        t.detach()
        check(t.clock.beat == .free,"ordinary drag did not disengage")
        t.ask(.delivery)
        step(45)
        t.ask(.cards)
        wait(.deal)
        check(t.clock.deliveries==0 && t.clock.height==0,"interrupted reach")
        t.point=here
        wait(.work)
        t.point=away
        wait(.resume)
        step(16)
        t.point=here
        wait(.work)
        step(320)
        check(t.clock.count==2 && t.clock.alarms==2,"re-entry counted a second time")
        t.point=away
        wait(.deal)
        t.point=here
        wait(.caught)
        step(26)
        t.detach()
        check(t.clock.beat == .caught,"released midway through the flip")
        wait(.free)
        check(!t.feedback,"stale press after drag")
        t.ask(.cards)
        t.point=away
        wait(.deal)
        t.point=here
        wait(.caught)
        step(6)
        t.detach()
        check(t.clock.beat == .free,"drag delayed before the alarm")
        print("PASS group clicks, transparent background and table, drag, interruption at flip, reach, lift, ride, resume reversal, zero spurious deliveries")
    }

    static func linkedScenarios(_ url:URL,_ cast:Cast) throws {
        let t=try Theatre(resources:url,cast:cast)
        var tick=0
        var time:Double { 300+Double(tick)/60 }
        t.uptime={ time }
        var trips=[Int]()
        t.progress={trips.append($0)}
        func step(_ n:Int=1) {
            for _ in 0..<n { tick+=1; t.update(time) }
        }
        func wait(_ beat:RehearsalClock.Beat,_ i:Int=0) {
            for _ in 0..<1150 {
                if t.clock.beat==beat && t.clock.frame==i { return }
                step()
            }
            check(false,"expected \(beat) \(i) now \(t.clock.beat) \(t.clock.frame)")
        }
        wait(.deal)
        t.input(now:time,keys:4,supply:.battery)
        step(16)
        t.point=here
        t.arrive(.large)
        t.input(now:time,keys:14,supply:.external)
        wait(.caught)
        check(t.events.started == .fan && t.events.pending == .large,"simultaneous cues")
        t.point=away
        wait(.fan,122)
        check(t.clock.count==1 && t.signals.contains("prop_blueprint"),"missing catch before fan")
        t.ask(.free)
        step(45)
        check(t.clock.beat == .fan && t.clock.frame==167,"cut during live fan")
        wait(.free)
        let end=time
        check(abs(t.events.allowedAt-end-180)<0.001 && trips.isEmpty,"cooldown")
        t.preview(.parcel)
        wait(.parcel,65)
        t.night=true
        step()
        check(t.clock.frame==66 && t.signals.contains("prop_parcel"),"parcel restarted on costume")
        wait(.deal)
        t.input(now:end+179.9,keys:21,supply:.battery)
        check(t.events.started==nil,"early cargo")
        tick+=Int(ceil((end+180-time)*60))
        t.input(now:time,keys:22,supply:.battery)
        check(t.events.started == .delivery,"pending cargo")
        wait(.raise,18)
        t.rest(detached:false)
        check(t.events.pending==nil && t.events.started==nil && trips.isEmpty && t.clock.count==1,"interrupted load")
        wait(.deal)
        t.arrive(.large)
        t.input(now:time,keys:nil,supply:.external)
        wait(.lower,37)
        check(trips.isEmpty,"cargo not grounded yet")
        step()
        check(trips==[1],"missing grounded trip")
        wait(.deal)
        for (i,job) in [RehearsalClock.Job.delivery,.evict,.cart].enumerated() {
            check(t.events.nextTrial==job,"wrong trial")
            t.preview(job)
            if i==0 { wait(.ride) }
            if i==1 { wait(.evict,132) }
            if i==2 { wait(.cart,201) }
            wait(.deal)
            check(t.events.previewTrips==i+1 && trips==[1],"trial leaked to real progress")
        }
        check(t.signals.contains("prop_trolley"),"parked cart disappeared")
        t.preview(.hammer)
        wait(.hammer,141)
        t.detach()
        step(40)
        check(t.clock.beat == .hammer && t.clock.frame==181,"drag cut free-falling hat")
        wait(.free)
        t.rest(detached:true)
        check(t.clock.beat == .free,"solo wake forced a show")
        t.ask(.cards)
        wait(.deal)
        t.point=here
        wait(.caught,36)
        t.rest(detached:false)
        check(t.clock.beat == .open && t.clock.count==1,"false alarm on rest")
        wait(.deal)
        t.preview(.cart)
        wait(.cart,195)
        t.rest(detached:false)
        wait(.deal)
        check(t.events.previewTrips==3 && trips==[1],"sleep counted half a cart")
        let restored=try Theatre(resources:url,cast:cast,caught:t.clock.count,completed:t.events.completed)
        check(!restored.events.parked && restored.events.completed==1 &&
              restored.clock.count==1 && restored.events.nextTrial == .delivery,"restored state")
        for i in 1...4 {
            let live=try Theatre(resources:url,cast:cast,completed:i)
            var history=[Int]()
            live.progress={history.append($0)}
            for f in 0...455 {
                if f==45 { live.arrive(.large); live.input(now:time,keys:nil,supply:nil) }
                live.update(Double(f)/60+1000)
                if f==245 { live.detach() }
            }
            check(history.isEmpty && live.events.completed==i,"cancelled cargo advanced real progress")
        }
        for replace in [true,false] {
            let v=try Theatre(resources:url,cast:cast)
            var queued=false
            for f in 0..<650 {
                v.point=(50..<92).contains(f) ? here : away
                if v.clock.beat == .caught && v.clock.frame==30 {
                    v.arrive(.large)
                    v.input(now:900,keys:nil,supply:nil)
                    check(v.events.started == .delivery,"reservation")
                    if replace { v.preview(.fan) } else { v.forgetFolder() }
                    queued=true
                }
                v.update(800+Double(f)/60)
                check(!v.clock.inTransit && v.events.completed==0,"departed after opt-out")
            }
            check(queued && v.events.allowedAt==0 && v.events.pending==(replace ? .large : nil),"lost reservation")
        }
        print("PASS opt-out or manual preview during flip, no false delivery, missing cargo or cooldown")
        print("PASS caught first, power over batch over typing, 179.9/180 s, wardrobe, suspend/resume, landing, three independent trials, parked trolley and safe exits")
    }

    static func hatchChecks(_ url:URL,_ cast:Cast) throws {
        let t=try Theatre(resources:url,cast:cast,caught:2,completed:3)
        var tick=0
        func step(_ count:Int) {
            for _ in 0..<count {
                tick+=1
                t.update(Double(tick)/60)
                check(t.clock.count==2 && t.events.completed==3,"unrelated progress changed")
            }
        }
        let hats=[CGPoint(x:61,y:31),CGPoint(x:153,y:31),CGPoint(x:245,y:31)]
        t.rest(detached:true)
        t.update(0)
        t.interactive=false
        for (index,who) in Theatre.company.enumerated() {
            t.ask(.hatch)
            check(t.hatchParent==who && t.clock.frame==0,"automatic turn")
            check(t.press(hats[(index+1)%hats.count])==nil && t.hatchParent==who,"pass-through changed parent")
            step(396)
            check(t.clock.beat == .open && t.clock.alarms==0,"handoff to open")
            t.detach()
            check(t.clock.beat == .free && t.hit(.zero)==nil && !t.feedback,"no stale touch \(index)")
        }
        t.interactive=true
        for (index,who) in Theatre.company.enumerated() {
            t.ask(.hatch)
            var previous=0
            for f in [0,37,98,150,156] {
                step(f-previous); previous=f
                let other=(index+1)%hats.count
                check(t.clock.choosing && t.press(hats[other])==Theatre.company[other],"first tap \(f)")
                check(t.press(hats[index])==who && t.hatchParent==who,"switch and commit \(f)")
                check(t.press(.zero)==nil && t.hatchParent==who,"blank changes choice")
            }
            step(1)
            check(!t.clock.choosing && t.press(hats[(index+1)%hats.count]) != nil && t.hatchParent==who,"late tap")
            t.point=away
            step(41)
            check(t.clock.frame==198 && t.signals.contains("prop_egg"),"egg landing")
            t.night.toggle()
            step(66)
            check(t.clock.frame==264 && t.signals.contains("prop_chick"),"chick or costume")
            t.ask(.nap)
            step(132)
            check(t.clock.beat == .nap && t.clock.alarms==0 && t.signals.isEmpty,"nap during finale")
            t.detach()
        }
        for frame in [1,37,98,156,198,243,281,313,334,395] {
            t.ask(.hatch)
            step(frame)
            t.detach()
            check(t.clock.beat == .free && !t.feedback && !t.signals.contains("prop_egg") &&
                  !t.signals.contains("prop_chick"),"drag leaves a prop at \(frame)")
        }
        t.ask(.hatch)
        step(282)
        t.rest(detached:false)
        check(t.clock.beat == .open && !t.feedback && t.events.completed==3 && t.clock.count==2,"stale rest")
        print("PASS hatch rotation, pass-through, all hats at 0/37/98/150/156, last tap, blank, cutoff, landing, outfit, nap, 10 drags and rest")
    }

    static func main() throws {
        let args=CommandLine.arguments
        let url=URL(fileURLWithPath:args[1])
        let cast=try Cast(resources:url)
        if args.count==2 { try scenarios(url,cast); try linkedScenarios(url,cast); return }
        if args[2]=="hatchChecks" { try hatchChecks(url,cast); return }
        let mode=args[2], slow=mode.hasSuffix("half")
        let cards=mode.hasPrefix("cards"), errand=mode.hasPrefix("away"), interrupt=mode.hasPrefix("break")
        let scene=mode.replacingOccurrences(of:"half",with:"")
        let hatch=scene.hasPrefix("hatch-")
        let choice=String(scene.dropFirst(6))
        let linked=RehearsalClock.durations[scene] != nil || scene=="delivery" || scene=="gentle"
        let initial=["cart":2,"evict":1,"haul":3,"stow":4][scene] ?? 0
        let t=try Theatre(resources:url,cast:cast,completed:initial)
        var sim=1000.0
        t.uptime={ sim }
        var history=[Int]()
        t.progress={history.append($0)}
        t.slow=slow
        let scale=slow ? 2 : 1
        let length=(hatch ? 528 : linked ? (RehearsalClock.durations[scene] ?? (scene=="gentle" ? 390 : 407))+145 : cards ? 1410 : errand ? 1020 : interrupt ? 1170 : 576)*scale
        let dev=MTLCreateSystemDefaultDevice()!
        let renderer=SKRenderer(device:dev)
        renderer.scene=t
        let q=dev.makeCommandQueue()!
        let desc=MTLTextureDescriptor.texture2DDescriptor(pixelFormat:.bgra8Unorm,width:w,height:h,mipmapped:false)
        desc.storageMode = .shared
        desc.usage=[.renderTarget,.shaderRead]
        let tex=dev.makeTexture(descriptor:desc)!
        let pass=MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture=tex
        pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .store
        pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,0,0)
        let view=CGRect(x:0,y:0,width:w,height:h)
        let box=MTLRegionMake2D(0,0,w,h)
        var data=Data(count:w*h*4)
        var log="frame,seconds,beat,i,dali,aliu,laojiao,height,both,seated,alarms,caught,bonus,deliveries,near,night,hit,props,renderMS,daliX,aliuX,laojiaoX,aliuRise,handLeftX,handLeftY,handRightX,handRightY\n"
        var saves=[Int]()
        t.changed={saves.append($0)}
        var absent=0, contact=0, exited=0
        var count=0
        for frame in 0..<length {
            try autoreleasepool {
                let i=frame/scale
                let start=DispatchTime.now().uptimeNanoseconds
                var pt=away
                var hit=""
                if hatch {
                    if frame==48*scale { t.ask(.hatch) }
                    if frame==i*scale && t.clock.beat == .hatch && t.clock.frame==78 {
                        let index=Theatre.company.firstIndex(of:choice)!
                        hit=t.press(CGPoint(x:61+index*92,y:34)) ?? ""
                        check(hit==choice,"tap \(choice) on actual helmet")
                    }
                } else if linked {
                    sim=1000+Double(i)/60
                    if frame==i*scale {
                        if i==0 { t.input(now:sim,keys:0,supply:.battery) }
                        if scene=="gentle" && i<=120 && i%15==0 {
                            t.input(now:sim,keys:UInt32(i/15),supply:.battery)
                        }
                        if i==48 && scene != "gentle" {
                            if scene=="parcel" { t.arrive(.parcel) }
                            if ["delivery","evict","cart","haul","stow"].contains(scene) { t.arrive(.large) }
                            t.input(now:sim,keys:scene=="hammer" ? 16 : 0,supply:scene=="fan" ? .external : .battery)
                        }
                    }
                } else if cards {
                    if (86..<390).contains(i) || (450..<502).contains(i) || (694..<871).contains(i) || (1051..<1260).contains(i) {
                        pt=here
                    }
                    if (269..<323).contains(i) { pt=CGPoint(x:i%2==0 ? 4 : 6,y:46) }
                    if frame==316*scale { hit=t.press(CGPoint(x:61,y:31)) ?? "" }
                } else if interrupt {
                    if i==63 { pt=here }
                    if frame==94*scale { t.ask(.delivery) }
                    if t.clock.seated && t.clock.frame==55 && t.clock.job == .delivery { t.detach() }
                    if t.clock.beat == .free {
                        exited+=1
                        if exited==1 { t.ask(.delivery) } else { t.ask(.cards) }
                    }
                    if exited==1 && t.clock.beat == .raise && t.clock.frame==21 { t.detach() }
                } else {
                    if frame==48*scale { t.ask(errand ? .errand : .delivery) }
                    if errand {
                        if frame==504*scale {hit=t.press(CGPoint(x:153,y:36)) ?? ""}
                        if frame==614*scale {hit=t.press(CGPoint(x:245,y:32)) ?? ""}
                    } else {
                        if t.clock.beat == .ride && t.clock.frame==71 && !t.night {
                            hit=t.press(CGPoint(x:62,y:47)) ?? ""
                            t.night=true
                        }
                    }
                }
                t.point=pt
                renderer.update(atTime:1000+Double(frame)/60)
                let cb=q.makeCommandBuffer()!
                renderer.render(withViewport:view,commandBuffer:cb,renderPassDescriptor:pass)
                cb.commit()
                cb.waitUntilCompleted()
                if let error=cb.error { throw error }
                let ms=Double(DispatchTime.now().uptimeNanoseconds-start)/1e6
                let c=t.clock
                check(c.height==0 || c.twoHands,"one-sided lift")
                if c.seated { check(c.height>0,"seated on ground") }
                if c.beat == .caught && (49...115).contains(c.frame) {
                    check(t.signals.contains("prop_spade") && t.signals.contains(c.bonus ? "bonus_heart" : "normal_heart"),"lost exposed pair")
                }
                if c.beat == .work && c.bonus { check(t.signals.contains("bonus_heart"),"third heart") }
                if c.beat == .errand && t.trace["dali"]==nil { absent+=1 }
                if hit != "" { contact+=1; check(t.feedback,"missed first frame") }
                if c.beat == .ride {count+=1}
                if c.beat == .hatch {
                    count+=1
                    if c.frame>78 { check(t.hatchParent==choice,"choice lost") }
                    check(!t.canReact && c.alarms==0 && c.count==0,"interrupted by another cue")
                }
                let names=Theatre.company.map{t.trace[$0] ?? "-"}.joined(separator:",")
                let props=t.signals.sorted().joined(separator:"|")
                let px=Theatre.company.map { id in
                    t.trace[id]==nil ? "-" : String(format:"%.2f",t.footOrigin(id).x+40)
                }.joined(separator:",")
                let sockets=c.twoHands ? "97.5,\(82.6-Double(c.height)/2),208.5,\(82.6-Double(c.height)/2)" : "-,-,-,-"
                log+="\(frame),\(Double(frame)/60),\(c.beat.rawValue),\(c.frame),\(names),\(c.height),\(c.twoHands),\(c.seated),\(c.alarms),\(c.count),\(c.bonus),\(c.deliveries),\(pt != away),\(t.night),\(hit),\(props),\(ms),\(px),\(t.footOrigin("aliu").y),\(sockets)\n"
                data.withUnsafeMutableBytes {tex.getBytes($0.baseAddress!,bytesPerRow:w*4,from:box,mipmapLevel:0)}
                let visible=data.withUnsafeBytes { raw -> Bool in
                    let buf=raw.bindMemory(to:UInt32.self)
                    for x in 0..<w { if buf[x] != 0 || buf[(h-1)*w+x] != 0 { return false } }
                    for y in 0..<h { if buf[y*w] != 0 || buf[y*w+w-1] != 0 { return false } }
                    return stride(from:0,to:buf.count,by:83).contains(where:{buf[$0] != 0})
                }
                check(visible,"blank or clipped at \(mode) frame \(frame), \(c.beat) \(c.frame)")
                try FileHandle.standardOutput.write(contentsOf:data)
            }
        }
        try log.write(toFile:args[3],atomically:true,encoding:.utf8)
        if hatch {
            check(t.clock.beat == .deal && count==396*scale && contact==1 && saves.isEmpty,"hatch completion")
        } else if linked {
            let cargo=["delivery","cart","evict","haul","stow"].contains(scene)
            check(history==(cargo ? [initial+1] : []),"cargo history \(history)")
            check(t.clock.beat == .deal && t.events.started==nil && t.events.allowedAt>1000,"finish \(scene) \(t.clock.beat)")
        } else if cards { check(saves==[1,2,3] && t.clock.alarms==3 && contact==1,"capture \(saves), hit \(contact)") }
        else if errand { check(absent>=480*scale && contact==2,"absent \(absent), hit \(contact)") }
        else if interrupt { check(exited==2 && t.clock.deliveries==0 && saves==[1],"exit \(exited) \(saves)") }
        else { check(t.clock.deliveries==1 && count==169*scale && contact==1,"delivery \(count), hit \(contact)") }
    }
}
