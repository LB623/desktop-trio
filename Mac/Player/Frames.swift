import SpriteKit
import Compression

// A compressed page covers neighbouring poses, never a whole costume.
// Legacy banks stay readable so artists can preview an individual raw render.
final class Frames {
    private struct Sheet:Decodable {
        let version:Int
        let lane:Int?
        let pages:[[Int]]
        let palette:[Int]
    }
    private let bytes:Data
    private let index:[[Int]]
    private let pages:[[Int]]
    private let palette:[UInt32]
    private let lane:Int
    private let cache=NSCache<NSNumber,Tile>()
    private let layered:Bool
    // The active layer pins only one bit per texel. A contact glint can
    // query hundreds of points even after both caches have been evicted.
    struct Mask {
        private let width,height:Int
        private let bits:[UInt8]
        init(_ pixels:Data,_ w:Int,_ h:Int) {
            width=w
            height=h
            var map=[UInt8](repeating:0,count:(w*h+7)/8)
            pixels.withUnsafeBytes { raw in
                let bytes=raw.bindMemory(to:UInt8.self)
                for i in 0..<(w*h) where bytes[4*i+3]>=16 {
                    map[i>>3] |= UInt8(1) << (i&7)
                }
            }
            bits=map
        }
        func contains(_ x:Int,_ y:Int)->Bool {
            guard x>=0,y>=0,x<width,y<height else { return false }
            let i=y*width+x
            return bits[i>>3] & (1 << (i&7)) != 0
        }
    }
    final class Tile {
        let texture:SKTexture
        let mask:Mask?
        init(_ texture:SKTexture,_ mask:Mask?) { self.texture=texture; self.mask=mask }
    }
    // A hand, its prop and the rest of a body can occupy different pages.
    // Share one budget across all costumes, including ones now off stage.
    private final class Page {
        let data:Data
        init(_ data:Data) { self.data=data }
    }
    private static let decoded:NSCache<NSObject,Page> = {
        let cache=NSCache<NSObject,Page>()
        cache.totalCostLimit=24*1024*1024
        return cache
    }()
    private static let ahead=DispatchQueue(label:"workmates.poses",qos:.userInitiated)
    private let pageKeys:[NSObject]
    private let sequential:Bool
    private var lastDrawn = -1
    let order:[Int]

    // Costume pairs share compressed pages, never file paths from JSON.
    // Resolve just the supported siblings while retaining each skin's palette.
    private static func classic(_ path:URL) throws ->URL {
        let folder=path.standardizedFileURL
        let parent=folder.deletingLastPathComponent()
        if folder.lastPathComponent=="night" {
            if parent.lastPathComponent=="Skins",
               ["dali","xiaoman"].contains(parent.deletingLastPathComponent().lastPathComponent),
               parent.deletingLastPathComponent().deletingLastPathComponent().lastPathComponent=="Characters" {
                return parent.appendingPathComponent("classic")
            }
            if ["Show","Events","Hatch"].contains(parent.lastPathComponent) {
                return parent.appendingPathComponent("dali")
            }
        }
        let pickup=folder.lastPathComponent=="Pickup"
        let base=pickup ? parent:folder
        let owner=base.deletingLastPathComponent()
        let root=owner.deletingLastPathComponent()
        func role(_ name:String)->String? { ["night":"dali","star":"xiaoman"][name] }
        let url:URL
        if owner.lastPathComponent=="Toys",let key=role(base.lastPathComponent) {
            url=owner.appendingPathComponent(key)
        } else if let key=role(owner.lastPathComponent),
            (root.lastPathComponent=="Moments" && ["type","cinema","heat","cell","coffee"].contains(base.lastPathComponent)) ||
            (root.lastPathComponent=="Lantern" && [key=="dali" ? "catch":"send","reply"].contains(base.lastPathComponent)) ||
            (root.lastPathComponent=="Visits" && key=="dali" && ["send","catch","reply"].contains(base.lastPathComponent)) {
            url=root.appendingPathComponent(key).appendingPathComponent(base.lastPathComponent)
        } else { throw CocoaError(.fileReadCorruptFile) }
        return pickup ? url.appendingPathComponent("Pickup"):url
    }

