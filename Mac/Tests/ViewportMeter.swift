#if TRIO_TEST_MODULE
@testable import Trio
#endif
import SpriteKit
import Metal
import Foundation

#if !TRIO_WORK_METER
@main
#endif
enum ViewportMeter {
    static var elapsed:Double { Double(DispatchTime.now().uptimeNanoseconds)*1e-9 }
    static var cpuTime:Double {
        var usage=rusage()
        precondition(getrusage(RUSAGE_SELF,&usage)==0)
        func seconds(_ t:timeval)->Double { Double(t.tv_sec)+Double(t.tv_usec)*1e-6 }
        return seconds(usage.ru_utime)+seconds(usage.ru_stime)
    }
    static func footprint()->[UInt64] {
        var info=task_vm_info_data_t()
        var n=mach_msg_type_number_t(MemoryLayout.size(ofValue:info)/MemoryLayout<natural_t>.size)
        let result=withUnsafeMutablePointer(to:&info) { ptr in
            ptr.withMemoryRebound(to:integer_t.self,capacity:Int(n)) {
                task_info(mach_task_self_,task_flavor_t(TASK_VM_INFO),$0,&n)
            }
        }
        precondition(result==KERN_SUCCESS)
        return [info.phys_footprint,UInt64(info.ledger_tag_graphics_footprint),info.resident_size,UInt64(info.ledger_phys_footprint_peak)]
    }

    @MainActor static func main() async throws {
        let args=CommandLine.arguments
        let root=URL(fileURLWithPath:args[1])
        let file=URL(fileURLWithPath:args[2])
        let cpu=args[3]=="cpu",count=Int(args[4])!,paced=args.contains("--paced")
        precondition([1,2,4,5].contains(count) && (cpu || args[3]=="gpu"))
        let full=args.contains("--full")
        let cpu0=cpuTime
        func sample(_ tick:Int,_ ms:Double,_ cpuMS:Double,_ checksum:Int) {
            let bytes=footprint().map(String.init).joined(separator:",")
            print("\(args[3]),\(count),\(tick),\(ms),\(cpuMS),\(checksum),\(cpuTime-cpu0),\(bytes)")
        }
        print("mode,guests,tick,wallMS,cpuMS,pose,cpuSeconds,physical,graphics,rss,peak")
        let launch=elapsed
        // An animal-only launch still validates the worker stories and
        // keeps their settings and LCD projection. Don't charge these to Solo.
        let cast=full ? try Cast(resources:root):nil
#if !PREVIOUS_SCENES && !TRIO_WORK_METER
        if full { SceneCanvas.prepare(resources:root) }
#endif
        let visits=full ? try Visits(resources:root):nil
        let table=try cast.map { try Theatre(resources:root,cast:$0) }
        let projector=cast.map { PocketScene($0) }
        var crew=[Stage](),portraits=[CGImage]()
        if let cast,!cpu {
            await SKTexture.preload(cast.pages)
            crew=cast.actors.map { actor in
                Stage(actor:actor,props:cast.props,facingLeft:actor.characterID=="xiaoman",choose:{$0.upperBound})
            }
            portraits=cast.actors.flatMap { $0.skins.compactMap(CrewMember.portrait) }
        }
        let books=try autoreleasepool { () throws ->[FriendBook] in
            if count==1 && !full {
                let dir=root.appendingPathComponent("Friends/bunny")
                return [try FriendBook("bunny",folder:dir,profile:nil)]
            }
            var books=try FriendBook.load(root)
            if count==5 { books.append(try Personal.load(file,root:root).book) }
            return books
        }
        sample(-3,(elapsed-launch)*1e3,0,0)
#if !PREVIOUS_SCENES
        let shadows=cpu ? FriendShadows(data:try Data(contentsOf:URL(fileURLWithPath:args[5]))):nil
        require(!cpu || shadows != nil,"shadow atlas")
        var planes=[FriendPlane]()
#else
        precondition(!cpu)
#endif
        sample(-2,(elapsed-launch)*1e3,0,0)
        let all=books.enumerated().map {
            let stage=FriendStage($0.element,left:$0.offset%2==1)
            stage.ambient=false
#if !PREVIOUS_SCENES
            require(stage.chooseCanvas(shadows,scale:2)==cpu,"projection")
#endif
            return stage
        }
        let stages=Array(all.prefix(count))
        let gpu=cpu ? nil:MTLCreateSystemDefaultDevice()!
        let queue=gpu?.makeCommandQueue()
        let menu=books.map(\.menuImage)
        var views=[Surface]()
        func invite() {
            autoreleasepool {
                for (i,s) in stages.enumerated() { s.enter(phase:i*79) }
#if !PREVIOUS_SCENES
                if cpu { planes=stages.map { _ in FriendPlane() } }
#endif
                views=gpu.map { device in stages.map { Surface($0,device) } } ?? []
            }
        }
        invite()
        sample(-1,(elapsed-launch)*1e3,0,0)
        let start=elapsed
        for i in 0...6900 {
            let at=Double(i)/60
            let gap=start+at-elapsed
            if paced && gap>0 { try await Task.sleep(nanoseconds:UInt64(gap*1e9)) }
            let t0=elapsed,c0=cpuTime
            autoreleasepool {
                if i==90 { for s in stages { s.play(.trick) } }
                if i==161 {
                    for s in stages {
                        var found=false
                        search: for y in 0..<102 {
                            for x in 0..<80 where s.press(CGPoint(x:x,y:y)) {
                                found=true
                                break search
                            }
                        }
                        require(found,"press")
                        s.drag()
                    }
                }
                if i==233 { for s in stages { s.release() } }
                if i>3600 && i<=4800 && (i-3601)%60==0 {
#if !PREVIOUS_SCENES
                    planes=[]
#endif
                    views=[]
                    for s in stages { s.leave() }
                    invite()
                }
                if i>6600 {
                    if i==6601 { for s in stages { s.pause(true) } }
                    return
                }
                if let queue {
                    let cmd=queue.makeCommandBuffer()!
                    for view in views {
                        view.renderer.update(atTime:1+at)
                        view.draw(cmd)
                    }
                    cmd.commit()
                    cmd.waitUntilCompleted()
                    require(cmd.status == .completed,"render")
                } else {
#if !PREVIOUS_SCENES
                    for (s,plane) in zip(stages,planes) {
                        s.update(1+at)
                        require(plane.present(s.canvas),"image")
                    }
                    CATransaction.flush()
#endif
                }
                if let projector,i%6==0 {
                    let show=projector.snapshot(table:nil,solos:[],friends:stages,pageTime:at)
                    require(show.actors.count==count,"LCD roster")
                    let wire=Pocket.packet(show,challenge:701,session:23,sequence:UInt32(i+1),tick:UInt32(i))
                    FileHandle.standardError.write(Data(wire))
                }
            }
            let t1=elapsed,c1=cpuTime
            let pose=stages.reduce(0) { $0 &* 1000 &+ $1.sample }
            sample(i,(t1-t0)*1e3,(c1-c0)*1e3,pose)
        }
        withExtendedLifetime((books,all,views,menu,cast,table,visits,crew,portraits,projector)) {
            for s in stages { s.leave() }
        }
    }
}
