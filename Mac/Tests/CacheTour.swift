import CryptoKit
import Metal
import SpriteKit

private func now()->Double { Double(DispatchTime.now().uptimeNanoseconds)/1e6 }

private struct Memory {
    let footprint,resident,peak:UInt64
    init() {
        var vm=task_vm_info_data_t(), usage=rusage()
        var n=mach_msg_type_number_t(MemoryLayout.size(ofValue:vm)/MemoryLayout<natural_t>.size)
        let result=withUnsafeMutablePointer(to:&vm) { ptr in
            ptr.withMemoryRebound(to:integer_t.self,capacity:Int(n)) {
                task_info(mach_task_self_,task_flavor_t(TASK_VM_INFO),$0,&n)
            }
        }
        require(result==KERN_SUCCESS && getrusage(RUSAGE_SELF,&usage)==0,"process metrics")
        footprint=vm.phys_footprint
        resident=vm.resident_size
        peak=UInt64(usage.ru_maxrss)
    }
    func check(_ label:String) {
        if footprint>=920*1048576 || resident>=960*1048576 {
            fflush(stdout)
            FileHandle.standardError.write(Data("LIMIT \(label) footprint=\(footprint) resident=\(resident)\n".utf8))
            exit(73)
        }
    }
}

// Keep the actual native canvas sizes. Hash every BGRA byte independently
// of the panel arrangement. The transparent wings of Stage are significant.
private final class View {
#if TRIO_WINDOW_PLANES
    // Preserve an old renderer for every actor in this comparison driver,
    // including the first original frame after a 2× layer becomes ineligible.
    private var work:WorkPlane?
    private var guest:FriendPlane?
    private var image:CGImage?
    private(set) var cpu=0,legacy=0,switches=0
    private var last:Bool?

    @MainActor func output(_ cmd:MTLCommandBuffer) {
        image=nil
        let scene=surface.renderer.scene!
        if let pet=scene as? FriendStage,pet.canvas != nil {
            if guest==nil { guest=FriendPlane() }
            require(guest!.present(pet.canvas),"window frame")
            image=(guest!.layer.contents as! CGImage)
        } else if scene is Stage || scene is Theatre {
            if work==nil { work=WorkPlane() }
            if work!.present(scene,scale:2) { image=(work!.layer.contents as! CGImage) }
            else { work!.clear() }
        }
        if let last,last != (image != nil) { switches+=1 }
        last=image != nil
        if image==nil { surface.draw(cmd);legacy+=1 }
        else { cpu+=1 }
    }
    func read() {
        if let image { bytes=image.dataProvider!.data! as Data }
        else { bytes.withUnsafeMutableBytes { surface.read($0.baseAddress!) } }
    }
#endif
    let surface:Surface
    let hit:((CGPoint)->UInt8)?
    let dx:CGFloat
    var bytes:Data
    init(_ scene:SKScene,_ device:MTLDevice) {
        surface=Surface(scene,device)
        bytes=Data(count:surface.texture.width*surface.texture.height*4)
        if let worker=scene as? Stage {
            dx=Placement.extensionWidth
            hit={ worker.dream.hit($0) ? 2 : worker.hit($0) ? 1:0 }
        } else if let table=scene as? Theatre {
            dx=Theatre.wing
            hit={ point in
                if let owner=table.cloud(at:point)?.owner { return UInt8(5+(Theatre.company.firstIndex(of:owner) ?? 3)) }
                guard let owner=table.hit(point) else { return 0 }
                return UInt8(1+(Theatre.company.firstIndex(of:owner) ?? 3))
            }
        } else if let guest=scene as? FriendStage {
            dx=0
            hit={ guest.hit($0) ? 1:0 }
        } else {
            dx=0
            hit=nil
        }
    }
#if !TRIO_WINDOW_PLANES
    func read() { bytes.withUnsafeMutableBytes { surface.read($0.baseAddress!) } }
#endif

