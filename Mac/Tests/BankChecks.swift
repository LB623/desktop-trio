import Foundation
import zlib

// Compare every texel (including invisible RGB) and every packed hit bit
// through the shipping decoder. No window or event source is needed.
@main private enum BankChecks {
    // Work on tiny scratch fixtures only. A good day tile must not mask a
    // regenerated or broken page when a night costume is opened afterwards.
    static func checkCache(_ root:URL) throws {
        let fm=FileManager.default
        for version in ["v3","v4"] {
            func sample(_ name:String) throws ->URL {
                let dir=root.appendingPathComponent(version+"-"+name)
                try fm.copyItem(at:root.appendingPathComponent(version),to:dir)
                let start=try Frames(dir.appendingPathComponent("Toys/dali"))
                precondition(start.pixels(0)==Data([0,1,2,15]) && !start.hit(0,0,0))
                return dir
            }
            func replace(_ file:URL,_ data:Data) throws {
                try fm.moveItem(at:file,to:file.appendingPathExtension("old"))
                try data.write(to:file,options:.withoutOverwriting)
            }
            let valid=try sample("normal")
            let dark=try Frames(valid.appendingPathComponent("Toys/night"))
            precondition(dark.pixels(0)==Data([3,4,5,16]) && dark.hit(0,0,0))
            for mode in ["page","offset","length","missing","table"] {
                if mode=="table" && version=="v3" { continue }
                let dir=try sample(mode)
                let night=dir.appendingPathComponent("Toys/night")
                let page=dir.appendingPathComponent("Toys/dali/poses.bin")
                switch mode {
                case "missing":
                    try fm.moveItem(at:page,to:page.appendingPathExtension("old"))
                case "page","table":
                    let file=mode=="page" ? page:dir.appendingPathComponent("Characters/dali/neighbors.bin")
                    try replace(file,Data(repeating:255,count:Data(contentsOf:file).count))
                default:
                    let file=night.appendingPathComponent("pages.json")
                    var header=try JSONSerialization.jsonObject(with:Data(contentsOf:file)) as! [String:Any]
                    var pages=header["pages"] as! [[Int]]
                    pages[0][mode=="offset" ? 0:1]=1
                    header["pages"]=pages
                    try replace(file,JSONSerialization.data(withJSONObject:header))
                }
                if mode=="table" || mode=="missing" {
                    precondition((try? Frames(night))==nil,"stale \(version) \(mode)")
                } else {
                    let bad=try Frames(night)
                    precondition(bad.pixels(0)==nil && !bad.hit(0,0,0),"stale \(version) \(mode)")
                }
            }
        }
        print("PASS v3/v4 paired colours, regenerated pages and tables, offset, length and missing bank")
    }

