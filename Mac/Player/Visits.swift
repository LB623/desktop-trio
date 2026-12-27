import SpriteKit

enum VisitRole { case sender,receiver,retort,reply }
enum PlaneEnding { case pocket, retort, intercept }

struct Socket:Decodable {
    let x,y,angle,scale:CGFloat
    let cue:Int
    func point(_ origin:CGPoint,_ left:Bool)->CGPoint {
        CGPoint(x:origin.x+(left ? 2*Placement.pivot-x : x),y:origin.y+Placement.size.height-y)
    }
}

struct VisitClips {
    struct Clip {
        let book:ToyBook
        let socket:Socket
        init(_ path:URL,_ copies:ToyTrackCache=ToyTrackCache()) throws {
            book=try ToyBook(path,copies)
            socket=try JSONDecoder().decode(Socket.self,from:Data(contentsOf:path.appendingPathComponent("socket.json")))
            guard socket.cue>0,socket.cue<book.ordinary.count,socket.scale>0 else { throw CocoaError(.fileReadCorruptFile) }
        }
    }
    let send,receive:Clip
    let reply:Clip?
    func clip(_ role:VisitRole)->Clip {
        switch role {
        case .sender:return send
        case .receiver:return receive
        case .retort,.reply:return reply!
        }
    }
    init(_ folder:URL,_ copies:ToyTrackCache=ToyTrackCache()) throws {
        send=try Clip(folder.appendingPathComponent("send"),copies)
        receive=try Clip(folder.appendingPathComponent("catch"),copies)
        let path=folder.appendingPathComponent("reply")
        reply=FileManager.default.fileExists(atPath:path.path) ? try Clip(path,copies) : nil
    }
}

enum Visit:Int,CaseIterable {
    case plane,star,bubble,firefly
    static let trio:[Visit]=[.plane,.star,.bubble]
    var title:String {
        switch self {
        case .plane: return "老焦的飞机落到大力帽上"
        case .star: return "大力弹颗星星给阿溜"
        case .bubble: return "阿溜吹泡泡粘老焦胡子"
        case .firefly: return "萤火接力 · 小满和大力"
        }
    }
    var sender:String {
        switch self { case .plane:return "laojiao"; case .star:return "dali"; case .bubble:return "aliu"; case .firefly:return "xiaoman" }
    }
    var receiver:String {
        switch self { case .plane,.firefly:return "dali"; case .star:return "aliu"; case .bubble:return "laojiao" }
    }
    var art:String {
        switch self { case .plane:return "plane"; case .star:return "star"; case .bubble:return "bubble"; case .firefly:return "firefly" }
    }
}

struct VisitActor {
    let stage:Stage
    let origin:CGPoint
    var id:String { stage.actor.characterID }
}

