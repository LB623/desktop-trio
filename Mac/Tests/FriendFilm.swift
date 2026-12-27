import Foundation
import SpriteKit
import Metal

// Identical SpriteKit scenes and view sizes to the app. Only the offscreen
// camera moves. Packet positions are calculated by the production projection.
@main private enum FriendFilm {
    static func main() throws {
        let res=URL(fileURLWithPath:CommandLine.arguments[1])
        let out=URL(fileURLWithPath:CommandLine.arguments[2])
        let cast=try Cast(resources:res)
        let books=try FriendBook.load(res).filter { ["bunny","seal"].contains($0.id) }
        if CommandLine.arguments.last=="--check" {
            try checkFriends(cast,books,out)
            return
        }
        let projector=PocketScene(cast)
        let device=MTLCreateSystemDefaultDevice()!,queue=device.makeCommandQueue()!
        let takes:[(String,Int)]=[("hello",278),("berry",268),("bubble",268),("carry",390),
                                 ("company",400),("cart",410),("solo",936),("link",468),("pillow",542)]
        var log="frame,take,n,ms,signal,scene,members,moves,samples,flags,touch,release,ink\n"
        var wire=Data(),total=0,online=true,second=false
        for (name,length) in takes {
            let crew=["company","cart","pillow"].contains(name)
            let table=["cart","pillow"].contains(name) ? try Theatre(resources:res,cast:cast) : nil
            if let table {
                table.rest(detached:true)
                table.ask(name=="cart" ? .cart:.nap)
            }
            let castIDs=table != nil || name=="solo" ? ["xiaoman"] : crew ? Theatre.company+["xiaoman"] : []
            let solo=castIDs.map { id in
                Stage(actor:cast.actors.first { $0.characterID==id }!,props:cast.props,
                      skinID:name=="pillow" ? "night":"classic",
                      facingLeft:id=="laojiao" || id=="xiaoman",choose:{ $0.upperBound })
            }
            let guests=books.filter { book in
                switch name {
                case "solo": return false
                case "berry","link": return book.id=="bunny"
                case "bubble": return book.id=="seal"
                default: return true
                }
            }.map { book in
                let pet=FriendStage(book,left:book.id=="seal")
                pet.enter(phase:pet.facingLeft ? 79:0)
                pet.ambient=false
                return pet
            }
            var surfaces=[Surface](),centers=[CGFloat]()
            if let table {
                surfaces.append(Surface(table,device))
                centers.append((name=="cart" ? 100:18)-Theatre.wing)
            }
            for (i,s) in solo.enumerated() {
                surfaces.append(Surface(s,device))
                let x:CGFloat=name=="cart" ? 439 : table != nil ? 371 : name=="solo" ? 320 : [55,161,266,371][i]
                centers.append(x-Placement.pivot-Placement.extensionWidth)
            }
            let start=surfaces.count
            for (i,p) in guests.enumerated() {
                surfaces.append(Surface(p,device))
                let x:CGFloat=name=="cart" ? [523,599][i] : crew ? [476,579][i] : guests.count==1 ? 320 : [248,392][i]
                centers.append(x-40)
            }
            var buffers=surfaces.map { Data(count:$0.texture.width*$0.texture.height*4) }
            for n in 0..<length {
                try autoreleasepool {
                    let begin=DispatchTime.now().uptimeNanoseconds
                    let now=100+Double(n)/60
                    for v in surfaces { v.renderer.update(atTime:now) }
                    var dx=0.0,dy=0.0
                    var touch = -1,released = -1
                    func tap(_ i:Int,double:Bool=false) {
                        let p=guests[i]
                        require(p.press(touchFriend(p)),"tap")
                        p.release(double:double)
                        touch=i
                    }
                    switch name {
                    case "hello":
                        if n==11 || n==41 {
                            let i=n==11 ? 0:1
                            guests[i].ambient=true
                            guests[i].approach(CGPoint(x:i==0 ? 56:23,y:49))
                        }
                        if n==110 { tap(0) }
                        if n==165 { tap(1) }
                    case "berry","bubble":
                        if n==21 { tap(0,double:true) }
                    case "carry":
                        if n==14 { tap(0,double:true) }
                        if n==62 { tap(1,double:true) }
                        if n==99 {
                            require(guests[0].press(touchFriend(guests[0])),"lift from berry")
                            guests[0].drag()
                            touch=0
                        }
                        let t=min(1,max(0,Double(n-99)/145))
                        dx = -32*pow(sin(.pi*t),2)
                        dy = 64*pow(sin(.pi*t),2)
                        if n==244 { guests[0].release();released=0 }
                        if n==292 { tap(1) }
                    case "company":
                        if n==23 || n==37 || n==52 || n==69 {
                            let i=[23,37,52,69].firstIndex(of:n)!
                            require(solo[i].react(Act([.type,.coffee,.cinema,.cell][i])),"solo reaction")
                        }
                        if n==90 { tap(0,double:true) }
                        if n==146 { tap(1,double:true) }
                    case "cart":
                        if n==24 { solo[0].perform() }
                        if n==94 { tap(0,double:true) }
                        if n==158 { tap(1,double:true) }
                    case "solo":
                        let one=solo[0]
                        if n==41 { require(one.wear("night"),"mid-session wardrobe") }
                        if n==101 { one.sleep() }
                        if n==381 { one.pause(true) }
                        if n==483 { one.pause(false) }
                        if n==800 { one.wake() }
                    case "link":
                        if n==12 { guests[0].nap(true) }
                        if n==122 { online=false }
                        if n==195 { tap(0) }
                        if n==249 { tap(0,double:true) }
                        if n==282 { online=true;second=true }
                    case "pillow":
                        if n==20 { solo[0].sleep() }
                        if n==120 { guests[1].nap(true) }
                        if n==165 { guests[0].nap(true) }
                    default: fatalError()
                    }
                    let snapshot=projector.snapshot(table:table,solos:solo,friends:guests)
                    require(!snapshot.hidden && snapshot.actors.count==(crew ? 6:solo.count+guests.count),"silent roster")
                    if name=="solo" {
                        let a=snapshot.actors[0]
                        require(a.role == .xiaoman && a.paused==solo[0].playbackPaused,"single presence")
                        if n>=41 { require(a.night,"night outfit") }
                        if (266..<800).contains(n) { require(a.move == .nap && a.frame>=35,"not asleep") }
                        if n>=861 { require(a.move != .nap,"did not wake") }
                    }
                    if name=="pillow" && n>=285 {
                        require(snapshot.actors.allSatisfy { $0.move == .nap },"ensemble sleep")
                    }
                    let command=queue.makeCommandBuffer()!
                    for v in surfaces { v.draw(command) }
                    command.commit()
                    command.waitUntilCompleted()
                    require(command.status == .completed,"GPU failed")
                    var composite=Data(count:w*h*4),ink=0
                    for i in surfaces.indices {
                        let x=Double(centers[i])+(i==start ? dx:0)
                        let y=14+(i==start ? dy:0)
                        buffers[i].withUnsafeMutableBytes { surfaces[i].read($0.baseAddress!) }
                        let count=buffers[i].withUnsafeBytes { src in
                            composite.withUnsafeMutableBytes { dst in
                                surfaces[i].place(src.baseAddress!,dst.baseAddress!,
                                    x:Int((2*x).rounded()),y:Int((2*y).rounded()))
                            }
                        }
                        require(count>0,"empty sprite")
                        ink+=count
                    }
                    let ms=Double(DispatchTime.now().uptimeNanoseconds-begin)/1e6
                    let actors=snapshot.actors
                    let ids=actors.map { String($0.id) }.joined(separator:"|")
                    let moves=actors.map { String(describing:$0.move) }.joined(separator:"|")
                    let poses=actors.map { String($0.frame) }.joined(separator:"|")
                    let clocks=actors.map { $0.paused ? "pause":$0.slow ? "half":"normal" }.joined(separator:"|")
                    log+="\(total),\(name),\(n),\(ms),\(online),\(snapshot.scene),\(ids),\(moves),\(poses),\(clocks),\(touch),\(released),\(ink)\n"
                    if online {
                        wire.append(contentsOf:Pocket.packet(snapshot,challenge:second ? 702:701,session:second ? 29:23,
                                                           sequence:UInt32(total+1),tick:UInt32(total)))
                    } else { wire.append(contentsOf:[45,10]) }
                    try FileHandle.standardOutput.write(contentsOf:composite)
                    total+=1
                }
            }
            FileHandle.standardError.write(Data("PASS \(name) \(length) frames\n".utf8))
        }
        require(total==3960,"timeline")
        try wire.write(to:out.appendingPathComponent("packets.txt"))
        try log.write(to:out.appendingPathComponent("friends.csv"),atomically:true,encoding:.utf8)
    }
}
