import SpriteKit
import zlib

// Cache only while loading an actor or theatre. Keys compare the complete bytes, so two
// costumes with different poses still load and validate independently.
final class ToyTrackCache {
    var pickup=[Data:[String:ToyBook.Releases]]()
    var ordinary=[Data:[String:[[Piece]]]]()
    static func read<T:Decodable>(_ folder:URL,_ cache:inout [Data:[String:T]]) throws ->[String:T] {
        let bytes=try Data(contentsOf:folder.appendingPathComponent("tracks.json"),options:.mappedIfSafe)
        if let tracks=cache[bytes] { return tracks }
        let decoder=JSONDecoder()
        // Decode the two runs in turn so JSONDecoder's temporary index
        // never spans both. The same run can still serve both variants.
        // Noncanonical order, extra fields or a nested separator fall back
        // to decoding the complete dictionary with the original schema.
        func pair()->[String:T]? {
            let prefix=Data("{\"ordinary\":".utf8),join=Data(",\"encore\":".utf8)
            guard bytes.starts(with:prefix),bytes.last==UInt8(ascii:"}"),
                  let split=bytes.range(of:join) else { return nil }
            let first=bytes[prefix.count..<split.lowerBound],second=bytes[split.upperBound..<(bytes.count-1)]
            guard let a=try? decoder.decode(T.self,from:first) else { return nil }
            if first==second { return ["ordinary":a,"encore":a] }
            guard let b=try? decoder.decode(T.self,from:second) else { return nil }
            return ["ordinary":a,"encore":b]
        }
        let tracks=try pair() ?? decoder.decode([String:T].self,from:bytes)
        cache[bytes]=tracks
        return tracks
    }
}

struct ToyBook {
    struct Timing:Decodable { let branch,peak:Int }
    struct Pickup:Decodable {
        // Both palm anchors are always present. Decode the four local
        // coordinates inline instead of retaining an array per gesture tick.
        struct Hands:Decodable {
            private let xy:SIMD4<Int16>
            init(_ xy:SIMD4<Int16>) { self.xy=xy }
            init(from decoder:Decoder) throws {
                var row=try decoder.unkeyedContainer()
                xy=try SIMD4(row.decode(Int16.self),row.decode(Int16.self),
                             row.decode(Int16.self),row.decode(Int16.self))
                guard row.isAtEnd else { throw CocoaError(.fileReadCorruptFile) }
            }
            subscript(_ i:Int)->Int { Int(xy[i]) }
        }
        struct Beat:Decodable { let parts:[Piece],hands:Hands }
        let start:Hands,steps:[Beat]
    }
    // After validation, a sample touches only its own hand coordinates and
    // its eight ranges of layers. No path, name or actor count is hardcoded.
    struct LiftTable {
        private let bytes:Data
        private let labels:[String]
        private let hands,ends,layers,parts,rows:Int
        let count:Int

