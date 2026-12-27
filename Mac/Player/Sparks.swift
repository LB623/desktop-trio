import SpriteKit

// A tap and a landing use the worker's sampled poses as their clock. The four
// sprites are behind the worker and outside its hit mask, even while mirrored.
final class Sparks:SKNode {
    static let preference="Play.contactEffects"
    static func enabled(_ saved:Bool?,reduceMotion:Bool)->Bool {
        saved ?? !reduceMotion
    }
    var enabled=false { didSet { if !enabled { clear() } } }
    private enum Cue {
        case cap(CGPoint)
        case boots
    }
    private var cue:Cue?
    private var planted=[Int?](repeating:nil,count:2)
    private let grains=(0..<4).map { _ in SKSpriteNode() }
    private static func texture(_ rows:[String],_ mid:[UInt8],_ light:[UInt8])->SKTexture {
        let colours:[[UInt8]]=[[0,0,0,0],[53,34,61,255],mid+[255],light+[255]]
        let data=Data(rows.joined().flatMap { colours[$0.wholeNumberValue ?? 0] })
        let t=FrameSource.texture(data:data,size:CGSize(width:rows[0].count,height:rows.count))
        t.filteringMode = .nearest
        return t
    }
    private static let twinkles:[SKTexture]=[
        ([255,163,29],[255,253,176]), ([61,211,178],[227,255,211]),
        ([122,146,255],[247,251,255]), ([255,104,54],[255,227,140])
    ].map { (tint:[UInt8],light:[UInt8]) in
        texture(["...11...","..1221..","..1331..",".123321.","12333321",
                 "12333321",".123321.","..1331..","..1221..","...11..."],tint,light)
    }
    private static let dust=texture(["..1111..",".133321.","13322221","12222221",
                                     ".111111.","........"],[223,152,91],[255,231,169])

    override init() {
        super.init()
        zPosition=1.5
        isHidden=true
        for node in grains { addChild(node) }
    }
    required init?(coder:NSCoder) { fatalError() }

    func clear() {
        cue=nil
        isHidden=true
    }
    func knock(_ point:CGPoint,art:String) {
        guard enabled else { return }
        let tone:Int
        switch art {
        case "night","xiaoman","star": tone=1
        case "aliu","indigo": tone=2
        case "laojiao","ember": tone=3
        default: tone=0
        }
        for node in grains { node.texture=Self.twinkles[tone] }
        cue = .cap(point)
    }
    func drop() {
        guard enabled else { return }
        for node in grains { node.texture=Self.dust }
        planted[0]=nil
        planted[1]=nil
        cue = .boots
    }
    private func show(_ i:Int,_ x:Double,_ y:Double,_ w:Double,_ h:Double,_ alpha:Double) {
        let node=grains[i]
        node.position=CGPoint(x:x.rounded(),y:y.rounded())
        node.size=CGSize(width:2*(w*0.5).rounded(),height:2*(h*0.5).rounded())
        node.alpha=min(1,max(0,alpha))
        node.isHidden=false
        isHidden=false
    }
    func update(_ state:Interaction,skin:Skin) {
        guard let cue else { return }
        guard state.pointerEnabled,!state.sleepRequested,!state.dragging else { clear();return }
        let frame=state.index-state.clips[state.motion.rawValue]![0]
        isHidden=true
        for node in grains { node.isHidden=true }
        switch cue {
        case let .cap(origin):
            guard state.motion == .tapHead else { clear();return }
            // The brim first gives way. The glints leave as the head springs up.
            for (i,(delay,dx,dy)) in [(7,-27.0,25.0),(8,2.0,38.0),(10,25.0,22.0)].enumerated() {
                let t=Double(frame-delay)/13
                guard t>=0,t<1 else { continue }
                let u=1-(1-t)*(1-t)
                let size=(i==1 ? 16.0:12.0)*(0.5+min(0.5,t*2)-0.75*t*t)
                show(i,origin.x+dx*u,origin.y+dy*u-9*t*t,size,size*1.25,4*(1-t))
            }
        case .boots:
            if state.motion == .pickup || state.motion == .swing { return }
            guard state.motion == .land else { clear();return }
            // The far sole settles first, then the near heel rolls down. Use the
            // planted anchors, so a different landing or a held frame works too.
            let atlas=skin.atlas
            let rest=atlas.anchors[state.clips["home"]![0]]
            for k in 0..<2 {
                let boot=atlas.anchors[state.index][k]
                guard boot==rest[k] else { continue }
                if planted[k]==nil { planted[k]=frame }
                let side=k==0 ? -1.0:1.0
                for j in 0..<2 {
                    let t=Double(frame-planted[k]!-j*2)/Double(12+j*2)
                    guard t>=0,t<1 else { continue }
                    let root=boot[0]+(k==0 ? -19:28)
                    let x=root+side*((j==0 ? 23:17)*t*(2-t)+3)
                    let y=204-boot[1]-9+(j==0 ? 8:15)*4*t*(1-t)
                    let size=(j==0 ? 13.0:9.0)*(1-0.52*t)
                    show(2*k+j,x,y,size,size*0.7,2.4*(1-t))
                }
            }
        }
    }
}
