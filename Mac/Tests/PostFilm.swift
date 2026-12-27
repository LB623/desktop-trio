import SpriteKit
import Metal

// A private, simulated clock. A new Keepsakes instance on day two gets only
// the first receipt's bytes, exactly as after an application restart.
@main private enum PostFilm {
    @MainActor static func main() throws {
        let root=URL(fileURLWithPath:CommandLine.arguments[1])
        let out=URL(fileURLWithPath:CommandLine.arguments[2])
        let books=try FriendBook.load(root)
        func book(_ gift:String)->FriendBook {
            guard let b=books.first(where:{ $0.gift?.gift==gift }) else { fatalError("missing "+gift) }
            return b
        }
        let letter=book("letter"),plane=book("plane"),star=book("star"),berry=book("berry")
        let takes=[[letter,plane],[letter,plane],[plane,star],[berry,letter,plane,star]]
        let projector=PocketScene(try Cast(resources:root))
        let device=MTLCreateSystemDefaultDevice()!,queue=device.makeCommandQueue()!
        var saved:Data?,writes=0,wire=Data()
        var log="frame,take,n,ms,sender,receiver,age,x,y,prop,first,second,receipts,gift,left,count,roster\n"
        for (take,cast) in takes.enumerated() {
            let day=take==0 ? 20261227:20261228
            let seats=cast.enumerated().map { i,book -> GiftSeat in
                let pet=FriendStage(book,left:i>=cast.count/2)
                pet.enter(phase:i*79)
                pet.ambient=false
                let x=cast.count==2 ? 208+i*144:100+i*120
                return GiftSeat(stage:pet,origin:CGPoint(x:x,y:14))
            }
            let gifts=Keepsakes(data:saved) { saved=$0;writes+=1 }
            let actors=seats.map(\.stage),screens=actors.map { Surface($0,device) }
            let icons=Dictionary(uniqueKeysWithValues:actors.map { s in
                let gift=s.book.gift!.gift
                let scene=GiftStage(image:NSImage(contentsOf:root.appendingPathComponent("Friends/"+gift+".png"))!)
                return (gift,(scene,Surface(scene,device)))
            })
            var start=0,air=0
            for n in 0..<(take==3 ? 420:360) {
                try autoreleasepool {
                    let tick=take*360+n,now=Double(tick)/60
                    let begin=DispatchTime.now().uptimeNanoseconds
                    for i in actors.indices where actors[i].active {
                        screens[i].renderer.update(atTime:now)
                    }
                    if take==3 {
                        switch n {
                        case 10: actors[0].nap(true)
                        case 28: actors[1].play(.trick)
                        case 42: actors[3].play(.tap)
                        case 94: actors[2].play(.trick)
                        case 136: actors[3].leave()
                        case 261: actors[3].enter(phase:83)
                        case 278: actors[1].play(.tap)
                        case 290: actors[3].play(.tap)
                        case 314: actors[0].nap(false)
                        default: break
                        }
                        if (136..<244).contains(n) {
                            require(actors[0].motion == .sleep && !actors[3].active,"sleep and leave")
                            require(actors[1].motion == .trick && actors[2].motion == .trick,"independent clocks")
                            require(abs(actors[1].sample-actors[2].sample-66)<=1,"separate gestures")
                        }
                    } else if n==24 {
                        require(!actors[0].facingLeft && actors[1].facingLeft,"facing")
                        require(gifts.start(seats,day:day),"start")
                        let sender=actors.first { $0.motion == .trick }!
                        require(sender.book.gift!.gift==["letter","plane","star"][take],"wrong gift")
                        start=sender.book.gift!.frame+24
                    } else {
                        if take==2 && n==start+30 {
                            require(actors[0].press(touchFriend(actors[0])),"press")
                            actors[0].drag()
                            require(!gifts.playing && actors[1].flight==nil,"residual gift")
                        }
                        if take==2 && n==start+78 { actors[0].release() }
                        gifts.advance(seats,day:day)
                    }
                    let visible=actors.indices.filter { actors[$0].active }
                    let f=gifts.flight
                    let frame=projector.snapshot(table:nil,solos:[],friends:actors)
                    require(frame.actors.map(\.id)==visible.map { actors[$0].book.gift!.wireID },"roster")
                    require((frame.prop == .star)==(f != nil),"LCD handshake")
                    for (i,entry) in zip(visible,frame.actors) {
                        let pet=actors[i]
                        require(pet.facingLeft==entry.left && pet.playbackPaused==entry.paused,"direction or pause")
                        require(entry.frame==pet.sample+(pet.motion == .lift ? 1:0),"motion clock")
                        require((entry.move == .nap)==(pet.motion == .sleep),"sleep")
                    }
                    wire.append(contentsOf:Pocket.packet(frame,challenge:701,session:23,
                                                        sequence:UInt32(tick+1),tick:UInt32(tick)))
                    var surfaces=visible.map { screens[$0] },origins=visible.map { seats[$0].origin }
                    if take==2 {
                        let t=Double(n-start-30)/48
                        if t>0 && t<1 {
                            origins[0].y+=31*pow(sin(.pi*t),2)
                            origins[0].x-=16*pow(sin(.pi*t),2)
                        }
                    }
                    if let f {
                        air+=1
                        require(f.left==(take==1),"paper plane heading")
                        let (scene,surface)=icons[f.gift]!
                        origins.append(scene.place(f))
                        surface.renderer.update(atTime:now)
                        surfaces.append(surface)
                    }
                    let cmd=queue.makeCommandBuffer()!
                    for s in surfaces { s.draw(cmd) }
                    cmd.commit()
                    cmd.waitUntilCompleted()
                    require(cmd.status == .completed,"GPU")
                    var composite=Data(count:w*h*4)
                    for (i,s) in surfaces.enumerated() {
                        var pixels=Data(count:s.texture.width*s.texture.height*4)
                        pixels.withUnsafeMutableBytes { s.read($0.baseAddress!) }
                        let ink=pixels.withUnsafeBytes { src in
                            composite.withUnsafeMutableBytes { dst in
                                s.place(src.baseAddress!,dst.baseAddress!,x:Int(origins[i].x*2),y:Int(origins[i].y*2))
                            }
                        }
                        require(ink>0,"empty ink")
                    }
                    let ms=Double(DispatchTime.now().uptimeNanoseconds-begin)/1e6
                    let roster=visible.map { actors[$0] }.map { "\($0.book.id)-\($0.motion)-\($0.sample)" }.joined(separator:" ")
                    log+="\(tick),\(take),\(n),\(ms),\(f?.from ?? 0),\(f?.to ?? 0),\(n-start),"
                    log+="\(f?.center.x ?? 0),\(f?.center.y ?? 0),\(frame.prop),"
                    log+="\(actors[0].motion)-\(actors[0].sample),\(actors[1].motion)-\(actors[1].sample),"
                    log+="\(writes),\(f?.gift ?? ""),\(f?.left ?? false),\(visible.count),\(roster)\n"
                    try FileHandle.standardOutput.write(contentsOf:composite)
                }
            }
            require(air==[75,75,30,0][take] && writes==min(2,take+1),"receipts and interruption")
            for actor in actors { actor.leave() }
        }
        try wire.write(to:out.appendingPathComponent("packets.txt"))
        try log.write(to:out.appendingPathComponent("post.csv"),atomically:true,encoding:.utf8)
        FileHandle.standardError.write(Data("PASS 1500 GPU frames, two receipts, one interruption and an independent trio\n".utf8))
    }
}
