import SpriteKit

extension Placement {
    // Keep the user's chosen spot. A newly arrived table or worker only
    // borrows that space until the next change to the company.
    func visitorOrigin(in area:CGRect,left:Bool,avoiding taken:[CGRect])->CGPoint {
        let p=restore(in:area,wide:false,left:left)
        let body=CGRect(origin:p,size:CGSize(width:80,height:102))
        if !taken.contains(where:{ $0.intersects(body) }) { return p }
        return Placement.newcomer(in:area,occupied:taken).restore(in:area,wide:false,left:left)
    }
}

// These visitors have their own rigs and gestures. They never claim a place at
// the card table or substitute for a named performer in a worker's story.
enum FriendMove:String,CaseIterable {
    case idle,look,tap,trick,carry,land,doze,sleep,wake,lift
}

struct FriendBook {
    let id,name,species,trick:String
    let gift:GiftProfile?
    let portrait:[UInt8]?
    let frames:FriendTiles
    let clips:[FriendMove:[[Int]]]
    // Store the six fields inline for every possible pickup. Only the
    // transition actually selected by a drag needs arrays for display.
    struct LiftStep:Decodable {
        private let tile:Int
        private let x,y,foot,radius,shadow:UInt8
        var pose:[Int] { [tile,Int(x),Int(y),Int(foot),Int(radius),Int(shadow)] }

        init(_ p:[Int]) {
            tile=p[0]
            x=UInt8(p[1]); y=UInt8(p[2]); foot=UInt8(p[3])
            radius=UInt8(p[4]); shadow=UInt8(p[5])
        }
        init(from decoder:Decoder) throws {
            var row=try decoder.unkeyedContainer()
            tile=try row.decode(Int.self)
            x=try row.decode(UInt8.self)
            y=try row.decode(UInt8.self)
            foot=try row.decode(UInt8.self)
            radius=try row.decode(UInt8.self)
            shadow=try row.decode(UInt8.self)
            guard row.isAtEnd else { throw CocoaError(.fileReadCorruptFile) }
        }
    }
    let lifts:[FriendMove:[[LiftStep]]]

    var menuImage:CGImage {
        let id=clips[.idle]![0][0]
        if let image=(frames as? Frames)?.menuImage(id) { return image }
        if let custom=frames as? PersonalTiles { return custom.menuImage(id) }
        return frames.tile(id).texture.cgImage()
    }

    init(_ file:Personal.File,atlas:PersonalTiles) {
        id=file.id
        name=file.name
        species=file.species
        trick=file.trick
        portrait=Array(file.portrait)
        frames=atlas
        gift=nil
        var poses=[FriendMove:[[Int]]](),paths=[FriendMove:[[LiftStep]]]()
        for move in FriendMove.allCases where move != .lift {
            let cells=file.clips[move.rawValue]!
            let clip=cells.enumerated().map { n,tile ->[Int] in
                let shadow=move == .carry ? 0:move == .land ? min(n*11,75):75
                return [tile,0,0,atlas.foot,atlas.radius,shadow]
            }
            poses[move]=clip
            guard move != .carry else { continue }
            paths[move]=clip.map { row in
                // Start a pickup at the currently visible cell, with the
                // shadow losing contact before the hanging arc takes over.
                (0..<12).map { n in
                    var p=row
                    if n>0 { p[0]=n==11 ? file.clips["carry"]![0]:atlas.count+row[0]*10+n-1 }
                    p[5]=max(0,row[5]*(9-n)/9)
                    return LiftStep(p)
                }
            }
        }
        clips=poses
        lifts=paths
    }
    private struct Tracks:Decodable {
        let name,species,trick:String
        let clips:[String:[[Int]]]
        let lifts:[String:[[LiftStep]]]
    }

    static func names(_ root:URL) throws ->[String] {
        let dir=root.appendingPathComponent("Friends")
        let names=try JSONDecoder().decode([String].self,from:Data(contentsOf:dir.appendingPathComponent("list.json")))
        guard Set(names).count==names.count,names.allSatisfy({
            !$0.isEmpty && $0.utf8.allSatisfy((97...122).contains)
        }) else { throw CocoaError(.fileReadCorruptFile) }
        return names
    }
    static func load(_ root:URL) throws ->[FriendBook] {
        let dir=root.appendingPathComponent("Friends")
        let profiles=GiftProfile.load(dir)
        return try names(root).map { try FriendBook($0,folder:dir.appendingPathComponent($0),profile:profiles[$0]) }
    }

