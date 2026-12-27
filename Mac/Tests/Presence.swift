import CryptoKit
import Metal
import SpriteKit

// One process per initial selection. Drive the same scenes at 60 ticks per
// second without a window. Frame time includes GPU completion and readback.
// The clock is scene time, so this does not measure energy or wall-time FPS.
@main private enum Presence {
    static func now()->Double { Double(DispatchTime.now().uptimeNanoseconds)*1e-6 }

    static func memory()->String {
        var info=task_vm_info_data_t()
        var n=mach_msg_type_number_t(MemoryLayout.size(ofValue:info)/MemoryLayout<natural_t>.size)
        let result=withUnsafeMutablePointer(to:&info) { ptr in
            ptr.withMemoryRebound(to:integer_t.self,capacity:Int(n)) {
                task_info(mach_task_self_,task_flavor_t(TASK_VM_INFO),$0,&n)
            }
        }
        require(result==KERN_SUCCESS,"task_info")
        return "\(info.resident_size),\(info.phys_footprint)"
    }

    @MainActor static func main() async throws {
        let root=URL(fileURLWithPath:CommandLine.arguments[1]), mode=CommandLine.arguments[2]
        let start=now()
        let device=MTLCreateSystemDefaultDevice()!
        func checkpoint(_ label:String) {
            let row="\(label),\(memory()),\(device.currentAllocatedSize)\n"
            FileHandle.standardError.write(Data(row.utf8))
        }
        checkpoint("device")
        let cast=try Cast(resources:root)
        checkpoint("cast")
        let visits=try Visits(resources:root)
        let table=try Theatre(resources:root,cast:cast)
        checkpoint("table")
        await SKTexture.preload(cast.pages)
        checkpoint("preload")
        let projector=PocketScene(cast)
        let names=try FriendBook.names(root)
        var only=names.contains(mode) || mode=="pair"
        let selected:[String]
        switch mode {
        case "workers": selected=[]
        case "pair","table","six": selected=["bunny","seal"]
        case "all": selected=names
        default:
            require(names.contains(mode),"unknown mode")
            selected=[mode]
        }
        let books=try selected.isEmpty ? []:FriendBook.load(root)
        let pets=books.enumerated().map { i,book -> FriendStage in
            let stage=FriendStage(book,left:i%2==1)
            stage.ambient=false
            return stage
        }
        var guests=pets.filter { selected.contains($0.book.id) }
        require(guests.count==selected.count,"guest roster")
        checkpoint("guests")
        let workers=cast.actors.map { actor in
            Stage(actor:actor,props:cast.props,facingLeft:actor.characterID=="xiaoman",choose:{$0.upperBound})
        }
        let faces=cast.actors.flatMap { $0.skins.compactMap(CrewMember.portrait) }
#if LEGACY_MENU_TEXTURE
        let thumbnails=books.map { $0.frames.tile($0.clips[.idle]![0][0]).texture.cgImage() }
#else
        let thumbnails=books.map(\.menuImage)
#endif
        let extras=workers.filter { $0.actor.characterID=="xiaoman" && (mode=="six" || mode=="all") }
        defer { withExtendedLifetime((workers,faces,visits,thumbnails,table,pets)) {} }
        checkpoint("workers")
        let queue=device.makeCommandQueue()!
        var crew=only ? []:[Surface(table,device)]+extras.map { Surface($0,device) }
        var views=[Surface]()
        func invite() {
            // Model one entry event. A command-line driver has no AppKit
            // event loop to drain autoreleased textures between visits.
            autoreleasepool {
                for pet in guests { pet.enter(phase:pet.facingLeft ? 79:0) }
                views=guests.map { Surface($0,device) }
            }
        }
        func leave() {
            for pet in guests { pet.leave() }
            views.removeAll()
        }
        invite()
        checkpoint("surfaces")
        var expected=(only ? 0:3)+extras.count+guests.count
        let maxima=(crew+views).map { $0.texture.width*$0.texture.height*4 }
        var raw=Data(count:maxima.max()!)
        var elapsed=[Double](), tick=0, hash=SHA256()
        print("event,frame,actors,ms,resident,footprint")
        func mark(_ code:String,_ ms:Double,_ count:Int) {
            print("\(code),\(tick),\(count),\(ms),\(memory())")
            checkpoint(code)
        }
        func step(_ label:String="") {
            autoreleasepool {
                let begin=now()
                let surfaces=crew+views
                for s in surfaces { s.renderer.update(atTime:200+Double(tick)/60) }
                let event=label=="trigger"
                if event {
                    for pet in guests {
                        let p=CGPoint(x:40,y:68)
                        require(pet.press(p),"hit on body")
                        pet.release(double:true)
                    }
                }
                if label=="grab" {
                    for pet in guests {
                        require(pet.press(CGPoint(x:40,y:68)),"lift")
                        pet.drag()
                    }
                }
                if label=="drop" { for pet in guests { pet.release() } }
                let snapshot=projector.snapshot(table:only ? nil:table,solos:extras,friends:guests)
                require(!snapshot.hidden && snapshot.actors.count==min(Pocket.capacity,expected),"missing actor in projection")
                let cmd=queue.makeCommandBuffer()!
                for s in surfaces { s.draw(cmd) }
                cmd.commit()
                cmd.waitUntilCompleted()
                require(cmd.status == .completed,"GPU completion")
                var drawTime=now()-begin
                for s in surfaces {
                    let t=now()
                    raw.withUnsafeMutableBytes { s.read($0.baseAddress!) }
                    drawTime+=now()-t
                    if tick%60==0 || !label.isEmpty {
                        let part=raw.prefix(s.texture.width*s.texture.height*4)
                        require(part.contains(where:{$0 != 0}),"empty readback")
                        hash.update(data:part)
                    }
                }
                if tick>0 { elapsed.append(drawTime) }
                if !label.isEmpty { mark(label,tick==0 ? now()-start:drawTime,expected) }
                tick+=1
            }
        }
        let events=[0:"first",60:"second",90:"trigger",161:"grab",233:"drop",1800:"half",3600:"minute"]
        for n in 0...3600 {
            step(events[n] ?? "")
        }
        let window=elapsed.sorted()
        print("activeP95,3600,\(expected),\(window[window.count*95/100])")
        if !guests.isEmpty {
            if mode=="bunny" {
                let seal=pets.first { $0.book.id=="seal" }!
                autoreleasepool {
                    seal.enter(phase:79)
                    guests.append(seal)
                    views.append(Surface(seal,device))
                }
                expected+=1
                step("addSeal")
                for _ in 0..<60 { step() }
            }
            for i in 0..<20 {
                leave()
                require(projector.snapshot(table:only ? nil:table,solos:extras,friends:guests).actors.count==expected-guests.count,
                        "retained a departed actor")
                if i==0 { mark("leave",0,expected-guests.count) }
                let t=now()
                invite()
                step()
                mark("return",now()-t,expected)
                if i<19 { for _ in 0..<59 { step() } }
            }
            leave()
            mark("after20",0,expected-guests.count)
            guests=[]
            let t=now()
            if only {
                only=false
                let restored=Surface(table,device)
                raw=Data(count:restored.texture.width*restored.texture.height*4)
                crew=[restored]
                table.resetTime()
            }
            expected=3+extras.count
            step()
            mark("table",now()-t,expected)
            for _ in 0..<1800 { step() }
            mark("idle30",0,expected)
        }
        var burst=0, longest=0
        for milliseconds in elapsed {
            burst=milliseconds>1000/60 ? burst+1:0
            longest=max(longest,burst)
        }
        print("longestOverBudget,\(longest)")
        elapsed.sort()
        mark("p95",elapsed[elapsed.count*95/100],expected)
        mark("max",elapsed.last!,expected)
        print("PASS",mode,tick,"frames",elapsed.filter{$0>1000/60}.count,"over budget",
              hash.finalize().map { String(format:"%02x",$0) }.joined())
    }
}
