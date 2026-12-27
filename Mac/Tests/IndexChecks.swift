import Foundation
import Darwin

// Run with the same Frames.swift and libTrioInk.dylib as the player. The
// timer ends before the independent JSON comparison and checksum scans.
@main private enum IndexChecks {
    private static func memory()->[UInt64] {
        var vm=task_vm_info_data_t(),heap=malloc_statistics_t()
        var count=mach_msg_type_number_t(MemoryLayout.size(ofValue:vm)/MemoryLayout<natural_t>.size)
        let result=withUnsafeMutablePointer(to:&vm) { pointer in
            pointer.withMemoryRebound(to:integer_t.self,capacity:Int(count)) {
                task_info(mach_task_self_,task_flavor_t(TASK_VM_INFO),$0,&count)
            }
        }
        precondition(result==KERN_SUCCESS)
        malloc_zone_statistics(nil,&heap)
        return [vm.phys_footprint,vm.resident_size,UInt64(heap.size_in_use)]
    }

    private static func check(_ folder:URL,_ original:URL) throws ->Int {
        let metadata=try Data(contentsOf:folder.appendingPathComponent("pages.json"))
        let sheet=try JSONSerialization.jsonObject(with:metadata) as! [String:Any]
        let rows=try Frames.Directory(folder,metadata:metadata,version:sheet["version"] as? Int,
                                      pages:(sheet["pages"] as! [[Int]]).count)
        let data=try Data(contentsOf:original.appendingPathComponent("index.json"))
        let json=try JSONDecoder().decode([[Int]].self,from:data)
        precondition(rows.count==json.count)
        for i in rows.indices.reversed() {
            let b=rows[i]
            precondition([b.page,b.offset,b.width,b.height]==json[i],"index mismatch \(folder) \(i)")
        }
        return rows.count
    }

    static func main() throws {
        let args=CommandLine.arguments
        let root=URL(fileURLWithPath:args[2],isDirectory:true)
        if args[1]=="--fixtures" {
            let paths=try FileManager.default.contentsOfDirectory(at:root,includingPropertiesForKeys:nil)
            for p in paths {
                if p.lastPathComponent.hasPrefix("good-") { _=try Frames(p) }
                else if p.lastPathComponent.hasPrefix("bad-") {
                    precondition((try? Frames(p))==nil,"accepted \(p)")
                } else {
                    let f=try Frames(p)
                    precondition(f.pixels(0)==nil,"unaligned record \(p)")
                }
            }
            precondition(!paths.isEmpty)
            print("PASS",paths.count,"index fixtures")
            return
        }
        let names=try String(contentsOfFile:args[3],encoding:.utf8).split(separator:"\n").map(String.init)
        let urls=names.map { root.appendingPathComponent($0,isDirectory:true) }
        if args[1]=="--match" {
            let reference=URL(fileURLWithPath:args[4],isDirectory:true)
            var count=0
            for (name,url) in zip(names,urls) {
                count+=try autoreleasepool { try check(url,reference.appendingPathComponent(name)) }
            }
            print("PASS",urls.count,"indexes",count,"rows, reversed")
            return
        }
        let initial=memory()
        let start=DispatchTime.now().uptimeNanoseconds
        let banks=try urls.map { path in try autoreleasepool { try Frames(path) } }
        let elapsed=DispatchTime.now().uptimeNanoseconds-start
        let final=memory()
        print(banks.count,banks.reduce(0){$0+$1.order.count},Double(elapsed)/1e6,
              zip(initial,final).map{String((Double($1)-Double($0))/1048576)}.joined(separator:" "))
    }
}
