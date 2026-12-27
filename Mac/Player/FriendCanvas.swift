import Foundation
import CoreGraphics
import zlib

struct FriendBitmap {
    let bytes:Data
    let width,height:Int
    let mask:Frames.Mask
    let premultiplied:Bool

    init?(_ source:Data,width:Int,height:Int,premultiplied:Bool) {
        guard (1...160).contains(width),(1...204).contains(height),source.count==width*height*4 else { return nil }
        self.width=width
        self.height=height
        self.premultiplied=premultiplied
        mask=Frames.Mask(source,width,height)
        bytes=source
    }
}

// Nearest-neighbor sampling is exact except at the ellipse's texel
// boundaries. FSH1 stores only SpriteKit's choices at those boundaries.
// Each 16-bit word is in row-major order before the optional mirror.
final class FriendShadows {
    private var edges=[Int:[UInt16]]()
    convenience init?(resources:URL) {
        guard let bytes=try? Data(contentsOf:resources.appendingPathComponent("Friends/shadow.bits")) else { return nil }
        self.init(data:bytes)
    }

    init?(data:Data) {
        guard data.count==2408,data.starts(with:"FSH1".utf8) else { return nil }
        let valid=data.withUnsafeBytes { raw in
            crc32(0,raw.baseAddress!.assumingMemoryBound(to:UInt8.self),2404)==UInt32(littleEndian:raw.loadUnaligned(fromByteOffset:2404,as:UInt32.self))
        }
        guard valid else { return nil }
        // For this 128×12 texture only these eight radii can straddle
        // the outline. Both directions, center from radius to 160-radius.
        var i=data.startIndex+4
        for r in [8,16,24,40,48,56,72,80] {
            var masks=[UInt16]()
            for _ in 0..<(2*(161-2*r)) {
                masks.append(UInt16(data[i]) | UInt16(data[i+1])<<8)
                i+=2
            }
            edges[r]=masks
        }
    }

    func footprint(center:Int,radius:Int,left:Bool)->[UInt16]? {
        guard radius>0 else { return [] }
        guard center>=radius && center+radius<=160 else { return nil }
        let index=2*(center-radius)+(left ? 1:0)
        let bits=edges[radius]?[index]
        var slots=[UInt16](),bit=0
        for i in 0..<12 {
            let b=(Double(i)-5.5)/6
            func inside(_ u:Int)->Bool {
                let a=(Double(u)-63.5)/64
                return a*a+b*b<=1
            }
            for j in 0..<(2*radius) {
                let n=(2*j+1)*32,u=n/radius
                var ink=inside(u)
                if n%radius==0 && inside(u-1) != ink {
                    guard let bits,bit<16 else { return nil }
                    ink=bits & (1<<bit) != 0
                    bit+=1
                }
                if ink {
                    let x=center-radius+j
                    slots.append(UInt16((184+i)*160+(left ? 159-x:x)))
                }
            }
        }
        return slots
    }
}

final class FriendCanvas {
    let shadows:FriendShadows
    private var pose=[Int]()
    private var facingLeft=false
    private var bitmap:FriendBitmap?
    private var footprint=[UInt16]()
    private(set) var revision=0
    private(set) var image:CGImage?
    var mask:Frames.Mask? { bitmap?.mask }

    init(_ shadows:FriendShadows) { self.shadows=shadows }

    private func makeImage(_ bytes:Data)->CGImage? {
        guard !bytes.isEmpty,let provider=CGDataProvider(data:bytes as CFData) else { return nil }
        return CGImage(width:160,height:204,bitsPerComponent:8,bitsPerPixel:32,bytesPerRow:640,
            space:CGColorSpaceCreateDeviceRGB(),
            bitmapInfo:[.byteOrder32Little,CGBitmapInfo(rawValue:CGImageAlphaInfo.premultipliedFirst.rawValue)],
            provider:provider,decode:nil,shouldInterpolate:false,intent:.defaultIntent)
    }

    func clear() {
        pose=[]
        bitmap=nil
        image=nil
        footprint=[]
    }

    @inline(__always) private static func mul(_ a:Int,_ b:Int)->UInt32 { UInt32((a*b+127)/255) }
    @inline(__always) private static func pixel(_ r:Int,_ g:Int,_ b:Int,_ a:Int,_ premultiplied:Bool)->UInt32 {
        let alpha=premultiplied ? 255:a
        return UInt32(a)<<24 | mul(r,alpha)<<16 | mul(g,alpha)<<8 | mul(b,alpha)
    }
    func draw(_ frames:FriendTiles,_ p:[Int],_ left:Bool)->Bool {
        if pose==p && facingLeft==left { return true }
        if pose.isEmpty || p[3] != pose[3] || p[4] != pose[4] || facingLeft != left {
            guard let mask=shadows.footprint(center:p[3],radius:p[4],left:left) else { return false }
            footprint=mask
        }
        if pose.first != p[0] { bitmap=frames.bitmap(p[0]) }
        guard let bitmap,p[1]>=0,p[2]>=0,p[1]+bitmap.width<=160,p[2]+bitmap.height<=204 else { return false }
        var out=Data(count:160*204*4)
        out.withUnsafeMutableBytes { dst in
            let target=dst.bindMemory(to:UInt32.self)
            let shadow=Self.pixel(38,28,59,p[5],false)
            if shadow != 0 { for i in footprint { target[Int(i)]=shadow } }
            bitmap.bytes.withUnsafeBytes { src in
                let s=src.bindMemory(to:UInt8.self)
                for v in 0..<bitmap.height {
                    let row=(p[2]+v)*160
                    for u in 0..<bitmap.width {
                        let offset=(v*bitmap.width+u)*4
                        let a=Int(s[offset+3])
                        if a==0 { continue }
                        let x=p[1]+u
                        let k=row+(left ? 159-x:x)
                        var color=Self.pixel(Int(s[offset]),Int(s[offset+1]),Int(s[offset+2]),a,bitmap.premultiplied)
                        let back=target[k]
                        if a<255 && back != 0 {
                            for shift in stride(from:0,to:32,by:8) {
                                color += Self.mul(Int((back>>shift)&255),255-a)<<shift
                            }
                        }
                        target[k]=color
                    }
                }
            }
        }
        guard let image=makeImage(out) else { return false }
        self.image=image
        pose=p
        facingLeft=left
        revision &+= 1
        return true
    }
}
