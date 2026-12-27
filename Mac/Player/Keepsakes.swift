import SpriteKit

// A socket belongs to an outfit. A memory belongs to the two stable IDs.
struct GiftProfile:Decodable {
    let gift,projection:String
    let greeting,directional:Bool?
    let world:String?
    let wireID:UInt8
    let frame:Int
    let origin:[Int]
    let catchPoints:[[Int]]
    static func load(_ folder:URL)->[String:GiftProfile] {
        guard let data=try? Data(contentsOf:folder.appendingPathComponent("keepsakes.json")),
              let all=try? JSONDecoder().decode([String:GiftProfile].self,from:data) else { return [:] }
        return all.filter { _,p in
            !p.gift.isEmpty && p.gift.utf8.allSatisfy((97...122).contains) && p.wireID>0 &&
            all.values.filter { $0.wireID==p.wireID }.count==1 &&
            NSImage(contentsOf:folder.appendingPathComponent(p.gift+".png"))?.size==CGSize(width:24,height:24)
        }
    }
    func valid(for clips:[FriendMove:[[Int]]])->Bool {
        func socket(_ a:[Int])->Bool { a.count==2 && (0..<160).contains(a[0]) && (0..<204).contains(a[1]) }
        return frame>=12 && frame<(clips[.trick]?.count ?? 0) &&
            clips[.look]?.count==72 && (clips[.tap]?.count ?? 0)>=15 && socket(origin) &&
            catchPoints.count==15 && catchPoints.allSatisfy(socket)
    }
}

struct GiftFlight {
    let from,to:UInt8
    let gift:String
    let left:Bool
    let progress:Double
    let center:CGPoint
    let scale:CGFloat
}

struct GiftSeat {
    let stage:FriendStage
    let origin:CGPoint
    var id:String { stage.book.id }
    func point(_ p:[Int])->CGPoint {
        CGPoint(x:origin.x+CGFloat(stage.facingLeft ? 160-p[0]:p[0])/2,
                y:origin.y+102-CGFloat(p[1])/2)
    }
}

// Only the participants borrow this clock. They yield on the very next
// input, returning to their own animation at the pose currently on screen.
final class Keepsakes {
    private struct Receipt:Codable {
        let sender,receiver:String
        let day:Int
        let returned:Bool
    }
    private struct Visit {
        let sender,receiver:GiftSeat
        let key:String
        let reply,preview,slow:Bool
        var frame=0
    }
    private var history:[String:Receipt]
    private var met=[String:Int]()
    private var visit:Visit?
    private let save:(Data)->Void
    var slow:Bool { visit?.slow==true }
    var playing:Bool { visit != nil }
    var flight:GiftFlight? { visit?.sender.stage.flight }
    init(data:Data?=nil,save:@escaping (Data)->Void={ _ in }) {
        history=data.flatMap { try? JSONDecoder().decode([String:Receipt].self,from:$0) } ?? [:]
        self.save=save
    }
    static func day(_ date:Date=Date())->Int {
        let c=Calendar(identifier:.gregorian).dateComponents(in:.current,from:date)
        return c.year!*10000+c.month!*100+c.day!
    }
    private func key(_ a:String,_ b:String)->String { min(a,b)+"."+max(a,b) }
    func present(_ seats:[GiftSeat],day:Int) {
        var current=[String:Int]()
        for (i,a) in seats.enumerated() {
            for b in seats.dropFirst(i+1) {
                let name=key(a.id,b.id)
                current[name]=met[name] ?? day
            }
        }
        met=current
        if let v=visit, !includes(v,seats) { cancel() }
    }
    private func includes(_ v:Visit,_ seats:[GiftSeat])->Bool {
        [v.sender,v.receiver].allSatisfy { member in
            seats.contains { $0.stage===member.stage && $0.origin==member.origin }
        }
    }