    static func checkShared(_ root:URL) throws {
        let fm=FileManager.default
        let fixture=root.appendingPathComponent("v5")
        let valid=try Frames(fixture.appendingPathComponent("Toys/dali"))
        precondition(valid.pixels(0)==Data([41,0,1,15]))
        for skin in ["dali","night"] {
            let bank=try Frames(fixture.appendingPathComponent("Visits/\(skin)/send"))
            let dark=skin=="night"
            for i in [2,0,1,2,1,0] {
                let colour:[UInt8]=[41,43,44]
                let rgba=Data([colour[i]]+(dark ? [2,3,16]:[0,1,15]))
                precondition(bank.pixels(i)==rgba && bank.hit(i,0,0)==dark)
            }
        }
        let cases=["wrong-role","pickup","missing","length","order","duplicate","empty","all","unknown",
                   "lane","colour","chain","legacy","block","short","local","source"]
        for mode in cases {
            let dir=root.appendingPathComponent("v5-"+mode)
            try fm.copyItem(at:fixture,to:dir)
            let base=dir.appendingPathComponent("Toys/dali")
            let send=dir.appendingPathComponent("Visits/dali/send")
            var test=send
            let upstream=["chain","legacy","colour"].contains(mode)
            let header=(upstream ? base:send).appendingPathComponent("pages.json")
            var sheet=try JSONSerialization.jsonObject(with:Data(contentsOf:header)) as! [String:Any]
            var pages=sheet["pages"] as! [[Int]]
            switch mode {
            case "wrong-role","pickup":
                test=mode=="pickup" ? send.appendingPathComponent("Pickup"):dir.appendingPathComponent("Visits/dali/catch")
                try fm.createDirectory(at:test,withIntermediateDirectories:true)
                for name in ["index.json","pages.json","poses.bin"] {
                    try fm.copyItem(at:send.appendingPathComponent(name),to:test.appendingPathComponent(name))
                }
            case "missing":
                try fm.moveItem(at:base,to:base.appendingPathExtension("hold"))
            case "length": pages[0][1]+=1
            case "order": pages.swapAt(0,1)
            case "duplicate": pages[1]=pages[0]
            case "empty": sheet["shared"]=0
            case "all": sheet["shared"]=3
            case "unknown": sheet["shared"]=nil
            case "lane": sheet["lane"]=nil
            case "colour": sheet["lane"]=1
            case "chain": sheet["version"]=5;sheet["shared"]=1
            case "legacy": sheet["shared"]=1
            case "block": try Data("[[0,9,1,1]]".utf8).write(to:send.appendingPathComponent("index.json"))
            case "short": try Data([0]).write(to:base.appendingPathComponent("poses.bin"))
            default:
                // Warm both buffers, then replace just one with nonsense of
                // the same length. Its sibling must still decode correctly.
                let good=try Frames(send)
                precondition(good.pixels(0) != nil && good.pixels(2) != nil)
                let file=(mode=="local" ? send:base).appendingPathComponent("poses.bin")
                let count=try Data(contentsOf:file).count
                try fm.moveItem(at:file,to:file.appendingPathExtension("old"))
                try Data(repeating:255,count:count).write(to:file)
                let dark=try Frames(dir.appendingPathComponent("Visits/night/send"))
                let broken=mode=="local" ? 2:0
                precondition(dark.pixels(broken)==nil && !dark.hit(broken,0,0))
                precondition(dark.pixels(2-broken)==Data([broken==2 ? 41:44,2,3,16]))
                continue
            }
            sheet["pages"]=pages
            try JSONSerialization.data(withJSONObject:sheet).write(to:header)
            precondition((try? Frames(test))==nil,"v5 \(mode)")
        }
        print("PASS v5 shared and local colours, masks, order, \(cases.count) invalid or replaced banks")
    }

    static func checkSharedMasks(_ root:URL) throws {
        let n=256*204/8
        var base=Data(repeating:0,count:n)
        base[7]=5; base[n-1]=234
        func marker(_ data:Data)->Data {
            var r=Data("HITR".utf8)
            let crc=data.withUnsafeBytes { crc32(0,$0.bindMemory(to:UInt8.self).baseAddress!,UInt32($0.count)) }
            for word in [UInt32(n),UInt32(data.count),UInt32(crc)] {
                withUnsafeBytes(of:word.littleEndian) { r.append(contentsOf:$0) }
            }
            return r
        }
        // A marker cannot redirect into an arbitrary directory or a second marker.
        let ref=marker(base)
        for mode in 0...11 {
            let dir=root.appendingPathComponent("mask-\(mode)/Skins")
            let day=dir.appendingPathComponent("classic/hit.bin")
            let night=dir.appendingPathComponent(mode==6 ? "other/hit.bin":"night/hit.bin")
            for f in [day,night] {
                try FileManager.default.createDirectory(at:f.deletingLastPathComponent(),withIntermediateDirectories:true)
            }
            var stored=ref,blob=base
            switch mode {
            case 1...4: stored[(mode-1)*4]^=1
            case 5: blob[7]^=1
            case 7: stored.removeLast()
            case 8: blob=ref;stored=marker(blob)
            case 9: blob.removeLast();stored=marker(blob)
            case 10: blob[8]^=2; stored=marker(blob)
            default: break
            }
            if mode != 11 { try blob.write(to:day) }
            try stored.write(to:night)
            if mode==0 || mode==10 {
                let first=try HitMap(day,count:n)
                let map=try HitMap(night,count:n,matching:first)
                let standalone=try HitMap(night,count:n)
                precondition(map.elementsEqual(blob) && standalone.elementsEqual(blob))
                precondition((try? HitMap(night,count:2*n))==nil)
            } else { precondition((try? HitMap(night,count:n))==nil) }
        }
        print("PASS local and paired masks, length, damaged source, missing classic and forbidden chains")
    }

