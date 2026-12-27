import CryptoKit
import Metal
import SpriteKit

// Reuse the same actors and GPU targets in both runs. No SKView, NSWindow,
// physical inputs or USB traffic. The reference keeps drawing at the old rate.
@main private enum StillChecks {
    static func memory()->String {
        var vm=task_vm_info_data_t()
        var n=mach_msg_type_number_t(MemoryLayout.size(ofValue:vm)/MemoryLayout<natural_t>.size)
        let status=withUnsafeMutablePointer(to:&vm) { ptr in
            ptr.withMemoryRebound(to:integer_t.self,capacity:Int(n)) {
                task_info(mach_task_self_,task_flavor_t(TASK_VM_INFO),$0,&n)
            }
        }
        require(status==KERN_SUCCESS,"process metrics")
        return "\(vm.phys_footprint),\(vm.ledger_tag_graphics_footprint),\(vm.resident_size)"
    }
    static func digest(_ bytes:Data)->String { Data(SHA256.hash(data:bytes)).base64EncodedString() }

    @MainActor static func main() throws {
        let root=URL(fileURLWithPath:CommandLine.arguments[1])
        let old=CommandLine.arguments.last=="--reference"
        let cast=try Cast(resources:root), link=PocketScene(cast)
        let actors=cast.actors.map { Stage(actor:$0,props:cast.props,choose:{$0.upperBound}) }
        let selector=NSSelectorFromString("view:shouldRenderAtTime:")
        require(actors.allSatisfy { $0.responds(to:selector) },"view delegate")
        let lead=actors.first { $0.actor.hasCrate }!
        let guest=actors.last!
        let device=MTLCreateSystemDefaultDevice()!, queue=device.makeCommandQueue()!
        let views=actors.map { Surface($0,device) }
        var frames=views.map { Data(count:$0.texture.width*$0.texture.height*4) }
        var hashes=actors.map { _ in "" }
        var draws=0,quiet=0,packets=0
        let pt=CGPoint(x:40,y:34)
        for a in actors { a.pointer={ CGPoint(x:40,y:78) } }
        print("tick,drawn,physical,graphics,resident,frames,wire")
        for n in 0..<900 {
            autoreleasepool {
                let time=100+Double(n)/60
                switch n {
                case 30: for a in actors { a.pause(true) }
                case 276: require(lead.wear("night"),"night")
                case 282: require(lead.wear("classic") && lead.wear("night"),"two selections")
                case 288: lead.setBox(true)
                case 294: lead.setBox(false)
                case 300: lead.locate()
                case 420: guest.locate()
                case 438: guest.dismissLocator()
                case 444: lead.locate();lead.dismissLocator()
                case 450: for a in actors { a.refreshStill() }
                case 456: for a in actors { a.pause(a.playbackPaused) }
                case 462: guest.pause(false);guest.pause(true)
                case 468: for a in actors { a.pause(false) }
                case 474:
                    require(guest.press(at:pt),"double")
                    guest.release(at:pt,double:true)
                case 492: guest.pause(true)
                case 504: guest.pause(false)
                case 510:
                    guard let p=(0..<100).compactMap({ k in
                        let point=CGPoint(x:10+k%10*6,y:10+k/10*8)
                        return guest.hit(point) ? point:nil
                    }).first else { fatalError("grab") }
                    require(guest.press(at:p),"grab")
                    guest.drag(by:6)
                case 516: guest.release(at:pt,cancel:true);guest.pause(true)
                case 534: guest.pause(false)
                case 576:
                    for a in actors { a.pause(true);a.resetForRest() }
                case 582: lead.sleep()
                case 702:
                    require(lead.state.sleeping && !lead.playbackPaused,"asleep")
                    lead.pause(true)
                case 714:
                    lead.wake()
                    require(!lead.playbackPaused,"manual wake")
                case 798:
                    for a in actors { a.pause(true);a.resetForRest() }
                    link.disconnect()
                case 828: for a in actors { a.pause(a.playbackPaused) }
                case 870: for a in actors { a.pause(false) }
                default: break
                }
                let hidden=(798..<828).contains(n)
                let active=actors.indices.filter { i in
                    let s=actors[i]
                    return !hidden && (s.displayRate==60 || n%6==0) && (old || s.needsFrame)
                }
                if !old {
                    if [0,30,450,456,468,576,828,870].contains(n) { require(active.count==actors.count,"restore \(n)") }
                    if [276,282,288,294,300,420,438,444,462,582,702,714].contains(n) {
                        require(active.count==1,"redraw \(n)")
                    }
                }
                if !active.isEmpty {
                    let cmd=queue.makeCommandBuffer()!
                    for i in active {
                        views[i].renderer.update(atTime:time)
                        views[i].draw(cmd)
                    }
                    cmd.commit()
                    cmd.waitUntilCompleted()
                    require(cmd.status == .completed,"Metal")
                    for i in active {
                        frames[i].withUnsafeMutableBytes { views[i].read($0.baseAddress!) }
                        require(frames[i].contains { $0 != 0 },"empty frame \(n)")
                        hashes[i]=digest(frames[i])
                    }
                }
                draws+=active.count
                if (31..<276).contains(n) {
                    quiet+=active.count
                    Thread.sleep(forTimeInterval:1/60)
                }
                var packet="-"
                if n*25/60 != (n-1)*25/60 || n==0 {
                    let s=link.snapshot(table:nil,solos:actors,stopped:hidden,pageTime:time)
                    require(s.hidden==hidden && s.actors.count==(hidden ? 0:actors.count),"missing worker")
                    if (30..<468).contains(n) { require(s.actors.allSatisfy(\.paused),"not paused") }
                    packets+=1
                    let wire=Pocket.packet(s,challenge:701,session:23,sequence:UInt32(packets),tick:UInt32(n))
                    packet=digest(Data(wire))
                }
                print("\(n),\(active.count),\(memory()),\(hashes.joined(separator:".")),\(packet)")
            }
        }
        require(packets==375 && quiet==(old ? actors.count*40:0),"quiet / wire")
        FileHandle.standardError.write(Data("PASS \(draws) draws, \(quiet) quiet, \(packets) packets\n".utf8))
    }
}
