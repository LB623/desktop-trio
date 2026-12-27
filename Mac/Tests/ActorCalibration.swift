import SpriteKit
import zlib
import Metal

@main enum ActorCalibration {
    static let device=MTLCreateSystemDefaultDevice()!
    static let queue=device.makeCommandQueue()!
    static var charts=[String:[Int]](),seen=Set<String>()
    static var n=0,offsets=0
    static func palette(_ w:Int,_ h:Int)->SKTexture {
        var data=Data()
        for y in 0..<h {
            for x in 0..<w { data.append(contentsOf:[UInt8(x),UInt8(y),255,255]) }
        }
        let cg=CGImage(width:w,height:h,bitsPerComponent:8,bitsPerPixel:32,bytesPerRow:4*w,
            space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGBitmapInfo(rawValue:CGImageAlphaInfo.premultipliedLast.rawValue),
            provider:CGDataProvider(data:data as CFData)!,decode:nil,shouldInterpolate:false,intent:.defaultIntent)!
        let t=SKTexture(cgImage:cg)
        t.filteringMode = .nearest
        return t
    }
    final class Stage {
        let scene:SKScene
        let surface:Surface
        let pivot=SKNode()
        let sprite=SKSpriteNode()
        let width,height,anchor:Int
        init(_ table:Bool) {
            width=table ? 844:1064
            height=table ? 404:348
            anchor=table ? 232:0
            scene=SKScene(size:CGSize(width:width,height:height))
            scene.anchorPoint=CGPoint(x:CGFloat(anchor)/CGFloat(width),y:0)
            scene.backgroundColor = .clear
            scene.scaleMode = .aspectFit
            scene.addChild(pivot)
            pivot.addChild(sprite)
            surface=Surface(scene,device)
        }
        func source(_ w:Int,_ h:Int) {
            sprite.setScale(1)
            sprite.texture=palette(w,h)
            sprite.size=CGSize(width:w,height:h)
        }
        func capture(_ label:String) {
            func q(_ n:CGFloat)->Int { Int((n*256).rounded(.toNearestOrEven)) }
            let x=CGFloat(anchor)+pivot.position.x+sprite.position.x*pivot.xScale
            let y=CGFloat(height)-pivot.position.y-sprite.position.y*pivot.yScale
            let dx=abs(pivot.xScale*sprite.size.width)/2,dy=abs(pivot.yScale*sprite.size.height)/2
            let px=q(x-dx),py=q(y-dy),pw=q(x+dx)-px,ph=q(y+dy)-py
            let tex=sprite.texture!.size(),w=Int(tex.width),h=Int(tex.height)
            let key=[width,w,h,px,py,pw,ph].map(String.init).joined(separator:",")
            if !seen.insert(key).inserted { return }
            let x0=(px+127)/256,x1=(px+pw+127)/256,y0=(py+127)/256,y1=(py+ph+127)/256
            guard x1>x0,y1>y0 else { return }
            let a=x1-x0,b=y1-y0
            autoreleasepool {
                let cmd=queue.makeCommandBuffer()!
                surface.renderer.update(atTime:Double(n)/60)
                surface.draw(cmd);cmd.commit();cmd.waitUntilCompleted()
                require(cmd.status == .completed,"calibration")
                n+=1
                var pixels=[UInt32](repeating:0,count:a*b)
                pixels.withUnsafeMutableBytes {
                    surface.texture.getBytes($0.baseAddress!,bytesPerRow:a*4,from:MTLRegionMake2D(x0,y0,a,b),mipmapLevel:0)
                }
                var map=[Int]()
                for j in y0..<y1 {
                    let vy=min(h-1,max(0,((256*j+128-py)*h)/ph))
                    for i in x0..<x1 {
                        let vx=min(w-1,max(0,((256*i+128-px)*w)/pw))
                        let color=pixels[(j-y0)*a+i-x0]
                        let u=Int((color>>16)&255),v=Int((color>>8)&255)
                        if color>>24==0 { map.append(contentsOf:[j*width+i,-1]) }
                        else if u != vx || v != vy { map.append(contentsOf:[j*width+i,v*w+u]) }
                    }
                }
                charts[key]=map
                offsets+=map.count/2
            }
        }
        func snore() {
            source(24,24)
            for left in [false,true] {
                pivot.position=CGPoint(x:left ? 612:452,y:0)
                pivot.xScale=left ? -1:1
                for i in 0...8192 {
                    let u=Double(i)/8192
                    sprite.position=CGPoint(x:(179+u*30+3*sin(u*6)).rounded(),y:(132+52*u).rounded())
                    sprite.setScale((11+13*u).rounded()/24)
                    if left { sprite.xScale = -sprite.xScale }
                    capture("snore")
                }
            }
        }
        func dreams(_ centers:[Int]) {
            for (w,h) in [(152,124),(104,68)] {
                source(w,h)
                for center in centers {
                    pivot.position=CGPoint(x:center,y:0)
                    sprite.position = .zero
                    for key in 0..<4 {
                        let phase=Double(key)*1.77
                        for i in 1...48 {
                            let t=Double(i)/2,rise=t/24
                            let bob=sin(phase+t*0.039)+0.4*sin(phase*2+t*0.021)
                            pivot.position.y=(204+67+3*bob-22*(1-rise)).rounded()
                            pivot.setScale(rise*(2-rise)+0.092*sin(.pi*rise))
                            capture("dream")
                        }
                    }
                    pivot.setScale(1)
                    for y in 267...275 {
                        for i in 1..<24 {
                            let t=Double(i)/24,ease=t*t*(3-2*t)
                            pivot.position.y=Double(y)+ease*10
                            sprite.setScale(1-0.65*ease)
                            capture("wake")
                        }
                    }
                    sprite.setScale(1)
                }
            }
        }
    }
    @MainActor static func main() throws {
        let workers=Stage(false)
        workers.snore()
        print("sleep",n,charts.count,offsets)
        workers.dreams([532])
        let table=Stage(true)
        table.dreams([122,306,490])
        print("dreams",n,charts.count,offsets)
        var data=Data()
        func put<T:FixedWidthInteger>(_ n:T) {
            withUnsafeBytes(of:n.littleEndian) { data.append(contentsOf:$0) }
        }
        for key in charts.keys.sorted() {
            let t=key.split(separator:",").map { Int($0)! },map=charts[key]!
            put(UInt16(t[0]));put(UInt8(t[1]));put(UInt8(t[2]))
            put(Int32(t[3]));put(Int32(t[4]));put(UInt16(t[5]));put(UInt16(t[6]))
            put(UInt16(map.count/2))
            let x=(t[3]+127)/256,y=(t[4]+127)/256
            let width=(t[3]+t[5]+127)/256-x
            for i in stride(from:0,to:map.count,by:2) {
                let dst=map[i],sample=map[i+1]
                put(UInt16((dst/t[0]-y)*width+dst%t[0]-x))
                put(sample<0 ? UInt16.max:UInt16(sample))
            }
        }
        var size=compressBound(uLong(data.count))
        var compressed=Data(count:Int(size))
        let status=compressed.withUnsafeMutableBytes { dst in
            data.withUnsafeBytes { src in
                compress2(dst.bindMemory(to:UInt8.self).baseAddress!,&size,src.bindMemory(to:UInt8.self).baseAddress!,uLong(src.count),9)
            }
        }
        guard status==Z_OK else { throw CocoaError(.fileWriteUnknown) }
        var file=Data("SMP1".utf8)
        withUnsafeBytes(of:UInt32(data.count).littleEndian) { file.append(contentsOf:$0) }
        file.append(compressed.prefix(Int(size)))
        try file.write(to:URL(fileURLWithPath:CommandLine.arguments[1]),options:.atomic)
        print("bytes",data.count,file.count)
    }
}