// Desktop coordinates in points, y up. Both end tangents match the two
// sockets. On a vertical stack the path swings out to the roomier side.
struct AirPath {
    let kind:Visit
    let start,end:CGPoint
    let out,into:Socket
    let left,otherLeft:Bool
    private(set) var ticks:Int
    private(set) var crossing:Int?
    private var samples=[CGPoint]()
    private let high:CGPoint
    private var headings=[CGFloat]()
    private let lead,up,down,brake:CGPoint
    private let split:CGFloat
    private let wave:CGFloat
    init(_ kind:Visit,from a:VisitActor,to b:VisitActor,screen:CGRect,returning:Bool=false,via:CGPoint?=nil) {
        self.kind=kind
        let one=a.stage.skin.visitClip(returning ? .retort : .sender,for:kind)!.socket
        let two=b.stage.skin.visitClip(returning ? .reply : .receiver,for:kind)!.socket
        let l=a.stage.state.facingLeft, r=b.stage.state.facingLeft
        let s=one.point(a.origin,l),e=two.point(b.origin,r)
        let direction:CGFloat=l ? -1 : 1
        left=l;otherLeft=r;out=one;into=two
        start=s;end=e
        let dx=abs(e.x-s.x),dy=abs(e.y-s.y)
        let side=l==r
        let extra:CGFloat=kind == .firefly ? (returning ? 47:58) : returning ? 49 : kind == .star ? 95 : kind == .bubble ? 65 : 69
        let top=min(screen.maxY-25,max(s.y,e.y)+extra+min(dx*0.13,142))
        func limit(_ x:CGFloat)->CGFloat { max(screen.minX+25,min(screen.maxX-25,x)) }
        let midX=side ? limit((s.x+e.x)/2+direction*(95+min(96,dy*0.24))) : (s.x+e.x)/2
        let leftRise=max(0,top-s.y),rightRise=max(0,top-e.y)
        let first=hypot(midX-s.x,leftRise),last=hypot(midX-e.x,rightRise)
        let k=max(0.23,min(0.77,first/max(1,first+last)))
        if side {
            // The outermost point has a vertical tangent. A climbing plane
            // must still have room above it to curl over the upper helmet.
            let y=(s.y+e.y)/2+min(22,dy*0.12)
            let tangent=(e.y-s.y)*0.24
            high=CGPoint(x:midX,y:y)
            split=0.5
            up=CGPoint(x:midX,y:y-tangent)
            down=CGPoint(x:midX,y:y+tangent)
        } else {
            high=CGPoint(x:midX,y:top)
            split=k
            let crest=min(dx*0.265,0.45*min(first,last))
            up=CGPoint(x:limit(midX-direction*crest*2*k),y:top)
            down=CGPoint(x:limit(midX+direction*crest*2*(1-k)),y:top)
        }
        let reach=min(0.52*first,14+dx*0.27)
        let push=kind == .plane ? min(leftRise*0.65,first*0.51) : kind == .star ? leftRise*0.67 : kind == .firefly ? min(65,leftRise*0.71):leftRise*0.32
        let dx0=kind == .plane ? min(push*(returning ? 0.839 : 0.325),side ? 75 : reach) :
            (side ? min(75,first*0.24) : kind == .star ? min(reach,5+dx*0.1) : reach)
        lead=CGPoint(x:limit(s.x+direction*dx0),y:s.y+push)
        let approach=side ? min(85,max(45,abs(midX-e.x)*0.55)) :
            (kind == .plane ? min(last*0.46,rightRise*0.72,dx*0.28+13) : min(last*0.4,dx*0.24+14))
        let dy1=kind == .plane ? min(rightRise,approach*(returning ? 0.404 : 0.675)) :
            (side && e.y>s.y ? rightRise : kind == .star ? rightRise*0.65 : min(rightRise,10+dx*0.01))
        if kind == .firefly {
            // Hover above the landing spot, then fold the wings on contact.
            let dx=min(17,approach*0.44)
            brake=CGPoint(x:limit(e.x+(r ? -dx:dx)),y:e.y+min(38,rightRise*0.71))
            wave=min(9,max(0,screen.maxY-20-top))
            ticks=max(two.cue+14,Int(min(460,47+(first+last)/6.7).rounded()))
        } else {
            brake=CGPoint(x:limit(e.x+(r ? -approach : approach)),y:e.y+dy1)
            wave=kind == .bubble ? min(6,max(0,screen.maxY-19-top)) : 0
            ticks=max(two.cue+14,Int((min(440,39+(first+last)/(kind == .bubble ? 7.2 : 9.3))).rounded()))
        }
        if let via {
            passOver(via)
            return
        }
        // Only stretch the fast parts of a long journey. On a high screen a
        // steep descent otherwise moves a whole star in one display interval.
        var costs=[CGFloat(0)]
        let arc=(0...ticks).map { rawPoint(CGFloat($0)/CGFloat(ticks)) }
        var previous=one.angle
        for (a,b) in zip(arc,arc.dropFirst()) {
            var cost=max(1,hypot(b.x-a.x,b.y-a.y)/(kind == .firefly ? 8:12))
            if kind == .plane {
                let heading=atan2(a.y-b.y,direction*(b.x-a.x))*180 / .pi
                cost=max(cost,abs((heading-previous).remainder(dividingBy:360))/6)
                previous=heading
            }
            costs.append(costs.last!+cost)
        }
        if costs.last!>CGFloat(ticks) {
            ticks=Int(ceil(costs.last!))
            var j=1
            for n in 0...ticks {
                let time=costs.last!*(CGFloat(n)/CGFloat(ticks))
                while costs[j]<time { j+=1 }
                let f=(time-costs[j-1])/(costs[j]-costs[j-1])
                samples.append(Self.between(arc[j-1],arc[j],f))
            }
        }
        if kind == .plane {
            let arrival=left==otherLeft ? two.angle : 180-two.angle
            // Steer through the bend, keeping both sockets exact. Limiting
            // from each end starts banking before a tight turn, not after it.
            headings=[one.angle]
            let bank:CGFloat=7
            var heading=one.angle
            for n in 1..<ticks {
                let t=CGFloat(n)/CGFloat(ticks)
                let offset=2/CGFloat(ticks)
                let a=point(t-offset),b=point(t+offset)
                let tilt=atan2(a.y-b.y,direction*(b.x-a.x))*180 / .pi
                heading+=(tilt-heading).remainder(dividingBy:360)
                headings.append(heading)
            }
            headings.append(heading+(arrival-heading).remainder(dividingBy:360))
            var curve=headings
            for n in 1..<ticks {
                let prior=curve[n-1]
                curve[n]=min(prior+bank,max(prior-bank,curve[n]))
            }
            for n in (1..<ticks).reversed() {
                let after=headings[n+1]
                headings[n]=min(after+bank,max(after-bank,headings[n]))
                curve[n]=(curve[n]+headings[n])/2
            }
            for n in 1..<ticks {
                let r=min(3,n,ticks-n)
                let smooth=curve[(n-r)...(n+r)].reduce(0,+)/CGFloat(2*r+1)
                let low=max(headings[n-1]-bank,headings[ticks]-bank*CGFloat(ticks-n))
                let high=min(headings[n-1]+bank,headings[ticks]+bank*CGFloat(ticks-n))
                headings[n]=min(high,max(low,smooth))
            }
        }
    }
    // A single return trajectory even if the middle worker changes his
    // mind. The wing passes through his open hand on an exact frame.
    private mutating func passOver(_ hand:CGPoint) {
        let d:CGFloat=left ? -1:1
        let startAngle=out.angle,endAngle=180-into.angle
        let first=hypot(hand.x-start.x,hand.y-start.y)
        let last=hypot(end.x-hand.x,end.y-hand.y)
        func duration(_ length:CGFloat)->Int {
            Int(ceil(length/(4.8+min(3.6,max(0,length-240)/210))))
        }
        let approach=max(22,duration(first))
        let depart=max(into.cue+4,duration(last))
        crossing=approach
        ticks=approach+depart
        // Hermite tangents in pt/tick. Match the hand velocity and the
        // crease of the glider at both ends. The middle tangent is shared.
        func tangent(_ degrees:CGFloat,_ v:CGFloat)->CGPoint {
            let a=degrees * .pi/180
            return CGPoint(x:d*v*cos(a),y:-v*sin(a))
        }
        let middle=tangent(16,min(5,first/CGFloat(approach),last/CGFloat(depart)))
        let launch=tangent(startAngle,min(4.55,first/CGFloat(approach)*1.43))
        let finish=tangent(endAngle,min(4,last/CGFloat(depart)))
        func leg(_ p:CGPoint,_ q:CGPoint,_ u:CGPoint,_ v:CGPoint,_ n:Int,_ i:Int)->(CGPoint,CGFloat) {
            let f=CGFloat(n),t=CGFloat(i)/f,r=1-t
            func axis(_ a:CGFloat,_ b:CGFloat,_ c:CGFloat,_ e:CGFloat,_ damp:CGFloat=0)->(CGFloat,CGFloat) {
                // Cap the vertical bow even on an ultrawide desktop, without
                // flattening the takeoff and contact tangents.
                let k=1+damp*t*r
                let x=a+(b-a)*t*t*(3-2*t)+f*t*r*(r*c-t*e)/k
                let speed=6*t*r*(b-a)/f+(1-2*t)*(r*c-t*e)/(k*k)-t*r*(c+e)/k
                return (x,speed)
            }
            let x=axis(p.x,q.x,u.x,v.x),y=axis(p.y,q.y,u.y,v.y,max(0,f-53)/9)
            return (CGPoint(x:x.0,y:y.0),atan2(-y.1,d*x.1)*180 / .pi)
        }
        for i in 0...ticks {
            let frame=i<=approach ? leg(start,hand,launch,middle,approach,i) :
                leg(hand,end,middle,finish,depart,i-approach)
            samples.append(frame.0)
            headings.append(frame.1)
        }
        for i in (1..<approach).reversed() {
            headings[i]=max(headings[i],headings[i+1]-7)
        }
    }
    private static func between(_ a:CGPoint,_ b:CGPoint,_ t:CGFloat)->CGPoint {
        CGPoint(x:a.x+(b.x-a.x)*t,y:a.y+(b.y-a.y)*t)
    }
    func point(_ u:CGFloat)->CGPoint {
        if samples.isEmpty { return rawPoint(u) }
        if u<=0 { return start }
        if u>=1 { return end }
        let i=u*CGFloat(ticks)
        return Self.between(samples[Int(i)],samples[Int(i)+1],i-floor(i))
    }
    private func rawPoint(_ u:CGFloat)->CGPoint {
        func bezier(_ a:CGPoint,_ b:CGPoint,_ c:CGPoint,_ d:CGPoint,_ t:CGFloat)->CGPoint {
            let q=1-t
            let f=q*q*q,g=3*q*q*t,h=3*q*t*t,j=t*t*t
            return CGPoint(x:f*a.x+g*b.x+h*c.x+j*d.x,y:f*a.y+g*b.y+h*c.y+j*d.y)
        }
        if u<=0 { return start }
        if u>=1 { return end }
        var p=u<split ? bezier(start,lead,up,high,u/split) : bezier(high,down,brake,end,(u-split)/(1-split))
        p.y+=wave*sin(4 * .pi*u)*sin(.pi*u)
        return p
    }
    func angle(_ u:CGFloat)->CGFloat {
        if kind == .bubble || kind == .firefly { return 0 }
        if kind == .star { return out.angle*(1-u)+into.angle*u+360*u*u*(3-2*u) }
        let index=max(0,min(CGFloat(ticks),u*CGFloat(ticks)))
        let i=Int(index)
        let fraction=index-CGFloat(i)
        return headings[i]+(headings[min(ticks,i+1)]-headings[i])*fraction
    }
}

