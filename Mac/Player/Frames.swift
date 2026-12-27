import SpriteKit
import Compression
import zlib
import ObjectiveC

// Recovering a texture with cgImage() can submit an implicit Metal readback.
// Keep its original immutable image for as long as this texture is alive.
// Neither the pose bank nor a separate image cache owns the extra reference.
final class FrameSource {
    private static var key:UInt8=0
    private let image:CGImage
    private init(_ image:CGImage) { self.image=image }

    private static func attach(_ texture:SKTexture,_ image:CGImage?)->SKTexture {
        if let image {
            objc_setAssociatedObject(texture,&key,FrameSource(image),.OBJC_ASSOCIATION_RETAIN_NONATOMIC)
        }
        return texture
    }
    static func image(for texture:SKTexture)->CGImage? {
        (objc_getAssociatedObject(texture,&key) as? FrameSource)?.image
    }
    static func texture(cgImage:CGImage)->SKTexture {
        attach(SKTexture(cgImage:cgImage),cgImage)
    }
    static func texture(image:NSImage)->SKTexture {
        attach(SKTexture(image:image),image.cgImage(forProposedRect:nil,context:nil,hints:nil))
    }
    static func texture(data:Data,size:CGSize)->SKTexture {
        let texture=SKTexture(data:data,size:size)
        // SKTexture(data:) starts at the lower left, unlike CGImage.
        let stride=Int(size.width)*4
        var rows=Data()
        for y in (0..<Int(size.height)).reversed() {
            rows.append(data[(y*stride)..<((y+1)*stride)])
        }
        guard let provider=CGDataProvider(data:rows as CFData) else { return texture }
        let image=CGImage(width:Int(size.width),height:Int(size.height),bitsPerComponent:8,bitsPerPixel:32,
                          bytesPerRow:4*Int(size.width),space:CGColorSpaceCreateDeviceRGB(),
                          bitmapInfo:CGBitmapInfo(rawValue:CGImageAlphaInfo.premultipliedLast.rawValue),
                          provider:provider,decode:nil,shouldInterpolate:false,intent:.defaultIntent)
        return attach(texture,image)
    }
}

// A compressed page covers neighbouring poses, never a whole costume.
// Legacy banks stay readable so artists can preview an individual raw render.
final class Frames {
    private struct Sheet:Decodable {
        let version:Int
        let lane:Int?
        let shared:Int?
        let pages:[[Int]]
        let palette:[Int]
    }
    private let bytes:Data
    private let shared:Data
    private let borrowed:Int
    // Read each four-integer index record into the same contiguous array.
    // A separate heap allocation per pose used to outlive every visit.
    struct Block:Decodable {
        private let pageID,position:UInt32
        private let w,h:UInt16
        var page:Int { Int(pageID) }
        var offset:Int { Int(position) }
        var width:Int { Int(w) }
        var height:Int { Int(h) }
        init(_ word:UInt64) {
            pageID=UInt32(word>>40)
            position=UInt32((word>>19)&0x1fffff)
            w=UInt16((word>>9)&1023)
            h=UInt16(word&511)
        }
        init(from decoder:Decoder) throws {
            var row=try decoder.unkeyedContainer()
            pageID=try row.decode(UInt32.self)
            position=try row.decode(UInt32.self)
            w=try row.decode(UInt16.self)
            h=try row.decode(UInt16.self)
            guard row.isAtEnd else { throw CocoaError(.fileReadCorruptFile) }
        }
    }
    // IDX1 keeps the six byte planes file-backed. Each pose is independently
    // addressable, including a night pose sharing its page with another bank.
    struct Directory:Decodable,RandomAccessCollection {
        private let rows:[Block]
        private let storage:Data?
        var startIndex:Int { 0 }
        let endIndex:Int
        var packed:Bool { storage != nil }

        subscript(i:Int)->Block {
            guard let storage else { return rows[i] }
            precondition(indices.contains(i))
            return storage.withUnsafeBytes { raw in
                let p=raw.baseAddress!.advanced(by:16+i).assumingMemoryBound(to:UInt8.self)
                let low=UInt64(p[0]) | UInt64(p[endIndex])<<8
                let mid=UInt64(p[2*endIndex]) | UInt64(p[3*endIndex])<<8
                let high=UInt64(p[4*endIndex]) | UInt64(p[5*endIndex])<<8
                return Block(low | mid<<16 | high<<32)
            }
        }
        init(from decoder:Decoder) throws {
            var list=try decoder.unkeyedContainer()
            var rows=[Block]()
            rows.reserveCapacity(list.count ?? 0)
            while !list.isAtEnd { rows.append(try list.decode(Block.self)) }
            self.rows=rows
            endIndex=rows.count
            storage=nil
        }
        init(_ folder:URL,metadata:Data?,version:Int?,pages:Int) throws {
            let file=folder.appendingPathComponent("index.bin")
            guard FileManager.default.fileExists(atPath:file.path) else {
                let data=try Data(contentsOf:folder.appendingPathComponent("index.json"))
                self=try JSONDecoder().decode(Self.self,from:data)
                return
            }
            // A corrupt binary must not resurrect a stale JSON index.
            let data=try Data(contentsOf:file,options:.alwaysMapped)
            guard let metadata,version==7 || version==8,(1...256).contains(pages),
                  data.count>=16,data.count<=UInt32.max,metadata.count<=UInt32.max,
                  data.starts(with:"IDX1".utf8) else { throw CocoaError(.fileReadCorruptFile) }
            endIndex=try data.withUnsafeBytes { raw in
                func word(_ i:Int)->UInt32 {
                    UInt32(littleEndian:raw.loadUnaligned(fromByteOffset:i,as:UInt32.self))
                }
                let count=Int(word(4))
                guard count>0,16+6*count==data.count,
                      metadata.withUnsafeBytes({ crc32(0,$0.bindMemory(to:UInt8.self).baseAddress!,UInt32($0.count)) })==word(8),
                      crc32(0,raw.bindMemory(to:UInt8.self).baseAddress!+16,UInt32(data.count-16))==word(12)
                else { throw CocoaError(.fileReadCorruptFile) }
                return count
            }
            storage=data
            rows=[]
        }
    }
    private let index:Directory
    private let pages:[[Int]]
    private let palette:[UInt32]
    private let neighbors:Neighbors?
    private let lane:Int
    private let shortCodes:Bool
    private let drawings,segmented:Bool
    private typealias Replay = @convention(c) (UnsafeRawPointer,Int,UInt32,Int32,Int32,UnsafeMutableRawPointer)->Bool
    // The application only loads its own signed framework. CLI checks use
    // the local build, or explicitly point to the release under comparison.
    private static let replay:Replay? = {
        let library:URL
#if TRIO_APPLICATION
        guard let frameworks=Bundle.main.privateFrameworksURL else { return nil }
        library=frameworks.appendingPathComponent("libTrioInk.dylib")
#else
        if let file=ProcessInfo.processInfo.environment["TRIO_INK_LIBRARY"] {
            library=URL(fileURLWithPath:file)
        } else if FileManager.default.fileExists(atPath:"底下那仨.app/Contents/Frameworks/libTrioInk.dylib") {
            library=URL(fileURLWithPath:"底下那仨.app/Contents/Frameworks/libTrioInk.dylib")
        } else {
            library=URL(fileURLWithPath:"Player",isDirectory:true).resolvingSymlinksInPath()
                .deletingLastPathComponent()
                .appendingPathComponent(".build/Ink/libTrioInk.dylib")
        }
#endif
        guard let handle=dlopen(library.path,RTLD_NOW|RTLD_LOCAL),
              let render=dlsym(handle,"TrioReplay") else { return nil }
        return unsafeBitCast(render,to:Replay.self)
    }()
    // Budget the recently used animations together. Keeping a separate
    // 10 MiB allowance for every past scene retains entire costume changes.
    private typealias Tiles=NSCache<NSNumber,Tile>
    private static let recent:NSCache<NSObject,Tiles> = {
        let store=NSCache<NSObject,Tiles>()
        store.countLimit=12
        return store
    }()
    private let bankKey=NSObject()