        init(_ folder:URL,samples:Int,tiles:Range<Int>) throws {
            let invalid=CocoaError(.fileReadCorruptFile)
            let data=try Data(contentsOf:folder.appendingPathComponent("tracks.bin"),options:.alwaysMapped)
            guard data.count>=28,data.starts(with:"LFT1".utf8) else { throw invalid }
            func checksum(_ seed:UInt32,_ block:Data) throws -> UInt32 {
                guard let size=UInt32(exactly:block.count) else { throw invalid }
                return block.withUnsafeBytes { UInt32(crc32(uLong(seed),$0.bindMemory(to:UInt8.self).baseAddress,size)) }
            }
            let parent=try Data(contentsOf:folder.deletingLastPathComponent().appendingPathComponent("tracks.json"),
                                options:.mappedIfSafe)
            let pages=try Data(contentsOf:folder.appendingPathComponent("pages.json"))
            let seed=try checksum(checksum(0,parent),pages)
            let info=try data.withUnsafeBytes { (src:UnsafeRawBufferPointer) -> ([String],Int,Int,Int,Int,Int) in
                func word(_ p:Int)->Int { Int(UInt32(littleEndian:src.loadUnaligned(fromByteOffset:p,as:UInt32.self))) }
                func half(_ p:Int)->Int { Int(UInt16(littleEndian:src.loadUnaligned(fromByteOffset:p,as:UInt16.self))) }
                let rows=word(12),parts=word(16),names=word(20),hands=28+word(24)
                let ends=hands+72*rows,layers=ends+2*(8*rows+1)
                guard samples>0,word(8)==samples,(rows==samples || rows==2*samples),
                      (1...256).contains(names),(1...65535).contains(parts),
                      data.count==layers+9*parts,half(ends)==0,
                      try checksum(seed,data.dropFirst(8))==word(4) else { throw invalid }
                var at=28,labels=[String]()
                for _ in 0..<names {
                    guard at<hands else { throw invalid }
                    let size=Int(src[at])
                    at+=1
                    guard size>0,size<=hands-at,
                          let name=String(bytes:src[at..<(at+size)],encoding:.utf8)
                    else { throw invalid }
                    labels.append(name)
                    at+=size
                }
                guard at==hands,Set(labels).count==names else { throw invalid }
                var last=0
                for i in 1...8*rows {
                    let end=half(ends+2*i)
                    guard end>last,end<=parts else { throw invalid }
                    last=end
                }
                guard last==parts else { throw invalid }
                for j in 0..<parts {
                    guard tiles.contains(half(layers+2*j)),Int(src[layers+8*parts+j])<names
                    else { throw invalid }
                }
                return (labels,hands,ends,layers,parts,rows)
            }
            (labels,hands,ends,layers,parts,rows)=info
            count=samples
            bytes=data
        }

        func pickup(_ sample:Int,encore:Bool)->Pickup {
            precondition((0..<count).contains(sample))
            let row=sample+(encore ? rows-count:0)
            return bytes.withUnsafeBytes { (src:UnsafeRawBufferPointer) -> Pickup in
                @inline(__always) func half(_ p:Int)->UInt16 {
                    UInt16(littleEndian:src.loadUnaligned(fromByteOffset:p,as:UInt16.self))
                }
                func hand(_ beat:Int)->Pickup.Hands {
                    let start=hands+2*(beat*4*rows+row)
                    func value(_ column:Int)->Int16 { Int16(bitPattern:half(start+2*column*rows)) }
                    return Pickup.Hands(SIMD4(value(0),value(1),value(2),value(3)))
                }
                let steps=(0..<8).map { i -> Pickup.Beat in
                    let at=ends+2*(row*8+i)
                    let pieces=(Int(half(at))..<Int(half(at+2))).map { j -> Piece in
                        let id=half(layers+2*j)
                        func value(_ k:Int)->Int16 { Int16(bitPattern:half(layers+2*(k*parts+j))) }
                        return Piece(labels[Int(src[layers+8*parts+j])],id,value(1),value(2),value(3))
                    }
                    return Pickup.Beat(parts:pieces,hands:hand(i+1))
                }
                return Pickup(start:hand(0),steps:steps)
            }
        }
    }
    // Each interruption needs exactly one eight-beat gesture. Keep the hand
    // positions and layer order contiguous instead of retaining one separate
    // layer array for every possible beat of every sleeping costume.
    struct Releases:Decodable {
        private var starts=[Pickup.Hands]()
        private var hands=[Pickup.Hands]()
        private var ends=[UInt32(0)]
        private var pieces=[Piece]()
        private var order=[UInt32]()
        private var table:LiftTable?
        private var encore=false
        init(_ table:LiftTable,encore:Bool) {
            self.table=table
            self.encore=encore
        }
        var count:Int { table?.count ?? starts.count }
        func fits(_ indices:Range<Int>)->Bool { pieces.allSatisfy { indices.contains($0.id) } }