// One small transparent, non-interactive scene. Each bead samples an earlier
// position on the actual path rather than spinning a rigid tail with the nose.
final class AirScene:SKScene {
    static let side:CGFloat=132
    private let bank:Frames
    private let tracks:[String:[Int]]
    private let lantern:Frames
    private let wings,motes:[Int]
    private let parcel=SKSpriteNode()
    private let beads=(0..<6).map { _ in SKSpriteNode() }
    private(set) var point=CGPoint.zero
    private(set) var showing=false
    private var drift=CGPoint.zero
    init(resources:URL) throws {
        let folder=resources.appendingPathComponent("Visits/air")
        let frames=try Frames(folder)
        bank=frames
        tracks=try JSONDecoder().decode([String:[Int]].self,from:Data(contentsOf:folder.appendingPathComponent("tracks.json")))
        for (key,n) in [("plane",180),("star",180),("bubble",40),("trail",3),("roll",1800),("shine",51)] {
            guard let a=tracks[key],a.count==n,a.allSatisfy(frames.order.indices.contains) else { throw CocoaError(.fileReadCorruptFile) }
        }
        let lamp=resources.appendingPathComponent("Lantern/air")
        lantern=try Frames(lamp)
        let poses=try JSONDecoder().decode([String:[Int]].self,from:Data(contentsOf:lamp.appendingPathComponent("tracks.json")))
        guard let art=poses["firefly"],art.count==24,let path=poses["trail"],path.count==8,
              (art+path).allSatisfy(lantern.order.indices.contains) else { throw CocoaError(.fileReadCorruptFile) }
        wings=art
        motes=path
        super.init(size:CGSize(width:Self.side*2,height:Self.side*2))
        backgroundColor = .clear
        scaleMode = .aspectFit
        for bead in beads { addChild(bead) }
        parcel.zPosition=1
        addChild(parcel)
        hide()
    }
    required init?(coder:NSCoder) { fatalError("Use init(resources:)") }
    func firefly(_ time:Int,trail:Bool=false)->SKTexture {
        let track=trail ? motes:wings
        return lantern[track[time%track.count]]
    }
    func hide() {
        showing=false
        parcel.isHidden=true
        for bead in beads { bead.isHidden=true }
    }
    func fade(_ value:CGFloat) {
        let x=drift.x*value,y=drift.y*value+0.9*(1-value)
        parcel.position.x+=x
        parcel.position.y+=y
        parcel.alpha=value*(2-value)
        parcel.xScale*=0.86+0.13*value
        parcel.yScale*=0.86+0.13*value
        parcel.zRotation+=0.06
        for bead in beads { bead.alpha*=value }
    }
    func show(_ path:AirPath,age:Double) {
        parcel.alpha=1
        showing=true
        let kind=path.kind, u=CGFloat(age)/CGFloat(path.ticks)
        point=path.point(u)
        let next=path.point(min(1,u+1/CGFloat(path.ticks)))
        drift=CGPoint(x:max(-10,min(10,2*(next.x-point.x))),y:max(-10,min(10,2*(next.y-point.y))))
        let angle=path.angle(u)
        let bankTime=path.crossing.map { CGFloat(age)/CGFloat($0) } ?? u
        let roll=kind == .plane && path.left != path.otherLeft ?
            Int((16*min(1,max(0,(bankTime-0.32)/0.36))).rounded()) : 0
        let image:SKTexture
        if kind == .firefly {
            let cycle=max(1,(CGFloat(path.ticks)/CGFloat(wings.count)).rounded())
            image=lantern[wings[Int((u*CGFloat(wings.count)*cycle).rounded())%wings.count]]
        } else if kind == .bubble {
            let flipped=path.otherLeft != path.left
            let frame=Int((u*(flipped ? 50 : 10)).rounded())
            image=bank[tracks[flipped ? "shine" : "bubble"]![frame]]
        } else if roll>0 && roll<16 {
            let i=Int((angle/3).rounded())
            image=bank[tracks["roll"]![(roll-1)*120+((i%120)+120)%120]]
        } else {
            let i=Int((angle/2).rounded())*(roll==16 ? -1 : 1)
            let frame=((i%180)+180)%180
            image=bank[tracks[kind.art]![frame]]
        }
        let direction:CGFloat=path.left ? -1 : 1
        let scale=path.out.scale*(1-u)+path.into.scale*u
        let center=CGPoint(x:Self.side+2*(point.x-point.x.rounded()),y:Self.side+2*(point.y-point.y.rounded()))
        parcel.isHidden=false
        parcel.position=center
        parcel.texture=image
        parcel.size=image.size()
        parcel.xScale=kind == .firefly ? scale:direction*scale
        parcel.zRotation=0
        parcel.yScale=roll==16 ? -scale : scale
        let trail=kind == .firefly ? nil:bank[tracks["trail"]![kind.rawValue]]
        for (i,node) in beads.enumerated() {
            let lag=CGFloat(i+1)*(kind == .bubble ? 3.8 : 2.5)
            let q=path.point(max(0,u-lag/CGFloat(path.ticks)))
            let x=q.x-point.x, y=q.y-point.y
            let d=hypot(x,y)
            node.isHidden = d<15 || d>58 || age<lag
            if node.isHidden { continue }
            let size=CGFloat(1)-CGFloat(i)*0.115
            let tile=trail ?? lantern[motes[(Int(age)+2*i)%motes.count]]
            node.texture=tile
            node.size=tile.size()
            node.position=CGPoint(x:center.x+2*x,y:center.y+2*y+sin(age*0.3+Double(i)*1.8)*5)
            node.setScale(size)
            node.alpha=min(1,(1-u)*7,(d-15)/6,(58-d)/9)*size
        }
    }
}

