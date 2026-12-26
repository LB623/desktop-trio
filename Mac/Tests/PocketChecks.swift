import Foundation
import SpriteKit

// Synthetic input goes to the same scene methods as the interactive player.
// Save the exact wire stream so all poses can also be inspected on the LCD.
func checkProjection(_ res:URL,_ cast:Cast,_ out:URL) throws {
    var projector=PocketScene(cast), sequence:UInt32=0
    var packets=Data(), seen=Set<Pocket.Scene>(), moves=Set<Pocket.Move>()
    var log="index,scene,frame,count,x,y,owners,reverse\n"
    func inspect(_ s:Pocket.Show) {
        require(!s.hidden && !s.actors.isEmpty,"empty pose")
        require(Set(s.actors.map(\.id)).count==s.actors.count,"reused identity")
        require(s.actors.allSatisfy { (0..<128).contains($0.x) && (0..<32).contains($0.y) },"seat outside screen")
        seen.insert(s.scene)
        moves.formUnion(s.actors.map(\.move))
        log+="\(sequence),\(s.scene),\(s.frame),\(s.actors.count),\(s.x),\(s.y),\(s.owners),\(s.reverse)\n"
        sequence+=1
        packets.append(contentsOf:Pocket.packet(s,challenge:701,session:23,sequence:sequence,tick:sequence))
    }
    func stages(_ left:Bool,_ box:Bool)->[Stage] {
        cast.actors.map { Stage(actor:$0,props:cast.props,showBox:box,facingLeft:left,choose:{ $0.upperBound }) }
    }
    require(projector.snapshot(table:nil,solos:[]).hidden,"empty roster")
    let right=stages(false,true),left=stages(true,true)
    for n in 1...min(right.count,4) {
        let a=projector.snapshot(table:nil,solos:Array(right.prefix(n)))
        let b=projector.snapshot(table:nil,solos:Array(left.prefix(n)))
        for s in [a,b] {
            require(s.prop == .crate && s.actors.count==n,"solo crate")
            for (i,actor) in s.actors.enumerated() {
                let dist=abs(s.x-actor.x)
                require(actor.role == .dali ? dist==28:dist>=29,"box overlaps neighbor")
                for other in s.actors.prefix(i) { require(abs(other.x-actor.x)>=22,"faces touching") }
            }
            inspect(s)
        }
        require(a.x>a.actors[0].x && b.x<b.actors[0].x,"wrong handle side")
        require(a.actors.dropFirst().map(\.x)==b.actors.dropFirst().map(\.x),"peers changed seats")
    }
    let solos=stages(false,false)
    for stage in solos { stage.pause(true) }
    projector.press(table:nil,solos:solos)
    require(solos.allSatisfy{ $0.playbackPaused && !$0.toy.playing },"button woke paused actor")
    for stage in solos { stage.pause(false) }
    for (i,key) in [Moment.type,.coffee,.cell,.heat].enumerated() {
        require(solos[i].react(Act(key,true)),"solo action")
    }
    inspect(projector.snapshot(table:nil,solos:solos))
    let guest=[solos.last!]
    let table=try Theatre(resources:res,cast:cast,caught:2)
    var clothes=Data()
    for mask in 0..<(1<<solos.count) {
        for (i,s) in solos.enumerated() {
            s.wear(mask & (1<<i)==0 ? "classic":"night")
        }
        Workwear.restore(solos,at:table)
        for group in [nil,table] {
            let pose=projector.snapshot(table:group,solos:solos)
            let code=UInt32(mask*2+(group==nil ? 1:2))
            let wire=Pocket.packet(pose,challenge:701,session:23,sequence:code,tick:code)
            require(pose.actors.count==solos.count && wire.count==67+20*solos.count,"outfit wire size")
            for (i,a) in pose.actors.enumerated() {
                let k=2+2*(30+10*i+2)
                let flags=UInt8(String(decoding:wire[k...k+1],as:UTF8.self),radix:16)!
                let person=Int(a.id)-1
                require(a.night==(mask & (1<<person) != 0) && a.night==(flags&2==2),"outfit bit")
            }
            clothes.append(contentsOf:wire)
        }
    }
    try clothes.write(to:out.appendingPathComponent("outfits.txt"))
    for stage in solos { stage.wear("classic") }
    Workwear.restore(solos,at:table)
    let near=CGPoint(x:153,y:33),far=CGPoint(x:-500,y:-500)
    var reversed=false,close=false,interlude=false,absent=0
    var time=2.0
    func tick(_ extras:[Stage]) {
        time+=1.0/60
        table.update(time)
        let s=projector.snapshot(table:table,solos:extras)
        require(s.frame==table.clock.frame && s.reverse==table.clock.reverse,"clock drift")
        if s.scene == .errand && (186...table.clock.returnAt).contains(s.frame) {
            require(!s.actors.contains{ $0.role == .dali },"absent actor came back early")
            absent+=1
        }
        if table.clock.twoHands { require(s.owners==5,"cargo lost a hand") }
        if s.scene == .interlude && s.actors.contains(where:{ $0.move == .cinema }) { interlude=true }
        inspect(s)
    }
    for _ in 0..<600 {
        let beat=table.clock.beat,f=table.clock.frame
        if beat == .resume && f==14 && !reversed { table.point=near;reversed=true }
        if reversed && beat == .work && !close { table.point=far;table.ask(.nap);close=true }
        else if !reversed { table.point=beat == .deal ? near:far }
        if beat == .nap && f==100 { table.ask(.cards) }
        autoreleasepool { tick(guest) }
    }
    require(reversed && close,"missed reversed cards")
    require(table.react(["dali":Act(.cinema),"aliu":Act(.type,true),"laojiao":Act(.coffee)]),"table reaction")
    for _ in 0..<470 { autoreleasepool { tick(guest) } }
    require(interlude,"no independent performance")
    for job:RehearsalClock.Job in [.hammer,.fan,.parcel,.evict,.cart,.haul,.stow,.delivery,.hatch,.errand] {
        for extras in [[],guest] {
            table.rest(detached:true)
            table.ask(job)
            let duration=RehearsalClock.durations[job.rawValue] ?? (job == .errand ? 890:420)
            for _ in 0..<duration {
                autoreleasepool { tick(extras) }
            }
        }
    }
    require(seen.count==Int(Pocket.Scene.hatch.rawValue)+1,"unseen scene \(seen)")
    require(absent==1002,"errand \(absent)")
    try packets.write(to:out.appendingPathComponent("matrix.txt"))
    try log.write(to:out.appendingPathComponent("matrix.csv"),atomically:true,encoding:.utf8)
    print("PASS \(sequence) projections, \(seen.count) scenes, \(moves.count) moves, 1–4 actors, mirrored box, pause, reverse and \(absent) absences")
}