    // Hit coordinates start at the top of the 102 pt stage. Probe both sides
    // of each visible silhouette and a regular grid on every frame. Repeat at
    // native 2x resolution on the first frame, each two seconds and on cues.
    func contacts(_ full:Bool)->Data {
        guard let hit else { return Data() }
        let width=surface.texture.width,height=surface.texture.height
        let step=full ? 1:16
        var mask=Data()
        mask.reserveCapacity((height/step+1)*(width/step+8))
        func test(_ x:Int,_ y:Int) {
            mask.append(hit(CGPoint(x:(CGFloat(x)+0.5)/2-dx,y:(CGFloat(y-height+204)+0.5)/2)))
        }
        bytes.withUnsafeBytes { raw in
            let pixels=raw.bindMemory(to:UInt32.self)
            for y in stride(from:0,to:height,by:step) {
                for x in stride(from:0,to:width,by:step) { test(x,y) }
                if full { continue }
                let row=y*width
                var left=0,right=width-1
                while left<width && pixels[row+left]>>24<16 { left+=1 }
                while right>left && pixels[row+right]>>24<16 { right-=1 }
                if left<width {
                    for x in [left-1,left,left+1,right-1,right,right+1] { test(x,y) }
                }
            }
        }
        return mask
    }
}

private enum Group { case single, table, solo, visit }

@MainActor private final class Tour {
    let cast:Cast
    let table:Theatre, visits:Visits
    let stages:[Stage], guests:[FriendStage], actors:[VisitActor]
    let queue:MTLCommandQueue
    let workers:[View], friends:[View], ensemble:View, flight:View
    let projection:PocketScene
    let screen=CGRect(x:0,y:0,width:640,height:276)
    let child:Stage
    var tick=0, lap=0, event="-"

    init(_ root:URL) async throws {
        let company=try Cast(resources:root)
#if TRIO_WINDOW_PLANES
        precondition(SceneCanvas.prepare(resources:root))
#endif
        cast=company
        Memory().check("cast")
        let room=try Theatre(resources:root,cast:company), route=try Visits(resources:root)
        route.automatic=false
        table=room
        visits=route
        projection=PocketScene(company)
        Memory().check("table")
        await SKTexture.preload(company.pages)
        let device=MTLCreateSystemDefaultDevice()!
        queue=device.makeCommandQueue()!
        let people=company.actors.map { actor in
            Stage(actor:actor,props:company.props,facingLeft:["laojiao","xiaoman"].contains(actor.characterID),
                  choose:{$0.upperBound})
        }
        require(people.map{$0.actor.characterID}==Theatre.company+["xiaoman"],"tour cast")
        stages=people
        child=people.last!
        let origins=[38,197,355,512]
        actors=zip(people,origins).map { VisitActor(stage:$0.0,origin:CGPoint(x:$0.1,y:14)) }
        let pets=try FriendBook.load(root).filter { ["bunny","seal"].contains($0.id) }.map { FriendStage($0,left:$0.id=="seal") }
        require(pets.count==2,"tour guests")
        guests=pets
#if TRIO_WINDOW_PLANES
        let shadows=FriendShadows(resources:root)
        for p in pets { require(p.chooseCanvas(shadows,scale:2),"missing 2× projection") }
#endif
        workers=people.map { View($0,device) }
        friends=pets.map { View($0,device) }
        ensemble=View(room,device)
        flight=View(route.air,device)
        for s in people {
            // Local scene input only. Keep a neutral gaze below the face and
            // outside the hat and crate so random idle shows cannot take over.
            s.pointer={ [weak self] in CGPoint(x:40+8*sin(Double(self?.tick ?? 0)/75),y:78) }
            s.joinVisit={ route.join($0) }
        }
        for p in pets { p.ambient=false }
        Memory().check("surfaces")
    }

    func wear(_ s:Stage,_ name:String) {
        let sample=s.toy.sample
        require(s.wear(name) && sample==s.toy.sample,"wardrobe")
        event="wear-\(s.actor.characterID)"
    }

    // Both passes run after the timed scene update and before the same draw.
    // Older players and --serial-wardrobe keep the original one-at-a-time path.
    func changeAll(_ look:(Int,Stage)->String) {
#if TRIO_BATCH_WEAR
        for (i,s) in stages.enumerated() { s.prepareWear(look(i,s)) }
#endif
        for (i,s) in stages.enumerated() { wear(s,look(i,s)) }
    }