        init(from decoder:Decoder) throws {
            var rows=try decoder.unkeyedContainer()
            var ids=[Piece:UInt32]()
            if let n=rows.count {
                starts.reserveCapacity(n)
                hands.reserveCapacity(n*8)
                ends.reserveCapacity(n*8+1)
                order.reserveCapacity(n*8)
            }
            while !rows.isAtEnd {
                let track=try rows.decode(Pickup.self)
                guard track.steps.count==8 else { throw CocoaError(.fileReadCorruptFile) }
                starts.append(track.start)
                for beat in track.steps {
                    guard !beat.parts.isEmpty else { throw CocoaError(.fileReadCorruptFile) }
                    hands.append(beat.hands)
                    for part in beat.parts {
                        if let id=ids[part] { order.append(id) }
                        else {
                            guard let slot=UInt32(exactly:pieces.count) else { throw CocoaError(.fileReadCorruptFile) }
                            ids[part]=slot
                            order.append(slot)
                            pieces.append(part)
                        }
                    }
                    guard let end=UInt32(exactly:order.count) else { throw CocoaError(.fileReadCorruptFile) }
                    ends.append(end)
                }
            }
        }
        subscript(_ sample:Int)->Pickup {
            if let table { return table.pickup(sample,encore:encore) }
            let start=sample*8
            let steps=(start..<(start+8)).map { i in
                let parts=order[Int(ends[i])..<Int(ends[i+1])].map { pieces[Int($0)] }
                return Pickup.Beat(parts:parts,hands:hands[i])
            }
            return Pickup(start:starts[sample],steps:steps)
        }
    }
    let poses:Frames
    let release,extraRelease:Releases
    let bank:Frames
    let ordinary,encore:[[Piece]]
    let timing:Timing
    init(_ folder:URL,_ copies:ToyTrackCache=ToyTrackCache()) throws {
        bank=try Frames(folder)
        let t=try JSONDecoder().decode(Timing.self,from:Data(contentsOf:folder.appendingPathComponent("timing.json")))
        let all=try ToyTrackCache.read(folder,&copies.ordinary)
        let ids=bank.order.indices
        guard let a=all["ordinary"],let b=all["encore"],a.count==b.count,0<t.branch,t.branch<t.peak,t.peak<a.count,
              (a+b).allSatisfy({!$0.isEmpty && $0.allSatisfy {ids.contains($0.id)}})
        else { throw CocoaError(.fileReadCorruptFile) }
        let path=folder.appendingPathComponent("Pickup")
        let poses=try Frames(path)
        if FileManager.default.fileExists(atPath:path.appendingPathComponent("tracks.bin").path) {
            let table=try LiftTable(path,samples:a.count,tiles:poses.order.indices)
            release=Releases(table,encore:false)
            extraRelease=Releases(table,encore:true)
        } else {
            let tracks=try ToyTrackCache.read(path,&copies.pickup)
            guard let first=tracks["ordinary"],let extra=tracks["encore"],first.count==a.count,extra.count==b.count,
                  first.fits(poses.order.indices),extra.fits(poses.order.indices)
            else { throw CocoaError(.fileReadCorruptFile) }
            release=first
            extraRelease=extra
        }
        self.poses=poses
        ordinary=a
        encore=b
        timing=t
    }
}

