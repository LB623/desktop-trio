import CryptoKit
import Metal
import SpriteKit

// Scene time. Validate the rendered bytes and simulated LCD outside
// the measured submission interval. No panel, app or pointing device.
@MainActor private final class WorkerOutput {
    let scene:SKScene
    private let device:MTLDevice
    private var surface:Surface?
#if TRIO_WORK_PLANES
    private var plane:WorkPlane?
    private var stable=0
#endif
    private(set) var gpuTicks=0
    private(set) var switches=0
    private(set) var rendered=0
    private(set) var uploaded=0
    private var previous:CGImage?

    init(_ scene:SKScene,_ device:MTLDevice) {
        self.scene=scene
        self.device=device
#if TRIO_WORK_PLANES
        plane=WorkPlane()
#else
        surface=Surface(scene,device)
#endif
    }

    func update(_ time:Double) {
        if let surface { surface.renderer.update(atTime:time) }
        else { scene.update(time) }
    }
    func draw(_ tick:Int,_ cmd:inout MTLCommandBuffer?,_ queue:MTLCommandQueue) {
        rendered+=1
#if TRIO_WORK_PLANES
        if plane==nil && tick%30==0 {
            stable=SceneCanvas.eligible(scene) ? stable+1:0
            if stable>=3 { plane=WorkPlane();stable=0 }
        }
        if let plane {
            if plane.present(scene,scale:2) {
                if surface != nil { switches+=1;surface=nil }
                let image=plane.layer.contents as! CGImage
                if image !== previous { uploaded+=1;previous=image }
                return
            }
            self.plane=nil
            previous=nil
            if surface==nil { switches+=1;surface=Surface(scene,device) }
        }
#endif
        if cmd==nil { cmd=queue.makeCommandBuffer()! }
        surface!.draw(cmd!)
        gpuTicks+=1
        uploaded+=1
    }

    func pixels()->Data {
        if let previous { return previous.dataProvider!.data! as Data }
        var bytes=Data(count:Int(scene.size.width*scene.size.height)*4)
        bytes.withUnsafeMutableBytes { surface!.read($0.baseAddress!) }
        return bytes
    }
}

