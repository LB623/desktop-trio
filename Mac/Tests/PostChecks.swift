import SpriteKit

private struct Trace {
    var rows="frame\tcase\tids\tseats\tprop\towners\tfocus\n"
    var stream=Data()
    var count=0
    mutating func send(_ s:Pocket.Show,_ name:String) {
        let ids=s.actors.map(\.id)
        require(!s.hidden && (1...Pocket.capacity).contains(ids.count),"count \(name)")
        require(Set(ids).count==ids.count,"duplicate \(name)")
        let visitors=s.actors.filter { $0.role == .bunny || $0.role == .seal }
        for (a,b) in zip(visitors,visitors.dropFirst()) {
            require(b.x-a.x>=18,"crowded \(name) \(a.x) \(b.x)")
        }
        rows+="\(count)\t\(name)\t"+ids.map(String.init).joined(separator:",")+"\t"
        rows+=s.actors.map { String($0.x) }.joined(separator:",")+"\t\(s.prop.rawValue)\t\(s.owners)\t\(s.focus)\n"
        count+=1
        stream.append(contentsOf:Pocket.packet(s,challenge:701,session:23,sequence:UInt32(count),tick:UInt32(count)))
    }
}

@main private enum PostChecks {
    @MainActor static func main() throws {
        let root=URL(fileURLWithPath:CommandLine.arguments[1])
        let out=URL(fileURLWithPath:CommandLine.arguments[2])
        let cast=try Cast(resources:root)
        let books=try FriendBook.load(root)
        require(books.count==4 && cast.actors.count==4,"1.60 assets")
        let ids=books.map { $0.gift!.wireID }
        require(Set(ids)==[252,253,254,255],"seat map")
        func guest(_ i:Int)->FriendStage {
            let s=FriendStage(books[i],left:false)
            s.ambient=false
            s.enter()
            return s
        }
        let guests=books.indices.map(guest)
        let workers=cast.actors.map { Stage(actor:$0,props:cast.props,choose:{$0.upperBound}) }
        let table=try Theatre(resources:root,cast:cast,caught:2)
        var trace=Trace()
        var over=0
        for mask in 1...255 {
            let link=PocketScene(cast)
            let workersHere=workers.indices.filter { mask&(1<<$0) != 0 }
            let team=workersHere.map { workers[$0] }
            let crew=workersHere.map { UInt8($0+1) }
            let invited=guests.indices.filter { mask&(16<<$0) != 0 }
            let pets=invited.map { guests[$0] }
            let all=invited.map { ids[$0] }
            let room=min(Pocket.capacity-crew.count,all.count)
            let overflow=all.count>room
            if overflow { over+=1 }
            for mode in [false,true] where !mode || mask&7==7 {
                link.disconnect()
                var seen=Set<UInt8>(),fixed=[Int]()
                for tick in 0..<(overflow ? 402:1) {
                    let s=link.snapshot(table:mode ? table:nil,solos:team,friends:pets,pageTime:Double(tick)/25)
                    let page=(200..<400).contains(tick) ? all.suffix(room):all.prefix(room)
                    require(s.actors.map(\.id)==crew+Array(page),"mask \(mask) at \(tick)")
                    let x=s.actors.prefix(crew.count).map(\.x)
                    if tick==0 { fixed=x }
                    require(fixed==x,"worker jumped \(mask)")
                    seen.formUnion(s.actors.map(\.id))
                    let tag=crew.isEmpty && room==1 ? "single-\(all[0])":"roster-\(mask)"
                    trace.send(s,tag)
                }
                require(seen==Set(crew+all),"unseen \(mask)")
            }
        }
        require(over==9,"7 or 8 participants")
        print("PASS 255 nonempty subsets, 9 over capacity, 25 Hz through two page changes, solo and table")
        let link=PocketScene(cast)
        func page(_ t:Double)->Pocket.Show {
            let s=link.snapshot(table:nil,solos:workers,friends:guests,pageTime:t)
            trace.send(s,"pages")
            return s
        }
        let first=page(0).actors.map(\.id)
        let second=page(8).actors.map(\.id)
        require(first != second,"no rotation")
        for s in guests { s.pause(true) }
        require(page(28).actors.map(\.id)==second && page(41).actors.suffix(2).allSatisfy(\.paused),"paused")
        for s in guests { s.pause(false) }
        require(page(48.96).actors.map(\.id)==second && page(49).actors.map(\.id)==first,"resume")
        let sleeper=guests[2]
        sleeper.nap(true)
        for tick in 0...72 { sleeper.update(Double(tick)/60) }
        require(page(57).actors[4].move == .nap,"asleep off page")
        sleeper.nap(false)
        require(page(57.04).actors[4].move == .wake,"wake")
        guests[0].leave()
        require(page(58).actors.suffix(2).map(\.id)==Array(ids[1...2]),"removal")
        guests[0].enter()
        require(page(59).actors.map(\.id)==first && page(67).actors.map(\.id)==second,"replace")
        link.disconnect()
        require(page(72).actors.map(\.id)==first,"disconnect")
        require(link.snapshot(table:nil,solos:workers,friends:guests,stopped:true).hidden,"hidden")
        require(page(110).actors.map(\.id)==first,"restart")
        var reconnect=Data()
        for tick in 0..<310 {
            if (80..<200).contains(tick) { reconnect.append(contentsOf:[45,10]);continue }
            let joined=tick>=200
            let show=link.snapshot(table:nil,solos:joined ? []:workers,
                                   friends:joined ? [sleeper]:guests,pageTime:Double(tick)/60)
            reconnect.append(contentsOf:Pocket.packet(show,challenge:joined ? 702:701,session:joined ? 24:23,
                                                       sequence:UInt32(tick+1),tick:UInt32(tick+1)))
        }
        try reconnect.write(to:out.appendingPathComponent("reconnect.txt"))
        print("PASS all paused, resume, sleep off page, wake, replace, disconnect, hidden")

        var exchanges=0
        for crewCount in [0,3,4] {
            for i in books.indices {
                for j in books.indices where i != j {
                    autoreleasepool {
                        let projection=PocketScene(cast)
                        let a=guest(i),b=guest(j)
                        let seats=[GiftSeat(stage:a,origin:CGPoint(x:144,y:8)),
                                   GiftSeat(stage:b,origin:CGPoint(x:288,y:8))]
                        require(Keepsakes.reason(seats) != nil && Keepsakes.reason(seats,arrange:true)==nil,
                                "same heading should need seating")
                        // Same stage calls and 144 pt spacing as sitTogether,
                        // without accessing a screen or opening a window.
                        for (k,s) in seats.enumerated() { s.stage.face(left:k==1) }
                        let line=[b]+books.indices.filter { $0 != i && $0 != j }.map(guest)+[a]
                        let team=Array(workers.prefix(crewCount))
                        let gifts=Keepsakes()
                        func view(_ t:Double)->Pocket.Show {
                            projection.snapshot(table:nil,solos:team,friends:line,pageTime:t)
                        }
                        _=view(0)
                        _=view(7.92)
                        require(Keepsakes.reason(seats)==nil && gifts.start(seats,day:20261227),"arrange \(i) \(j)")
                        var before=[UInt8](),fixed=[Int](),air=0,n=0
                        while gifts.playing {
                            let s=view(7.96+Double(n)/60)
                            let names=s.actors.map(\.id),places=s.actors.map(\.x)
                            if n==0 { before=names;fixed=places }
                            require(before==names && places==fixed,"page changed in flight \(i) \(j) \(n)")
                            guard let k=names.firstIndex(of:ids[i]),k+1<names.count else { fatalError("lost pair") }
                            require(names[k+1]==ids[j] && !s.actors[k].left && s.actors[k+1].left,"not facing")
                            if let f=gifts.flight {
                                require(s.prop == .star && Set([f.from,f.to])==Set([ids[i],ids[j]]),"wrong prop")
                                require((places[k]...places[k+1]).contains(s.x),"wrong lane")
                                air+=1
                            }
                            trace.send(s,"gift-\(crewCount)-\(i)-\(j)")
                            gifts.advance(seats,day:20261227)
                            n+=1
                            require(n<360,"hung")
                        }
                        require(air==75 && a.flight==nil && b.flight==nil,"flight")
                        exchanges+=1
                    }
                }
            }
        }
        print("PASS \(exchanges) arranged exchanges, swapped partners, fixed neighbours through page boundary")
        var company=PocketScene(cast)
        let visits=try Visits(resources:root)
        visits.automatic=false
        let signal=Pocket.LightInput(canSense:true,covered:false)
        let carrier=workers.first { $0.actor.hasCrate }!
        let sender=workers.first { $0.canLight }!
        carrier.setBox(true)
        carrier.state.call(true)
        var y=80.0
        carrier.pointer={ CGPoint(x:290,y:y) }
        for s in workers where s !== carrier && s !== sender { s.perform() }
        company.press(table:nil,solos:workers,friends:guests,visits:visits,light:signal)
        require(sender.palm != nil,"light sender")
        var both=0,stars=0
        for tick in 0..<370 {
            autoreleasepool {
                if carrier.state.grabbed { y=46 }
                for s in workers { s.update(500+Double(tick)/60) }
                let s=company.snapshot(table:nil,solos:workers,visits:visits,friends:guests,
                                       light:signal,pageTime:7.1+Double(tick)/60)
                require(s.actors.count==6 && s.actors.prefix(4).map(\.id)==[1,2,3,4],"lost worker")
                if s.prop == .star { require(s.focus==4,"wrong keeper");stars+=1 }
                if s.light != nil && carrier.state.liftPixels>0 {
                    require(s.prop == .crate && s.owners==1 && s.y==30-carrier.state.liftPixels/7,"crate")
                    both+=1
                }
                trace.send(s,"crate")
            }
        }
        require(stars>80 && both>60,"overlap \(stars) \(both)")
        print("PASS \(stars) handheld or flying, \(both) simultaneous lift and lit snapshots")
        try trace.stream.write(to:out.appendingPathComponent("native.txt"))
        try trace.rows.write(to:out.appendingPathComponent("frames.tsv"),atomically:true,encoding:.utf8)
        print("PASS \(trace.count) snapshots")
    }
}
