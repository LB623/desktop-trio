import SpriteKit

// One firefly travels from the actual hand socket, over the top of this
// stage, into the accessory and back onto the live silhouette. The light
// and both projections share the same clock, including pauses and slow play.
final class PalmLight:SKNode {
    enum Phase:String { case hand,up,lamp,search,back,brim }
    private(set) var phase=Phase.hand
    private(set) var age=0.0
    private(set) var point=CGPoint.zero
    let left:Bool
    private let air:AirScene
    private let socket:Socket
    private let fly=SKSpriteNode()
    private let sparks=(0..<4).map { _ in SKSpriteNode() }
    private var covered=false
    private let climb=58.0,descent=74.0
    // The transparent panel ends above the halo. Let it thin into a glint
    // before the transfer, without cutting even the outer wing pixels.
    private var ceiling:CGFloat { 2*Placement.performanceHeight-54 }
    var visible:Bool { !fly.isHidden }
    var progress:Double {
        switch phase {
        case .up:return age/climb
        case .back:return age/descent
        case .brim:return 1
        default:return 0
        }
    }
    var light:(UInt8,UInt8,UInt8)? {
        switch phase {
        case .lamp:
            let rise=min(1,(age+4)/11)
            let beat=cos(age/17)
            return (UInt8((229+18*beat)*rise),UInt8((146+17*beat)*rise),26)
        case .search:
            let fall=max(0,1-age/10)
            return (UInt8(9+215*fall),UInt8(3+135*fall),UInt8(1+25*fall))
        default:return nil
        }
    }
    init(air:AirScene,socket:Socket,left:Bool) {
        self.air=air
        self.socket=socket
        self.left=left
        super.init()
        zPosition=70
        for node in sparks+[fly] { node.isHidden=true;addChild(node) }
    }
    required init?(coder:NSCoder) { fatalError("Use init(air:socket:left:)") }

    func sense(_ dark:Bool) {
        guard phase == .lamp || phase == .search else { return }
        covered=dark
    }
    private func change(_ next:Phase) {
        phase=next
        age=0
        for node in sparks+[fly] { node.isHidden=true }
    }
    private func climbAt(_ u:CGFloat)->CGPoint {
        // Continue the last six-pixel horizontal and eight-pixel vertical
        // step, then curl back towards the centre of the stage.
        let x=socket.x*2,y=204-socket.y*2
        let t=1-u
        return CGPoint(x:x*t*t*t+3*(x+110)*u*t*t+3*72*u*u*t+146*u*u*u,
                       y:y+(ceiling-y)*(u+0.95*u*t*(2-3*u)))
    }
    private func descendAt(_ u:CGFloat,to p:CGPoint)->CGPoint {
        let t=1-u
        return CGPoint(x:146*t+p.x*u+58*sin(u*CGFloat.pi)*t,
                       y:p.y+(ceiling-p.y)*t*t+15*sin(2*CGFloat.pi*u)*t)
    }
    private func draw(_ u:Double,path:(CGFloat)->CGPoint) {
        point=path(u)
        fly.position=point
        fly.isHidden=false
        let tick=Int(age)
        let image=air.firefly(tick)
        fly.texture=image
        fly.size=image.size()
        fly.alpha=min(1,max(0,(ceiling-point.y)/32))
        fly.setScale(socket.scale*(0.28+0.72*fly.alpha))
        for (i,node) in sparks.enumerated() {
            let lag=4.5*Double(i+1)
            let past=path(max(0,u-lag/(phase == .up ? climb:descent)))
            let distance=hypot(point.x-past.x,point.y-past.y)
            node.isHidden=age<lag || distance<18
            if node.isHidden { continue }
            let trail=air.firefly(tick+i*2,trail:true)
            node.texture=trail
            node.size=trail.size()
            node.position=past
            node.setScale(0.87-0.14*CGFloat(i))
            node.alpha=fly.alpha*min(1,(distance-18)/14,(1-u)*6)
        }
    }
    private func brim(_ stage:Stage)->CGPoint {
        let clip=stage.clip,i=stage.state.index
        let eyes=clip.eyes[i]
        let x=(eyes[2]+12).rounded()
        let column=Int(x-clip.x[i])
        let mask=stage.skin.atlas.masks
        if (0..<clip.w).contains(column) {
            for y in 0..<min(clip.h,max(0,Int(eyes[3]))) {
                let bit=(i*clip.h+y)*clip.w+column
                if mask[bit/8] & (1 << (bit%8)) != 0 {
                    return CGPoint(x:x,y:204-CGFloat(y)+10)
                }
            }
        }
        return CGPoint(x:x,y:204-eyes[3]+39)
    }
    func advance(_ ticks:Double,in stage:Stage)->Bool {
        age+=ticks
        switch phase {
        case .hand:
            guard stage.toy.role == .sender else { return false }
            if stage.toy.sample>=socket.cue {
                change(.up)
                draw(0,path:climbAt)
            }
        case .up:
            if age>=climb { change(.lamp) }
            else { draw(progress,path:climbAt) }
        case .lamp:
            if covered { change(.search) }
            else if age>=420 { change(.back) }
        case .search:
            // A single look over the shoulder. Finish the pivot with planted
            // feet before a returning firefly approaches the helmet.
            if !stage.toy.playing,!stage.state.turning {
                let away = covered && (12..<95).contains(age)
                if stage.state.facingLeft != (left != away) {
                    stage.state.face(left:left != away)
                } else if !covered { change(.back) }
            }
        case .back:
            guard stage.state.motion == .home else { return false }
            if age>=descent { change(.brim) }
        case .brim:
            guard stage.state.motion == .home,age<82 else { return false }
        }
        if phase == .back || phase == .brim {
            let landing=brim(stage)
            draw(progress) { self.descendAt($0,to:landing) }
            if phase == .brim {
                let hop=sin(.pi*min(1,age/18))
                point.y+=7*hop
                fly.position=point
                fly.alpha=min(1,(82-age)/26)
                fly.setScale(socket.scale*(0.45+0.55*fly.alpha))
            }
        }
        let target:CGPoint
        if visible { target=point }
        else if phase == .search {
            target=CGPoint(x:80+190*cos(age/15),y:163+58*sin(age/23))
        } else { target=CGPoint(x:164,y:287) }
        let x=stage.state.facingLeft ? 2*Placement.pivot-target.x/2:target.x/2
        stage.state.paperSight=CGPoint(x:x,y:102-target.y/2)
        return true
    }
}