// The actor, palms and moving props have separate masks. Reflections, dust,
// floor shadows and highlights must never consume the first press.
final class SoloToy:SKNode {
    private var layers=[String:SKSpriteNode]()
    private var solid=[(piece:Piece,mask:Frames.Mask)]()
    private var book:ToyBook?
    private(set) var role:VisitRole?
    private(set) var visit:Visit?
    private(set) var moment:Moment?
    private var keyboard=Typist()
    private var reversing=false
    private var loose=[(SKSpriteNode,CGPoint,Int?)]()
    private var pickup:ToyBook.Pickup?
    private var transitionBank:Frames?
    var recovering:Bool { pickup != nil }
    private var dropped=0.0
    private(set) var time=0.0
    private(set) var boosted=false
    var sample:Int { Int(time+0.00001) }
    var playing:Bool { book != nil }
    var hasLantern:Bool { visit == .firefly && layers["prop_lantern"]?.isHidden==false }
    var length:Int { book?.ordinary.count ?? 0 }
    var open:Bool { if role==nil,let book { return sample<=book.timing.branch };return false }
    func begin(_ clip:ToyBook,role:VisitRole?=nil,at frame:Double=0,moment:Moment?=nil,visit:Visit?=nil) {
        self.moment=moment
        keyboard=Typist()
        self.role=role
        self.visit=visit
        reversing=false
        clearTools()
        book=clip
        boosted=false
        time=frame
        draw()
    }
    func boost() { if open { boosted=true } }
    // Move the panel immediately. The first grip stays exactly where the
    // player touched it, then both wrists join the usual pickup over 9 ticks.
    func interrupt() {
        guard let book else { return }
        clearTools()
        let track=(boosted ? book.extraRelease : book.release)[sample]
        pickup=track
        transitionBank=book.poses
        for (p,_) in solid where p.name.hasPrefix("prop_") {
            guard let source=layers[p.name],let texture=source.texture else { continue }
            let tool=SKSpriteNode(texture:texture)
            let centre=CGPoint(x:source.position.x+tool.size.width/2,y:source.position.y-tool.size.height/2)
            tool.position=centre
            tool.zPosition=p.z
            parent?.addChild(tool)
            var hand:Int?
            if p.name=="prop_mallet" { hand=0 }
            if p.name=="prop_firefly" && (52...176).contains(sample) { hand=2 }
            if p.name=="prop_lantern" {
                // The lamp can be on a helmet, in flight, or in either
                // palm. Only a hand that was actually close takes it along.
                func distance(_ i:Int)->CGFloat {
                    hypot(centre.x-CGFloat(track.start[i]),204-centre.y-CGFloat(track.start[i+1]))
                }
                let nearest=distance(0)<distance(2) ? 0:2
                if distance(nearest)<34 { hand=nearest }
            }
            if p.name=="prop_star" && abs(centre.x-CGFloat(track.start[2]))<28 &&
                abs(204-centre.y-CGFloat(track.start[3]))<40 { hand=2 }
            loose.append((tool,centre,hand))
            source.isHidden=true
        }
        for (name,node) in layers where name.hasPrefix("fx_") { node.isHidden=true }
        solid.removeAll { $0.piece.name.hasPrefix("prop_") }
        self.book=nil
        moment=nil
        role=nil
        visit=nil
    }
    func settle(_ ticks:Double) {
        guard recovering || !loose.isEmpty else { return }
        dropped+=ticks
        let n=Int(dropped+0.00001)
        let t=min(1,dropped/10)
        for (node,centre,hand) in loose {
            node.setScale(1-t*t)
            node.alpha=1-t*t*(3-2*t)
            if let hand,let pickup,n>0 {
                let wrist=pickup.steps[min(n,8)-1].hands
                let x=CGFloat(pickup.start[hand]),y=204-CGFloat(pickup.start[hand+1])
                node.position.x=CGFloat(wrist[hand])+(centre.x-x)*node.xScale
                node.position.y=204-CGFloat(wrist[hand+1])+(centre.y-y)*node.yScale
            } else {
                node.position.y=centre.y-min(max(0,centre.y-node.size.height/2-2),22)*t*t
            }
        }
        if let pickup,let transitionBank,n>0 {
            if n<=pickup.steps.count { display(pickup.steps[n-1].parts,bank:transitionBank) }
            else { self.pickup=nil; self.transitionBank=nil; end() }
        }
        if t>=1 { clearTools() }
    }
    func clearTools() {
        for (node,_,_) in loose { node.removeFromParent() }
        loose.removeAll()
        pickup=nil
        transitionBank=nil
        dropped=0
    }
    // Before release, the solo and social introductions share the same poses.
    // Before impact the lookout can settle back without inventing a catch.
    func withdraw(_ skin:Skin) {
        if role == .sender,visit != .firefly,let clip=skin.toy,sample<clip.ordinary.count {
            book=clip
            role=nil
            visit=nil
            draw()
        } else if role != nil { reversing=true }
    }
    func end() {
        role=nil
        visit=nil
        moment=nil
        book=nil
        solid.removeAll()
        for node in layers.values { node.texture=nil }
        isHidden=true
    }
    private func replacement(_ skin:Skin)->ToyBook? {
        let clip=moment.flatMap { skin.moments[$0] } ?? role.flatMap { skin.visitClip($0,for:visit)?.book } ?? skin.toy
        return clip?.ordinary.count==book?.ordinary.count ? clip:nil
    }
    func prepareWear(_ skin:Skin) {
        guard let b=replacement(skin),b.bank !== book?.bank else { return }
        let clip=boosted ? b.encore : b.ordinary
        if clip.indices.contains(sample) { b.bank.prepare(clip[sample].map(\.id)) }
    }
    func advance(_ ticks:Double,skin:Skin,echo:KeyEcho?=nil) {
        guard let b=book else { return }
        if let next=replacement(skin) { book=next }
        let old=sample
        if moment == .type,let echo {
            time=keyboard.advance(ticks,from:time,echo:echo,finish:boosted)
        } else { time+=reversing ? -ticks : ticks }
        // Set down a cancelled throw from the common palm pose. Never
        // rewind the first catch and launch the paper back onto the hat.
        if reversing,role == .retort,sample<=b.timing.branch,let original=skin.visitClip(.receiver,for:visit) {
            begin(original.book,role:.receiver,at:time,visit:visit)
            return
        }
        if time<0 || sample>=b.ordinary.count { end() }
        else if sample != old || book?.bank !== b.bank { draw() }
    }
    private func draw() {
        guard let b=book else { return }
        let clip=boosted ? b.encore : b.ordinary
        display(clip[sample],bank:b.bank)
        let next=sample+(reversing ? -1:1)
        if clip.indices.contains(next) { b.bank.prepare(clip[next].map(\.id)) }
    }
    private func display(_ parts:[Piece],bank:Frames) {
        isHidden=false
        for layer in layers.values { layer.isHidden=true }
        solid.removeAll(keepingCapacity:true)
        for p in parts {
            let node:SKSpriteNode
            if let current=layers[p.name] { node=current }
            else {
                node=SKSpriteNode()
                node.anchorPoint=CGPoint(x:0,y:1)
                node.name=p.name
                layers[p.name]=node
                addChild(node)
            }
            let tile=bank.tile(p.id)
            let texture=tile.texture
            if texture !== node.texture { node.texture=texture; node.size=texture.size() }
            node.position=CGPoint(x:p.x,y:204-p.y)
            node.zPosition=p.z
            node.isHidden=false
            if !p.name.hasPrefix("fx_"),!p.name.lowercased().contains("shadow"),let mask=tile.mask {
                solid.append((p,mask))
            }
        }
        // Node names are reusable. An old offstage prop need not keep its
        // image alive after the shared texture cache has evicted it.
        for node in layers.values where node.isHidden && node.texture != nil { node.texture=nil }
    }
    private func contains(_ x:Int,_ y:Int)->Bool {
        solid.contains { $0.mask.contains(x-$0.piece.x,y-$0.piece.y) }
    }
    func bodyHit(_ x:Int,_ y:Int)->Bool {
        recovering && contains(x,y)
    }
    func hit(_ x:Int,_ y:Int)->Bool {
        playing && contains(x,y)
    }
}

