import Foundation
import zlib

// Exercise the production reader in reverse sample order, including
// interrupts between ordinary and encore on the same frame.
@main private enum LiftChecks {
    private static func check(_ a:ToyBook.Pickup,_ b:ToyBook.Pickup) {
        for i in 0..<4 { precondition(a.start[i]==b.start[i]) }
        precondition(a.steps.count==8 && b.steps.count==8)
        for (old,new) in zip(a.steps,b.steps) {
            for i in 0..<4 { precondition(old.hands[i]==new.hands[i]) }
            precondition(!new.parts.isEmpty && old.parts==new.parts)
        }
    }

    private static func damaged(_ original:URL,_ scratch:URL,_ samples:Int,_ tiles:Range<Int>) throws {
        let fm=FileManager.default
        try fm.createDirectory(at:scratch,withIntermediateDirectories:true)
        let file=scratch.appendingPathComponent("tracks.bin")
        let meta=scratch.appendingPathComponent("pages.json")
        let parent=scratch.deletingLastPathComponent().appendingPathComponent("tracks.json")
        let header=try Data(contentsOf:original.appendingPathComponent("pages.json"))
        let timeline=try Data(contentsOf:original.deletingLastPathComponent().appendingPathComponent("tracks.json"))
        let bytes=try Data(contentsOf:original.appendingPathComponent("tracks.bin"))
        try header.write(to:meta)
        try timeline.write(to:parent)
        func crc(_ seed:uLong,_ data:Data)->uLong {
            data.withUnsafeBytes { crc32(seed,$0.bindMemory(to:UInt8.self).baseAddress,UInt32(data.count)) }
        }
        let seed=crc(crc(0,timeline),header)
        func word(_ i:Int)->Int {
            bytes.withUnsafeBytes { Int(UInt32(littleEndian:$0.loadUnaligned(fromByteOffset:i,as:UInt32.self))) }
        }
        var n=0
        func reject(_ data:Data,repair:Bool=true) throws {
            var data=data
            if repair {
                var value=UInt32(crc(seed,data.dropFirst(8))).littleEndian
                withUnsafeBytes(of:&value) { data.replaceSubrange(4..<8,with:$0) }
            }
            try data.write(to:file,options:.atomic)
            do {
                _=try ToyBook.LiftTable(scratch,samples:samples,tiles:tiles)
                fatalError("Accepted damaged lift table at case \(n)")
            } catch { n+=1 }
        }
        try bytes.write(to:file,options:.atomic)
        _=try ToyBook.LiftTable(scratch,samples:samples,tiles:tiles)
        try reject(bytes.prefix(27),repair:false)
        try reject(bytes.dropLast())
        try reject(bytes+Data([1]))
        let rows=word(12),parts=word(16)
        let ends=28+word(24)+72*rows,layers=ends+2*(8*rows+1)
        for p in [0,8,12,16,20,24,28,29,ends,ends+1,ends+3,layers-1,layers,layers+8*parts] {
            var damaged=bytes
            damaged[p]=255
            if p==layers { damaged[p+1]=255 }
            try reject(damaged)
        }
        var empty=bytes
        empty[ends+2]=0;empty[ends+3]=0
        try reject(empty)
        var changed=bytes
        changed[28+word(24)]^=1
        try reject(changed,repair:false)
        try (header+Data([32])).write(to:meta)
        try reject(bytes,repair:false)
        try header.write(to:meta)
        try (timeline+Data([32])).write(to:parent)
        try reject(bytes,repair:false)
        print("PASS rejected",n,"damaged or mismatched lift tables")
    }

    static func main() throws {
        let paths=CommandLine.arguments.dropFirst().map { URL(fileURLWithPath:$0) }
        let entries=try FileManager.default.subpathsOfDirectory(atPath:paths[1].path).sorted()
        var count=0,total=0,layers=0
        for name in entries where name.hasSuffix("/Pickup/tracks.bin") {
            let root=paths[1].appendingPathComponent(name).deletingLastPathComponent()
            let legacy=paths[0].appendingPathComponent(name).deletingLastPathComponent()
            let a=try ToyBook(legacy.deletingLastPathComponent())
            let b=try ToyBook(root.deletingLastPathComponent())
            precondition(a.ordinary==b.ordinary && a.encore==b.encore)
            if count==0 { try damaged(root,paths[2].appendingPathComponent("Pickup"),a.ordinary.count,b.poses.order.indices) }
            count+=1
            for sample in a.ordinary.indices.reversed() {
                for (old,new) in [(a.release,b.release),(a.extraRelease,b.extraRelease)] {
                    let expected=old[sample]
                    check(expected,new[sample])
                    layers+=expected.steps.reduce(0){ $0+$1.parts.count }
                    total+=1
                }
            }
        }
        precondition(count>0)
        print("PASS",count,"banks",total,"interruptions",total*8,"beats",layers,"layers")
    }
}