    func scene(_ name:String,_ group:Group,_ count:Int,
               _ cue:(Int)->Void={ _ in },until done:()->Bool={ false }) {
        let views:[View]
        switch group {
        case .single: views=[workers.last!]
        case .table: views=[ensemble,workers.last!]+friends
        case .solo: views=workers+friends
        case .visit: views=workers+friends+[flight]
        }
        let solos=group == .solo || group == .visit ? stages:[child]
        let pets=group == .single ? []:guests
        let room=group == .table ? table:nil
        let flight=group == .visit ? visits:nil
        for n in 0..<count {
            autoreleasepool {
                event="-"
                let start=now(),time=100+Double(tick)/60
                for view in views { view.surface.renderer.update(atTime:time) }
                cue(n)
                let cmd=queue.makeCommandBuffer()!
#if TRIO_WINDOW_PLANES
                for view in views { view.output(cmd) }
                CATransaction.flush()
#else
                for view in views { view.surface.draw(cmd) }
#endif
                cmd.commit()
                cmd.waitUntilCompleted()
                require(cmd.status == .completed,"Metal")
                let drawn=now()
                for view in views { view.read() }
                let read=now()
                let show=projection.snapshot(table:room,solos:solos,visits:flight,friends:pets)
                require(!show.hidden && !show.actors.isEmpty,"empty show")
                if let x=show.actors.first(where:{$0.role == .xiaoman}) {
                    require(x.paused==child.playbackPaused && x.night==(child.skin.skinID=="night"),"clock or wardrobe")
                    if child.playbackPaused {
                        require(x.move == .nap && x.frame>=35 && x.duration==0,"paused sleep depth")
                    }
                } else { require(false,"missing xiaoman") }
                if name=="nap" && n>=204 {
                    require(show.actors.count==6 && show.actors.allSatisfy{$0.move == .nap},"six asleep")
                }
                let wire=Pocket.packet(show,challenge:701,session:23,sequence:UInt32(tick+1),tick:UInt32(tick))
                var image=SHA256(),hit=SHA256()
                let full=n%120==0 || event != "-"
                for view in views {
                    image.update(data:view.bytes)
                    hit.update(data:view.contacts(full))
                }
                let pixels=Data(image.finalize()).base64EncodedString()
                let clicks=Data(hit.finalize()).base64EncodedString()
                let msg=Data(SHA256.hash(data:Data(wire))).base64EncodedString()
                let vm=Memory()
                print("\(lap),\(name),\(n),\(tick),\(event),\(drawn-start),\(read-start),\(vm.footprint),\(vm.resident),\(vm.peak),\(pixels),\(clicks),\(msg)")
                vm.check("\(lap)/\(name)/\(n)")
            }
            tick+=1
            if done() { break }
        }
        fflush(stdout)
    }

