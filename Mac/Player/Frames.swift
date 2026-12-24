import SpriteKit
import Compression

// Mapped sprite data stays compressed on disk. A small texture cache holds the
// active gestures instead of uploading every atlas of every costume on launch.
final class Frames {
    private let bytes: Data
    private let index: [[Int]]
    private let cache=NSCache<NSNumber,SKTexture>()
    let order: [Int]

    init(_ folder: URL, count: Int? = nil) throws {
        bytes=try Data(contentsOf:folder.appendingPathComponent("poses.bin"),options:.alwaysMapped)
        let blocks=try JSONDecoder().decode([[Int]].self,from:Data(contentsOf:folder.appendingPathComponent("index.json")))
        let length=bytes.count
        guard blocks.allSatisfy({ b in
            b.count==4 && b[0]>=0 && b[1]>0 && (1...640).contains(b[2]) && (1...420).contains(b[3])
              && b[0]<=length-b[1]-(count == nil ? (b[2]*b[3]+7)/8 : 0)
        }) else { throw CocoaError(.fileReadCorruptFile) }
        index=blocks
        if let count {
            let mapping=try JSONDecoder().decode([Int].self,from:Data(contentsOf:folder.appendingPathComponent("order.json")))
            guard mapping.count==count, mapping.allSatisfy({ blocks.indices.contains($0) }),
                  blocks.allSatisfy({$0[2]==256 && $0[3]==204}) else { throw CocoaError(.fileReadCorruptFile) }
            order=mapping
        } else { order=Array(blocks.indices) }
        cache.totalCostLimit = count == nil ? 10*1024*1024 : 7*1024*1024
    }

    func hit(_ id:Int, _ x:Int, _ y:Int) -> Bool {
        let b=index[id]
        guard x>=0, y>=0, x<b[2], y<b[3] else { return false }
        let bit=y*b[2]+x
        return bytes[b[0]+b[1]+bit/8] & (1 << (bit%8)) != 0
    }

    subscript(_ n:Int) -> SKTexture {
        let id=order[n], key=NSNumber(value:id)
        if let cached=cache.object(forKey:key) { return cached }
        let b=index[id], w=b[2], h=b[3], size=w*h*4
        var pixels=Data(count:size)
        let produced=pixels.withUnsafeMutableBytes { out in
            bytes.withUnsafeBytes { src in
                compression_decode_buffer(out.baseAddress!.assumingMemoryBound(to:UInt8.self),size,
                    src.baseAddress!.advanced(by:b[0]).assumingMemoryBound(to:UInt8.self),b[1],nil,COMPRESSION_ZLIB)
            }
        }
        guard produced==size, let provider=CGDataProvider(data:pixels as CFData),
              let image=CGImage(width:w,height:h,bitsPerComponent:8,bitsPerPixel:32,bytesPerRow:w*4,
                    space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGBitmapInfo(rawValue:CGImageAlphaInfo.last.rawValue),
                    provider:provider,decode:nil,shouldInterpolate:false,intent:.defaultIntent)
        else { return SKTexture() }
        let t=SKTexture(cgImage:image)
        t.filteringMode = .nearest
        cache.setObject(t,forKey:key,cost:size)
        return t
    }
}
