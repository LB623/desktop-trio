import CryptoKit
import Metal
import SpriteKit

// Run in a fresh process with Tests/Surface.swift and the offscreen Player
// sources. Each row is one 60 Hz tick. GPU completion, CPU readback and the
// composite are timed separately. The digest is always outside the timer.
@main private enum LaunchChecks {
    static func now()->Double { Double(DispatchTime.now().uptimeNanoseconds)/1e6 }

    static func memory()->String {
        var vm=task_vm_info_data_t()
        var n=mach_msg_type_number_t(MemoryLayout.size(ofValue:vm)/MemoryLayout<natural_t>.size)
        let result=withUnsafeMutablePointer(to:&vm) { ptr in
            ptr.withMemoryRebound(to:integer_t.self,capacity:Int(n)) {
                task_info(mach_task_self_,task_flavor_t(TASK_VM_INFO),$0,&n)
            }
        }
        var usage=rusage()
        require(result==KERN_SUCCESS && getrusage(RUSAGE_SELF,&usage)==0,"process metrics")
        return "\(vm.resident_size),\(vm.phys_footprint),\(usage.ru_maxrss)"
    }

    @MainActor static func main() async throws {
        let url=URL(fileURLWithPath:CommandLine.arguments[1])
        // A separate unmeasured pass can send the exact composites to the
        // review encoder. Keep the measurements and digests on stdout.
        let film=CommandLine.arguments.contains("--film") ? FileHandle(fileDescriptor:3):nil
        let begin=now()
        var last=begin
        func mark(_ label:String) {
            let time=now()
            print("phase,\(label),\(time-last),\(time-begin),\(memory())")
            last=time
        }
        let cast=try Cast(resources:url)
        mark("Cast")
        let visits=try Visits(resources:url)
        mark("Visits")
        let table=try Theatre(resources:url,cast:cast)
        mark("Theatre")
        await SKTexture.preload(cast.pages)
        mark("preload")
        let stages=cast.actors.map { actor in
            Stage(actor:actor,props:cast.props,facingLeft:["aliu","laojiao"].contains(actor.characterID),
                  choose:{$0.upperBound})
        }
        let portraits=cast.actors.flatMap { $0.skins.compactMap(CrewMember.portrait) }
        #if WINDOW_FRIENDS
        let names=try FriendBook.names(url)
        require(!names.isEmpty,"window roster")
        #endif
        defer { withExtendedLifetime((visits,portraits,cast,table)) {} }
        let device=MTLCreateSystemDefaultDevice()!,queue=device.makeCommandQueue()!
        let group=Surface(table,device)
        var views=[group],origins=[218]
        var raw=Data(count:4*max(group.texture.width*group.texture.height,
                                 Int(Placement.panelSize.width*Placement.performanceHeight*4)))
        var composite=Data(count:w*h*4)
        var previous=Data(),drags=0,changes=0,worker=stages[0]
        var lifted=0,dx=0,dy=0
        let touch=CGPoint(x:40,y:32)
        defer { withExtendedLifetime(group) {} }
        // First composite is the default table. Then exercise the four
        // independent actors for 30 seconds of scene time, without a window.
        for i in 0...1800 {
            if i==1 {
                views=stages.map { Surface($0,device) }
                origins=stages.indices.map { Int(2*(39+158*CGFloat($0)-Placement.extensionWidth)) }
            }
            autoreleasepool {
                let beginFrame=now()
                let n=(i-1)%300
                var event="-"
                if n==1 {
                    let order=stages.indices.map { stages[(i/300+$0)%stages.count] }
                    worker=order.first { $0.state.canPlay && !$0.toy.playing } ?? order[0]
                    worker.perform()
                    require(worker.toy.playing,"perform \(i)")
                    event="perform"
                }
                if [11,38,105,165,224,270].contains(n) {
                    let stage=stages.first { $0.actor.characterID == (i%2==0 ? "dali":"xiaoman") }!
                    require(stage.wear(stage.skin.skinID=="night" ? "classic":"night"),"outfit")
                    changes+=1
                    event="wear"
                }
                if n==54 {
                    require(worker.press(at:touch),"press \(i)")
                    require(worker.toy.playing,"interrupt \(i)")
                    lifted=stages.firstIndex { $0===worker }!
                    drags+=1
                }
                if (54...134).contains(n) {
                    let u=Double(n-54)/80
                    let offset=Int((24*(1-cos(2 * .pi*u))).rounded())*(lifted>1 ? -1:1)
                    worker.drag(by:CGFloat(offset-dx)/2)
                    dx=offset
                    dy=Int((154*sin(.pi*u)).rounded())
                    if n==134 { worker.release(at:touch) }
                    if event=="-" { event=n==54 ? "press":n<64 ? "pickup":"drag" }
                }
                let afterEvent=now()
                for view in views { view.renderer.update(atTime:400+Double(i)/60) }
                let cmd=queue.makeCommandBuffer()!
                for view in views { view.draw(cmd) }
                cmd.commit()
                cmd.waitUntilCompleted()
                require(cmd.status == .completed,"Metal")
                let rendered=now()
                composite.resetBytes(in:0..<composite.count)
                composite.withUnsafeMutableBytes { dst in
                    raw.withUnsafeMutableBytes { pixels in
                        for (slot,view) in views.enumerated() {
                            view.read(pixels.baseAddress!)
                            let x=origins[slot]+(slot==lifted ? dx:0)
                            let ink=view.place(pixels.baseAddress!,dst.baseAddress!,x:x,y:26+(slot==lifted ? dy:0))
                            require(ink>0,"no ink \(i)")
                        }
                    }
                }
                let end=now()
                if i==0 { mark("composite") }
                let hash=Data(SHA256.hash(data:composite))
                let state=stages.map { s in
                    let flags=[s.hit(touch),s.toy.playing,s.toy.recovering,s.state.dragging]
                    return "\(s.actor.actorID).\(s.skin.skinID).\(s.state.index).\(s.toy.sample)." +
                           flags.map { $0 ? "1":"0" }.joined()
                }.joined(separator:"|")
                print("frame,\(i),\(event),\(afterEvent-beginFrame),\(rendered-beginFrame),\(end-beginFrame),\(previous==hash ? 1:0),\(hash.base64EncodedString()),\(state)")
                previous=hash
                film?.write(composite)
            }
        }
        require(drags==6 && changes==36,"missing interaction")
        mark("30s")
    }
}