struct DreamBook {
    let bank:Frames
    let frames:[String:[Int]]
    static let themes=["dali","aliu","laojiao","xiaoman"]
    init(_ url:URL) throws {
        bank=try Frames(url)
        frames=try JSONDecoder().decode([String:[Int]].self,from:Data(contentsOf:url.appendingPathComponent("tracks.json")))
        let ids=bank.order.indices
        for key in Self.themes+["spark"] {
            guard let seq=frames[key],seq.count==(key=="spark" ? 48 : 72),seq.allSatisfy(ids.contains)
            else { throw CocoaError(.fileReadCorruptFile) }
        }
    }
}

final class DreamBubble:SKNode {
    let book:DreamBook
    private let cloud=SKSpriteNode()
    private var fading:SKSpriteNode?
    private var releaseTime=0.0
    let owner:String
    private(set) var theme:String
    private(set) var generation=0
    private var age=0.0
    private var changedAt = -60.0
    private var mask:Frames.Mask?
    private let phase:Double
    var available:Bool { !isHidden && age>=26 && age-changedAt>=23 && !isPaused }

    init(_ owner:String,book:DreamBook) {
        self.book=book
        self.owner=owner
        theme=owner
        phase=Double(DreamBook.themes.firstIndex(of:owner) ?? 0)*1.77
        super.init()
        zPosition=45
        isHidden=true
        addChild(cloud)
    }
    required init?(coder:NSCoder) { fatalError() }
    // The hit mask retires immediately, the sky closes over twelve ticks.
    func dismiss() {
        if !isHidden,let texture=cloud.texture,let parent {
            discardFade()
            let echo=SKSpriteNode(texture:texture)
            echo.zPosition=zPosition
            echo.position=position
            echo.setScale(xScale)
            echo.alpha=alpha
            parent.addChild(echo)
            fading=echo
            releaseTime=0
        }
        clear()
    }
    func releaseFrame(_ delta:Double) {
        guard let echo=fading else { return }
        releaseTime+=delta
        let t=min(1,releaseTime/12)
        let ease=t*t*(3-2*t)
        echo.setScale(xScale*(1-0.65*ease))
        echo.alpha=alpha*(1-ease)
        echo.position.y=position.y+ease*10
        if t>=1 { discardFade() }
    }
    func discardFade() {
        fading?.removeFromParent()
        fading=nil
    }
    func clear() {
        if !isHidden { generation+=1 }
        mask=nil
        isHidden=true
        age=0
        theme=owner
        changedAt = -60
    }
    func change(to name:String) {
        theme=name
        changedAt=age
        generation+=1
    }
    func alternate() {
        let index=DreamBook.themes.firstIndex(of:theme) ?? 0
        change(to:DreamBook.themes[(index+1)%DreamBook.themes.count])
    }
    func show(age t:Double,x:CGFloat) {
        guard t>0,let track=book.frames[theme] else { clear();return }
        age=t
        let bob=sin(phase+t*0.039)+0.4*sin(phase*2+t*0.021)
        let rise=min(1,t/24)
        let scale=rise*(2-rise)+0.092*sin(.pi*rise)
        let impact=min(1,(age-changedAt)/22)
        let pulse=1+0.105*sin(2 * .pi * impact)*(1-impact)
        position=CGPoint(x:x*2,y:(204+67+3*bob-22*(1-rise)).rounded())
        setScale(scale*pulse)
        alpha=min(1,t/10)
        let tile=book.bank.tile(track[Int(t/2+phase*9)%track.count])
        mask=tile.mask
        let texture=tile.texture
        if texture !== cloud.texture { cloud.texture=texture; cloud.size=texture.size() }
        isHidden=false
    }
    // Point is in the same downward-positive local space as the actor.
    func hit(_ p:CGPoint)->Bool {
        guard available else { return false }
        let x=(p.x*2-position.x)/xScale+cloud.size.width/2
        let y=(p.y*2+position.y-204)/yScale+cloud.size.height/2
        return mask?.contains(Int(floor(x)),Int(floor(y))) == true
    }
}