    init(_ id:String,folder:URL,profile:GiftProfile?) throws {
        let file=folder.appendingPathComponent("tracks.json")
        let book=try JSONDecoder().decode(Tracks.self,from:Data(contentsOf:file))
        let atlas=try Frames(folder)
        func valid(_ p:[Int])->Bool {
            p.count==6 && (0..<160).contains(p[1]) && (0..<204).contains(p[2]) &&
            atlas.fits(p[0],width:160-p[1],height:204-p[2]) &&
            (0...160).contains(p[3]) && p[4]>0 && p[4]<=min(p[3],160-p[3]) && (0...255).contains(p[5])
        }
        var poses=[FriendMove:[[Int]]](),paths=[FriendMove:[[LiftStep]]]()
        for motion in FriendMove.allCases where motion != .lift {
            guard let clip=book.clips[motion.rawValue],!clip.isEmpty,clip.allSatisfy(valid)
            else { throw CocoaError(.fileReadCorruptFile) }
            poses[motion]=clip
            if motion == .carry { continue }
            guard let rows=book.lifts[motion.rawValue],rows.count==clip.count,
                  rows.allSatisfy({ !$0.isEmpty && $0.allSatisfy {valid($0.pose)} })
            else { throw CocoaError(.fileReadCorruptFile) }
            paths[motion]=rows
        }
        self.id=id
        name=book.name
        species=book.species
        trick=book.trick
        gift=profile.flatMap { $0.valid(for:poses) ? $0:nil }
        portrait=nil
        frames=atlas
        clips=poses
        lifts=paths
    }
}

// The worker selection stays intact during an animal-only visit. Removing the
// final visitor returns to the same table or solo cast, even after a restart.
struct FriendRoster:Equatable {
    let ids:[String]
    private(set) var selected:Set<String>
    private(set) var only:Bool
    init(ids:[String],saved:[String],only:Bool) {
        self.ids=ids
        selected=Set(ids).intersection(saved)
        self.only=only && !selected.isEmpty
    }
    var saved:[String] { ids.filter(selected.contains) }
    mutating func toggle(_ id:String) {
        guard ids.contains(id) else { return }
        if !selected.insert(id).inserted { selected.remove(id) }
        if selected.isEmpty { only=false }
    }
    mutating func invite(_ group:[String]) {
        let members=Set(ids).intersection(group)
        guard !members.isEmpty else { return }
        selected=members
        only=true
    }
    mutating func showAll() { selected=Set(ids) }
    mutating func focus(_ id:String) {
        guard ids.contains(id) else { return }
        selected=[id]
        only=true
    }
    mutating func toggleWorkers() {
        if selected.isEmpty { showAll() }
        only = !only && !selected.isEmpty
    }
    mutating func dismiss() { selected=[];only=false }
}

final class FriendStage:SKScene {
    let book:FriendBook
    private let cast=SKNode()
    private let body=SKSpriteNode()
    private let shadow=SKSpriteNode()
    private var current:Frames.Tile?
    // Several gestures start on the idle drawing. Retain it only after
    // it was actually shown, and only on the active SpriteKit projection.
    private var opening:Frames.Tile?
    private(set) var canvas:FriendCanvas?
    private var displayed = -1
    private var left:Bool
    private(set) var motion=FriendMove.idle
    private(set) var sample=0
    private var raising=[[Int]]()
    private var previous:TimeInterval?
    private var fraction=0.0
    private var loops=0
    private var nextLook=0
    private var pending:FriendMove?
    private var hover=false
    private var held=false
    private var sway=0
    private(set) var pressed=false
    private(set) var sleeping=false
    private(set) var playbackPaused=false
    private(set) var active=false
    weak var exchangeOwner:Keepsakes?
    var exchanging:Bool { exchangeOwner != nil }
    var flight:GiftFlight?
    var available:Bool { active && !pressed && !held && !sleeping && !playbackPaused && pending==nil }
    var readyForGift:Bool { available && motion == .idle && !exchanging && book.gift != nil }
    func exchange(_ owner:Keepsakes?) {
        exchangeOwner=owner
        flight=nil
        resetClock()
    }
    func exchangeStep(_ move:FriendMove?=nil) {
        if let move { begin(move) } else { step() }
        draw()
    }
    var slow=false
    var ambient=true
    var pointerEnabled=true
    var facingLeft:Bool { left }
    func face(left:Bool) {
        guard readyForGift else { return }
        self.left=left
        cast.xScale=left ? -1:1
        if canvas != nil { draw() }
    }
    var dragging:Bool { held }
    var count:Int { track.count }
    private var track:[[Int]] { motion == .lift ? raising:book.clips[motion]! }
    private var pose:[Int] { track[sample] }
    private static let shade:SKTexture = {
        var pixels=Data()
        for y in 0..<12 {
            for x in 0..<128 {
                let a=(Double(x)-63.5)/64,b=(Double(y)-5.5)/6
                pixels.append(contentsOf:a*a+b*b<=1 ? [38,28,59,255]:[0,0,0,0])
            }
        }
        let result=SKTexture(data:pixels,size:CGSize(width:128,height:12))
        result.filteringMode = .nearest
        return result
    }()

