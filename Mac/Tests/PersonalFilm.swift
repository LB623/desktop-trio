import SpriteKit
import Metal

// Both projects come from the editor. All writes go to the review directory,
// including the throwaway adoption slot. No live preferences or windows.
@main private enum PersonalFilm {
    @MainActor static func main() throws {
        let args=CommandLine.arguments
        let root=URL(fileURLWithPath:args[1]),out=URL(fileURLWithPath:args[2])
        let first=try Personal.load(URL(fileURLWithPath:args[3]),root:root)
        let second=try Personal.load(URL(fileURLWithPath:args[4]),root:root)
        let slot=out.appendingPathComponent("adopted.trio")
        try first.save(to:slot)
        let saved=try Personal.load(slot,root:root)
        require(saved.bytes==first.bytes && saved.book.id != second.book.id,"project round trip")
        try rejectCorrupt(first,root:root,out:out)
        let books=try FriendBook.load(root)
        let visitors=try ["letter","plane"].map { gift ->FriendBook in
            guard let b=books.first(where:{ $0.gift?.gift==gift }) else { throw CocoaError(.fileNoSuchFile) }
            return b
        }
        let device=MTLCreateSystemDefaultDevice()!,queue=device.makeCommandQueue()!
        let projector=PocketScene(try Cast(resources:root))
        let actors=([first.book,second.book]+visitors).enumerated().map { i,book ->FriendStage in
            let s=FriendStage(book,left:i==3)
            s.ambient=false
            return s
        }
        let hero=actors[0],guest=actors[1]
        hero.enter()
        let screens=actors.map { Surface($0,device) }
        var log="frame,ms,roster,action,pose,ink\n",packets=Data()
        var moves=Set<FriendMove>()
        func grab(_ actor:FriendStage) {
            require(actor.press(touchFriend(actor)),"contact")
            actor.drag()
            require(actor.motion == .lift && actor.dragging,"pickup")
        }
        for n in 0..<1200 {
            try autoreleasepool {
                let start=DispatchTime.now().uptimeNanoseconds
                let now=Double(n)/60
                for i in actors.indices where actors[i].active {
                    actors[i].update(now)
                    screens[i].renderer.update(atTime:now)
                }
                switch n {
                case 30: hero.play(.trick)
                case 318: grab(hero)
                case 390: hero.release()
                case 451: hero.nap(true)
                case 540:
                    require(hero.motion == .sleep && hero.press(touchFriend(hero)),"sleep \(hero.motion) \(hero.sample), \(hero.pressed)")
                    hero.release()
                case 600: hero.leave();guest.enter()
                case 612: guest.play(.tap)
                case 686: grab(guest)
                case 735: guest.release()
                case 815:
                    guest.leave()
                    let intact=try Data(contentsOf:slot)
                    require(intact==first.bytes,"trial altered slot")
                    hero.enter()
                case 826: hero.play(.tap)
                case 900: actors[2].enter(phase:90);actors[3].enter(phase:15)
                case 908: actors[2].play(.trick)
                case 939: hero.play(.trick)
                case 959: actors[3].play(.tap)
                case 1026: actors[3].leave()
                case 1098: actors[3].enter()
                case 1115: actors[3].nap(true)
                default: break
                }
                if (1027..<1090).contains(n) {
                    require(!actors[3].active && hero.motion == .trick && actors[2].motion == .trick &&
                            abs(actors[2].sample-hero.sample-31)<=1,"two independent clocks")
                }
                let visible=actors.indices.filter { actors[$0].active }.sorted { ($0==2 ? -1:$0)<($1==2 ? -1:$1) }
                let personal=guest.active ? guest:hero
                moves.insert(personal.motion)
                let show=projector.snapshot(table:nil,solos:[],friends:visible.map { actors[$0] })
                let seq=UInt32(n+1)
                require(show.actors.count==visible.count && show.portrait==personal.book.portrait,"missing portrait")
                for (index,actor) in zip(visible,show.actors) {
                    let pet=actors[index]
                    require(actor.id==(pet.book.gift?.wireID ?? 251),"roster")
                    require(actor.left==pet.facingLeft && actor.frame==pet.sample+(pet.motion == .lift ? 1:0),"LCD pose")
                    require((actor.move == .nap)==(pet.motion == .sleep),"LCD nap")
                }
                if n==0 { packets.append(contentsOf:Pocket.packet(show,challenge:701,session:23,sequence:0,tick:0)) }
                packets.append(contentsOf:Pocket.portrait(show.portrait!,challenge:701,session:23,sequence:seq))
                packets.append(contentsOf:Pocket.packet(show,challenge:701,session:23,sequence:seq,tick:seq))
                let cmd=queue.makeCommandBuffer()!
                for i in visible { screens[i].draw(cmd) }
                cmd.commit()
                cmd.waitUntilCompleted()
                require(cmd.status == .completed,"GPU")
                var composite=Data(count:w*h*4),ink=0
                for i in visible {
                    let s=screens[i]
                    var pixels=Data(count:s.texture.width*s.texture.height*4)
                    pixels.withUnsafeMutableBytes { s.read($0.baseAddress!) }
                    let x=[280,280,150,410][i]
                    var dx=0,dy=0
                    let t=i==1 ? Double(n-686)/49:Double(n-318)/72
                    if i<2 && t>0 && t<1 {
                        let arc=pow(sin(.pi*t),2)
                        dx=Int((i==0 ? 80 : -68)*arc)
                        dy=Int(46*arc)
                    }
                    let count=pixels.withUnsafeBytes { a in
                        composite.withUnsafeMutableBytes { b in
                            s.place(a.baseAddress!,b.baseAddress!,x:x*2+dx,y:28+dy)
                        }
                    }
                    require(count>0,"missing pixels")
                    ink+=count
                }
                let ms=Double(DispatchTime.now().uptimeNanoseconds-start)/1e6
                let ids=visible.map { actors[$0].book.id }.joined(separator:" ")
                log+="\(n),\(ms),\(ids),\(personal.motion),\(personal.sample),\(ink)\n"
                try FileHandle.standardOutput.write(contentsOf:composite)
            }
        }
        require(moves.isSuperset(of:[.idle,.tap,.trick,.lift,.carry,.land,.doze,.sleep,.wake]),"missing action")
        try log.write(to:out.appendingPathComponent("personal.csv"),atomically:true,encoding:.utf8)
        try packets.write(to:out.appendingPathComponent("packets.txt"))
        FileHandle.standardError.write(Data("PASS 1200 Metal frames, trial and restore, sleep, 2 pickups, independent clocks\n".utf8))
    }

