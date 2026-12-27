#if TRIO_TEST_MODULE
@testable import Trio
#endif
import SpriteKit
import zlib

// One snapshot of the visible sprites, preserving the scene's own event
// clock, parent transforms and painter order. No new animation state.
final class SceneCanvas {
    private struct Part:Equatable {
        let texture:SKTexture
        let x,y,width,height:CGFloat
        let flipX,flipY:Bool
        let opacity,depth:CGFloat
        let name:String
        var corrections:Range<Int>?
    }
    private struct Transform {
        let x,y,sx,sy,z,alpha:CGFloat
        func next(_ node:SKNode)->Transform {
            Transform(x:x+node.position.x*sx,y:y-node.position.y*sy,
                      sx:sx*node.xScale,sy:sy*node.yScale,z:z+node.zPosition,alpha:alpha*node.alpha)
        }
    }
    private struct Bitmap {
        let width,height:Int
        let pixels:Data
        init?(_ texture:SKTexture) {
            guard let source=FrameSource.image(for:texture) else { return nil }
            let w=source.width,h=source.height
            var bytes=Data(count:w*h*4)
            let success=bytes.withUnsafeMutableBytes { raw -> Bool in
                guard let data=raw.baseAddress,let context=CGContext(data:data,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,
                        space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:SceneCanvas.format.rawValue) else { return false }
                context.draw(source,in:CGRect(x:0,y:0,width:w,height:h))
                return true
            }
            guard success else { return nil }
            width=w
            height=h
            pixels=bytes
        }
    }
    private static let format:CGBitmapInfo=[.byteOrder32Little,CGBitmapInfo(rawValue:CGImageAlphaInfo.premultipliedFirst.rawValue)]
    private struct SampleKey:Hashable {
        let scene:UInt16,w:UInt8,h:UInt8,x:Int32,y:Int32,pw:UInt16,ph:UInt16
    }
    private struct Samples {
        var selectors=[SampleKey:Range<Int>]()
        var coordinates=[UInt16]()
        init?(_ file:Data) {
            guard (9...1048576).contains(file.count),file.starts(with:"SMP1".utf8) else { return nil }
            let size=file.withUnsafeBytes { Int(UInt32(littleEndian:$0.loadUnaligned(fromByteOffset:4,as:UInt32.self))) }
            guard (18...4194304).contains(size) else { return nil }
            var data=Data(count:size),written=uLongf(size)
            let status=data.withUnsafeMutableBytes { dst in
                file.withUnsafeBytes { src in
                    uncompress(dst.bindMemory(to:UInt8.self).baseAddress!,&written,
                               src.bindMemory(to:UInt8.self).baseAddress!+8,uLong(src.count-8))
                }
            }
            guard status==Z_OK,written==size else { return nil }
            let valid=data.withUnsafeBytes { raw -> Bool in
                var i=0
                func get<T:FixedWidthInteger>()->T {
                    defer { i+=MemoryLayout<T>.size }
                    return T(littleEndian:raw.loadUnaligned(fromByteOffset:i,as:T.self))
                }
                while i<size {
                    guard i+18<=size else { return false }
                    let id=SampleKey(scene:get(),w:get(),h:get(),x:get(),y:get(),pw:get(),ph:get())
                    let n:UInt16=get()
                    guard i+4*Int(n)<=size,selectors[id]==nil else { return false }
                    let start=coordinates.count
                    for _ in 0..<(2*Int(n)) { coordinates.append(get()) }
                    selectors[id]=start..<coordinates.count
                }
                return true
            }
            guard valid else { return nil }
        }
    }
    private static var samples:Samples?
    @discardableResult static func prepare(resources:URL)->Bool {
        let file=resources.appendingPathComponent("SceneSampling.bin")
        samples=(try? Data(contentsOf:file)).flatMap { Samples($0) }
        return samples != nil
    }
    private var previous=[Part]()
    private var active=[ObjectIdentifier:Bitmap]()
    private(set) var reason=""
    private(set) var image:CGImage?
    private(set) var revision=0

    func describe(_ x:Int,_ y:Int)->String {
        previous.filter { $0.x<=CGFloat(x)+10 && $0.y<=CGFloat(y)+10 &&
            $0.x+$0.width>CGFloat(x)-10 && $0.y+$0.height>CGFloat(y)-10
        }.map { "\($0.name) (\($0.x),\($0.y),\($0.width)×\($0.height)) a\($0.opacity) z\($0.depth) f\($0.flipX) src\($0.texture.size())" }.joined(separator:" / ")
    }
    func clear() {
        previous=[]
        active=[:]
        image=nil
    }