    // A loop may outlive both the two-pose texture cache and the prepared
    // layers. The token distinguishes costumes and rebuilt banks without
    // keeping the bank or any of its textures alive.
    struct CycleKey:Hashable {
        let bank:NSObject,id:Int
    }
    struct Packet {
        let bytes:Data
        let length:Int
    }
    final class CyclePool {
        static let capacity=512*1024
        private struct Entry {
            let page,start,count,length:Int
        }
        private final class Page {
            let bytes:NSPurgeableData
            var used=0,keys=[CycleKey]()
            init?() {
                guard let storage=NSPurgeableData(length:CyclePool.capacity) else { return nil }
                bytes=storage
            }
        }
        // 4.5 MiB of discardable bytes plus one shared 512 KiB predecessor budget.
        private var pages=[Page?](repeating:nil,count:9)
        private var cursor=0
        private var entries=[CycleKey:Entry]()
        private let gate=NSLock()
        // An old preparation may finish after the theatre has closed.
        private var generation:UInt64=0
        var epoch:UInt64 {
            gate.lock();defer { gate.unlock() }
            return generation
        }
        private var bases=[(key:CycleKey,part:Int,rgba:Data)]()
        func previous(_ key:CycleKey)->Data? {
            gate.lock();defer { gate.unlock() }
            return bases.last(where:{ $0.key==key })?.rgba
        }
        func keep(_ key:CycleKey,_ part:Int,_ rgba:Data,_ epoch:UInt64,restored:Bool=false) {
            guard rgba.count<=Self.capacity else { return }
            gate.lock();defer { gate.unlock() }
            guard epoch==generation else { return }
#if TRIO_CYCLE_TEST
            if restored { hits+=1 }
#endif
            if let i=bases.lastIndex(where:{ $0.key.bank === key.bank && $0.part==part }) {
                bases.remove(at:i)
            }
            var count=bases.reduce(rgba.count) { $0+$1.rgba.count }
            while count>Self.capacity { count-=bases.removeFirst().rgba.count }
            bases.append((key,part,rgba))
        }
        func reset() {
            gate.lock();defer { gate.unlock() }
            generation &+= 1
            pages=[Page?](repeating:nil,count:pages.count)
            entries.removeAll()
            bases.removeAll()
            cursor=0
        }
        private func drop(_ i:Int) {
            guard let page=pages[i] else { return }
            for key in page.keys { entries.removeValue(forKey:key) }
            pages[i]=nil
        }
        func find(_ key:CycleKey)->Packet? {
            gate.lock();defer { gate.unlock() }
            guard let e=entries[key],let page=pages[e.page] else { return nil }
            guard page.bytes.beginContentAccess() else { drop(e.page);return nil }
            defer { page.bytes.endContentAccess() }
            // Copy only the compressed packet. A painter never holds the
            // lock while decoding or a pointer into a page after release.
            return Packet(bytes:Data(bytes:page.bytes.bytes.advanced(by:e.start),count:e.count),length:e.length)
        }
        func save(_ key:CycleKey,_ source:UnsafeRawPointer,_ count:Int,_ length:Int,_ epoch:UInt64) {
            guard count>0,count<=Self.capacity else { return }
            gate.lock();defer { gate.unlock() }
            guard epoch==generation,entries[key]==nil else { return }
            if let page=pages[cursor],page.used+count>Self.capacity || page.keys.count>=384 {
                cursor=(cursor+1)%pages.count
                drop(cursor)
            }
            if let page=pages[cursor],!page.bytes.beginContentAccess() { drop(cursor) }
            // A new NSPurgeableData starts with its content acquired.
            if pages[cursor]==nil { pages[cursor]=Page() }
            guard let page=pages[cursor] else { return }
            defer { page.bytes.endContentAccess() }
            page.bytes.mutableBytes.advanced(by:page.used).copyMemory(from:source,byteCount:count)
            entries[key]=Entry(page:cursor,start:page.used,count:count,length:length)
            page.keys.append(key)
            page.used+=count
#if TRIO_CYCLE_TEST
            writes+=1
#endif
        }
#if TRIO_CYCLE_TEST
        private var hits=0,writes=0
        var status:CycleStatus {
            gate.lock();defer { gate.unlock() }
            return (pages.compactMap({ $0 }).count,pages.reduce(0) { $0+($1?.used ?? 0) },
                    bases.reduce(0) { $0+$1.rgba.count },hits,writes)
        }
        func purge()->Int {
            gate.lock();defer { gate.unlock() }
            bases.removeAll()
            var count=0
            for case let page? in pages where page.bytes.beginContentAccess() {
                page.bytes.discardContentIfPossible()
                precondition(page.bytes.beginContentAccess(),"discarded a pinned page")
                page.bytes.endContentAccess()
                page.bytes.endContentAccess()
                page.bytes.discardContentIfPossible()
                count+=1
            }
            return count
        }
#endif
    }
    private static let cycles=CyclePool()
#if TRIO_CYCLE_TEST
    typealias CycleStatus=(pages:Int,bytes:Int,refs:Int,hits:Int,writes:Int)
    @discardableResult static func purgeCycles()->Int { cycles.purge() }
    static var cycleStatus:CycleStatus { cycles.status }
#endif