    private static func rejectCorrupt(_ project:Personal,root:URL,out:URL) throws {
        let invalid=out.appendingPathComponent("invalid.trio")
        let original=try JSONSerialization.jsonObject(with:project.bytes) as! [String:Any]
        let builtin=try FriendBook.names(root)[0]
        func reject(_ change:(inout [String:Any])->Void) throws {
            var test=original
            change(&test)
            try JSONSerialization.data(withJSONObject:test).write(to:invalid)
            if (try? Personal.load(invalid,root:root)) != nil { require(false,"accepted broken project") }
        }
        try reject { $0["id"]=builtin }
        try reject { $0["id"]="../name" }
        try reject { $0["name"]="a\u{202e}b" }
        try reject { $0["portrait"]=Data(count:40).base64EncodedString() }
        try reject { $0["clips"]=["idle":[999]] }
        try reject { $0["atlas"]=String(($0["atlas"] as! String).dropLast(8)) }
        for key in ["png","anchors","rig","box"] {
            try reject {
                var s=$0["source"] as! [String:Any]
                switch key {
                case "png":
                    var png=Data(base64Encoded:s[key] as! String)!
                    png[png.count-1] ^= 1
                    s[key]=png.base64EncodedString()
                case "box": s[key]=[1,1,999,30]
                default: s[key]=[]
                }
                $0["source"]=s
            }
        }
    }
}
