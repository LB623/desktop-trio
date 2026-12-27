import SpriteKit
import Metal

// Capture the 2× plane and the reference from a single update. Only
// the animation presentation is different. Film output always contains
// the actual selected frame, even when the original renderer takes over.
@MainActor final class WorkFilm {
    private let planes:[WorkPlane]
    private var projected=0,original=0
    init(_ surfaces:[Surface]) {
        planes=surfaces.map { _ in WorkPlane() }
    }
    func read(_ views:[Surface],_ buffers:inout [Data],_ take:String,_ n:Int) {
        for i in views.indices {
            let surface=views[i]
            buffers[i].withUnsafeMutableBytes { surface.read($0.baseAddress!) }
            let scene=surface.renderer.scene!
            guard planes[i].present(scene,scale:2) else {
                planes[i].clear()
                original+=1
                continue
            }
            let output=planes[i].layer.contents as! CGImage
            let bytes=output.dataProvider!.data! as Data
            require(bytes==buffers[i],"plane difference \(take) \(n) panel \(i)")
            buffers[i]=bytes
            projected+=1
        }
    }

    func finish(_ take:String) {
        let line="\(take) plane \(projected) original \(original)\n"
        FileHandle.standardError.write(Data(line.utf8))
    }
}