    // For each requested pose we record a single immutable predecessor.
    // Missing frames, pauses and speculative work may skip past it.
    typealias LoopItem=(name:String,id:Int,x:Int,y:Int)
    private struct Step {
        let part,id,dx,dy:Int
    }
    private final class Repeats {
        let path:[Int:Step]
        private let gate=NSLock()
        private var oversized=Set<Int>()
        init(_ loop:[LoopItem]) {
            var plan=[Int:Step]()
            let groups=Dictionary(grouping:loop,by:{ $0.name })
            // A cel may be shared between tracks, e.g. bonus and normal
            // cards. Pick its predecessor in the same order at each launch.
            for (part,name) in groups.keys.sorted().enumerated() {
                guard let items=groups[name],var last=items.last else { continue }
                for next in items {
                    if next.id != last.id {
                        plan[next.id]=Step(part:part,id:last.id,dx:next.x-last.x,dy:next.y-last.y)
                    }
                    last=next
                }
            }
            path=plan
        }
        func admit(_ id:Int)->Bool {
            gate.lock();defer { gate.unlock() }
            return !oversized.contains(id)
        }
        func skip(_ id:Int) {
            gate.lock();oversized.insert(id);gate.unlock()
        }
    }
    private let repeats:Repeats?

    static func clearCycle() { cycles.reset() }

    private typealias Pixel=SIMD4<UInt8>

    // Align by the complete, uncropped track coordinates. Transparent pixels
    // are included, with the original bytes preserved behind zero alpha.
    private func aligned(_ b:Block,_ step:Step,_ prior:Data)->Data {
        let a=index[step.id],dx=step.dx,dy=step.dy
        if dx==0 && dy==0 && a.width==b.width && a.height==b.height { return prior }
        let left=max(0,-dx),top=max(0,-dy)
        let right=min(b.width,a.width-dx),bottom=min(b.height,a.height-dy)
        var result=Data(count:b.width*b.height*4)
        guard right>left,bottom>top else { return result }
        result.withUnsafeMutableBytes { dst in
            prior.withUnsafeBytes { src in
                for y in top..<bottom {
                    let start=(y+dy)*a.width+left+dx
                    let dest=y*b.width+left
                    (dst.baseAddress!+dest*4).copyMemory(from:src.baseAddress!+start*4,byteCount:(right-left)*4)
                }
            }
        }
        return result
    }

    // One bit per changed pixel, followed in scan order by four wrapping
    // channel differences. Padding to 32 bits aligns the SIMD4 payload.
    private static func save(_ key:CycleKey,_ bytes:Data,_ prior:Data,_ epoch:UInt64)->Bool {
        let n=bytes.count/4,offset=(n+31)/32
        var record=Data(count:(offset+n)*4)
        let length=record.withUnsafeMutableBytes { data in
            let mask=UnsafeMutableRawBufferPointer(rebasing:data[0..<(offset*4)]).bindMemory(to:UInt32.self)
            let diff=UnsafeMutableRawBufferPointer(rebasing:data[(offset*4)..<data.count]).bindMemory(to:Pixel.self)
            return bytes.withUnsafeBytes { dst in
                prior.withUnsafeBytes { src in
                    let a=src.bindMemory(to:Pixel.self),b=dst.bindMemory(to:Pixel.self)
                    var j=0
                    for i in 0..<n where a[i] != b[i] {
                        mask[i>>5] |= 1 &<< i
                        diff[j]=b[i] &- a[i]
                        j+=1
                    }
                    return (offset+j)*4
                }
            }
        }
        let cap=min(48*1024,bytes.count/2)
        let packet=UnsafeMutablePointer<UInt8>.allocate(capacity:cap)
        defer { packet.deallocate() }
        let count=record.withUnsafeBytes { data in
            compression_encode_buffer(packet,cap,data.bindMemory(to:UInt8.self).baseAddress!,length,nil,COMPRESSION_LZFSE)
        }
        guard count>0 else { return false }
        cycles.save(key,packet,count,length,epoch)
        return true
    }

    private static func apply(_ packet:Packet,to rgba:inout Data)->Bool {
        let n=rgba.count/4,offset=(n+31)/32
        guard packet.length>=4*offset,packet.length<=4*(offset+n),packet.length%4==0 else { return false }
        var record=Data(count:packet.length)
        return record.withUnsafeMutableBytes { data in
            let bytes=packet.bytes.withUnsafeBytes { src in
                compression_decode_buffer(data.bindMemory(to:UInt8.self).baseAddress!,data.count,
                                          src.bindMemory(to:UInt8.self).baseAddress!,src.count,nil,COMPRESSION_LZFSE)
            }
            guard bytes==packet.length else { return false }
            let mask=UnsafeMutableRawBufferPointer(rebasing:data[0..<(offset*4)]).bindMemory(to:UInt32.self)
            let diff=UnsafeMutableRawBufferPointer(rebasing:data[(offset*4)..<bytes]).bindMemory(to:Pixel.self)
            return rgba.withUnsafeMutableBytes { dst in
                let pixels=dst.bindMemory(to:Pixel.self)
                var j=0
                for row in 0..<offset {
                    var word=mask[row]
                    while word != 0 {
                        let i=row*32+word.trailingZeroBitCount
                        guard i<n,j<diff.count else { return false }
                        pixels[i] &+= diff[j]
                        word &= word-1
                        j+=1
                    }
                }
                return j==diff.count
            }
        }
    }

    private func reusable(_ id:Int,epoch:UInt64?=nil)->Data? {
        guard let repeats,let step=repeats.path[id] else { return pixels(id) }
        let b=index[id],size=b.width*b.height*4
        guard size>=4096,size<=160*1024 else { return pixels(id) }
        let current=epoch ?? Self.cycles.epoch
        let key=CycleKey(bank:bankKey,id:id)
        let previous=Self.cycles.previous(CycleKey(bank:bankKey,id:step.id))
        if let previous,let packet=Self.cycles.find(key) {
            var output=aligned(b,step,previous)
            if Self.apply(packet,to:&output) {
                Self.cycles.keep(key,step.part,output,current,restored:true)
                return output
            }
        }
        guard let rgba=pixels(id) else { return nil }
        if let previous,repeats.admit(id),!Self.save(key,rgba,aligned(b,step,previous),current) { repeats.skip(id) }
        Self.cycles.keep(key,step.part,rgba,current)
        return rgba
    }

