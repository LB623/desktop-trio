import SpriteKit
import Metal

@main private enum GiftFilm {
    @MainActor static func main() throws {
        let root=URL(fileURLWithPath:CommandLine.arguments[1])
        let out=URL(fileURLWithPath:CommandLine.arguments[2])
        let books=try FriendBook.load(root)
        let pair=books.filter { $0.gift != nil }.prefix(2)
        require(pair.count==2,"gift profiles missing")
        let one=pair.first!,two=pair.last!
        let d=20261227,tomorrow=d+1
        func seats(_ a:FriendBook,_ b:FriendBook,back:Bool=false)->[GiftSeat] {
            [a,b].enumerated().map { i,book in
                let pet=FriendStage(book,left:(i==1) != back)
                pet.enter(phase:i*79)
                pet.ambient=false
                return GiftSeat(stage:pet,origin:CGPoint(x:208+i*144,y:14))
            }
        }
        func check(_ ok:Bool,_ name:String) { require(ok,name) }
        func note(_ text:String) { FileHandle.standardError.write(Data(("PASS "+text+"\n").utf8)) }
        var saved:Data?,writes=0
        func restore()->Keepsakes {
            Keepsakes(data:saved) { saved=$0;writes+=1 }
        }
        let p=seats(one,two)
        let initial=restore()
        initial.present(p,day:d)
        check(initial.start(p,day:d),"initial")
        for _ in 0..<300 { initial.advance(p,day:d) }
        check(writes==1 && saved != nil,"one receipt")
        let baseline=saved!
        let restarted=restore()
        let q=seats(one,two)
        check(!restarted.start(q,day:d),"same day")
        check(!restarted.start(q,day:tomorrow),"midnight")
        restarted.present([q[1]],day:tomorrow)
        check(restarted.start(q,day:tomorrow),"next reunion")
        restarted.cancel()
        for test in ["pause","sleep","busy","speed","facing","distance","absent","above"] {
            var at=seats(one,two,back:test=="facing")
            switch test {
            case "pause": at[0].stage.pause(true)
            case "sleep": at[1].stage.nap(true)
            case "busy": at[0].stage.play(.tap)
            case "speed": at[1].stage.slow=true
            case "absent": at.removeLast()
            case "distance","above": at[0]=GiftSeat(stage:at[0].stage,origin:CGPoint(x:test=="above" ? 208:3,y:test=="above" ? 60:14))
            default: break
            }
            check(Keepsakes.reason(at) != nil && !restore().start(at,day:tomorrow),test)
        }
        note("same day, midnight without reunion, restart, nap, pause, distance, availability and facing")
        let dir=root.appendingPathComponent("Friends").appendingPathComponent(one.id)
        let twin=try FriendBook("twin",folder:dir,profile:one.gift)
        let noGift=try FriendBook("silent",folder:dir,profile:nil)
        check(!restore().start(seats(noGift,two),day:tomorrow),"missing capability")
        let alt=seats(twin,two)
        check(restore().start(alt,day:d),"names must not alias IDs")
        let replacement=try FriendBook(one.id,folder:root.appendingPathComponent("Friends/"+two.id),profile:one.gift)
        check(!restore().start(seats(replacement,two),day:d),"outfit keeps ID")
        let other=try FriendBook("another",folder:dir,profile:two.gift)
        let choices=seats(twin,other)+seats(one,two).enumerated().map { i,s in
            GiftSeat(stage:s.stage,origin:CGPoint(x:520+i*140,y:14))
        }
        let choice=restore()
        check(choice.start(choices,day:tomorrow) && choices[2].stage.exchanging && !choices[0].stage.exchanging,"return first")
        choices[0].stage.play(.tap)
        for n in 0...17 {
            choice.advance(choices,day:tomorrow)
            choices[0].stage.update(Double(n)/60)
        }
        check(choices[0].stage.sample==17 && choices[0].stage.motion == .tap,"independent clock")
        choice.cancel()
        note("costume, same-name distinct IDs, optional gestures, pending reply priority and independent third actor")
        for offset in [-10,25,59,63] {
            for action in ["press","tap","nap","pause","remove","speed","move"] {
                let exchange=restore()
                var at=seats(one,two)
                check(exchange.start(at,day:tomorrow),"retry")
                let source=at.first { $0.stage.motion == .trick }!.stage
                let target=at.first { $0.stage.motion != .trick }!.stage
                for _ in 0..<(source.book.gift!.frame+offset) { exchange.advance(at,day:tomorrow) }
                switch action {
                case "press": check(target.press(touchFriend(target)),"press");target.drag()
                case "tap":
                    check(source.press(touchFriend(source)),"short press")
                    source.release()
                    check(!exchange.playing && source.flight==nil,"same tick cancellation")
                case "nap": source.nap(true)
                case "pause": target.pause(true)
                case "speed": target.slow.toggle()
                case "move": at[0]=GiftSeat(stage:at[0].stage,origin:.zero)
                default: at.removeLast()
                }
                exchange.advance(at,day:tomorrow)
                check(!exchange.playing && source.flight==nil && saved==baseline && writes==1,"interrupt "+action)
            }
        }
        let preview=restore(),stage=seats(one,two)
        check(preview.start(stage,day:d,preview:true),"preview")
        for _ in 0..<300 { preview.advance(stage,day:d) }
        check(writes==1,"preview wrote a receipt")
        note("28 interruptions before release, in flight, before contact and before settling, no duplicate memory or residual prop")
        saved=nil
        writes=0
        let projector=PocketScene(try Cast(resources:root))
        let device=MTLCreateSystemDefaultDevice()!,queue=device.makeCommandQueue()!
        var wire=Data(),log="frame,take,n,ms,sender,receiver,age,x,y,prop,first,second,receipts\n"
        for take in 0..<3 {
            let day=take==0 ? d:tomorrow
            let at=seats(one,two),actors=at.map(\.stage),gifts=restore()
            let screens=actors.map { Surface($0,device) }
            let icons=Dictionary(uniqueKeysWithValues:actors.map { s in
                let gift=s.book.gift!.gift
                let scene=GiftStage(image:NSImage(contentsOf:root.appendingPathComponent("Friends/"+gift+".png"))!)
                return (gift,(scene,Surface(scene,device)))
            })
            var start=0
            for n in 0..<360 {
                try autoreleasepool {
                    let tick=take*360+n,now=Double(tick)/60
                    let begin=DispatchTime.now().uptimeNanoseconds
                    for s in screens { s.renderer.update(atTime:now) }
                    if n==24 {
                        check(gifts.start(at,day:day),"start")
                        start=actors.first { $0.motion == .trick }!.book.gift!.frame+24
                    } else {
                        if take==1 && n==start+30 {
                            check(actors[1].press(touchFriend(actors[1])),"grab")
                            actors[1].drag()
                        }
                        if take==1 && n==start+70 { actors[1].release() }
                        gifts.advance(at,day:day)
                    }
                    let f=gifts.flight
                    let frame=projector.snapshot(table:nil,solos:[],friends:actors)
                    check(frame.actors.count==2 && (frame.prop == .star)==(f != nil),"sync")
                    wire.append(contentsOf:Pocket.packet(frame,challenge:701,session:23,sequence:UInt32(tick+1),tick:UInt32(tick)))
                    var surfaces=screens,origins=at.map(\.origin)
                    if take==1 {
                        let t=Double(n-start-30)/40
                        if t>0 && t<1 { origins[1].y+=27*pow(sin(.pi*t),2) }
                    }
                    if let f {
                        let (scene,surface)=icons[f.gift]!
                        origins.append(scene.place(f))
                        surface.renderer.update(atTime:now)
                        surfaces.append(surface)
                    }
                    let cmd=queue.makeCommandBuffer()!
                    for s in surfaces { s.draw(cmd) }
                    cmd.commit()
                    cmd.waitUntilCompleted()
                    check(cmd.status == .completed,"GPU")
                    var composite=Data(count:w*h*4)
                    for (i,s) in surfaces.enumerated() {
                        var pixels=Data(count:s.texture.width*s.texture.height*4)
                        pixels.withUnsafeMutableBytes { s.read($0.baseAddress!) }
                        let ink=pixels.withUnsafeBytes { src in
                            composite.withUnsafeMutableBytes { dst in
                                s.place(src.baseAddress!,dst.baseAddress!,x:Int(origins[i].x*2),y:Int(origins[i].y*2))
                            }
                        }
                        check(ink>0,"empty")
                    }
                    let ms=Double(DispatchTime.now().uptimeNanoseconds-begin)/1e6
                    log+="\(tick),\(take),\(n),\(ms),\(f?.from ?? 0),\(f?.to ?? 0),\(n-start),\(f?.center.x ?? 0),\(f?.center.y ?? 0),\(frame.prop),\(actors[0].motion)-\(actors[0].sample),\(actors[1].motion)-\(actors[1].sample),\(writes)\n"
                    try FileHandle.standardOutput.write(contentsOf:composite)
                }
            }
            check(writes==(take==2 ? 2:1),"receipt \(take)")
        }
        check(!restore().start(seats(one,two),day:tomorrow+1),"endless return")
        try wire.write(to:out.appendingPathComponent("packets.txt"))
        try log.write(to:out.appendingPathComponent("gifts.csv"),atomically:true,encoding:.utf8)
        note("1080 GPU frames, two complete receptions across simulated days, one drag, one reply, no loop")
    }
}