// Only those actually touching the plane share a performance clock.
// A failed interception must not change the original flight.
final class Visits {
    private struct Interceptor {
        let actor:VisitActor
        let left:Bool
        var original:Bool
        var reaching=false
        func release() {
            let s=actor.stage
            s.leaveVisit(withdraw:true)
            if s.state.requestedLeft==left { s.face(left:original) }
        }
    }
    private struct Pair {
        let kind:Visit
        let a:Stage
        var b:Stage
        var originalA,originalB:Bool
        let left:Bool
        var right:Bool
        var returning=false
        var window:VisitActor?
        var thief:Interceptor?
        var waiting=0
        var path:AirPath?
        var time=0.0
        var receiving=false
        var landed=false
        var sending:VisitRole { returning ? .retort : .sender }
        var catching:VisitRole { returning ? .reply : .receiver }
        var stolen:Bool { returning && b.actor.characterID=="aliu" }
        var released:Bool { if let path { return time>=Double(path.out.cue) };return false }
        var age:Double { time-Double(path?.out.cue ?? 0) }
        func restore() {
            thief?.release()
            a.leaveVisit(withdraw:!released)
            b.leaveVisit(withdraw:!landed)
            if a.state.requestedLeft==left { a.face(left:originalA) }
            if b.state.requestedLeft==right { b.face(left:originalB) }
        }
    }
    let air:AirScene
    private var pair:Pair?
    private var queue=[Visit]()
    private var ending=PlaneEnding.pocket
    private var lastEnding=PlaneEnding.pocket
    private weak var watcher:Stage? {
        willSet { watcher?.state.paperSight=nil }
    }
    private var patience=0
    private var quiet=0
    private var next=150
    private var previous:Visit?
    private var fade=0
    var automatic=true
    var engaged:Bool { pair != nil || !queue.isEmpty || fade>0 }
    func needsClock(active:Int)->Bool { engaged || (automatic && active>=2) }
    var playing:Visit? { pair?.kind }
    var route:AirPath? { pair?.path }
    var age:Double? { pair?.age }
    var landed:Bool { pair?.landed==true }
    var returning:Bool { pair?.returning==true }
    var stolen:Bool { pair?.stolen==true }
    var nextEnding:PlaneEnding {
        switch lastEnding {
        case .pocket:return .retort
        case .retort:return .intercept
        case .intercept:return .pocket
        }
    }
    init(resources:URL) throws { air=try AirScene(resources:resources) }

