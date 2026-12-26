import Foundation
import SpriteKit
import Metal

let w=1280,h=552
func require(_ condition:Bool,_ why:String) {
    if !condition { FileHandle.standardError.write(Data("FAIL \(why)\n".utf8));exit(1) }
}
final class Surface {
    let renderer:SKRenderer
    let pass=MTLRenderPassDescriptor()
    let texture:MTLTexture
    let rect:CGRect
    init(_ scene:SKScene,_ device:MTLDevice) {
        rect=CGRect(origin:.zero,size:scene.size)
        renderer=SKRenderer(device:device)
        renderer.scene=scene
        let desc=MTLTextureDescriptor.texture2DDescriptor(pixelFormat:.bgra8Unorm,width:Int(scene.size.width),height:Int(scene.size.height),mipmapped:false)
        desc.storageMode = .shared
        desc.usage=[.renderTarget,.shaderRead]
        texture=device.makeTexture(descriptor:desc)!
        pass.colorAttachments[0].texture=texture
        pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .store
        pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,0,0)
    }
    func draw(_ cmd:MTLCommandBuffer) {
        renderer.render(withViewport:rect,commandBuffer:cmd,renderPassDescriptor:pass)
    }
    func read(_ memory:UnsafeMutableRawPointer) {
        texture.getBytes(memory,bytesPerRow:texture.width*4,from:MTLRegionMake2D(0,0,texture.width,texture.height),mipmapLevel:0)
    }
    // Composite real premultiplied BGRA readbacks without resampling them.
    func place(_ raw:UnsafeRawPointer,_ dst:UnsafeMutableRawPointer,x:Int,y:Int)->Int {
        let src=raw.assumingMemoryBound(to:UInt32.self)
        let out=dst.assumingMemoryBound(to:UInt32.self)
        let m=texture.width,n=texture.height
        var ink=0
        for j in 0..<n {
            let r=h-n-y+j
            for i in 0..<m {
                let v=src[j*m+i]
                if v==0 { continue }
                require(r>0 && r<h-1 && x+i>0 && x+i<w-1 && i>0 && i<m-1 && j>0 && j<n-1,"clipped ink")
                ink+=1
                let k=r*w+x+i
                let alpha=255-(v>>24)
                if alpha==0 || out[k]==0 { out[k]=v;continue }
                let old=out[k]
                var u:UInt32=0
                for c in stride(from:0,to:32,by:8) {
                    u |= min(255,((v>>c)&255)+((((old>>c)&255)*alpha+127)/255))<<c
                }
                out[k]=u
            }
        }
        return ink
    }
}