    // Painters share only immutable bank bytes and locked caches. Each
    // pending layer still requests the exact tile for its own beat.
    private final class Layer {
        let id:Int
        private let mutex=NSLock()
        private var pixels:Data?
        init(_ id:Int) { self.id=id }
        func resolve(_ bank:Frames,epoch:UInt64?=nil)->Data? {
            mutex.lock()
            defer { mutex.unlock() }
            if pixels==nil { pixels=bank.reusable(id,epoch:epoch) }
            return pixels
        }
    }
    private final class Preparation {
        let layers:[Layer]
        init(_ layers:[Layer]) { self.layers=layers }
    }
    private static let painters:OperationQueue = {
        let queue=OperationQueue()
        queue.name="workmates.ink"
        queue.qualityOfService = .userInitiated
        queue.maxConcurrentOperationCount=4
        return queue
    }()
    // Hold the next requested pose until it is replaced or falls out of
    // the budget. A cost-based NSCache can evict the just-submitted job
    // while retaining larger, inactive scenes. Workers keep only weak
    // references until they start, so eviction also cancels queued work.
    private static let preparationLock=NSLock()
    private static var prepared=[(key:NSObject,job:Preparation,cost:Int)]()
    private static func preparation(for key:NSObject)->Preparation? {
        preparationLock.lock()
        defer { preparationLock.unlock() }
        guard let i=prepared.lastIndex(where:{ $0.key === key }) else { return nil }
        if i != prepared.count-1 {
            let entry=prepared.remove(at:i)
            prepared.append(entry)
        }
        return prepared.last?.job
    }
    private static func replacePreparation(_ key:NSObject,with job:Preparation?=nil,cost:Int=0) {
        preparationLock.lock()
        defer { preparationLock.unlock() }
        if let i=prepared.lastIndex(where:{ $0.key === key }) { prepared.remove(at:i) }
        let limit=2*1024*1024
        guard let job,cost<=limit else { return }
        var bytes=cost
        for entry in prepared { bytes+=entry.cost }
        while prepared.count>=12 || bytes>limit {
            bytes-=prepared.removeFirst().cost
        }
        prepared.append((key,job,cost))
    }
    func prepare(_ ids:[Int]) {
        guard drawings,!ids.isEmpty else { return }
        let cached=Self.recent.object(forKey:bankKey)
        let previous=Self.preparation(for:bankKey)
        var cost=0,layers=[Layer]()
        for id in ids where cached?.object(forKey:NSNumber(value:id))==nil {
            let block=index[id], size=4*block.width*block.height
            if cost+size>512*1024 || layers.contains(where:{ $0.id==id }) { continue }
            cost+=size
            layers.append(previous?.layers.first(where:{ $0.id==id }) ?? Layer(id))
        }
        if layers.isEmpty {
            if previous != nil { Self.replacePreparation(bankKey) }
            return
        }
        if layers.elementsEqual(previous?.layers ?? [],by:{ $0 === $1 }) { return }
        let job=Preparation(layers)
        Self.replacePreparation(bankKey,with:job,cost:cost)
        let epoch=repeats != nil ? Self.cycles.epoch:nil
        Self.painters.addOperation { [weak self, weak job] in
            guard let self,let job else { return }
            for layer in job.layers { _=layer.resolve(self,epoch:epoch) }
        }
    }
    private func preparedPixels(_ id:Int)->Data? {
        if drawings,let job=Self.preparation(for:bankKey),
           let layer=job.layers.first(where:{ $0.id==id }) { return layer.resolve(self) }
        return reusable(id)
    }

    private func textures()->Tiles {
        if let tiles=Self.recent.object(forKey:bankKey) { return tiles }
        let tiles=Tiles()
        // A standing worker uses 256×204×4 bytes. Two complete poses
        // fit, with room for the masks of smaller foreground layers.
        tiles.totalCostLimit=512*1024
        Self.recent.setObject(tiles,forKey:bankKey)
        return tiles
    }

    func discardTextures() {
        Self.recent.removeObject(forKey:bankKey)
        Self.replacePreparation(bankKey)
        lastDrawn = -1
    }
    deinit { discardTextures() }
    private let layered:Bool
    // The active layer pins only one bit per texel. A contact glint can
    // query hundreds of points even after both caches have been evicted.
    struct Mask {
        private let width,height:Int
        let bits:[UInt8] // Identical byte layout to the original bank's packed hit map.
        init(bits:[UInt8],width:Int,height:Int) {
            precondition(bits.count==(width*height+7)/8)
            self.width=width
            self.height=height
            self.bits=bits
        }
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
    // Keep the most recently read pages. A cost-only cache can evict a
    // just-decoded page on every frame when several actors change poses.
    // Each page is validated at <= 2 MiB. Never hold the lock while decoding.
#if TRIO_SOLO
    // One companion and its next page. The largest supported page
    // must fit even if the bank has only a single, oversized drawing.
    private static let pageLimit=2*1024*1024
#else
    private static let pageLimit=7*1024*1024
#endif
    private static let pageLock=NSLock()
    private static var decoded=[(key:NSObject,data:Data)]()
    private static func cached(_ key:NSObject)->Data? {
        pageLock.lock()
        defer { pageLock.unlock() }
        guard let i=decoded.lastIndex(where:{ $0.key==key }) else { return nil }
        if i != decoded.count-1 {
            let page=decoded.remove(at:i)
            decoded.append(page)
        }
        return decoded.last?.data
    }
    private static func remember(_ key:NSObject,_ data:Data) {
        pageLock.lock()
        defer { pageLock.unlock() }
        // A prefetch and the foreground may finish the same page together.
        if decoded.contains(where:{ $0.key==key }) { return }
        // Keep a whole prefetched page, even for large paired motion
        // banks. Do not let a run of those pages pin 32 MiB afterwards.
        var bytes=data.count
        for item in decoded { bytes+=item.data.count }
        while decoded.count>=12 || bytes>pageLimit {
            bytes-=decoded.removeFirst().data.count
        }
        decoded.append((key,data))
    }
    private static let ahead=DispatchQueue(label:"workmates.poses",qos:.userInitiated)
    private let pageKeys:[NSObject]
    private let sequential:Bool
    private var lastDrawn = -1
    // Layered poses already use their tile ID. Only a standalone actor
    // has a frame-to-tile map; don't allocate an identity array per book.
    struct Order:RandomAccessCollection,Equatable {
        let startIndex=0
        let endIndex:Int
        private let mapping:[Int]?
        init(count:Int,mapping:[Int]?=nil) {
            endIndex=count
            self.mapping=mapping
        }
        subscript(_ position:Int)->Int { mapping?[position] ?? position }
    }
    let order:Order