    init(_ book:FriendBook,left:Bool) {
        self.book=book
        self.left=left
        super.init(size:CGSize(width:160,height:204))
        scaleMode = .aspectFit
        backgroundColor = .clear
        cast.position.x=80
        cast.xScale=left ? -1:1
        addChild(cast)
        cast.addChild(shadow)
        body.anchorPoint=CGPoint(x:0,y:1)
        body.zPosition=1
        cast.addChild(body)
    }
    required init?(coder:NSCoder) { fatalError() }

    // Switch projection without replaying a gesture or advancing its clock.
    // At other scales SpriteKit samples at different texel centers.
    @discardableResult func chooseCanvas(_ shadows:FriendShadows?,scale:CGFloat)->Bool {
        if let shadows,scale==2 {
            if canvas?.shadows === shadows { return true }
            canvas=FriendCanvas(shadows,book.frames,openingID:book.clips[.idle]![0][0])
            body.texture=nil
            shadow.texture=nil
            current=nil
            opening=nil
            displayed = -1
            book.frames.discardTextures()
        } else {
            guard canvas != nil else { return false }
            canvas=nil
        }
        if active { autoreleasepool { draw() } }
        return canvas != nil
    }

    func enter(phase:Int=0) {
        guard !active else { return }
        active=true
        loops=0
        nextLook=2+phase%3
        resetClock()
        begin(sleeping ? .sleep:.idle)
        sample=phase%count
        // A visitor can be dismissed in the same event that invited it.
        // Drain temporary texture-cache references before returning.
        autoreleasepool { draw() }
    }
    func leave() {
        active=false
        exchangeOwner?.cancel()
        pressed=false
        held=false
        hover=false
        pending=nil
        raising=[]
        motion = .idle
        sample=0
        current=nil
        opening=nil
        canvas?.clear()
        displayed = -1
        body.texture=nil
        book.frames.discardTextures()
        shadow.isHidden=true
        resetClock()
    }
    func pause(_ flag:Bool) {
        if flag { exchangeOwner?.cancel() }
        playbackPaused=flag
        resetClock()
        view?.isPaused=playbackPaused || !active
    }
    private func resetClock() { previous=nil;fraction=0 }

    private func draw() {
        let p=pose
        defer {
            if sample+1<count,let bank=book.frames as? Frames {
                let next=track[sample+1]
                if next[0] != p[0] && canvas?.contains(next) != true { bank.prepare([next[0]]) }
            }
        }
        if let canvas {
            if canvas.draw(p,left,motion) { return }
            self.canvas=nil
        }
        if shadow.texture==nil { shadow.texture=Self.shade }
        if displayed != p[0] {
            let first=p[0]==book.clips[.idle]![0][0]
            let picture=(first ? opening:nil) ?? book.frames.tile(p[0])
            if first { opening=picture }
            body.texture=picture.texture
            body.size=picture.texture.size()
            current=picture
            displayed=p[0]
        }
        body.position=CGPoint(x:p[1]-80,y:204-p[2])
        shadow.isHidden=p[5]==0
        shadow.alpha=CGFloat(p[5])/255
        shadow.size=CGSize(width:p[4]*2,height:12)
        shadow.position=CGPoint(x:p[3]-80,y:14)
    }

