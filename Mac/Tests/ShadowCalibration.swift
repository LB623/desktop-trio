import Foundation
import Metal
import SpriteKit
import zlib

// Generated during packaging, never at login. No character art is involved.
@main enum ShadowCalibration {
    @MainActor static func main() throws {
        let args=CommandLine.arguments
        guard (2...3).contains(args.count),args.count==2 || args[2]=="--all" else {
            print("usage: ShadowCalibration /output/shadow.bits [--all]")
            exit(2)
        }
        let full=args.count==3
        var rgba=Data()
        for y in 0..<12 {
            for x in 0..<128 {
                let a=(Double(x)-63.5)/64,b=(Double(y)-5.5)/6
                rgba.append(contentsOf:a*a+b*b<=1 ? [38,28,59,255]:[0,0,0,0])
            }
        }
        let ellipse=SKTexture(data:rgba,size:CGSize(width:128,height:12))
        ellipse.filteringMode = .nearest
        let scene=SKScene(size:CGSize(width:160,height:204))
        scene.scaleMode = .aspectFit
        scene.backgroundColor = .clear
        let axis=SKNode(),sprite=SKSpriteNode(texture:ellipse)
        axis.position.x=80
        axis.addChild(sprite)
        scene.addChild(axis)
        guard let device=MTLCreateSystemDefaultDevice(),let queue=device.makeCommandQueue() else {
            throw CocoaError(.featureUnsupported)
        }
        let renderer=SKRenderer(device:device)
        renderer.scene=scene
        let desc=MTLTextureDescriptor.texture2DDescriptor(pixelFormat:.bgra8Unorm,width:160,height:204,mipmapped:false)
        desc.storageMode = .shared
        desc.usage=[.renderTarget,.shaderRead]
        guard let texture=device.makeTexture(descriptor:desc) else { throw CocoaError(.featureUnsupported) }
        let pass=MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture=texture
        pass.colorAttachments[0].loadAction = .clear
        pass.colorAttachments[0].storeAction = .store
        pass.colorAttachments[0].clearColor=MTLClearColorMake(0,0,0,0)
        var record=Data("FSH1".utf8),draws=0,words=0
        for r in 1...80 {
            var ties=[Int](),base=[UInt32](repeating:0,count:160*12)
            for i in 0..<12 {
                for j in 0..<(2*r) {
                    let n=(2*j+1)*32,u=n/r
                    let source=(i*128+u)*4+3,k=i*160+j
                    if rgba[source] != 0 { base[k]=0xff261c3b }
                    if n%r==0 && rgba[source] != rgba[source-4] { ties.append(k) }
                }
            }
            guard ties.count<=16 else { throw CocoaError(.fileWriteUnknown) }
            if ties.isEmpty && !full { continue }
            sprite.size=CGSize(width:r*2,height:12)
            for center in r...(160-r) {
                sprite.position=CGPoint(x:center-80,y:14)
                for left in [false,true] {
                    try autoreleasepool {
                        axis.xScale=left ? -1:1
                        guard let cmd=queue.makeCommandBuffer() else { throw CocoaError(.featureUnsupported) }
                        renderer.update(atTime:Double(draws)/60)
                        renderer.render(withViewport:CGRect(origin:.zero,size:scene.size),commandBuffer:cmd,renderPassDescriptor:pass)
                        cmd.commit()
                        cmd.waitUntilCompleted()
                        guard cmd.status == .completed else { throw CocoaError(.featureUnsupported) }
                        var observed=[UInt32](repeating:0,count:160*12)
                        observed.withUnsafeMutableBytes {
                            texture.getBytes($0.baseAddress!,bytesPerRow:640,from:MTLRegionMake2D(0,184,160,12),mipmapLevel:0)
                        }
                        var bits:UInt16=0
                        for i in 0..<12 {
                            for x in 0..<160 {
                                let j=x-(center-r)
                                let offset=i*160+j
                                let pixel=observed[i*160+(left ? 159-x:x)]
                                let expected:UInt32=(j>=0 && j<2*r) ? base[offset]:0
                                if j>=0 && j<2*r,let bit=ties.firstIndex(of:offset),pixel==0 || pixel==0xff261c3b {
                                    if pixel != 0 { bits |= 1<<bit }
                                } else if pixel != expected {
                                    print("Unexpected shadow",r,center,left,x,i,pixel,expected)
                                    throw CocoaError(.fileWriteUnknown)
                                }
                            }
                        }
                        if !ties.isEmpty {
                            record.append(UInt8(truncatingIfNeeded:bits))
                            record.append(UInt8(truncatingIfNeeded:bits>>8))
                            words+=1
                        }
                        draws+=1
                    }
                }
            }
        }
        guard words==1200 else { throw CocoaError(.fileWriteUnknown) }
        let crc=record.withUnsafeBytes { bytes in
            crc32(0,bytes.baseAddress!.assumingMemoryBound(to:UInt8.self),uInt(bytes.count))
        }
        for shift in stride(from:0,to:32,by:8) { record.append(UInt8(truncatingIfNeeded:crc>>shift)) }
        try record.write(to:URL(fileURLWithPath:args[1]),options:.atomic)
        print("FSH1",record.count,"bytes",draws,"projections",words,"boundary masks")
    }
}