    // Costume pairs share compressed pages, never file paths from JSON.
    // Resolve just the supported siblings while retaining each skin's palette.
    private static func classic(_ path:URL) throws ->URL {
        let folder=path.standardizedFileURL
        let parent=folder.deletingLastPathComponent()
        let roles=["night":"dali","star":"xiaoman","indigo":"aliu","ember":"laojiao"]
        if folder.lastPathComponent=="night",parent.lastPathComponent=="Skins",
           roles.values.contains(parent.deletingLastPathComponent().lastPathComponent),
           parent.deletingLastPathComponent().deletingLastPathComponent().lastPathComponent=="Characters" {
            return parent.appendingPathComponent("classic")
        }
        if let key=roles[folder.lastPathComponent],key != "xiaoman",
           ["Show","Events","Hatch"].contains(parent.lastPathComponent) {
            return parent.appendingPathComponent(key)
        }
        let pickup=folder.lastPathComponent=="Pickup"
        let base=pickup ? parent:folder
        let owner=base.deletingLastPathComponent()
        let root=owner.deletingLastPathComponent()
        let url:URL
        if owner.lastPathComponent=="Toys",let key=roles[base.lastPathComponent] {
            url=owner.appendingPathComponent(key)
        } else if let key=roles[owner.lastPathComponent],
            (root.lastPathComponent=="Moments" && ["type","cinema","heat","cell","coffee"].contains(base.lastPathComponent)) ||
            (root.lastPathComponent=="Lantern" && ["dali","xiaoman"].contains(key) &&
             [key=="dali" ? "catch":"send","reply"].contains(base.lastPathComponent)) ||
            (root.lastPathComponent=="Visits" && key != "xiaoman" && ["send","catch","reply"].contains(base.lastPathComponent)) {
            url=root.appendingPathComponent(key).appendingPathComponent(base.lastPathComponent)
        } else { throw CocoaError(.fileReadCorruptFile) }
        return pickup ? url.appendingPathComponent("Pickup"):url
    }

    // A throw reuses the beginning of a solo trick. A return throw can
    // reuse a catch. There are no paths in the sheet and no chained reads.
    private static func opening(_ folder:URL) throws ->URL {
        let source=folder.standardizedFileURL
        let pickup=source.lastPathComponent=="Pickup"
        let action=pickup ? source.deletingLastPathComponent():source
        let actor=action.deletingLastPathComponent()
        let group=actor.deletingLastPathComponent()
        let name=actor.lastPathComponent
        let url:URL
        if action.lastPathComponent=="send",group.lastPathComponent=="Visits",
           ["dali","aliu","laojiao"].contains(name) {
            url=group.deletingLastPathComponent().appendingPathComponent("Toys").appendingPathComponent(name)
        } else if action.lastPathComponent=="reply",name=="dali",
                  ["Visits","Lantern"].contains(group.lastPathComponent) {
            url=actor.appendingPathComponent("catch")
        } else { throw CocoaError(.fileReadCorruptFile) }
        return pickup ? url.appendingPathComponent("Pickup"):url
    }

    // Artists may regenerate a bank at the same path between previews. Never
    // hand a new mapping the old codes or palette, even at the same length.
    private static func identity(_ file:URL)->String? {
        var info=stat()
        guard stat(file.path,&info)==0 else { return nil }
        let m=info.st_mtimespec,c=info.st_ctimespec
        return "\(info.st_dev):\(info.st_ino):\(info.st_gen):\(info.st_size):\(m.tv_sec).\(m.tv_nsec):\(c.tv_sec).\(c.tv_nsec)"
    }

    // v4 shares a small, immutable prediction table across a character's
    // banks. Its location follows the resolved classic bank, never a JSON path.
    private final class Neighbors {
        private static let cache:NSCache<NSString,Neighbors> = {
            let cache=NSCache<NSString,Neighbors>()
            cache.totalCostLimit=12*1024*1024
            return cache
        }()
        private let palette:[UInt32]
        private let table:Data
        private let lanes,rows,count:Int

        static func load(_ folder:URL,paired:Bool) throws -> Neighbors {
            let base=folder.lastPathComponent=="Pickup" ? folder.deletingLastPathComponent():folder
            let parent=base.deletingLastPathComponent()
            let section=parent.deletingLastPathComponent()
            let role:URL
            if parent.lastPathComponent=="Skins" && section.deletingLastPathComponent().lastPathComponent=="Characters" {
                role=section
            } else if ["Toys","Events","Show","Hatch","Friends"].contains(parent.lastPathComponent) {
                role=base
            } else if ["Moments","Visits","Lantern"].contains(section.lastPathComponent) {
                role=parent
            } else { throw CocoaError(.fileReadCorruptFile) }
            let root=role.deletingLastPathComponent().deletingLastPathComponent()
            let home=parent.lastPathComponent=="Friends" ? "Friends":"Characters"
            let url=root.appendingPathComponent(home).appendingPathComponent(role.lastPathComponent)
                .appendingPathComponent("neighbors.bin").standardizedFileURL
            let book:Neighbors
            let key=Frames.identity(url)
            if let key,let saved=cache.object(forKey:key as NSString) {
                book=saved
            } else {
                let data=try Data(contentsOf:url,options:.alwaysMapped)
                book=try Neighbors(data)
                if let key { cache.setObject(book,forKey:key as NSString,cost:data.count) }
            }
            guard book.lanes==(paired ? 2:1) else { throw CocoaError(.fileReadCorruptFile) }
            return book
        }

        private init(_ data:Data) throws {
            guard data.count>=16,data.prefix(4)==Data("NBR4".utf8) else { throw CocoaError(.fileReadCorruptFile) }
            func word(_ offset:Int) -> Int {
                data.withUnsafeBytes { Int($0.loadUnaligned(fromByteOffset:offset,as:UInt32.self).littleEndian) }
            }
            lanes=word(4)
            count=word(8)
            rows=word(12)
            guard (1...2).contains(lanes),(1...24352).contains(count),rows==min(8192,count) else {
                throw CocoaError(.fileReadCorruptFile)
            }
            let end=16+4*lanes*count
            guard data.count==end+rows*256 else { throw CocoaError(.fileReadCorruptFile) }
            palette=data[16..<end].withUnsafeBytes { Array($0.bindMemory(to:UInt32.self)) }
            table=data[end...]
        }