    func tour(_ pass:Int) {
        lap=pass
        table.rest(detached:false)
        for id in Theatre.company { require(table.wear(id,"classic"),"table day") }
        wear(child,"night")
        child.sleep()
        var depth=0
        scene("sleep",.single,210) { n in
            if n==170 {
                require(child.state.motion == .nap,"not asleep")
                depth=child.state.index
                child.pause(true)
                child.locate()
                self.event="pause"
            }
            if n>=170 { require(child.state.index==depth,"paused pose") }
        }
        for (i,p) in guests.enumerated() { p.enter(phase:i*79) }
        scene("regroup",.table,90) { n in
            require(child.playbackPaused && child.state.index==depth,"reset on return")
            if n==42 { require(table.wear("aliu","night"),"table outfit");event="night" }
        }
        scene("nap",.table,235) { n in
            if n==0 {
                child.pause(false)
                table.ask(.nap)
                for p in guests { p.nap(true) }
                event="nap"
            }
            if n==157 { wear(child,"classic") }
            if n==204 {
                require(table.clock.beat == .nap && guests.allSatisfy{$0.motion == .sleep},"group nap")
                require(child.state.motion == .nap,"lost guest nap")
                table.dreams.first?.alternate()
                event="dream"
            }
        }
        scene("wake",.table,105) { n in
            if n==0 {
                child.wake()
                table.ask(.cards)
                for p in guests { p.nap(false) }
                event="wake"
            }
        }
        let lead=stages[0]
        var walking=false,holding=false
        scene("walk",.solo,575) { n in
            if n==1 { lead.setBox(true); lead.state.call(true); event="approach" }
            if n==72 { wear(lead,"night") }
            if lead.state.motion == .approach { walking=true }
            if lead.state.motion == .hold { holding=true }
            if n==272 { lead.state.call(false);event="let-go" }
            if n==400 { wear(lead,"classic") }
            if n==570 { lead.setBox(false);event="hide" }
        }
        require(walking && holding && lead.state.atHome,"walk and return")
        scene("talents",.solo,304) { n in
            if n==2 {
                for s in stages { s.perform();require(s.toy.playing,"solo \(s.actor.name)") }
                for p in guests { p.play(.trick) }
                event="show"
            }
            if n==97 || n==191 {
                changeAll { i,_ in (i+n/96)%2==0 ? "night":"classic" }
            }
        }
        let moments=Moment.allCases
        func reactions(_ j:Int) {
            // A blink can span the first tick back from the table. Wait for
            // the same ready state the live reaction menu requires.
            var start:Int?,age=0
            scene("moment-\(j)",.solo,330,{ n in
                if n>0 && start==nil && stages.allSatisfy({ $0.availableForMoment }) {
                    start=n
                    for (i,s) in stages.enumerated() {
                        let action=moments[(i+j)%moments.count]
                        require(s.react(Act(action,(i+j)%2==1)),"moment \(action) \(s.actor.name)")
                    }
                    event="reaction"
                }
                guard let start else { return }
                age=n-start
                if age==110 {
                    changeAll { _,s in s.skin.skinID=="night" ? "classic":"night" }
                }
            },until:{age>=246})
            require(start != nil && age>=246,"incomplete reaction \(j)")
        }
        func crossing(_ kind:Visit) {
            require(visits.request([kind]),"invite")
            var landed=false,air=false,free=0
            scene("visit-\(kind.art)",.visit,950,{ _ in
                visits.step(actors,screen:screen)
                if visits.air.showing { air=true }
                if visits.landed && !landed {
                    let target=stages.first { $0.actor.characterID==kind.receiver }!
                    wear(target,target.skin.skinID=="night" ? "classic":"night")
                    landed=true
                    event="catch"
                }
                if !visits.engaged { free+=1 }
            },until:{free>=48})
            require(air && landed && !visits.engaged,"incomplete visit \(kind.art)")
        }
        func groupJob(_ job:RehearsalClock.Job,_ limit:Int) {
            var alone=false,independent=false
            scene(job.rawValue,.table,limit) { n in
                if n==0 {
                    table.rest(detached:true)
                    table.ask(job)
                    event="start"
                }
                if job == .errand && n==236 {
                    table.gesture("aliu")
                    table.gesture("laojiao")
                    event="gesture"
                }
                if job == .errand && n==270 {
                    alone = !table.onStage("dali")
                    independent=table.clock.yawn.frame != nil && table.clock.watch.frame != nil
                }
                if n==135 || n==223 {
                    for id in Theatre.company { require(table.wear(id,n==135 ? "night":"classic"),"table swap") }
                    event="table-wear"
                }
                if n==64 { guests[0].play(.trick) }
                if n==147 { guests[1].play(.trick) }
            }
            if job == .errand { require(alone && independent,"absent lead and two independent actions") }
        }
        groupJob(.errand,880)
        reactions(0)
        for kind in [Visit.plane,.firefly,.star,.bubble] { crossing(kind) }
        groupJob(.cart,409)
        groupJob(.hatch,404)
        for j in moments.indices.dropFirst() { reactions(j) }
        for s in stages { wear(s,"classic") }
        scene("settle",.solo,180)
        for p in guests { p.leave() }
    }
}

@main private enum CacheTour {
    @MainActor static func main() async throws {
        let tour=try await Tour(URL(fileURLWithPath:CommandLine.arguments[1]))
        print("lap,scene,n,tick,event,drawMS,readMS,footprint,resident,maxRSS,pixels,hits,packet")
        for pass in 1...2 { tour.tour(pass) }
#if TRIO_WINDOW_PLANES
        for (i,v) in (tour.workers+tour.friends+[tour.ensemble,tour.flight]).enumerated() {
            let report="panel \(i) projected \(v.cpu) original \(v.legacy) switches \(v.switches)\n"
            FileHandle.standardError.write(Data(report.utf8))
        }
#endif
    }
}