    static func fits(_ left:GiftSeat,_ right:GiftSeat)->Bool {
        let a=left.stage,b=right.stage
        return left.id != right.id && a.readyForGift && b.readyForGift && a.slow==b.slow &&
            !a.facingLeft && b.facingLeft && (80...250).contains(right.origin.x-left.origin.x) &&
            abs(left.origin.y-right.origin.y)<=24
    }
    static func reason(_ seats:[GiftSeat],arrange:Bool=false)->String? {
        let active=seats.filter { $0.stage.book.gift != nil }
        if active.count<2 { return "请先邀请两位会送礼的伙伴" }
        let ready=active.filter { $0.stage.readyForGift }
        if ready.count<2 {
            if active.contains(where:{ $0.stage.playbackPaused }) { return "请先继续播放" }
            if active.contains(where:{ $0.stage.sleeping }) { return "等伙伴醒来" }
            return "等伙伴忙完"
        }
        if arrange {
            return ready.contains { a in ready.contains { b in a.id != b.id && a.stage.slow==b.stage.slow } }
                ? nil:"请把两位调到同一速度"
        }
        let pairs=ready.filter { !$0.stage.facingLeft }.flatMap { l in
            ready.filter { $0.stage.facingLeft }.map { (l,$0) }
        }
        if pairs.isEmpty { return "需要朝向相反的伙伴" }
        if !pairs.contains(where:{ $0.0.stage.slow==$0.1.stage.slow }) { return "请把两位调到同一速度" }
        let order=seats.sorted { $0.origin.x<$1.origin.x }
        return zip(order,order.dropFirst()).contains(where:fits) ? nil:"请先让两只坐到一起"
    }
    @discardableResult func start(_ seats:[GiftSeat],day:Int,preview:Bool=false)->Bool {
        guard visit==nil else { return false }
        present(seats,day:day)
        let order=seats.sorted { $0.origin.x<$1.origin.x }
        // A waiting reply has priority over an introduction.
        for reply in [true,false] {
            for (left,right) in zip(order,order.dropFirst()) {
                let a=left.stage,name=key(left.id,right.id)
                guard Self.fits(left,right) else { continue }
                let first=right.stage.book.gift?.greeting==true ? right:left
                let sender:GiftSeat
                if preview {
                    sender=first.id==left.id ? right:left
                } else if let last=history[name] {
                    guard reply,!last.returned,day>last.day,(met[name] ?? 0)>last.day,
                          key(last.sender,last.receiver)==name else { continue }
                    sender=last.receiver==left.id ? left:right
                } else {
                    guard !reply else { continue }
                    sender=first
                }
                let receiver=sender.id==left.id ? right:left
                visit=Visit(sender:sender,receiver:receiver,key:name,reply:reply,preview:preview,slow:a.slow)
                sender.stage.exchange(self)
                receiver.stage.exchange(self)
                sender.stage.exchangeStep(.trick)
                return true
            }
        }
        return false
    }
    func cancel() {
        guard let v=visit else { return }
        v.sender.stage.exchange(nil)
        v.receiver.stage.exchange(nil)
        visit=nil
    }
    func advance(_ seats:[GiftSeat],day:Int) {
        guard var v=visit else { return }
        let a=v.sender.stage,b=v.receiver.stage
        guard includes(v,seats),a.available,b.available,a.exchanging,b.exchanging,
              a.slow==v.slow,b.slow==v.slow else { cancel();return }
        let send=a.book.gift!,receive=b.book.gift!
        v.frame+=1
        visit=v
        let age=v.frame-send.frame
        a.exchangeStep()
        b.exchangeStep(age == -12 ? .look : age==60 ? .tap:nil)
        guard age>=0 else { return }
        if age>=75 { cancel();return }
        let t=min(1,Double(age)/60)
        let start=v.sender.point(send.origin)
        let end=v.receiver.point(receive.catchPoints[max(0,age-60)])
        let scale=min(1,0.35+Double(age)*0.12,Double(75-age)/8)
        let x=start.x+(end.x-start.x)*t
        let arc=min(78,34+abs(end.x-start.x)*0.17)
        let y=start.y+(end.y+5*scale-start.y)*t+4*t*(1-t)*arc
        a.flight=GiftFlight(from:send.wireID,to:receive.wireID,gift:send.gift,left:a.facingLeft && send.directional==true,progress:t,
                            center:CGPoint(x:(x*2).rounded()/2,y:(y*2).rounded()/2),scale:scale)
        if age==66 && !v.preview {
            history[v.key]=Receipt(sender:v.sender.id,receiver:v.receiver.id,day:day,returned:v.reply)
            if let data=try? JSONEncoder().encode(history) { save(data) }
        }
    }
}

final class GiftStage:SKScene {
    private let icon=SKSpriteNode()
    init(image:NSImage) {
        super.init(size:CGSize(width:32,height:32))
        scaleMode = .aspectFit
        backgroundColor = .clear
        icon.texture=SKTexture(image:image)
        icon.texture?.filteringMode = .nearest
        icon.position=CGPoint(x:16,y:16)
        addChild(icon)
    }
    required init?(coder:NSCoder) { fatalError() }
    func place(_ gift:GiftFlight)->CGPoint {
        let width=(24*gift.scale).rounded()
        icon.size=CGSize(width:width,height:width)
        icon.xScale=gift.left ? -1:1
        return CGPoint(x:gift.center.x-8,y:gift.center.y-8)
    }
}