    static func checkSegments(_ root:URL) throws {
        let sample=root.appendingPathComponent("v8")
        let fm=FileManager.default
        let banks=try ["dali","night"].map { try Frames(sample.appendingPathComponent("Toys/"+$0)) }
        let colors:[[UInt8]]=[[0,1,2,15],[3,4,5,16]]
        // Begin with the very last 16-byte recipe, not the record it uses.
        // Cross-lane copies use the source bytes but retain their own ID.
        for id in [6,8,1,3,5,0,7,2,4,6] {
            for (lane,bank) in banks.enumerated() {
                let which=id==3 ? 1-lane:lane
                let width=id>=7 ? 256:(id==5 ? 37:32),height=id>=7 ? 128:1
                let pixels=Data(Array(repeating:colors[which],count:id==5 ? 32:width*height).joined())
                bank.prepare([id,id])
                let result=bank.pixels(id)
                precondition(result?.count==width*height*4 && result?.suffix(pixels.count)==pixels)
                precondition(bank.hit(id,width-1,height-1)==(which==1))
                precondition(!bank.hit(id,-1,0) && !bank.hit(id,width,0))
            }
        }
        let damaged=sample.appendingPathComponent("damaged")
        let cases=try fm.contentsOfDirectory(atPath:damaged.path).filter { !$0.hasPrefix(".") }
        precondition(cases.count==25)
        let intact=Data(Array(repeating:colors[0],count:32).joined())
        for name in cases {
            let bank=try Frames(damaged.appendingPathComponent(name))
            precondition(bank.pixels(2)==intact,"v8 following record \(name)")
            precondition(bank.pixels(1)==nil && !bank.hit(1,0,0),"accepted v8 \(name)")
            precondition(bank.pixels(0)==intact && bank.pixels(2)==intact,"v8 neighbours \(name)")
        }
        for mode in ["short","large","shared","palette","lane"] {
            let dir=root.appendingPathComponent("v8-"+mode)
            try fm.copyItem(at:sample.appendingPathComponent("Toys/dali"),to:dir)
            let header=dir.appendingPathComponent("pages.json")
            var sheet=try JSONSerialization.jsonObject(with:Data(contentsOf:header)) as! [String:Any]
            var pages=sheet["pages"] as! [[Int]]
            switch mode {
            case "short":
                let file=dir.appendingPathComponent("index.json")
                let bad=[[0,pages[0][2]-15,32,1]]
                try JSONEncoder().encode(bad).write(to:file)
            case "large": pages[0][2]=2_097_153
            case "shared": sheet["shared"]=1
            case "palette": sheet["palette"]=[0]
            default: sheet["lane"]=2
            }
            sheet["pages"]=pages
            try JSONSerialization.data(withJSONObject:sheet).write(to:header)
            precondition((try? Frames(dir))==nil,"v8 header \(mode)")
        }
        print("PASS v8 paired copies, 16-byte and 65535-byte bounds, \(cases.count) damaged records and 5 invalid headers")
    }