    private func add(_ node:SKNode,_ parent:Transform,to parts:inout [Part])->Bool {
        if node.isHidden || node.alpha<=0 || node.xScale==0 || node.yScale==0 { return true }
        guard node.zRotation==0 else { reason="rotation";return false }
        let t=parent.next(node)
        if let s=node as? SKSpriteNode {
            // SKSpriteNode.size already includes the sprite's own scale.
            let w=abs(parent.sx*s.size.width),h=abs(parent.sy*s.size.height)
            if w>0 && h>0 {
                guard s.colorBlendFactor==0 else { reason="tint";return false }
                guard s.blendMode == .alpha,s.shader==nil,s.warpGeometry==nil,
                      s.centerRect==CGRect(x:0,y:0,width:1,height:1),let texture=s.texture,
                      texture.filteringMode == .nearest else { reason="sprite";return false }
                let a=s.anchorPoint
                let x=t.x-w*(t.sx<0 ? 1-a.x:a.x),y=t.y-h*(t.sy<0 ? a.y:1-a.y)
                func vertex(_ n:CGFloat)->CGFloat { (n*256).rounded(.toNearestOrEven)/256 }
                let x0=vertex(x),y0=vertex(y),dx=vertex(x+w)-x0,dy=vertex(y+h)-y0
                parts.append(Part(texture:texture,x:x0,y:y0,width:dx,height:dy,flipX:t.sx<0,flipY:t.sy<0,
                                  opacity:t.alpha,depth:t.z,name:s.name ?? "-"))
            }
        } else if node is SKLabelNode || node is SKShapeNode || node is SKEmitterNode || node is SKCropNode ||
                    node is SKEffectNode || node is SK3DNode || node is SKTileMapNode {
            reason="nonSprite"
            return false
        }
        for child in node.children where !add(child,t,to:&parts) { return false }
        return true
    }

    @inline(__always) private static func attenuate(_ p:UInt32,_ k:UInt32)->UInt32 {
        let pairs:UInt32=0x00ff00ff
        let rb=(p & pairs)*k+0x00800080
        let ag=((p>>8) & pairs)*k+0x00800080
        let r=((rb+((rb>>8)&pairs))>>8)&pairs
        let g=(ag+((ag>>8)&pairs))&0xff00ff00
        return r|g
    }
    @inline(__always) private static func place(_ p:UInt32,_ weight:UInt32,_ dst:UnsafeMutableBufferPointer<UInt32>,_ k:Int) {
        guard p != 0 else { return }
        let a=p>>24
        if weight==255 {
            if a==255 || dst[k]==0 { dst[k]=p }
            else { dst[k]=p+attenuate(dst[k],255-a) }
        } else if dst[k]==0 {
            dst[k]=attenuate(p,weight)
        } else {
            // SpriteKit truncates the vertex alpha to eight bits. Modulate
            // and blend at full precision, rounding only the final result.
            let base=dst[k],back=65025-a*weight
            var out:UInt32=0
            for shift in stride(from:0,to:32,by:8) {
                let f=((p>>shift)&255)*weight*255
                let b=((base>>shift)&255)*back
                out |= ((f+b+32512)/65025)<<shift
            }
            dst[k]=out
        }
    }

    private func paint(_ part:Part,_ bitmap:Bitmap,_ dst:UnsafeMutableBufferPointer<UInt32>,_ width:Int,_ height:Int) {
        let left=max(0,Int(ceil(part.x-0.5))),right=min(width,Int(ceil(part.x+part.width-0.5)))
        let top=max(0,Int(ceil(part.y-0.5))),bottom=min(height,Int(ceil(part.y+part.height-0.5)))
        guard left<right && top<bottom else { return }
        let w=bitmap.width,h=bitmap.height
        let weight=UInt32(Float(part.opacity)*255)
        bitmap.pixels.withUnsafeBytes { bytes in
            let src=bytes.bindMemory(to:UInt32.self)
            if part.width==CGFloat(w) && part.height==CGFloat(h) && part.x.rounded()==part.x && part.y.rounded()==part.y {
                let x0=Int(part.x),y0=Int(part.y)
                for y in top..<bottom {
                    let i=(part.flipY ? h-1-y+y0:y-y0)*w
                    let row=y*width
                    for x in left..<right {
                        let j=part.flipX ? w-1-x+x0:x-x0
                        Self.place(src[i+j],weight,dst,row+x)
                    }
                }
            } else {
                let px=Int(part.x*256),py=Int(part.y*256),pw=Int(part.width*256),ph=Int(part.height*256)
                guard pw>0 && ph>0 else { return }
                let corrections=Self.samples?.coordinates ?? []
                var n=part.corrections?.lowerBound ?? 0
                let end=part.corrections?.upperBound ?? 0
                for y in top..<bottom {
                    let v=y*256+128-py
                    let i=max(0,min(h-1,(part.flipY ? ph-v:v)*h/ph))*w
                    for x in left..<right {
                        let u=x*256+128-px
                        let j=max(0,min(w-1,(part.flipX ? pw-u:u)*w/pw))
                        let k=y*width+x
                        if n+1<end && corrections[n]==(y-top)*(right-left)+x-left {
                            let index=Int(corrections[n+1])
                            if src.indices.contains(index) { Self.place(src[index],weight,dst,k) }
                            n+=2
                        } else { Self.place(src[i+j],weight,dst,k) }
                    }
                }
            }
        }
    }

