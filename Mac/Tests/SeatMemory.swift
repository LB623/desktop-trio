#if TRIO_TEST_MODULE
@testable import Trio
#endif
import SpriteKit
import CryptoKit
import QuartzCore

@main enum SeatMemory {
    static var now:Double { Double(DispatchTime.now().uptimeNanoseconds)*1e-6 }
    static func info()->task_vm_info_data_t {
        var data=task_vm_info_data_t()
        var n=mach_msg_type_number_t(MemoryLayout.size(ofValue:data)/MemoryLayout<natural_t>.size)
        let r=withUnsafeMutablePointer(to:&data) { ptr in
            ptr.withMemoryRebound(to:integer_t.self,capacity:Int(n)) {
                task_info(mach_task_self_,task_flavor_t(TASK_VM_INFO_PURGEABLE),$0,&n)
            }
        }
        precondition(r==KERN_SUCCESS)
        return data
    }
    @MainActor static func main() throws {
        let args=CommandLine.arguments
        let root=URL(fileURLWithPath:args[1])
        let cast=try Cast(resources:root)
        let table=try Theatre(resources:root,cast:cast)
        precondition(SceneCanvas.prepare(resources:root))
        let worker=Stage(actor:cast.actors.last!,props:cast.props,showBox:false,choose:{$0.upperBound})
        worker.pointer={CGPoint(x:-800,y:-800)}
        let team=WorkPlane(),solo=WorkPlane()
        table.uptime={100}
        let purge=args.contains("--discard")
        var digest=SHA256()
        print("tick,phase,ms,discarded,physical,rss,volatile,peak,pages,payload,references,hits,writes")
        func dump(_ n:Int,_ phase:String,_ ms:Double,_ count:Int) {
            let snapshot=info()
#if TRIO_CYCLE_TEST
            let state=Frames.cycleStatus
            precondition(state.pages<=9 && state.bytes<=9*524288 && state.refs<=524288)
            if phase=="solo" || phase=="empty" || phase=="stopped" {
                precondition(state.pages==0 && state.bytes==0 && state.refs==0)
            }
            if n==599 { precondition(state.hits>0) }
            let stats="\(state.pages),\(state.bytes),\(state.refs),\(state.hits),\(state.writes)"
#else
            let stats="0,0,0,0,0"
#endif
            print("\(n),\(phase),\(ms),\(count),\(snapshot.phys_footprint),\(snapshot.resident_size),\(snapshot.purgeable_volatile_resident),\(snapshot.ledger_phys_footprint_peak),\(stats)")
        }
        dump(-1,"opening",0,0)
        for tick in 0...3960 {
            autoreleasepool {
                let alone=(900..<2700).contains(tick)
                let phase=alone ? "solo":tick<900 ? "table":"return"
                let time=100+Double(tick)/60 + (tick>=2870 ? 1.31:0)+(tick>=2900 ? 4.11:0)
                var count=0
#if TRIO_CYCLE_TEST
                if purge && ((601...620).contains(tick) || [3190,3244,3650].contains(tick)) {
                    count=Frames.purgeCycles()
                }
#endif
                let start=now
                if tick==900 {
                    table.detach()
                    precondition(table.clock.beat == .free)
                    team.clear()
                }
                if tick==2700 { solo.clear();table.ask(.cards) }
                if (3020..<3032).contains(tick) {
                    precondition(table.wear("dali",tick%2==0 ? "night":"classic"))
                }
                if tick==3100 || tick==3400 { precondition(table.wear("dali","night")) }
                if tick==3250 || tick==3650 { precondition(table.wear("dali","classic")) }
                let scene:SKScene=alone ? worker:table
                let plane=alone ? solo:team
                scene.update(time)
                precondition(plane.present(scene,scale:2))
                CATransaction.flush()
                let ms=now-start
                dump(tick,phase,ms,count)
                let image=plane.layer.contents as! CGImage
                digest.update(data:image.dataProvider!.data! as Data)
            }
        }
        autoreleasepool { table.rest(detached:false);team.clear();solo.clear();CATransaction.flush() }
        dump(3961,"stopped",0,0)
        autoreleasepool { table.rest(detached:true);CATransaction.flush() }
        dump(3962,"empty",0,0)
        let result=digest.finalize().map {String(format:"%02x",$0)}.joined()
        FileHandle.standardError.write(Data("PASS 3961 frames \(result)\n".utf8))
    }
}