    @discardableResult func request(_ list:[Visit],ending:PlaneEnding = .pocket)->Bool {
        guard !engaged,!list.isEmpty else { return false }
        self.ending=ending
        queue=list
        patience=300
        return true
    }
    func rememberFacing(_ stage:Stage,left:Bool) {
        if pair?.a===stage { pair?.originalA=left }
        if pair?.b===stage { pair?.originalB=left }
        if pair?.thief?.actor.stage===stage { pair?.thief?.original=left }
    }
    func stop() {
        watcher=nil
        pair?.restore()
        pair=nil
        queue.removeAll()
        quiet=0
        fade=0
        air.hide()
    }
    private func finish(_ success:Bool) {
        watcher=nil
        if air.showing { fade=10 }
        if success,pair?.kind == .plane { lastEnding=ending }
        previous=pair?.kind
        pair?.restore()
        pair=nil
        if !success { queue.removeAll() }
        patience=300
        quiet=0
        next=Int.random(in:2040...2400)
    }
    static func haveRoom(_ p:CGPoint,_ q:CGPoint)->Bool {
        abs(q.x-p.x)>=108 || abs(q.y-p.y)>=104
    }

    // Leave room on each side to throw and land. No magnetic catches from
    // the far corner of the desktop, or from a floor above the flight line.
    static func canReach(_ m:CGPoint,from p:CGPoint,to q:CGPoint)->Bool {
        let d:CGFloat=q.x>p.x ? 1:-1
        return (m.x-p.x)*d>=118 && (q.x-m.x)*d>=112 &&
            abs(m.y-p.y)<=16 && abs(m.y-q.y)<=22
    }