    // The window can ask for a stable handoff point without touching any
    // asset, advancing the scene clock or walking the sprite hierarchy.
    static func eligible(_ scene:SKScene)->Bool {
        guard scene.camera==nil else { return false }
        if let stage=scene as? Stage {
            return stage.locator.target==nil && (samples != nil || (stage.state.motion != .nap && stage.state.motion != .wake)) &&
                stage.palm==nil && !stage.echoes.active && stage.sparks.isHidden && !stage.toy.recovering
        }
        if let table=scene as? Theatre {
            return table.locator.target==nil && (samples != nil || (table.clock.beat != .nap && table.clock.beat != .rise)) &&
                !table.feedback && !table.choosingGlow && !table.echoes.active &&
                !table.players.values.contains(where:{ $0.recovering })
        }
        return false
    }

    @discardableResult func project(_ scene:SKScene,scale:CGFloat)->Bool {
        reason=""
        guard scale==2,Self.eligible(scene) else { reason="gesture";return false }
        let size=scene.size
        let width=Int(size.width),height=Int(size.height)
        guard (1...2048).contains(width),(1...1024).contains(height) else { reason="size";return false }
        let start=Transform(x:(size.width*scene.anchorPoint.x).rounded(),y:(size.height*(1-scene.anchorPoint.y)).rounded(),
                            sx:1,sy:1,z:0,alpha:1)
        var parts=[Part]()
        for child in scene.children where !add(child,start,to:&parts) { return false }
        for i in parts.indices {
            let p=parts[i],size=p.texture.size()
            if p.width==size.width && p.height==size.height && p.x==p.x.rounded() && p.y==p.y.rounded() { continue }
            if size==CGSize(width:10,height:10) && (p.width==10 || p.width==8) { continue }
            guard !p.flipX,!p.flipY,p.x>=0,p.y>=0,p.x+p.width<=CGFloat(width),p.y+p.height<=CGFloat(height),
                  p.width<256,p.height<256,size.width<256,size.height<256 else { reason="resize";return false }
            let key=SampleKey(scene:UInt16(width),w:UInt8(size.width),h:UInt8(size.height),
                              x:Int32(p.x*256),y:Int32(p.y*256),pw:UInt16(p.width*256),ph:UInt16(p.height*256))
            guard let region=Self.samples?.selectors[key] else { reason="sampling";return false }
            parts[i].corrections=region
        }
        parts.sort { $0.depth<$1.depth }
        if image?.width==width && image?.height==height && previous==parts { return true }
        let sizeInBytes=width*height*4
        guard let p=mmap(nil,sizeInBytes,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANON,-1,0),p != MAP_FAILED else { return false }
        guard let provider=CGDataProvider(dataInfo:nil,data:p,size:sizeInBytes,releaseData:{ _,bytes,n in
            munmap(UnsafeMutableRawPointer(mutating:bytes),n)
        }) else { munmap(p,sizeInBytes);return false }
        let dst=UnsafeMutableBufferPointer(start:p.bindMemory(to:UInt32.self,capacity:width*height),count:width*height)
        var next=[ObjectIdentifier:Bitmap]()
        for part in parts {
            let key=ObjectIdentifier(part.texture)
            guard let bitmap=next[key] ?? active[key] ?? Bitmap(part.texture) else { return false }
            next[key]=bitmap
            paint(part,bitmap,dst,width,height)
        }
        guard let image=CGImage(width:width,height:height,bitsPerComponent:8,bitsPerPixel:32,bytesPerRow:width*4,
                    space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:Self.format,provider:provider,decode:nil,
                    shouldInterpolate:false,intent:.defaultIntent) else { reason="image";return false }
        self.image=image
        previous=parts
        active=next
        revision &+= 1
        return true
    }
}