    // Compare the packed columns straight to the author's two runs. This
    // verification binary only links Frames, not the runtime pickup reader.
    static func checkLift(_ source:URL,_ file:URL) throws ->Int {
        struct Row:Decodable {
            struct Part:Decodable { let name:String,id:UInt16,x:Int16,y:Int16,z:Int16 }
            struct Step:Decodable { let hands:[Int16],parts:[Part] }
            let start:[Int16],steps:[Step]
        }
        let invalid=CocoaError(.fileReadCorruptFile)
        let original=try JSONDecoder().decode([String:[Row]].self,from:Data(contentsOf:source))
        guard let a=original["ordinary"],let b=original["encore"],original.count==2,
              !a.isEmpty,a.count==b.count else { throw invalid }
        let folder=file.deletingLastPathComponent()
        let metadata=try Data(contentsOf:folder.appendingPathComponent("pages.json"))
        let parent=try Data(contentsOf:folder.deletingLastPathComponent().appendingPathComponent("tracks.json"))
        let data=try Data(contentsOf:file,options:.alwaysMapped)
        func crc(_ bytes:Data,_ seed:uLong=0) throws ->uLong {
            guard let n=UInt32(exactly:bytes.count) else { throw invalid }
            return bytes.withUnsafeBytes { crc32(seed,$0.bindMemory(to:UInt8.self).baseAddress,n) }
        }
        guard data.count>=28,data.starts(with:"LFT1".utf8) else { throw invalid }
        let check=try crc(data.dropFirst(8),crc(metadata,crc(parent)))
        try data.withUnsafeBytes { (raw:UnsafeRawBufferPointer) in
            func word(_ p:Int)->Int { Int(UInt32(littleEndian:raw.loadUnaligned(fromByteOffset:p,as:UInt32.self))) }
            func half(_ p:Int)->Int { Int(UInt16(littleEndian:raw.loadUnaligned(fromByteOffset:p,as:UInt16.self))) }
            func signed(_ p:Int)->Int16 { Int16(littleEndian:raw.loadUnaligned(fromByteOffset:p,as:Int16.self)) }
            let rows=word(12),pieces=word(16),names=word(20),start=28+word(24)
            let ends=start+72*rows,columns=ends+2*(8*rows+1)
            guard check==word(4),word(8)==a.count,rows==a.count || rows==2*a.count,
                  (1...256).contains(names),(1...65535).contains(pieces),
                  columns+9*pieces==data.count,half(ends)==0,half(columns-2)==pieces else { throw invalid }
            var labels=[String](),pos=28
            for _ in 0..<names {
                guard pos<start else { throw invalid }
                let n=Int(raw[pos])
                pos+=1
                guard n>0,pos+n<=start,let label=String(bytes:raw[pos..<(pos+n)],encoding:.utf8)
                else { throw invalid }
                labels.append(label)
                pos+=n
            }
            guard pos==start,Set(labels).count==names else { throw invalid }
            for (variant,run) in [a,b].enumerated() {
                for (i,row) in run.enumerated() {
                    let r=i+variant*(rows-a.count)
                    guard row.steps.count==8 else { throw invalid }
                    for (k,hand) in ([row.start]+row.steps.map(\.hands)).enumerated() {
                        guard hand.count==4 else { throw invalid }
                        for j in 0..<4 where hand[j] != signed(start+2*((k*4+j)*rows+r)) { throw invalid }
                    }
                    for (beat,step) in row.steps.enumerated() {
                        let at=ends+2*(r*8+beat),lo=half(at),hi=half(at+2)
                        guard lo<hi,hi<=pieces,hi-lo==step.parts.count else { throw invalid }
                        for (j,piece) in zip(lo..<hi,step.parts) {
                            let label=Int(raw[columns+8*pieces+j])
                            let field=columns+2*j
                            guard label<names,labels[label].utf8.elementsEqual(piece.name.utf8),
                                  half(field)==piece.id,signed(field+2*pieces)==piece.x,
                                  signed(field+4*pieces)==piece.y,signed(field+6*pieces)==piece.z
                            else { throw invalid }
                        }
                    }
                }
            }
        }
        return a.count+b.count
    }

