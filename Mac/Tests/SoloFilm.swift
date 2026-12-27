import CryptoKit
import Metal
import SpriteKit

// Exercise the single-role build with the same gestures used on the full
// desktop. No application, NSWindow or real pointing device is involved.
@main private enum SoloFilm {
    static func memory()->UInt64 {
        var info=task_vm_info_data_t()
        var n=mach_msg_type_number_t(MemoryLayout.size(ofValue:info)/MemoryLayout<natural_t>.size)
        let code=withUnsafeMutablePointer(to:&info) {
            $0.withMemoryRebound(to:integer_t.self,capacity:Int(n)) {
                task_info(mach_task_self_,task_flavor_t(TASK_VM_INFO),$0,&n)
            }
        }
        require(code==KERN_SUCCESS,"footprint")
        return info.phys_footprint
    }

    @MainActor static func main() throws {
        let root=URL(fileURLWithPath:CommandLine.arguments[1])
        let books=try FriendBook.load(root)
        require(books.count==1,"one companion")
        let book=books[0],scene=FriendStage(book,left:false)
        let cpu=scene.chooseCanvas(FriendShadows(resources:root),scale:2)
        let device=cpu ? nil:MTLCreateSystemDefaultDevice()!
        let queue=device?.makeCommandQueue()
        let surface=device.map { Surface(scene,$0) }
        let plane=cpu ? FriendPlane():nil
        let film=CommandLine.arguments.contains("--film") ? FileHandle(fileDescriptor:3):nil
        var raw=Data(count:160*204*4),times=[Double](),hash=SHA256()
        scene.enter()
        scene.ambient=false
        func press() {
            for y in [68,58,48,78,38,88] {
                for x in [40,46,34,50,30] where scene.press(CGPoint(x:x,y:y)) { return }
            }
            fatalError("miss at \(scene.motion) \(scene.sample)")
        }
        var frozen=Data()
        print("frame,move,sample,ms,footprint")
        for n in 0...3600 {
            autoreleasepool {
                let start=DispatchTime.now().uptimeNanoseconds
                let time=100+Double(n)/60
                if let surface { surface.renderer.update(atTime:time) }
                else { scene.update(time) }
                switch n {
                case 12: press();scene.release()
                case 100,370: press();scene.release(double:true)
                case 455,617: press();scene.drag()
                case 600,632: scene.release()
                case 730: scene.nap(true)
                case 840: scene.pause(true)
                case 930: scene.pause(false)
                case 1010: press();scene.release()
                case 1120:
                    scene.pointerEnabled=false
                    require(!scene.press(CGPoint(x:40,y:68)),"mouse passthrough")
                    scene.pointerEnabled=true
                case 1160:
                    scene.leave()
                    require(!scene.active && !scene.hit(CGPoint(x:40,y:68)),"off duty")
                    scene.enter()
                default:break
                }
                if let plane {
                    require(plane.present(scene.canvas),"2× layer")
                    CATransaction.flush()
                    let image=plane.layer.contents as! CGImage
                    raw=image.dataProvider!.data! as Data
                } else if let surface,let queue {
                    let command=queue.makeCommandBuffer()!
                    surface.draw(command)
                    command.commit()
                    command.waitUntilCompleted()
                    require(command.status == .completed,"render")
                    raw.withUnsafeMutableBytes { surface.read($0.baseAddress!) }
                }
                let duration=Double(DispatchTime.now().uptimeNanoseconds-start)*1e-6
                if n>0 { times.append(duration) }
                require(raw.contains(where:{$0 != 0}),"blank")
                if n==840 { frozen=raw }
                if (841...930).contains(n) { require(frozen==raw && scene.motion == .sleep,"pause") }
                if n==100 || n==370 { require(scene.motion == .trick,"missed trick") }
                if n==455 { require(scene.motion == .lift,"missed pickup") }
                if n==720 || n==1100 { require(scene.motion == .idle,"recovery") }
                if n==1010 { require(scene.motion == .wake,"wake") }
                hash.update(data:raw)
                print("\(n),\(scene.motion.rawValue),\(scene.sample),\(duration),\(memory())")
                if n<1140 { film?.write(raw) }
            }
        }
        print("PASS",book.id,hash.finalize().map { String(format:"%02x",$0) }.joined(),
              "p95",times.sorted()[times.count*95/100],"max",times.max()!,"over",times.filter{$0>1000/60}.count)
    }
}
