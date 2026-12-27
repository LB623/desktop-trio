import SpriteKit

// Only an explicit selection in the roster changes the next launch.
// Older installations and a roster whose selected actors no longer exist
// open the table, with any extra enabled actors beside it.
struct CrewPlan {
    static let preference="Actors.independent"
    let solo:Bool
    let returning:Set<String>
    init(_ cast:[ActorPackage],independent:Bool,enabled:(ActorPackage)->Bool?) {
        let selected=cast.filter { enabled($0) ?? Theatre.company.contains($0.characterID) }
        solo=independent && !selected.isEmpty
        let showTable = !solo
        returning=Set(selected.filter { !showTable || !Theatre.company.contains($0.characterID) }.map(\.actorID))
    }
}

// Identity follows the roster, even when the table and solo panels exchange
// performers. The label distinguishes unavailable actions without colour.
struct CrewMember {
    let key,name,skin,title:String
    let onDuty,canLocate,individual:Bool

    init(_ stage:Stage,active:Bool,table:Theatre?,stopped:Bool) {
        let person=stage.actor
        key=person.actorID
        name=person.name
        let group=table?.hasSeat(person)==true ? table:nil
        if let group { skin=group.outfit(person.characterID).skinID }
        else { skin=stage.skin.skinID }
        individual=active && !stopped && group==nil
        onDuty=individual || (group != nil && !stopped)
        let present=group?.onStage(person.characterID) ?? individual
        canLocate=onDuty && present
        let whereNow:String
        if stopped { whereNow="已收工" }
        else if !onDuty { whereNow="休息中" }
        else if !present { whereNow="出门拿工具" }
        else if let group {
            whereNow=group.clock.beat == .nap ? "午睡中":group.clock.performing ? "演出中":"小剧场"
        } else if stage.playbackPaused { whereNow="已暂停" }
        else if stage.state.sleeping { whereNow="午睡中" }
        else { whereNow=stage.skin.title }
        title=name+" · "+whereNow
    }

    var locateTitle:String { canLocate ? "找一下"+name : name+"出门拿工具了" }
    var toggleTitle:String { individual ? "让"+name+"休息" : "叫"+name+"上场" }

    static func canLeave(_ stage:Stage)->Bool {
        let state=stage.state
        // A paused solo pose can be hidden and resumed. Never park a worker
        // halfway through a pickup, a landing or a shared prop transfer.
        return !stage.pressed && !state.dragging && !state.grabbed && state.atHome &&
            !state.relocating && !state.hopping && ![.pickup,.swing,.land].contains(state.motion) &&
            !stage.toy.recovering && (!stage.toy.playing || stage.playbackPaused)
    }

    static func canSplit(_ table:Theatre?)->Bool {
        guard let table else { return true }
        return [.deal,.work,.open,.nap].contains(table.clock.beat)
    }

    // Rest poses have separate animated pupils. Use the first reaction pose
    // for the menu, keeping the eyes, helmet and braid in a single crop.
    static func portrait(_ skin:Skin)->CGImage? {
        guard let first=skin.atlas.clip.clips["tapBody"]?.first else { return nil }
        let bank=skin.atlas.frames
        return bank.menuImage(bank.order[first])?.cropping(to:CGRect(x:30,y:0,width:156,height:132))
    }
}

// When the trio shares the table, change the visible seat and its off-stage
// counterpart together. Only Stage persists the choice to the actor's key.
struct Workwear {
    let stage:Stage
    let group:Theatre?
    private var id:String { stage.actor.characterID }

    init?(_ stage:Stage,active:Bool,table:Theatre?) {
        let person=stage.actor
        let group=table?.hasSeat(person)==true ? table:nil
        guard active || group != nil,person.skin("night") != nil,person.skin("classic") != nil,
              group?.canWear(person.characterID,"night") != false,
              group?.canWear(person.characterID,"classic") != false else { return nil }
        self.stage=stage
        self.group=group
    }

    var atNight:Bool {
        let current=group?.outfit(id) ?? stage.waiting ?? stage.skin
        return current.skinID=="night"
    }
    var next:Skin { stage.actor.skin(atNight ? "classic":"night")! }
    func change(to skinID:String) {
        guard group?.wear(id,skinID) != false else { return }
        stage.wear(skinID)
    }
    static func nextShift(_ people:[Workwear])->String {
        people.allSatisfy(\.atNight) ? "classic":"night"
    }
    static func restore(_ stages:[Stage],at table:Theatre) {
        for stage in stages where table.hasSeat(stage.actor) {
            if !table.wear(stage.actor.characterID,stage.skin.skinID) {
                table.wear(stage.actor.characterID,stage.actor.standard.skinID)
            }
        }
    }
}