    init(_ folder: URL, count: Int? = nil) throws {
        layered=count==nil
        let decoder=JSONDecoder()
        let blocks=try decoder.decode([[Int]].self,from:Data(contentsOf:folder.appendingPathComponent("index.json")))
        let header=folder.appendingPathComponent("pages.json")
        let sheet=FileManager.default.fileExists(atPath:header.path)
            ? try decoder.decode(Sheet.self,from:Data(contentsOf:header)):nil
        lane=sheet?.lane ?? 0
        let source=lane==1 ? try Self.classic(folder):folder
        bytes=try Data(contentsOf:source.appendingPathComponent("poses.bin"),options:.alwaysMapped)
        let length=bytes.count
        guard length>0 else { throw CocoaError(.fileReadCorruptFile) }
        let sheets:[[Int]]
        if let sheet {
            guard !sheet.pages.isEmpty,
                  (sheet.version==1 && sheet.palette.count==255 && sheet.lane==nil) ||
                  (sheet.version==2 && sheet.palette.count==2294 && sheet.lane==nil) ||
                  (sheet.version==3 && sheet.palette.count==8414 && (sheet.lane==0 || sheet.lane==1)),
                  sheet.palette.allSatisfy({ (0..<32768).contains($0) }),
                  sheet.pages.allSatisfy({ p in
                      p.count==3 && p[0]>=0 && (1...length).contains(p[1]) &&
                      p[0]<=length-p[1] && (1...2_097_152).contains(p[2])
                  }) else { throw CocoaError(.fileReadCorruptFile) }
            sheets=sheet.pages
            if sheet.version>=2 {
                // Low codes index opaque colours. Slot zero is the exact
                // transparent bin centre and preserves its invisible RGB.
                palette=[0x00040404]+sheet.palette.map { 0xff000000 | Self.rgb(UInt32($0)) }
            } else { palette=sheet.palette.map { Self.rgb(UInt32($0)) } }
        } else {
            sheets=[]
            palette=[]
        }
        guard !blocks.isEmpty,blocks.allSatisfy({ b in
            guard b.count==4,b[0]>=0,b[1]>=0,(1...640).contains(b[2]),(1...420).contains(b[3]) else { return false }
            let n=b[2]*b[3]
            if !sheets.isEmpty {
                return sheets.indices.contains(b[0]) && b[1]<=sheets[b[0]][2]-1-n
            }
            return b[1]>0 && b[1]<=length && b[0]<=length-b[1]-(count == nil ? (n+7)/8 : 0)
        }) else { throw CocoaError(.fileReadCorruptFile) }
        pages=sheets
        pageKeys=sheets.map { _ in NSObject() }
        sequential=folder.lastPathComponent != "Pickup"
        index=blocks
        if let count {
            let mapping=try decoder.decode([Int].self,from:Data(contentsOf:folder.appendingPathComponent("order.json")))
            guard mapping.count==count, mapping.allSatisfy({ blocks.indices.contains($0) }),
                  blocks.allSatisfy({$0[2]==256 && $0[3]==204}) else { throw CocoaError(.fileReadCorruptFile) }
            order=mapping
        } else { order=Array(blocks.indices) }
        cache.totalCostLimit = count == nil ? 10*1024*1024 : 7*1024*1024
    }

    private func expand(_ offset:Int,_ length:Int,_ size:Int,_ algorithm:compression_algorithm)->Data? {
        var data=Data(count:size)
        let produced=data.withUnsafeMutableBytes { out in
            bytes.withUnsafeBytes { src in
                compression_decode_buffer(out.baseAddress!.assumingMemoryBound(to:UInt8.self),size,
                    src.baseAddress!.advanced(by:offset).assumingMemoryBound(to:UInt8.self),length,nil,algorithm)
            }
        }
        return produced==size ? data : nil
    }

    private func load(_ number:Int)->Data? {
        let key=pageKeys[number]
        if let page=Self.decoded.object(forKey:key) { return page.data }
        let p=pages[number]
        guard let data=expand(p[0],p[1],p[2],COMPRESSION_BROTLI) else { return nil }
        Self.decoded.setObject(Page(data),forKey:key,cost:data.count)
        return data
    }

    // All layered animations already use alpha >= 16 as their click map.
    // The separate boot-aware walking mask is still read by Atlas.
    func hit(_ id:Int, _ x:Int, _ y:Int) -> Bool {
        let b=index[id]
        guard layered,x>=0, y>=0, x<b[2], y<b[3] else { return false }
        let bit=y*b[2]+x
        if pages.isEmpty { return bytes[b[0]+b[1]+bit/8] & (1 << (bit%8)) != 0 }
        return tile(id).mask?.contains(x,y) ?? false
    }

    // Expand the original five-bit colour bin centre to RGBA on Apple Silicon.
    private static func rgb(_ code:UInt32)->UInt32 {
        0x040404 | (code & 31)<<3 | (code & 992)<<6 | (code & 31744)<<9
    }