    // This is called on a real tap after the drag threshold has been checked.
    // A tap on a sleeping, busy or out-of-reach bystander stays a normal tap.
    func join(_ s:Stage)->Bool {
        guard let beat=pair,beat.kind == .plane,s.acceptsVisits else { return false }
        if !beat.returning,beat.landed,let book=beat.b.skin.visits?.reply?.book,
           beat.b.toy.sample<book.timing.branch {
            if s===beat.b {
                if ending == .pocket { ending = .retort }
                return true
            }
            if beat.window?.stage===s,s.visitReady { ending = .intercept;return true }
        }
        if beat.returning,beat.window?.stage===s,s.visitReady || s.state.turning,
           let path=beat.path,let crossing=path.crossing,let grab=s.skin.visits?.reply,
           beat.age<Double(crossing-grab.socket.cue) {
            ending = .intercept
            return true
        }
        return false
    }

    private func bystander(_ actors:[VisitActor],_ p:VisitActor,_ q:VisitActor)->VisitActor? {
        actors.first { $0.id=="aliu" && $0.stage.palm==nil && $0.stage.skin.visits?.reply != nil &&
            Self.canReach($0.origin,from:p.origin,to:q.origin) }
    }

    private func turnBack(_ beat:Pair,_ actors:[VisitActor],_ screen:CGRect)->Pair? {
        let kind=beat.kind
        guard (kind == .plane && ending != .pocket) || kind == .firefly,!beat.returning,beat.landed,
              beat.b.toy.role == .receiver,beat.b.toy.sample==beat.b.skin.visitClip(.retort,for:kind)?.book.timing.branch,
              let old=beat.path,let p=actors.first(where:{$0.stage===beat.b}),
              let q=actors.first(where:{$0.stage===beat.a}),
              beat.a.visitReady,beat.b.acceptsVisits,beat.a.skin.visitClip(.reply,for:kind) != nil,
              beat.b.state.requestedLeft==beat.right,beat.a.state.requestedLeft==beat.left,
              old.out.point(q.origin,beat.left)==old.start,old.into.point(p.origin,beat.right)==old.end
        else { return nil }
        let middle=kind == .plane ? bystander(actors,p,q) : nil
        let hand=middle.map { $0.stage.skin.visits!.reply!.socket.point($0.origin,beat.left) }
        var reply=Pair(kind:kind,a:beat.b,b:beat.a,originalA:beat.originalB,originalB:beat.originalA,
                       left:beat.right,right:beat.left,returning:true,window:middle)
        reply.path=AirPath(kind,from:p,to:q,screen:screen,returning:true,via:hand)
        reply.time=beat.b.toy.time
        reply.a.beginVisit(.retort,of:kind,at:reply.time)
        return reply
    }

