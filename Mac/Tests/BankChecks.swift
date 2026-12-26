import Foundation

// Compare every texel (including invisible RGB) and every packed hit bit
// through the shipping decoder. No window or event source is needed.
@main private enum BankChecks {
    static func main() throws {
        let original=URL(fileURLWithPath:CommandLine.arguments[1],isDirectory:true)
        let release=URL(fileURLWithPath:CommandLine.arguments[2],isDirectory:true)
        let fm=FileManager.default
        let files=try fm.subpathsOfDirectory(atPath:original.path).sorted()
        func named(_ path:String,_ basename:String)->Bool {
            path==basename || path.hasSuffix("/"+basename)
        }
        let banks=files.filter { named($0,"poses.bin") }
        var sprites=0,pixels=0,masks=0,maskBits=0,probes=0,random=0,metadata=0
        for name in files where !named(name,"index.json") && !named(name,"poses.bin") && !named(name,".packed") {
            let f=original.appendingPathComponent(name)
            if f.hasDirectoryPath { continue }
            guard fm.contentsEqual(atPath:f.path,andPath:release.appendingPathComponent(name).path) else {
                fatalError("Different track, pose order, base mask, anchor or character file: \(name)")
            }
            metadata+=1
        }
        for name in banks {
            let a=original.appendingPathComponent(name).deletingLastPathComponent()
            let b=release.appendingPathComponent(name).deletingLastPathComponent()
            let json=JSONDecoder()
            func index(_ dir:URL) throws -> [[Int]] {
                try json.decode([[Int]].self,from:Data(contentsOf:dir.appendingPathComponent("index.json")))
            }
            let ia=try index(a),ib=try index(b)
            let order=a.appendingPathComponent("order.json")
            let count=fm.fileExists(atPath:order.path) ? try json.decode([Int].self,from:Data(contentsOf:order)).count : nil
            let raw=try Frames(a,count:count), packed=try Frames(b,count:count)
            let originalBytes=try Data(contentsOf:a.appendingPathComponent("poses.bin"),options:.alwaysMapped)
            precondition(ia.count==ib.count && raw.order==packed.order)
            precondition(fm.fileExists(atPath:b.appendingPathComponent("pages.json").path))
            for id in ib.indices.sorted(by:{ ib[$0][0]<ib[$1][0] }) {
                let w=ib[id][2],h=ib[id][3]
                guard w==ia[id][2],h==ia[id][3],let source=raw.pixels(id),source.count==w*h*4,
                      let decoded=packed.pixels(id),decoded==source else { fatalError("\(name) #\(id) RGBA or bounds") }
                if count==nil {
                    let mask=Frames.Mask(decoded,w,h)
                    let start=ia[id][0]+ia[id][1],end=start+mask.bits.count
                    guard end<=originalBytes.count,originalBytes[start..<end]==Data(mask.bits) else {
                        fatalError("\(name) #\(id) packed hit mask")
                    }
                    masks+=1
                    maskBits+=w*h
                    for (x,y) in [(0,0),(w-1,h-1),(w/2,h/2),(w/5,h/3),(id%w,id%h),(-1,0),(w,h-1),(0,h)] {
                        let expected=raw.hit(id,x,y)
                        precondition(mask.contains(x,y)==expected,
                                     "\(name) #\(id) hit \(x),\(y)")
                        probes+=1
                    }
                }
                pixels+=w*h
                sprites+=1
            }
            // Walk backwards through disjoint pages, then return to the start.
            for id in stride(from:ia.count-1,through:0,by:-max(1,ia.count/23)) {
                precondition(raw.pixels(id)==packed.pixels(id))
                if count==nil {
                    let x=ia[id][2]/2,y=ia[id][3]/2
                    precondition(raw.hit(id,x,y)==packed.hit(id,x,y))
                }
                random+=1
            }
            print("OK",name,ib.count)
        }
        precondition(!banks.isEmpty && probes>0)
        print("PASS",banks.count,"banks",sprites,"sprites",pixels,"pixels",metadata,"metadata files",
              masks,"packed masks",maskBits,"mask bits",probes,"hit probes",random,"out-of-order reads")
    }
}