@main private enum WorkMeter {
    @MainActor static func main() async throws {
        let args=CommandLine.arguments
        let root=URL(fileURLWithPath:args[1]),mode=args[2]
        let tableMode=["table","six"].contains(mode)
        let count=mode=="six" ? 2:mode=="eight" ? 4:0
        require(["one","table","four","six","eight"].contains(mode),"roster")
        let trace=args.contains("--trace"),automatic=args.contains("--automatic")
        func sample(_ role:String,_ bytes:Data,_ digest:inout SHA256) {
            digest.update(data:bytes)
            if trace {
                let hash=SHA256.hash(data:bytes).prefix(6).map { String(format:"%02x",$0) }.joined()
                FileHandle.standardError.write(Data("\(role) \(hash)\n".utf8))
            }
        }
        let launch=ViewportMeter.elapsed,cpuStart=ViewportMeter.cpuTime
        let cast=try Cast(resources:root)
#if TRIO_WORK_PLANES
        precondition(SceneCanvas.prepare(resources:root))
#endif
        let visits=try Visits(resources:root)
        let table=try Theatre(resources:root,cast:cast)
        let projection=PocketScene(cast)
        await SKTexture.preload(cast.pages)
        let people=cast.actors.map { p in
            Stage(actor:p,props:cast.props,facingLeft:p.characterID=="xiaoman",choose:{ $0.upperBound })
        }
        let faces=cast.actors.flatMap { $0.skins.compactMap(CrewMember.portrait) }
        let solos=mode=="table" ? []:(mode=="one" || mode=="six" ? [people.last!]:people)
        let device=MTLCreateSystemDefaultDevice()!
        let queue=device.makeCommandQueue()!
        let views=(tableMode ? [WorkerOutput(table,device)]:[])+solos.map { WorkerOutput($0,device) }
        let books=try count==0 ? []:FriendBook.load(root)
        let menu=books.map(\.menuImage)
        let all=books.enumerated().map { FriendStage($0.element,left:$0.offset%2==1) }
        let pets=Array(all.prefix(count)),shadows=FriendShadows(resources:root)
        let expected=(tableMode ? 3:0)+solos.count+pets.count
        var panels=[FriendPlane]()
        func invite() {
            panels=pets.enumerated().map { i,pet in
                require(pet.chooseCanvas(shadows,scale:2),"shadow calibration")
                pet.ambient=false
                pet.enter(phase:79*i)
                return FriendPlane()
            }
        }
        invite()
        var digest=SHA256(),samples=0
        let last=pets.isEmpty ? 3600:6600
        defer { withExtendedLifetime((faces,menu,people,all,table,visits,cast)) {} }
        print("tick,ms,cpuSeconds,physical,graphics,rss,peak")
        for n in 0...last {
            autoreleasepool {
                let t=ViewportMeter.elapsed,time=200+Double(n)/60
                // Ask for an encore before each random 35...52 second
                // reprise. Keep the original first shows and natural naps.
                if !automatic && n>=2100 && (n-2100)%1680==0 {
                    for worker in solos { worker.perform() }
                }
                for view in views { view.update(time) }
                if n>3600 && n<=4800 && (n-3601)%60==0 {
                    panels=[]
                    for pet in pets { pet.leave() }
                    require(projection.snapshot(table:tableMode ? table:nil,solos:solos,friends:pets,pageTime:time).actors.count==min(expected-count,Pocket.capacity),"departed")
                    invite()
                }
                for pet in pets { pet.update(time) }
                if n==90 { for pet in pets { pet.play(.trick) } }
                if n==161 {
                    for pet in pets {
                        require(pet.press(CGPoint(x:40,y:68)),"press")
                        pet.drag()
                    }
                }
                if n==233 { for pet in pets { pet.release() } }
                var cmd:MTLCommandBuffer?
                for view in views { view.draw(n,&cmd,queue) }
                for (pet,output) in zip(pets,panels) { require(output.present(pet.canvas),"visitor output") }
                cmd?.commit()
                CATransaction.flush()
                cmd?.waitUntilCompleted()
                require(cmd==nil || cmd?.status == .completed,"GPU")
                if n%6==0 {
                    let show=projection.snapshot(table:tableMode ? table:nil,solos:solos,friends:pets,pageTime:time)
                    require(show.actors.count==min(expected,Pocket.capacity),"projection")
                    sample("\(n) lcd",Data(Pocket.packet(show,challenge:701,session:23,sequence:UInt32(n+1),tick:UInt32(n))),&digest)
                }
                let cost=1000*(ViewportMeter.elapsed-(n==0 ? launch:t))
                let bytes=ViewportMeter.footprint().map(String.init).joined(separator:",")
                print("\(n),\(cost),\(ViewportMeter.cpuTime-cpuStart),\(bytes)")
                if n%60==0 || [90,161,233].contains(n) {
                    samples+=1
                    for (i,view) in views.enumerated() {
                        let state=trace ? (view.scene as? Stage).map { "\($0.state.motion) \($0.toy.playing)" } ?? "group":""
                        sample("\(n) crew \(i) \(state)",view.pixels(),&digest)
                    }
                    for (i,output) in panels.enumerated() {
                        sample("\(n) guest \(i)",(output.layer.contents as! CGImage).dataProvider!.data! as Data,&digest)
                    }
                }
            }
        }
        for view in views {
            let row="output \(view.rendered) submissions \(view.uploaded) gpu \(view.gpuTicks) switches \(view.switches)\n"
            FileHandle.standardError.write(Data(row.utf8))
        }
        let hash=digest.finalize().map { String(format:"%02x",$0) }.joined()
        FileHandle.standardError.write(Data("PASS \(mode) \(samples) \(hash)\n".utf8))
    }
}