    // Open the jumping pose *before* the hand reaches the crossing. If the
    // player pulls him away, Lao Jiao still receives the very same plane.
    private func intercept(_ beat:inout Pair,_ actors:[VisitActor],_ dt:Double) {
        guard !beat.landed,let mid=beat.window,
              let crossing=beat.path?.crossing,let clip=mid.stage.skin.visits?.reply else { return }
        let s=mid.stage
        let start=Double(crossing-clip.socket.cue)
        if beat.thief==nil,beat.age<=start,s.visitReady,
           actors.contains(where:{$0.stage===s && $0.origin==mid.origin}) {
            beat.thief=Interceptor(actor:mid,left:beat.right,original:s.state.facingLeft)
            s.face(left:beat.right)
        }
        guard var thief=beat.thief else { return }
        guard actors.contains(where:{$0.stage===s && $0.origin==mid.origin}),
              s.acceptsVisits,s.state.requestedLeft==thief.left,
              !thief.reaching || s.toy.role == .reply,
              thief.reaching || beat.age<start || (ending == .intercept ? s.visitReady : beat.age<Double(crossing+8)) else {
            thief.release()
            beat.thief=nil
            beat.window=nil
            return
        }
        if thief.reaching { s.stepVisit(dt) }
        else if beat.age>=start && ending == .intercept {
            s.state.expectingPartner=true
            s.beginVisit(.reply,at:beat.age-start)
            thief.reaching=true
        }
        beat.thief=thief
        if thief.reaching && beat.age>=Double(crossing) {
            beat.b.leaveVisit(withdraw:false)
            if beat.b.state.requestedLeft==beat.right { beat.b.face(left:beat.originalB) }
            beat.b=s
            beat.originalB=thief.original
            beat.thief=nil
            beat.window=nil
            beat.receiving=true
            beat.landed=true
        }
    }
    private func invite(_ kind:Visit,_ actors:[VisitActor],_ screen:CGRect)->Bool {
        guard let p=actors.first(where:{$0.id==kind.sender}),
              let q=actors.first(where:{$0.id==kind.receiver}) else { return false }
        let a=p.stage,b=q.stage
        guard a.visitReady,b.visitReady,a.skin.visitClip(.sender,for:kind) != nil,
              b.skin.visitClip(.receiver,for:kind) != nil else { return false }
        let dx=q.origin.x-p.origin.x, dy=q.origin.y-p.origin.y
        guard Self.haveRoom(p.origin,q.origin) else { return false }
        let stacked=abs(dx)<165 && abs(dy)>=104
        let l=stacked ? (p.origin.x+q.origin.x)/2+Placement.pivot>screen.midX : dx<0
        let r=stacked ? l : !l
        pair=Pair(kind:kind,a:a,b:b,originalA:a.state.facingLeft,originalB:b.state.facingLeft,left:l,right:r)
        a.state.expectingPartner=true
        b.state.expectingPartner=true
        a.face(left:l)
        b.face(left:r)
        return true
    }

