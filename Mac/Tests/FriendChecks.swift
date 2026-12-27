import Foundation
import SpriteKit

// The gift prop remains a SpriteKit surface. At 2×, read a visitor
// through the same immutable layer contents used by the panel.
@MainActor final class WindowFrames {
    let shadows:FriendShadows?
    private var planes=[ObjectIdentifier:FriendPlane]()

    init(_ root:URL) {
        shadows=FriendShadows(resources:root)
    }

    func prepare(_ stage:FriendStage) {
        guard let shadows else { return }
        require(stage.chooseCanvas(shadows,scale:2),"2× canvas")
        planes[ObjectIdentifier(stage)]=FriendPlane()
    }

    func pixels(_ surface:Surface)->Data {
        if let stage=surface.renderer.scene as? FriendStage,let plane=planes[ObjectIdentifier(stage)] {
            require(plane.present(stage.canvas),"window submission")
            let image=plane.layer.contents as! CGImage
            return image.dataProvider!.data! as Data
        }
        var result=Data(count:surface.texture.width*surface.texture.height*4)
        result.withUnsafeMutableBytes { surface.read($0.baseAddress!) }
        return result
    }
}

// Use a foreground texel in the rendered pose, including when a friend is
// asleep, squashing its belly or halfway through a jump.
func touchFriend(_ scene:FriendStage)->CGPoint {
    for y in [68,58,48,78,38,88] {
        for x in [40,46,34,50,30] {
            let point=CGPoint(x:x,y:y)
            if scene.hit(point) { return point }
        }
    }
    fatalError("No body in \(scene.book.id), \(scene.motion), frame \(scene.sample)")
}