    // This is the clicked texel in the current pose, not the surrounding
    // rectangle or the contact shadow. Desktop points start at top left.
    func hit(_ p:CGPoint)->Bool {
        guard active,pointerEnabled,!playbackPaused,p.x>=0,p.y>=0,p.x<80,p.y<102,
              let mask=canvas?.mask ?? current?.mask else { return false }
        let x=Int(p.x*2),y=Int(p.y*2)
        return mask.contains((left ? 159-x:x)-pose[1],y-pose[2])
    }
    func approach(_ p:CGPoint) {
        let front=left ? 40-p.x:p.x-40
        let near=(0...86).contains(front) && (-15...100).contains(p.y)
        defer { hover=near }
        if active && !playbackPaused && !pressed && !sleeping && pointerEnabled && ambient && !exchanging &&
            motion == .idle && !hover && near {
            begin(.look)
            draw()
        }
    }
    func press(_ p:CGPoint)->Bool {
        guard !pressed,hit(p) else { return false }
        exchangeOwner?.cancel()
        pressed=true
        return true
    }
    func drag() {
        guard active,pressed,!held,!playbackPaused else { return }
        pending=nil
        held=true
        sleeping=false
        if motion == .lift || motion == .carry { return }
        raising=book.lifts[motion]![sample].map(\.pose)
        begin(.lift)
        draw()
    }
    func release(cancel:Bool=false,double:Bool=false) {
        guard pressed else { return }
        pressed=false
        if held {
            held=false
            settle()
        } else if !cancel {
            if sleeping { nap(false) }
            else { play(double ? .trick:.tap) }
        }
    }
    func play(_ move:FriendMove) {
        guard active,!playbackPaused,!held,!sleeping,move == .tap || move == .trick else { return }
        exchangeOwner?.cancel()
        if motion == .idle {
            begin(move)
            draw()
        } else if motion != .trick && pending != .trick { pending=move }
    }
    func nap(_ sleep:Bool) {
        guard active,sleeping != sleep else { return }
        exchangeOwner?.cancel()
        if playbackPaused { pause(false) }
        if pressed { release(cancel:true) }
        sleeping=sleep
        pending=nil
        if sleep && motion == .idle { begin(.doze) }
        if !sleep && motion == .sleep { begin(.wake) }
        draw()
    }

    private func begin(_ move:FriendMove) {
        motion=move
        sample=0
    }
    private func settle() {
        guard motion == .carry else { return }
        // Finish the shortest arc of the hanging sway before weight returns.
        if sample==0 { begin(.land);draw() }
        else { sway=sample<=count/2 ? -1:1 }
    }
    private func step() {
        // A hover often starts just before the click. Retrace a short
        // glance or finish the return, without cutting the ears or paws.
        if motion == .look && (pending != nil || sleeping) {
            if sample>0 && sample<count/2 { sample=max(0,sample-2);return }
            if sample==0 { sample=count-1 }
            else { sample=min(count-1,sample+1) }
        }
        if motion == .carry && !held {
            let distance=sway<0 ? sample:count-sample
            if distance<=3 { begin(.land) }
            else { sample+=sway*3 }
            return
        }
        sample+=1
        guard sample==count else { return }
        switch motion {
        case .lift:
            begin(.carry)
            raising=[]
            if !held { settle() }
        case .carry: sample=0
        case .sleep,.doze:
            begin(sleeping ? .sleep:.wake)
        default:
            if motion == .idle { loops+=1 }
            if sleeping { begin(.doze) }
            else if let move=pending { pending=nil;begin(move) }
            else if ambient && !exchanging && loops>=nextLook && !pressed {
                nextLook=loops+2+loops%3
                begin(.look)
            } else { begin(.idle) }
        }
    }
    override func update(_ currentTime:TimeInterval) {
        guard active,!playbackPaused,!exchanging else { return }
        defer { previous=currentTime }
        guard let previous else { return }
        fraction+=min(3,max(0,currentTime-previous)*60)*(slow ? 0.5:1)
        let ticks=Int(fraction+0.000001)
        if ticks==0 { return }
        fraction-=Double(ticks)
        for _ in 0..<ticks { step() }
        draw()
    }
}