// The same curved route is sampled by the compact non-interactive courier
// panel and by the offscreen renderer. Never cover the whole desktop.
final class DreamFlight {
    let source,target:DreamBubble
    let from,to:CGPoint
    let duration:Int
    let lift:CGFloat
    let right:Bool
    private let original:(Int,Int)
    private(set) var time=0.0
    private(set) var finished=false
    private(set) var delivered=false
    var fraction:Double { min(1,time/Double(duration)) }
    var point:CGPoint {
        let u=fraction,t=u*u*(3-2*u)
        let loop=source === target
        return CGPoint(x:from.x+(to.x-from.x)*t+(loop ? 19*sin(t*2 * .pi) : 0),
                       y:from.y+(to.y-from.y)*t+lift*sin(.pi*t))
    }
    var texture:SKTexture { source.book.bank[source.book.frames["spark"]![Int(time)%48]] }
    var opacity:CGFloat { max(0,min(1,fraction*7,(1-fraction)*7)) }
    init(source:DreamBubble,target:DreamBubble,from:CGPoint,to:CGPoint,ceiling:CGFloat) {
        self.source=source;self.target=target
        self.from=from;self.to=to
        original=(source.generation,target.generation)
        let distance=hypot(to.x-from.x,to.y-from.y)
        duration=min(95,34+Int(distance/16))
        lift=max(0,min(88,30+distance*0.11,ceiling-max(from.y,to.y)-18))
        right=to.x>=from.x
    }
    func advance(_ step:Double) {
        guard !finished else { return }
        guard source.available,target.available,original==(source.generation,target.generation) else { cancel();return }
        time+=step
        if fraction>=1 {
            if source === target || source.theme==target.theme { source.alternate() }
            else {
                let theme=source.theme
                source.change(to:target.theme)
                target.change(to:theme)
            }
            delivered=true
            finished=true
        }
    }
    func cancel() { finished=true }
}