        func decode(_ page:Data,_ start:Int,_ w:Int,_ h:Int,_ lane:Int,short:Bool) -> Data? {
            let n=w*h,base=start+(short ? 13:9)
            let escapeStart=base+(short ? (n+3)/4:n)
            guard escapeStart<=page.count,page[start]==(short ? 6:5) else { return nil }
            var rgba=Data(count:4*n)
            let valid=table.withUnsafeBytes { words in
                let table=words.bindMemory(to:UInt16.self)
                return rgba.withUnsafeMutableBytes { output in
                    page.withUnsafeBytes { raw -> Bool in
                        let src=raw.bindMemory(to:UInt8.self)
                        let out=output.bindMemory(to:UInt32.self)
                        let extended=Int(raw.loadUnaligned(fromByteOffset:start+1,as:UInt32.self).littleEndian)
                        let rare=Int(raw.loadUnaligned(fromByteOffset:start+5,as:UInt32.self).littleEndian)
                        // v6 stores four prediction ranks per byte. The fourth rank
                        // escapes to the original symbol, followed by the v4 tails.
                        let escapes=short ? Int(raw.loadUnaligned(fromByteOffset:start+9,as:UInt32.self).littleEndian):0
                        if short && n%4 != 0 && src[escapeStart-1] >> (2*(n%4)) != 0 { return false }
                        var symbol=escapeStart
                        let symbolEnd=symbol+escapes
                        var extra=symbolEnd
                        let bound=extra+extended,end=bound+4*lanes*rare
                        var literal=bound
                        guard escapes<=n,extended+rare<=(short ? escapes:n),end<=raw.count else { return false }

                        @inline(__always) func pixel(_ i:Int,_ previous:Int,_ pos:Int) -> Int {
                            var key:Int
                            if short {
                                key=Int(src[base+i/4] >> ((i&3)*2)) & 3
                                if key==3 {
                                    guard symbol<symbolEnd,src[symbol]>=3 else { return -1 }
                                    key=Int(src[symbol])
                                    symbol+=1
                                }
                            } else { key=Int(src[base+i]) }
                            let rank:Int
                            if key<128 {
                                guard previous<rows else { return -1 }
                                rank=Int(table[(previous<<7)+key])
                            } else if key<160 {
                                rank=key-128
                            } else if key<255 {
                                guard extra<bound else { return -1 }
                                rank=32+((key-160)<<8)+Int(src[extra])
                                extra+=1
                            } else {
                                guard literal+4*lanes<=end else { return -1 }
                                out[pos]=raw.loadUnaligned(fromByteOffset:literal+lane*4,as:UInt32.self)
                                literal+=4*lanes
                                return 65535 // Literal pixels cannot predict a neighbour.
                            }
                            guard rank<count else { return -1 }
                            out[pos]=palette[rank*lanes+lane]
                            return rank
                        }
                        // Each upper pixel follows its left neighbour. The lower
                        // pixel follows the upper one. An odd last row runs alone.
                        for y in stride(from:0,to:h-1,by:2) {
                            var previous=0
                            let row=y*w
                            for x in 0..<w {
                                let i=row+2*x
                                previous=pixel(i,previous,row+x)
                                guard previous>=0,pixel(i+1,previous,row+w+x)>=0 else { return false }
                            }
                        }
                        if h%2==1 {
                            var previous=0
                            for i in (n-w)..<n {
                                previous=pixel(i,previous,i)
                                guard previous>=0 else { return false }
                            }
                        }
                        return symbol==symbolEnd && extra==bound && literal==end
                    }
                }
            }
            return valid ? rgba:nil
        }
    }

    init(_ folder: URL, count: Int? = nil, loop:[LoopItem]?=nil) throws {
        layered=count==nil
        let decoder=JSONDecoder()
        let header=folder.appendingPathComponent("pages.json")
        let metadata=FileManager.default.fileExists(atPath:header.path) ? try Data(contentsOf:header):nil
        let sheet=try metadata.map { try decoder.decode(Sheet.self,from:$0) }
        let blocks=try Directory(folder,metadata:metadata,version:sheet?.version,pages:sheet?.pages.count ?? 0)
        segmented=sheet?.version==8
        drawings=segmented || sheet?.version==7
        repeats=drawings ? loop.map(Repeats.init):nil
        if drawings && Self.replay==nil { throw CocoaError(.fileReadUnknown) }
        shortCodes=sheet?.version==6
        if shortCodes && (folder.lastPathComponent != "Pickup" || sheet?.lane==nil) {
            throw CocoaError(.fileReadCorruptFile)
        }
        lane=sheet?.lane ?? 0
        let source=lane==1 ? try Self.classic(folder):folder
        let file=source.appendingPathComponent("poses.bin")
        let key=sheet?.lane == nil ? nil:Self.identity(file)
        bytes=try Data(contentsOf:file,options:.alwaysMapped)
        let length=bytes.count
        guard length>0 else { throw CocoaError(.fileReadCorruptFile) }
        let prefix=sheet?.shared ?? 0
        let opening:Data
        var sourceKey:String?
        if let sheet,sheet.version==5 || (shortCodes && sheet.shared != nil) {
            guard sheet.lane != nil,prefix>0,prefix<sheet.pages.count else { throw CocoaError(.fileReadCorruptFile) }
            let upstream=try Self.opening(source)
            let path=upstream.appendingPathComponent("pages.json")
            let base=try decoder.decode(Sheet.self,from:Data(contentsOf:path))
            guard base.version==(shortCodes ? 6:4),base.lane==0,base.palette.isEmpty,base.shared==nil else {
                throw CocoaError(.fileReadCorruptFile)
            }
            // The prefix is an ordered subset of whole pages in the other bank.
            var remaining=base.pages[...]
            for p in sheet.pages.prefix(prefix) {
                guard let i=remaining.firstIndex(of:p) else { throw CocoaError(.fileReadCorruptFile) }
                remaining=remaining[(i+1)...]
            }
            let other=upstream.appendingPathComponent("poses.bin")
            sourceKey=Self.identity(other)
            opening=try Data(contentsOf:other,options:.alwaysMapped)
            guard !opening.isEmpty else { throw CocoaError(.fileReadCorruptFile) }
        } else {
            guard sheet?.shared==nil else { throw CocoaError(.fileReadCorruptFile) }
            opening=Data()
        }
        shared=opening
        borrowed=prefix
        let sheets:[[Int]]
        if let sheet {
            guard !sheet.pages.isEmpty,
                  (sheet.version==1 && sheet.palette.count==255 && sheet.lane==nil) ||
                  (sheet.version==2 && sheet.palette.count==2294 && sheet.lane==nil) ||
                  (sheet.version==3 && sheet.palette.count==8414 && (sheet.lane==0 || sheet.lane==1)) ||
                  ((4...8).contains(sheet.version) && sheet.palette.isEmpty && (lane==0 || lane==1)),
                  sheet.palette.allSatisfy({ (0..<32768).contains($0) }),
                  sheet.pages.enumerated().allSatisfy({ i,p in
                      let bound=i<prefix ? opening.count:length
                      return p.count==3 && p[0]>=0 && (1...bound).contains(p[1]) &&
                      p[0]<=bound-p[1] && (1...2_097_152).contains(p[2])
                  }) else { throw CocoaError(.fileReadCorruptFile) }
            sheets=sheet.pages
            neighbors=(4...6).contains(sheet.version) ? try Neighbors.load(source,paired:sheet.lane != nil):nil
            if sheet.version>=4 {
                palette=[]
            } else if sheet.version>=2 {
                // Low codes index opaque colours. Slot zero is the exact
                // transparent bin centre and preserves its invisible RGB.
                palette=[0x00040404]+sheet.palette.map { 0xff000000 | Self.rgb(UInt32($0)) }
            } else { palette=sheet.palette.map { Self.rgb(UInt32($0)) } }
        } else {
            sheets=[]
            palette=[]
            neighbors=nil
        }
        let short=shortCodes,vector=drawings,recipe=segmented
        let headerSize=short ? 13:((sheet?.version ?? 0)>=4 ? 9:1)
        var previousEnd=0
        guard !blocks.isEmpty,blocks.allSatisfy({ b in
            guard b.page>=0,b.offset>=0,(1...640).contains(b.width),(1...420).contains(b.height) else { return false }
            let n=b.width*b.height
            if !sheets.isEmpty {
                guard sheets.indices.contains(b.page) else { return false }
                let minimum=vector ? (recipe ? 16:20):headerSize+(short ? (n+3)/4:n)
                if blocks.packed {
                    let address=(b.page<<21)|b.offset
                    guard address>=previousEnd else { return false }
                    previousEnd=address+minimum
                }
                return b.offset<=sheets[b.page][2]-minimum
            }
            return b.offset>0 && b.offset<=length && b.page<=length-b.offset-(count == nil ? (n+7)/8 : 0)
        }) else { throw CocoaError(.fileReadCorruptFile) }
        pages=sheets
        // Both outfits read exactly the same compressed pages. Reuse the
        // expanded codes, but keep the coloured pixels and masks private.
        pageKeys=sheets.enumerated().map { i,p -> NSObject in
            guard let id=i<prefix ? sourceKey:key else { return NSObject() }
            return "\(id):\(p[0]):\(p[1]):\(p[2])" as NSString
        }
        sequential=folder.lastPathComponent != "Pickup"
        index=blocks
        if let count {
            let mapping=try decoder.decode([Int].self,from:Data(contentsOf:folder.appendingPathComponent("order.json")))
            guard mapping.count==count, mapping.allSatisfy({ blocks.indices.contains($0) }),
                  blocks.allSatisfy({$0.width==256 && $0.height==204}) else { throw CocoaError(.fileReadCorruptFile) }
            order=Order(count:count,mapping:mapping)
        } else { order=Order(count:blocks.count) }
    }