// A short-lived, non-interactive cue. Its clock is independent of the scene,
// so a paused worker can still be found without advancing their performance.
final class Locator:SKNode {
    private(set) var target:String?
    private var since:TimeInterval?
    private static let pin:SKTexture = {
        let pattern=[
            "....#####....",
            "..##wwwww##..",
            ".#wwyyyyyww#.",
            ".#wyyyooyyw#.",
            "#wyyyo#ooyyo#",
            "#wyy#www#yyo#",
            "#yyy#www#yyo#",
            "#oyyy###yyyo#",
            ".#oyyyyyyyo#.",
            ".#ooyyyyyoo#.",
            "..#ooyyyoo#..",
            "...#ooyoo#...",
            "....#ooo#....",
            ".....#o#.....",
            "......#......"
        ]
        let colours:[Character:[UInt8]]=[
            ".":[0,0,0,0],"#":[33,25,56,255],"o":[233,112,22,255],
            "y":[255,198,42,255],"w":[255,251,204,255]
        ]
        let data=Data(pattern.joined().flatMap { colours[$0]! })
        let image=CGImage(width:13,height:15,bitsPerComponent:8,bitsPerPixel:32,bytesPerRow:52,
                          space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGBitmapInfo(rawValue:CGImageAlphaInfo.last.rawValue),
                          provider:CGDataProvider(data:data as CFData)!,decode:nil,shouldInterpolate:false,intent:.defaultIntent)!
        let texture=FrameSource.texture(cgImage:image)
        texture.filteringMode = .nearest
        return texture
    }()
    private let pin=SKSpriteNode()
    private var sparks=[SKSpriteNode]()
    private var shift=CGPoint.zero,from=CGPoint.zero,toward=CGPoint.zero
    private var changed=0.0

    override init() {
        super.init()
        isHidden=true
        zPosition=160
        addChild(pin)
        for _ in 0..<4 {
            let star=SKSpriteNode()
            addChild(star)
            sparks.append(star)
        }
    }
    required init?(coder:NSCoder) { fatalError() }

    func show(_ id:String) {
        if pin.texture==nil {
            pin.texture=Self.pin
            for star in sparks { star.texture=KeyEcho.glint }
        }
        target=id
        since=nil
        isHidden=true
    }

    func clear() {
        target=nil
        since=nil
        isHidden=true
    }

    func update(_ now:TimeInterval,at center:CGPoint?,offset:CGPoint) {
        guard target != nil,let center else { clear();return }
        // Follow dragging and walking exactly. A prop opening above the
        // helmet or a change of posture gets a short, eased adjustment.
        if since==nil {
            since=now
            shift=offset
            toward=offset
        }
        let f=max(0,(now-since!)*60)
        if f>=106 { clear();return }
        if toward != offset { from=shift;toward=offset;changed=f }
        if shift != toward {
            let dx=toward.x-from.x,dy=toward.y-from.y
            let u=min(1,(f-changed)/max(11,hypot(dx,dy)/6))
            let ease=u*u*(3-2*u)
            shift=CGPoint(x:from.x+dx*ease,y:from.y+dy*ease)
        }
        let scale=1-0.26*min(1,abs(shift.x)/43)
        setScale(scale)
        let t=min(1,f/11),enter=1-(1-t)*(1-t)
        let bounce=abs(sin(.pi*(f-11)/25))*10*min(1,(106-f)/27)
        let end=min(1,(106-f)/17)
        let width=(39*(0.72+0.28*enter)*(0.8+0.2*end)/2).rounded()*2
        pin.size=CGSize(width:width,height:width+6)
        isHidden=false
        alpha=min(1,f/5,end)
        position=CGPoint(x:(center.x+shift.x).rounded(),
                         y:(center.y+shift.y+scale*(24*(1-enter)+bounce+12*(1-end))).rounded())
        for (i,star) in sparks.enumerated() {
            let age=f-8-Double(i/2)*7
            let u=max(0,min(1,age/24))
            let side=i%2==0 ? 1 : -1
            let size=Int((sin(.pi*u)*(i<2 ? 8:5)).rounded())*2
            star.isHidden=size<2
            star.size=CGSize(width:size,height:size)
            star.position=CGPoint(x:side*Int((20+25*u).rounded()),
                                  y:Int(((i<2 ? 6.0:-16.0)+18*u-10*u*u).rounded()))
        }
    }
}