@MainActor func checkFriends(_ cast:Cast,_ books:[FriendBook],_ out:URL) throws {
    func note(_ text:String) { FileHandle.standardError.write(Data((text+"\n").utf8)) }
    let names=books.map(\.id)
    require(names==["bunny","seal"],"window cast")
    var roster=FriendRoster(ids:names,saved:["retired"],only:true)
    require(!roster.only && roster.saved.isEmpty,"missing role")
    for name in names {
        roster.focus(name)
        let saved=FriendRoster(ids:names,saved:roster.saved,only:roster.only)
        require(saved==roster && saved.saved==[name],"reopen animal-only")
        roster.toggle(name)
        require(!roster.only && roster.saved.isEmpty,"no one came back")
    }
    roster.toggleWorkers()
    require(roster.saved==names && roster.only,"both friends")
    roster.toggleWorkers()
    require(!roster.only && roster.saved==names,"worker return")
    var rest=WorkBreak()
    require(rest.set(.friendsOnly,true) && !rest.friendsStopped,"friends-only")
    for reason in [WorkBreak.Cause.display,.session,.fullScreen,.sleep] {
        rest.set(reason,true)
        require(rest.friendsStopped,"missed suppression")
        rest.set(.manual,true)
        rest.set(reason,false)
        require(rest.friendsStopped,"manual break ignored")
        rest.set(.manual,false)
        require(!rest.friendsStopped && rest.stopped,"friends lost on return")
    }
    for width in [900,1024,1280,1366,1440,1512,1728,1920,2560,3024,3840] {
        let area=Placement.playArea(CGRect(x:-width,y:42,width:width,height:800))
        let table=CGRect(x:area.midX-153-Theatre.wing,y:area.minY+2,width:Theatre.points.width,
                         height:Theatre.points.height)
        var taken=[table]
        for i in books.indices {
            let whereIWas=Placement(saved:[0.5,0])
            let spot=whereIWas.visitorOrigin(in:area,left:i==1,avoiding:taken)
            let body=CGRect(origin:spot,size:CGSize(width:80,height:102))
            require(area.contains(body) && !taken.contains(where:{ $0.intersects(body) }),"overlapping table")
            require(whereIWas.saved==[0.5,0],"preferred location overwritten")
            taken.append(body)
        }
    }
    note("PASS roster, visibility, suppression, recovery and two friends around the table at 11 widths")

    let resources=URL(fileURLWithPath:CommandLine.arguments[1])
    for solo in [false,true] {
        for only in [false,true] {
            let saved=FriendRoster(ids:names,saved:["bunny"],only:only)
            let table=try Theatre(resources:resources,cast:cast)
            let view=SKView(frame:CGRect(origin:.zero,size:Theatre.points))
            table.install(in:view,solo:solo,friendsOnly:saved.only)
            require(view.window==nil && view.scene===table,"offscreen table not installed")
            require(view.isPaused==(solo || only),"first mount solo=\(solo) friendsOnly=\(only)")
            require((table.clock.beat == .free)==solo,"table detached in wrong mode")
            view.presentScene(nil)
        }
    }
    let visits=try Visits(resources:resources)
    require(!visits.needsClock(active:0) && !visits.needsClock(active:1),"idle solo polling")
    require(visits.needsClock(active:2),"automatic pair stopped")
    visits.automatic=false
    require(!visits.needsClock(active:2),"manual pair polling")
    require(visits.request([.plane]) && visits.needsClock(active:1),"pending invite stalled")
    visits.step([],screen:.zero)
    require(!visits.engaged && !visits.needsClock(active:1),"cancelled invite polling")
    note("PASS four first mounts, solo idle, automatic pair and manual invite cancellation")

    for book in books {
        let pet=FriendStage(book,left:false)
        pet.enter()
        let point=touchFriend(pet)
        weak var tile:Frames.Tile?
        autoreleasepool { tile=book.frames.tile(book.clips[.idle]![0][0]) }
        require(tile != nil,"missing first frame")
        pet.leave()
        require(tile==nil && !pet.hit(point),"hidden \(book.id) kept its tile")
        pet.enter()
        require(pet.hit(point),"missing mask on \(book.id) return")
        pet.leave()
    }
    note("PASS both friends release their tiles on leave and restore body hits on return")

    let people=cast.actors.map { Stage(actor:$0,props:cast.props,choose:{ $0.upperBound }) }
    let pets=books.enumerated().map { FriendStage($0.element,left:$0.offset==1) }
    for pet in pets { pet.enter();pet.ambient=false }
    var projector=PocketScene(cast),matrix=Data(),seq:UInt32=0
    func send(_ show:Pocket.Show) {
        seq+=1
        matrix.append(contentsOf:Pocket.packet(show,challenge:701,session:23,sequence:seq,tick:seq))
    }
    for mask in 1..<64 {
        let solo=people.enumerated().compactMap { mask & (1<<$0.offset)==0 ? nil:$0.element }
        let present=pets.enumerated().compactMap { mask & (16<<$0.offset)==0 ? nil:$0.element }
        let show=projector.snapshot(table:nil,solos:solo,friends:present)
        require(!show.hidden && show.actors.count==mask.nonzeroBitCount,"partial roster")
        require(Set(show.actors.map(\.id)).count==show.actors.count,"duplicate seat")
        let roles=show.actors.reduce(0) { $0 | (1<<(Int($1.role.rawValue)-1)) }
        require(roles==mask,"wrong roles \(roles)/\(mask)")
        for (i,a) in show.actors.enumerated() {
            require((9...118).contains(a.x),"outer contour")
            if i>0 { require(a.x-show.actors[i-1].x>=18,"stacked faces") }
        }
        send(show)
        let stop=projector.snapshot(table:nil,solos:solo,friends:present,stopped:true)
        require(stop.hidden && stop.actors.isEmpty,"residual roster")
    }
    for face in [false,true] {
        let box=Stage(actor:cast.actors[0],props:cast.props,showBox:true,facingLeft:face)
        for n in 1...2 {
            let s=projector.snapshot(table:nil,solos:[box]+people.dropFirst(),friends:Array(pets.prefix(n)))
            require(s.prop == .crate && abs(s.actors[0].x-s.x)==15,"missing compact box")
            require(s.actors.dropFirst().allSatisfy { abs($0.x-s.x)>=19 },"box crossed a neighbour")
            send(s)
        }
    }
    for i in pets.indices {
        projector.press(table:nil,solos:[],friends:pets)
        require(pets[i].motion == .trick,"button did not reach animal")
        pets[i].nap(true)
    }
    require(people.allSatisfy { !$0.toy.playing },"phantom worker")
    try matrix.write(to:out.appendingPathComponent("rosters.txt"))
    note("PASS 63 solo line-ups, two independent button recipients and 4 compact crates")

    var pickups=0
    for book in books {
        for left in [false,true] {
            let pet=FriendStage(book,left:left)
            var time=100.0
            func step(_ n:Int) {
                for _ in 0..<n { time+=1.0/60;pet.update(time) }
            }
            func reset() {
                if pet.sleeping { pet.nap(false) }
                pet.leave()
                pet.enter()
                pet.ambient=false
                pet.update(time)
            }
            reset()
            let tap=touchFriend(pet)
            require(!pet.hit(.zero) && !pet.hit(CGPoint(x:40,y:97)),"hit halo or shadow")
            pet.pointerEnabled=false
            require(!pet.hit(tap) && !pet.press(tap),"through")
            pet.pointerEnabled=true
            pet.pause(true)
            step(450)
            require(!pet.hit(tap) && pet.sample==0,"pause")
            pet.pause(false)
            pet.slow=true
            step(61)
            require(pet.sample==30,"half speed")
            pet.slow=false
            reset()
            pet.ambient=true
            pet.approach(CGPoint(x:left ? 15:65,y:50))
            step(31)
            require(pet.motion == .look && pet.press(touchFriend(pet)),"hover")
            pet.release()
            step(17)
            require(pet.motion == .tap && pet.press(touchFriend(pet)),"slow click after glance")
            pet.release(double:true)
            step(61)
            require(pet.motion == .trick,"double click lost")
            reset()
            pet.nap(true)
            step(65)
            require(pet.motion == .sleep && pet.press(touchFriend(pet)),"sleep")
            pet.release()
            require(pet.motion == .wake && !pet.sleeping,"wake")
            if left { continue }
            for move in FriendMove.allCases where move != .carry && move != .lift {
                for n in book.clips[move]!.indices {
                    autoreleasepool {
                        reset()
                        switch move {
                        case .look:
                            pet.ambient=true
                            pet.approach(CGPoint(x:62,y:34))
                        case .tap,.trick: pet.play(move)
                        case .doze,.sleep,.wake:
                            pet.nap(true)
                            if move != .doze { step(book.clips[.doze]!.count) }
                            if move == .wake { pet.nap(false) }
                        case .land:
                            require(pet.press(touchFriend(pet)),"land prep")
                            pet.drag()
                            step(pet.count)
                            pet.release()
                        default: break
                        }
                        step(n)
                        require(pet.motion==move && pet.sample==n,"pose for drag \(move)/\(n) got \(pet.motion)/\(pet.sample)")
                        require(pet.press(touchFriend(pet)),"missed contact")
                        pet.drag()
                        require(pet.motion == .lift && !pet.sleeping,"stale gesture")
                        if n%3==0 { pet.release(cancel:true) }
                        step(pet.count)
                        if n%3 != 0 {
                            require(pet.motion == .carry,"not held")
                            step(n%pet.count)
                            pet.release()
                        }
                        step(50)
                        require(pet.motion == .idle && !pet.pressed && !pet.dragging,"drop recovery")
                        pickups+=1
                    }
                }
            }
        }
    }
    note("PASS \(pickups) interruptions from every rest, glance, tap, prop, landing, nod, sleep and wake frame")
}
