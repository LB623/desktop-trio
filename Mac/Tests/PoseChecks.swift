#if TRIO_TEST_MODULE
@testable import Trio
#endif
import Foundation

// Exercise real bank loads and the same prepared-pose lookup as the scene.
// Keep only prior raw pixels, with no texture upload or window.
@main enum PoseChecks {
#if TRIO_CYCLE_TEST
    static func checkPool() {
        let pool=Frames.CyclePool(),owner=NSObject()
        let bytes=Frames.CyclePool.capacity
        func key(_ i:Int)->Frames.CycleKey { .init(bank:owner,id:i) }
        func fill(_ index:Int,_ count:Int,_ value:UInt8) {
            let packet=Data(repeating:value,count:bytes+1)
            packet.withUnsafeBytes { pool.save(key(index),$0.baseAddress!,count,count,pool.epoch) }
        }
        fill(0,0,31)
        fill(0,bytes+1,31)
        precondition(pool.find(key(0))==nil)
        for i in 0..<9 { fill(i,bytes,UInt8(i)) }
        let copy=pool.find(key(0))!.bytes
        fill(9,bytes,9)
        precondition(pool.find(key(0))==nil && pool.find(key(9))?.bytes==Data(repeating:9,count:bytes))
        precondition(pool.purge()==9)
        for i in 0...9 { precondition(pool.find(key(i))==nil) }
        fill(0,bytes,31)
        precondition(copy==Data(count:bytes) && pool.find(key(0))?.bytes==Data(repeating:31,count:bytes))
        let epoch=pool.epoch
        pool.keep(key(0),0,copy,epoch)
        precondition(pool.previous(key(0))==copy)
        pool.keep(key(1),1,copy,epoch)
        precondition(pool.previous(key(0))==nil && pool.previous(key(1))==copy)
        pool.reset()
        pool.keep(key(0),0,copy,epoch)
        copy.withUnsafeBytes { pool.save(key(0),$0.baseAddress!,bytes,bytes,epoch) }
        precondition(pool.previous(key(0))==nil && pool.find(key(0))==nil)
        print("PASS zero, exact and oversize packets, nine pinned pages, wraparound, discard, reset and refill")
        DispatchQueue.concurrentPerform(iterations:4) { i in
            let packet=Data(repeating:UInt8(i),count:8192)
            for j in 0..<150 {
                let stamp=pool.epoch
                packet.withUnsafeBytes { pool.save(key(i),$0.baseAddress!,packet.count,packet.count,stamp) }
                let held=pool.find(key(i))
                if i==1 && j%7==0 { pool.reset() }
                if i==2 && j%3==0 { _=pool.purge() }
                if let held { precondition(held.bytes==packet) }
            }
        }
        print("PASS 600 concurrent page reads, clears and discards")
    }
#endif
    struct Item:Decodable {
        let name:String
        let id,x,y:Int
    }
    static func track(_ path:URL) throws -> [[Item]] {
        let bytes=try Data(contentsOf:path.appendingPathComponent("tracks.json"))
        return try JSONDecoder().decode([String:[[Item]]].self,from:bytes)["deal"]!
    }
    static func reader(_ folder:URL,_ repeated:Bool=true) throws -> Frames {
        if repeated {
            let loop=try track(folder).flatMap { row in row.map { (name:$0.name,id:$0.id,x:$0.x,y:$0.y) } }
            return try Frames(folder,loop:loop)
        }
        return try Frames(folder)
    }
#if TRIO_CYCLE_TEST
    static func swapped(_ root:URL) throws {
        Frames.clearCycle()
        let classic=root.appendingPathComponent("Show/dali")
        let night=root.appendingPathComponent("Show/night")
        let a=try reader(classic),b=try reader(night)
        let path=try track(classic).flatMap { $0 }.filter { $0.name=="dali" }.map(\.id)
        let other=try track(night).flatMap { $0 }.filter { $0.name=="dali" }.map(\.id)
        precondition(path==other && path.count>=20)
        let poses=Array(path.prefix(20))
        let frames=[a,b]
        let expected=frames.map { f in poses.map { f.pixels($0)! } }
        precondition(expected[0] != expected[1])
        var held=[[Data](),[Data]()]
        for i in poses.indices {
            for k in frames.indices { held[k].append(frames[k].rawTile(poses[i])!.0) }
        }
        precondition(held==expected)
        let start=Frames.cycleStatus.hits
        // Omit the predecessor, even though its packet exists. Do not
        // reconstruct using the last frame from the other appearance.
        for k in frames.indices {
            precondition(frames[k].rawTile(poses[4])!.0==expected[k][4])
        }
        precondition(Frames.cycleStatus.hits==start)
        for i in 5..<poses.count {
            for k in frames.indices { precondition(frames[k].rawTile(poses[i])!.0==expected[k][i]) }
        }
        precondition(Frames.cycleStatus.hits>start)
        let restored=Frames.cycleStatus.hits
        precondition(Frames.purgeCycles()>0)
        for i in 0..<10 {
            for k in frames.indices { precondition(frames[k].rawTile(poses[i])!.0==expected[k][i]) }
        }
        precondition(Frames.cycleStatus.hits==restored && held==expected)
        print("PASS shared numeric IDs, two costumes, wrong predecessor, cold rebuild")
    }
#endif
    static func rounds(_ root:URL) throws {
        var n=0,total=0
        for names in [["dali","aliu","laojiao","props"],["night","indigo","ember","props"]] {
            Frames.clearCycle()
            let books=try names.map { name -> (Frames,[[Item]]) in
                let path=root.appendingPathComponent("Show/"+name)
                return (try reader(path),try track(path))
            }
            for turn in 0..<3 {
#if TRIO_CYCLE_TEST
                let before=Frames.cycleStatus.hits
#endif
                for tick in 0..<180 {
                    for (b,pieces) in books {
                        let t=turn==2 ? (tick*7+5)%180:tick
                        if turn==2 && tick%25==0 { b.discardTextures() }
                        if turn>0 { b.prepare(pieces[(t+1)%180].map(\.id)) }
                        for part in pieces[t] {
                            let value=b.rawTile(part.id)!.0
                            precondition(value==b.pixels(part.id)!)
                            total+=value.count;n+=1
                        }
                    }
                }
#if TRIO_CYCLE_TEST
                let info=Frames.cycleStatus
                precondition(info.pages<=9 && info.bytes<=9*524288 && info.refs<=524288)
                if turn==1 { precondition(info.hits>before) }
                print(names[0],turn,info.pages,info.bytes,info.refs,info.hits-before)
#endif
            }
        }
        print("PASS regular and interrupted tracks",n,"RGBA tiles",total,"bytes")
    }
    static func main() throws {
#if TRIO_CYCLE_TEST
        checkPool()
#endif
        let args=CommandLine.arguments,fm=FileManager.default
        let root=URL(fileURLWithPath:args[1],isDirectory:true)
        let scratch=URL(fileURLWithPath:args[2],isDirectory:true)
#if TRIO_CYCLE_TEST
        try swapped(root)
#endif
        try rounds(root)
        let members=try fm.subpathsOfDirectory(atPath:root.path).filter { $0.hasSuffix("/pages.json") }.sorted()
        var cases=0,n=0
        for name in members {
            let folder=root.appendingPathComponent(name).deletingLastPathComponent()
            let repeated=name.hasPrefix("Show/")
            let bank=try reader(folder,repeated)
            let full=repeated && args.contains("--all")
            let ids=full ? Array(bank.order.indices):[0,bank.order.count/2,bank.order.count-1]
            for id in ids {
                let pristine=bank.pixels(id)!
                let first=bank.rawTile(id)!
                precondition(first.0==pristine && first.1*first.2*4==pristine.count)
                bank.prepare([id])
                let before=first.0
                for _ in 0..<3 { precondition(bank.rawTile(id)?.0==pristine) }
                bank.discardTextures()
                precondition(bank.rawTile(id)?.0==pristine && pristine==before)
#if TRIO_CYCLE_TEST
                if repeated && (!full || id%100==0) {
                    Frames.purgeCycles()
                    precondition(bank.rawTile(id)?.0==pristine)
                }
#endif
                cases+=1;n+=pristine.count
            }
        }
        print("PASS",members.count,"banks",cases,"samples",n,"RGBA bytes")
        let casesByRole=[("Show/dali","dali"),("Show/night","dali"),("Show/aliu","aliu"),("Show/indigo","aliu"),
                         ("Toys/dali/Pickup",""),("Toys/night/Pickup","")]
        let books=try casesByRole.map { name,role -> (Frames,[Int]) in
            let folder=root.appendingPathComponent(name)
            var ids=Array(0..<12)
            if !role.isEmpty {
                ids=try track(folder).prefix(12).map { row in row.first(where:{ $0.name==role })!.id }
            }
            return (try reader(folder,!role.isEmpty),ids)
        }
        let original=books.map { bank,ids in ids.map { bank.pixels($0)! } }
        for j in 0..<60 {
            let n=j%12
            for (bank,ids) in books { bank.prepare([ids[n],ids[(n+1)%12]]) }
            DispatchQueue.concurrentPerform(iterations:4) { t in
#if TRIO_CYCLE_TEST
                if t==2 && j%5==0 { Frames.purgeCycles() }
                if t==3 && j%7==0 { Frames.clearCycle() }
#endif
                for (i,book) in books.enumerated() {
                    let k=(n+t/2)%12
                    precondition(book.0.rawTile(book.1[k])?.0==original[i][k])
                }
            }
            if j%3==0 { for (bank,_) in books { bank.discardTextures() } }
        }
        print("PASS 1440 concurrent reads, 120 releases and restarts")
        let name=scratch.appendingPathComponent("same")
        func rebuild(_ lane:String) throws -> Frames {
            try fm.createDirectory(at:name,withIntermediateDirectories:true)
            for file in ["pages.json","index.json","index.bin","poses.bin","tracks.json"] where fm.fileExists(atPath:root.appendingPathComponent("Show/"+lane+"/"+file).path) {
                try fm.copyItem(at:root.appendingPathComponent("Show/"+lane+"/"+file),to:name.appendingPathComponent(file))
            }
            return try reader(name)
        }
        let first=try rebuild("dali")
        let a=first.rawTile(1)!.0
        for _ in 0..<2 { precondition(first.rawTile(1)?.0==a) }
        try fm.moveItem(at:name,to:scratch.appendingPathComponent("old"))
        let second=try rebuild("aliu")
        let b=second.rawTile(1)!.0
        precondition(a != b && first.rawTile(1)?.0==a && second.rawTile(1)?.0==b)
        precondition(a==first.pixels(1) && b==second.pixels(1))
        print("PASS same path rebuilt, previous bank remains independently readable")
    }
}