    // v2 and v3 use one byte per pixel plus alpha and RGB15 exceptions.
    // In a paired page, both skins share codes but have their own exceptions.
    private func indexed(_ page:Data,_ start:Int,_ w:Int,_ h:Int)->Data? {
        let paired=palette.count==8415,limit=paired ? 222:246
        let n=w*h,base=start+4
        guard base+n<=page.count else { return nil }
        var rgba=Data(count:4*n)
        let valid=rgba.withUnsafeMutableBytes { dest in
            page.withUnsafeBytes { source -> Bool in
                let count=Int(source.loadUnaligned(fromByteOffset:start,as:UInt32.self).littleEndian)
                let opacity=base+n+3*count*lane
                var tail=base+n+(paired ? 6:3)*count,rare=0
                guard count<=n,tail<=source.count else { return false }
                let src=source.bindMemory(to:UInt8.self)
                let out=dest.bindMemory(to:UInt32.self)
                @inline(__always) func decode(_ i:Int,_ position:Int)->Bool {
                    let key=Int(src[base+i])
                    if key<=limit {
                        out[position]=palette[key]
                    } else if key==255 {
                        guard rare<count else { return false }
                        let p=opacity+count+2*rare
                        let color=UInt32(src[p]) | UInt32(src[p+1])<<8
                        out[position]=Self.rgb(color) | UInt32(src[opacity+rare])<<24
                        rare+=1
                    } else {
                        guard tail<src.count else { return false }
                        out[position]=palette[limit+1+((key-limit-1)<<8)+Int(src[tail])]
                        tail+=1
                    }
                    return true
                }
                if h%2==0 {
                    for y in stride(from:0,to:n,by:2*w) {
                        for x in 0..<w {
                            let i=y+2*x
                            guard decode(i,y+x),decode(i+1,y+w+x) else { return false }
                        }
                    }
                } else {
                    for i in 0..<n where !decode(i,i) { return false }
                }
                return rare==count
            }
        }
        return valid ? rgba : nil
    }

    func pixels(_ id:Int)->Data? {
        let b=index[id],n=b[2]*b[3]
        if pages.isEmpty { return expand(b[0],b[1],n*4,COMPRESSION_ZLIB) }
        guard let page=load(b[0]) else { return nil }
        let start=b[1]+1
        if page[b[1]]==0 {
            guard start+4*n<=page.count else { return nil }
            return page.subdata(in:start..<(start+4*n))
        }
        if page[b[1]]==4 && palette.count==8415 {
            guard start+8*n<=page.count else { return nil }
            let offset=start+4*n*lane
            return page.subdata(in:offset..<(offset+4*n))
        }
        if (page[b[1]]==2 && palette.count==2295) || (page[b[1]]==3 && palette.count==8415) {
            return indexed(page,start,b[2],b[3])
        }
        guard page[b[1]]==1,palette.count==255,start+2*n<=page.count else { return nil }
        var rgba=Data(count:n*4)
        let valid=rgba.withUnsafeMutableBytes { dest in
            page.withUnsafeBytes { source -> Bool in
                let out=dest.bindMemory(to:UInt32.self)
                let src=source.bindMemory(to:UInt8.self)
                var tail=start+2*n
                for i in 0..<n {
                    let key=Int(src[start+i])
                    let color:UInt32
                    if key==255 {
                        guard tail+2<=src.count else { return false }
                        color=Self.rgb(UInt32(src[tail]) | UInt32(src[tail+1])<<8)
                        tail+=2
                    } else { color=palette[key] }
                    out[i]=color | UInt32(src[start+n+i])<<24
                }
                return true
            }
        }
        return valid ? rgba : nil
    }

    subscript(_ n:Int) -> SKTexture { tile(order[n]).texture }

    func tile(_ id:Int) -> Tile {
        let key=NSNumber(value:id)
        if let cached=cache.object(forKey:key) { return cached }
        let b=index[id], w=b[2], h=b[3], size=w*h*4
        // Only immutable mapped bytes and the thread-safe page cache are
        // touched off the render thread. Never enqueue a texture upload.
        if sequential, b[0] != lastDrawn, pages.indices.contains(b[0]+1) {
            lastDrawn=b[0]
            let next=b[0]+1
            if Self.decoded.object(forKey:pageKeys[next])==nil {
                Self.ahead.async { [weak self] in _=self?.load(next) }
            }
        }
        guard let pixels=pixels(id),let provider=CGDataProvider(data:pixels as CFData),
              let image=CGImage(width:w,height:h,bitsPerComponent:8,bitsPerPixel:32,bytesPerRow:w*4,
                    space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGBitmapInfo(rawValue:CGImageAlphaInfo.last.rawValue),
                    provider:provider,decode:nil,shouldInterpolate:false,intent:.defaultIntent)
        else { return Tile(SKTexture(),nil) }
        let t=SKTexture(cgImage:image)
        t.filteringMode = .nearest
        let item=Tile(t,layered ? Mask(pixels,w,h) : nil)
        cache.setObject(item,forKey:key,cost:size+(layered ? (w*h+7)/8 : 0))
        return item
    }
}