    static func main() throws {
        if CommandLine.arguments[1]=="--masks" {
            let base=URL(fileURLWithPath:CommandLine.arguments[2]),release=URL(fileURLWithPath:CommandLine.arguments[3])
            var bits=0,files=0
            for name in try FileManager.default.subpathsOfDirectory(atPath:base.path) where name.hasSuffix("/hit.bin") {
                let source=try Data(contentsOf:base.appendingPathComponent(name),options:.alwaysMapped)
                let data=try HitMap(release.appendingPathComponent(name),count:source.count)
                precondition(data.elementsEqual(source))
                files+=1;bits+=source.count*8
            }
            precondition(files>0)
            print("PASS",files,"maps",bits,"bits")
            return
        }
        if CommandLine.arguments[1]=="--cache" {
            try checkCache(URL(fileURLWithPath:CommandLine.arguments[2]))
            let root=URL(fileURLWithPath:CommandLine.arguments[2])
            try checkShared(root)
            try checkSharedMasks(root)
            for skin in ["dali","night"] {
                let bank=try Frames(root.appendingPathComponent("v6/Toys/\(skin)/Pickup"))
                let dark=skin=="night"
                let rgba:[UInt8]=dark ? [3,4,5,16]:[0,1,2,15]
                precondition(bank.pixels(0)==Data(Array(repeating:rgba,count:5).joined()))
                precondition(bank.hit(0,4,0)==dark)
                for bad in 1..<8 {
                    precondition(bank.pixels(bad)==nil && !bank.hit(bad,0,0),"short code \(bad)")
                }
            }
            print("PASS v6 paired short codes, masks, odd width and 14 malformed tiles")
            if CommandLine.arguments.contains("--v7") {
                for skin in ["dali","night"] {
                    let bank=try Frames(root.appendingPathComponent("v7/Toys/\(skin)"))
                    let dark=skin=="night"
                    let rgba=Data(dark ? [3,4,5,16]:[0,1,2,15])
                    for id in [6,0] {
                        precondition(bank.pixels(id)==rgba && bank.hit(id,0,0)==dark)
                    }
                    for id in 1...5 {
                        precondition(bank.pixels(id)==nil && !bank.hit(id,0,0),"v7 record \(id)")
                    }
                }
                print("PASS v7 paired offsets, masks and 10 invalid lane, ID, CRC and length records")
                try checkSegments(root)
            }
            return
        }
        let metadataOnly=CommandLine.arguments[1]=="--metadata"
        let offset=metadataOnly ? 2:1
        let original=URL(fileURLWithPath:CommandLine.arguments[offset],isDirectory:true)
        let release=URL(fileURLWithPath:CommandLine.arguments[offset+1],isDirectory:true)
        let fm=FileManager.default
        let files=try fm.subpathsOfDirectory(atPath:original.path).sorted()
        func named(_ path:String,_ basename:String)->Bool {
            path==basename || path.hasSuffix("/"+basename)
        }
        let banks=files.filter { named($0,"poses.bin") }
        var sprites=0,pixels=0,masks=0,maskBits=0,probes=0,random=0,metadata=0,baseBytes=0
        var lifts=0,poses=0
        let generated=["index.json","poses.bin","pictures.json","pictures.bin",".packed"]
        for name in files where !generated.contains(where:{ named(name,$0) }) {
            let f=original.appendingPathComponent(name)
            if f.hasDirectoryPath { continue }
            if named(name,"Pickup/tracks.json") {
                let legacy=release.appendingPathComponent(name)
                let table=legacy.deletingPathExtension().appendingPathExtension("bin")
                if fm.fileExists(atPath:table.path) {
                    precondition(!fm.fileExists(atPath:legacy.path),"Duplicate pickup track: \(name)")
                    do { poses+=try checkLift(f,table) }
                    catch {
                        print("Different pickup track: \(name) \(error)")
                        exit(1)
                    }
                    lifts+=1
                    metadata+=1
                    continue
                }
            }
            if named(name,"hit.bin") {
                let master=try Data(contentsOf:f,options:.alwaysMapped)
                let hit=try HitMap(release.appendingPathComponent(name),count:master.count)
                precondition(hit.elementsEqual(master),"Different base mask: \(name)")
                baseBytes+=master.count
                continue
            }
            guard fm.contentsEqual(atPath:f.path,andPath:release.appendingPathComponent(name).path) else {
                fatalError("Different track, pose order, anchor or character file: \(name)")
            }
            metadata+=1
        }
        if lifts>0 { print("PASS",lifts,"packed pickup tracks,",poses,"ordinary and encore poses") }
        if metadataOnly {
            precondition(metadata>0)
            print("PASS",metadata,"metadata files,",baseBytes,"base mask bytes")
            return
        }
        for name in banks {
            let a=original.appendingPathComponent(name).deletingLastPathComponent()
            let b=release.appendingPathComponent(name).deletingLastPathComponent()
            let json=JSONDecoder()
            let ia=try json.decode([[Int]].self,from:Data(contentsOf:a.appendingPathComponent("index.json")))
            let header=try Data(contentsOf:b.appendingPathComponent("pages.json"))
            let sheet=try JSONSerialization.jsonObject(with:header) as! [String:Any]
            let ib=try Frames.Directory(b,metadata:header,version:sheet["version"] as? Int,
                                        pages:(sheet["pages"] as! [[Int]]).count)
            let order=a.appendingPathComponent("order.json")
            let count=fm.fileExists(atPath:order.path) ? try json.decode([Int].self,from:Data(contentsOf:order)).count : nil
            let raw=try Frames(a,count:count), packed=try Frames(b,count:count)
            let originalBytes=try Data(contentsOf:a.appendingPathComponent("poses.bin"),options:.alwaysMapped)
            precondition(ia.count==ib.count && raw.order==packed.order)
            for id in ib.indices.sorted(by:{ ib[$0].page<ib[$1].page }) {
                let w=ib[id].width,h=ib[id].height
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
              baseBytes,"base mask bytes",
              masks,"packed masks",maskBits,"mask bits",probes,"hit probes",random,"out-of-order reads")
    }
}