    func step(_ actors:[VisitActor],screen:CGRect,idleTicks:Int=1) {
        if fade>0 {
            fade-=1
            air.fade(CGFloat(fade)/10)
            if fade==0 { air.hide() }
            return
        }
        guard var beat=pair else {
            quiet+=idleTicks
            if let wanted=queue.first {
                if invite(wanted,actors,screen) { queue.removeFirst() }
                else {
                    patience-=1
                    if patience<=0 || ![wanted.sender,wanted.receiver].allSatisfy({ id in
                        actors.contains { $0.id==id && $0.stage.acceptsVisits }
                    }) { queue.removeAll();quiet=0 }
                }
            } else if automatic && quiet>=next {
                ending=nextEnding
                let candidates=previous==nil ? Visit.allCases : Visit.allCases.filter { $0 != previous }.shuffled()+[previous!]
                for kind in candidates where invite(kind,actors,screen) { break }
                if pair==nil { quiet=next-30 }
            }
            return
        }
        let a=beat.a,b=beat.b
        let source=actors.first { $0.stage===a }, target=actors.first { $0.stage===b }
        if beat.kind == .plane,(ending != .pocket || queue.isEmpty),let source,let target {
            // Only defer *new* idle habits. A tap, a drag, sleep or a running
            // solo still belongs to the middle actor until the jump starts.
            let mid=beat.returning ? beat.window : bystander(actors,target,source)
            if watcher !== mid?.stage { watcher=mid?.stage }
            if let mid,let path=beat.path {
                let at=path.point(max(0,min(1,beat.age/Double(path.ticks))))
                mid.stage.state.paperSight=CGPoint(x:at.x-mid.origin.x,y:mid.origin.y+Placement.size.height-at.y)
            }
        }
        // Once thrown, a prop is independent. Carrying the thrower away
        // cannot pull it back. Before contact the receiver can still dodge.
        if !beat.released && (source==nil || !a.acceptsVisits || a.state.requestedLeft != beat.left) ||
           !beat.landed && (target==nil || !b.acceptsVisits || b.state.requestedLeft != beat.right) {
            finish(false);return
        }
        guard let path=beat.path else {
            guard let source,let target else { finish(false);return }
            if a.visitReady,b.visitReady {
                beat.path=AirPath(beat.kind,from:source,to:target,screen:screen)
                a.beginVisit(.sender,of:beat.kind)
            } else {
                beat.waiting+=1
                if beat.waiting>150 || a.pressed || b.pressed { finish(false);return }
            }
            pair=beat
            return
        }
        // A position reset need not change facing or generate a drag.
        if !beat.released && (a.toy.role != beat.sending || source.map({ path.out.point($0.origin,beat.left) }) != path.start) ||
           !beat.landed && (target.map({ path.into.point($0.origin,beat.right) }) != path.end ||
                            (beat.receiving ? b.toy.role != beat.catching : !b.visitReady)) {
            finish(false);return
        }
        let dt:Double=a.state.slow || b.state.slow || beat.thief?.actor.stage.state.slow==true ? 0.5 : 1
        beat.time+=dt
        if source != nil && a.acceptsVisits { a.stepVisit(dt) }
        else if a.toy.role != nil { a.leaveVisit(withdraw:false) }
        if beat.returning && beat.window != nil {
            intercept(&beat,actors,dt)
            if beat.stolen { air.hide();pair=beat;return }
        }
        let landing=Double(beat.stolen ? path.crossing! : path.ticks)
        if !beat.receiving && beat.age>=landing-Double(path.into.cue) {
            b.beginVisit(beat.catching,of:beat.kind)
            // A mid-flight change from half to full speed can step across
            // the start of anticipation by half a tick.
            b.stepVisit(beat.age-(landing-Double(path.into.cue)))
            beat.receiving=true
        } else if beat.receiving && target != nil && b.acceptsVisits {
            b.stepVisit(dt)
        } else if beat.receiving && b.toy.role != nil {
            b.leaveVisit(withdraw:false)
        }
        if beat.released && beat.age<landing {
            air.show(path,age:beat.age)
        } else if beat.age>=landing {
            beat.landed=true
            air.hide()
            if beat.kind == .plane,!beat.returning,let source,let target {
                beat.window=bystander(actors,target,source)
            }
        }
        if let reply=turnBack(beat,actors,screen) { pair=reply;return }
        pair=beat
        if beat.landed && (b.toy.role != beat.catching || target==nil || !b.acceptsVisits) {
            finish(b.toy.role==nil && b.acceptsVisits && target != nil)
        }
    }
}