    private func expand(_ input:Data,_ offset:Int,_ length:Int,_ size:Int,_ algorithm:compression_algorithm)->Data? {
        // Return large pages to the OS immediately on eviction. Repeated
        // costume changes otherwise leave large, differently sized holes
        // in the allocator even when the decoded-page cache is empty.
        var data:Data
        if size>=128*1024,let p=mmap(nil,size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANON,-1,0),p != MAP_FAILED {
            data=Data(bytesNoCopy:p,count:size,deallocator:.unmap)
        } else { data=Data(count:size) }
        let produced=data.withUnsafeMutableBytes { out in
            input.withUnsafeBytes { src in
                compression_decode_buffer(out.baseAddress!.assumingMemoryBound(to:UInt8.self),size,
                    src.baseAddress!.advanced(by:offset).assumingMemoryBound(to:UInt8.self),length,nil,algorithm)
            }
        }
        return produced==size ? data : nil
    }

    private func load(_ number:Int)->Data? {
        let key=pageKeys[number]
        if let page=Self.cached(key) { return page }
        let p=pages[number]
        let file=number<borrowed ? shared:bytes
        guard let data=expand(file,p[0],p[1],p[2],COMPRESSION_BROTLI) else { return nil }
        Self.remember(key,data)
        return data
    }

    // All layered animations already use alpha >= 16 as their click map.
    // The separate boot-aware walking mask is still read by Atlas.
    func hit(_ id:Int, _ x:Int, _ y:Int) -> Bool {
        let b=index[id]
        guard layered,x>=0, y>=0, x<b.width, y<b.height else { return false }
        let bit=y*b.width+x
        if pages.isEmpty { return bytes[b.page+b.offset+bit/8] & (1 << (bit%8)) != 0 }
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

    // A v8 recipe only points into verbatim records that precede it on
    // this page. Walk the framing, never draw or recursively expand them.
    // The original ID, lane, dimensions and checksum still go to TrioReplay.
    private static func drawSegment(_ data:UnsafeRawBufferPointer,_ offset:Int,
                                    _ draw:(UnsafeRawPointer,Int)->Bool)->Bool {
        let page=data.baseAddress!
        @inline(__always) func word(_ at:Int)->Int {
            Int(UInt32(littleEndian:page.loadUnaligned(fromByteOffset:at,as:UInt32.self)))
        }
        var anchors=[Range<Int>]()
        var start=0
        while start<offset {
            let header=word(start)
            let len=header & 0x7fffffff
            let raw=header==len
            guard len >= (raw ? 20:16),len<=offset-start else { return false }
            if raw { anchors.append(start..<(start+len)) }
            start+=len
        }
        let header=word(offset)
        let length=header & 0x7fffffff
        guard length<=data.count-offset else { return false }
        if header==length {
            return length>=20 && draw(page+offset,length)
        }
        let size=word(offset+4)
        guard length>=16,length+16<size,size<=2_097_152,!anchors.isEmpty else { return false }
        let end=offset+length
        var record=Data(count:size)
        return record.withUnsafeMutableBytes { buffer in
            let out=buffer.baseAddress!
            var i=offset+8,at=0
            while i<end {
                guard end-i>=8 else { return false }
                let command=word(i),source=word(i+4)
                let literal=command & 65535,copy=command>>16
                i+=8
                guard literal<=end-i,literal+copy<=size-at else { return false }
                if literal>0 {
                    (out+at).copyMemory(from:page+i,byteCount:literal)
                    at+=literal
                    i+=literal
                }
                if copy==0 {
                    guard source==0,literal>0,i==end else { return false }
                } else {
                    var lo=0,hi=anchors.count
                    while lo<hi {
                        let mid=(lo+hi)/2
                        if anchors[mid].upperBound<=source { lo=mid+1 } else { hi=mid }
                    }
                    guard copy>=16,lo<anchors.count,source>=anchors[lo].lowerBound,
                          source+copy<=anchors[lo].upperBound else { return false }
                    (out+at).copyMemory(from:page+source,byteCount:copy)
                    at+=copy
                }
            }
            return at==size && UInt32(littleEndian:out.loadUnaligned(as:UInt32.self))==UInt32(size)
                && draw(UnsafeRawPointer(out),size)
        }
    }

    func pixels(_ id:Int)->Data? {
        let b=index[id],n=b.width*b.height
        if pages.isEmpty { return expand(bytes,b.page,b.offset,n*4,COMPRESSION_ZLIB) }
        guard let page=load(b.page) else { return nil }
        if drawings,let paint=Self.replay {
            var rgba=Data(count:4*n)
            let key=UInt32(id)|(UInt32(lane)<<31)
            let valid=page.withUnsafeBytes { src in
                rgba.withUnsafeMutableBytes { dst in
                    func draw(_ p:UnsafeRawPointer,_ length:Int)->Bool {
                        paint(p,length,key,Int32(b.width),Int32(b.height),dst.baseAddress!)
                    }
                    if segmented { return Self.drawSegment(src,b.offset,draw) }
                    return draw(src.baseAddress!+b.offset,page.count-b.offset)
                }
            }
            return valid ? rgba:nil
        }
        if let neighbors { return neighbors.decode(page,b.offset,b.width,b.height,lane,short:shortCodes) }
        let start=b.offset+1
        if page[b.offset]==0 {
            guard start+4*n<=page.count else { return nil }
            return page.subdata(in:start..<(start+4*n))
        }
        if page[b.offset]==4 && palette.count==8415 {
            guard start+8*n<=page.count else { return nil }
            let offset=start+4*n*lane
            return page.subdata(in:offset..<(offset+4*n))
        }
        if (page[b.offset]==2 && palette.count==2295) || (page[b.offset]==3 && palette.count==8415) {
            return indexed(page,start,b.width,b.height)
        }
        guard page[b.offset]==1,palette.count==255,start+2*n<=page.count else { return nil }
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

    func prepareFrame(_ n:Int) {
        if drawings,order.indices.contains(n) { prepare([order[n]]) }
    }

    func fits(_ id:Int,width:Int,height:Int)->Bool {
        index.indices.contains(id) && index[id].width<=width && index[id].height<=height
    }
    func rawTile(_ id:Int)->(Data,Int,Int)? {
        guard let bytes=preparedPixels(id) else { return nil }
        return (bytes,index[id].width,index[id].height)
    }

    private func image(_ pixels:Data,_ w:Int,_ h:Int)->CGImage? {
        guard let provider=CGDataProvider(data:pixels as CFData) else { return nil }
        return CGImage(width:w,height:h,bitsPerComponent:8,bitsPerPixel:32,bytesPerRow:w*4,
                       space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGBitmapInfo(rawValue:CGImageAlphaInfo.last.rawValue),
                       provider:provider,decode:nil,shouldInterpolate:false,intent:.defaultIntent)
    }

    // A menu item needs a CGImage only. Match the premultiplied, interpolated
    // image returned by SpriteKit without a texture upload or a page prefetch.
    func menuImage(_ id:Int)->CGImage? {
        let b=index[id], w=b.width, h=b.height
        guard let data=pixels(id),let source=image(data,w,h),
              let context=CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,
                  space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)
        else { return nil }
        context.draw(source,in:CGRect(x:0,y:0,width:w,height:h))
        return context.makeImage()
    }

    func tile(_ id:Int) -> Tile {
        let cache=textures(), key=NSNumber(value:id)
        if let cached=cache.object(forKey:key) { return cached }
        let b=index[id], w=b.width, h=b.height, size=w*h*4
        // Only immutable mapped bytes and the thread-safe page cache are
        // touched off the render thread. Never enqueue a texture upload.
        if sequential, b.page != lastDrawn, pages.indices.contains(b.page+1) {
            lastDrawn=b.page
            let next=b.page+1
            if Self.cached(pageKeys[next])==nil {
                Self.ahead.async { [weak self] in _=self?.load(next) }
            }
        }
        guard let pixels=preparedPixels(id),let image=image(pixels,w,h)
        else { return Tile(SKTexture(),nil) }
        let t=FrameSource.texture(cgImage:image)
        t.filteringMode = .nearest
        let item=Tile(t,layered ? Mask(pixels,w,h) : nil)
        cache.setObject(item,forKey:key,cost:size+(layered ? (w*h+7)/8 : 0))
        return item
    }
}

// Each 256-bit scan line is either at its original offset (legacy masks)
// or addressed by a 16-bit row number. Neither path expands an entire
// costume, retains mutable state, or needs to decode the pose to test a hit.
struct HitMap:RandomAccessCollection {
    let startIndex=0
    let endIndex:Int
    private let data:Data
    private let dictionary:Int

    init(_ file:URL,count:Int,matching other:HitMap?=nil) throws {
        guard count>0,count%(256*204/8)==0 else { throw CocoaError(.fileReadCorruptFile) }
        var bytes=try Data(contentsOf:file,options:.alwaysMapped)
        if bytes.count==16,bytes.starts(with:"HITR".utf8) {
            let folder=file.deletingLastPathComponent()
            let skins=folder.deletingLastPathComponent()
            guard folder.lastPathComponent=="night",skins.lastPathComponent=="Skins",
                  file.lastPathComponent=="hit.bin" else { throw CocoaError(.fileReadCorruptFile) }
            let base=try Data(contentsOf:skins.appendingPathComponent("classic/hit.bin"),options:.alwaysMapped)
            let valid=bytes.withUnsafeBytes { raw in
                func word(_ i:Int)->UInt32 { UInt32(littleEndian:raw.loadUnaligned(fromByteOffset:i,as:UInt32.self)) }
                guard word(4)==count,word(8)==base.count,base.count>16,base.count<=count else { return false }
                return base.withUnsafeBytes {
                    crc32(0,$0.bindMemory(to:UInt8.self).baseAddress!,UInt32($0.count))==word(12)
                }
            }
            guard valid else { throw CocoaError(.fileReadCorruptFile) }
            if let other,other.endIndex==count,other.data==base {
                data=other.data
                dictionary=other.dictionary
                endIndex=count
                return
            }
            bytes=base
        }
        data=bytes
        endIndex=count
        if bytes.count==count {
            dictionary=0
            return
        }
        let offset=16+(count/32)*2
        guard bytes.count<count,bytes.count>=offset,bytes.starts(with:"HIT1".utf8) else {
            throw CocoaError(.fileReadCorruptFile)
        }
        try bytes.withUnsafeBytes { raw in
            func field(_ i:Int)->UInt32 { UInt32(littleEndian:raw.loadUnaligned(fromByteOffset:i,as:UInt32.self)) }
            let n=Int(field(8))
            guard Int(field(4))==count,(1...65536).contains(n),offset+32*n==bytes.count,
                  crc32(0,raw.bindMemory(to:UInt8.self).baseAddress!+16,UInt32(bytes.count-16))==field(12)
            else { throw CocoaError(.fileReadCorruptFile) }
            for i in stride(from:16,to:offset,by:2) {
                let id=UInt16(littleEndian:raw.loadUnaligned(fromByteOffset:i,as:UInt16.self))
                guard Int(id)<n else { throw CocoaError(.fileReadCorruptFile) }
            }
        }
        dictionary=offset
    }

    subscript(_ i:Int)->UInt8 {
        precondition(i>=0 && i<endIndex)
        if dictionary==0 { return data[i] }
        return data.withUnsafeBytes { raw in
            let id=UInt16(littleEndian:raw.loadUnaligned(fromByteOffset:16+(i/32)*2,as:UInt16.self))
            return raw[dictionary+Int(id)*32+(i%32)]
        }
    }
}
