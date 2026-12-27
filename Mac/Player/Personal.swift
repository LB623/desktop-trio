import SpriteKit
import ImageIO
import zlib

protocol FriendTiles:AnyObject {
    func tile(_ index:Int)->Frames.Tile
    func bitmap(_ index:Int)->FriendBitmap?
    func discardTextures()
}
extension Frames:FriendTiles {
    func bitmap(_ index:Int)->FriendBitmap? {
        guard let (raw,w,h)=rawTile(index) else { return nil }
        return FriendBitmap(raw,width:w,height:h,premultiplied:false)
    }
}

// Never put personal artwork in the bundled banks or derive a file path
// from its display name. Only an explicit adoption writes this local slot.
struct Personal {
    let bytes:Data
    let book:FriendBook
    static let limit=24*1024*1024
    static var slot:URL {
        FileManager.default.urls(for:.applicationSupportDirectory,in:.userDomainMask)[0]
            .appendingPathComponent("local.dixianasa.workmates/Partners/Current.trio")
    }

    struct File:Decodable {
        let version:Int
        let id,name,species,trick:String
        let portrait,atlas:Data
        let clips:[String:[Int]]
        let source:Source
    }
    struct Source:Decodable {
        let version,size,offset:Int
        let png:Data
        let box:[Int]
        let anchors:[String:[Double]]
        let rig:[[Double]]
    }
    private struct CastIDs:Decodable {
        struct Entry:Decodable { let characterID:String }
        let actors:[Entry]
    }
    static func load(_ file:URL,root:URL) throws ->Personal {
        let size=try file.resourceValues(forKeys:[.fileSizeKey,.isRegularFileKey])
        guard size.isRegularFile==true,let n=size.fileSize,n>0,n<=limit else { throw CocoaError(.fileReadTooLarge) }
        let data=try Data(contentsOf:file)
        guard data.count<=limit else { throw CocoaError(.fileReadTooLarge) }
        let object=try JSONDecoder().decode(File.self,from:data)
        let names=try FriendBook.names(root)
        let cast=try JSONDecoder().decode(CastIDs.self,from:Data(contentsOf:root.appendingPathComponent("roster.json")))
        func label(_ s:String,_ max:Int)->Bool {
            (1...max).contains(s.unicodeScalars.count) && s.trimmingCharacters(in:.whitespacesAndNewlines)==s &&
                s.rangeOfCharacter(from:.controlCharacters)==nil
        }
        guard object.version==1,(1...24).contains(object.id.utf8.count),
              object.id.utf8.allSatisfy((97...122).contains),
              !names.contains(object.id),!cast.actors.contains(where:{ $0.characterID==object.id }),
              label(object.name,12),label(object.species,12),label(object.trick,18),
              object.portrait.count==40,object.portrait.contains(where:{ $0 != 0 }) else {
            throw CocoaError(.fileReadCorruptFile)
        }
        let atlas=try PersonalTiles(object)
        var used=Set<Int>()
        for move in FriendMove.allCases where move != .lift {
            guard let frames=object.clips[move.rawValue],(12...360).contains(frames.count),
                  frames.allSatisfy({ (0..<atlas.count).contains($0) }) else { throw CocoaError(.fileReadCorruptFile) }
            used.formUnion(frames)
        }
        try atlas.check(used)
        return Personal(bytes:data,book:FriendBook(object,atlas:atlas))
    }
    func save(to url:URL) throws {
        try FileManager.default.createDirectory(at:url.deletingLastPathComponent(),withIntermediateDirectories:true)
        try bytes.write(to:url,options:.atomic)
    }
}

final class PersonalTiles:FriendTiles {
    private let image:CGImage
    private let cache=NSCache<NSNumber,Frames.Tile>()
    var count:Int { image.height/204*8 }
    private let rig:Personal.Source
    private let neutral,carry:Int
    private lazy var base=pixels(neutral)
    private var start:(id:Int,decoration:Data)?
    var foot:Int { rig.box[0]+Int(local("feet").0) }
    var radius:Int { min(foot-1,158-foot,max(1,rig.box[2]*35/100)) }

    // ImageIO accepts some incomplete streams. A portable project must also
    // reopen in the editor, including the cropped editable PNG.
    private static func decode(_ png:Data,atlas:Bool) throws ->CGImage {
        let complete=png.withUnsafeBytes { raw ->Bool in
            let p=raw.bindMemory(to:UInt8.self)
            func word(_ a:Int)->Int { Int(UInt32(bigEndian:raw.loadUnaligned(fromByteOffset:a,as:UInt32.self))) }
            var i=8
            while i+12<=p.count {
                let n=word(i),end=i+8+n
                guard end+4<=p.count,crc32(0,p.baseAddress!+i+4,UInt32(n+4))==word(end) else { return false }
                if word(i+4)==0x49454e44 { return n==0 && end+4==p.count }
                i=end+4
            }
            return false
        }
        guard complete else { throw CocoaError(.fileReadCorruptFile) }
        guard let source=CGImageSourceCreateWithData(png as CFData,nil),
              CGImageSourceGetType(source) as String? == "public.png",CGImageSourceGetCount(source)==1,
              let props=CGImageSourceCopyPropertiesAtIndex(source,0,nil) as? [String:Any],
              let w=props[kCGImagePropertyPixelWidth as String] as? Int,
              let h=props[kCGImagePropertyPixelHeight as String] as? Int,
              atlas ? (w==1280 && (204...6528).contains(h) && h%204==0):((1...384).contains(w) && (1...384).contains(h)),
              let decoded=CGImageSourceCreateImageAtIndex(source,0,[kCGImageSourceShouldCacheImmediately:true] as CFDictionary),
              CGImageSourceGetStatusAtIndex(source,0) == .statusComplete,
              decoded.width==w,decoded.height==h else { throw CocoaError(.fileReadCorruptFile) }
        return decoded
    }
    init(_ file:Personal.File) throws {
        let s=file.source
        guard s.version==1,(42...100).contains(s.size),(-32...32).contains(s.offset),
              s.png.count<1572864,s.box.count==4,s.box.allSatisfy({ (1...202).contains($0) }),
              s.box[0]+s.box[2]<=158,s.box[1]+s.box[3]<=202,
              let idle=file.clips["idle"]?.first,let held=file.clips["carry"]?.first else {
            throw CocoaError(.fileReadCorruptFile)
        }
        for key in ["eyes","feet","left","right"] {
            guard let pair=s.anchors[key],pair.count==2,pair.allSatisfy({ (0...1).contains($0) }) else {
                throw CocoaError(.fileReadCorruptFile)
            }
        }
        _=try Self.decode(s.png,atlas:false)
        image=try Self.decode(file.atlas,atlas:true)
        neutral=idle
        carry=held
        rig=s
        guard s.rig.count==count,s.rig.allSatisfy({ r in
            r.count==5 && (0...20).contains(r[0]) && (0.68...1.16).contains(r[1]) &&
                (-8...8).contains(r[2]) && r.suffix(2).allSatisfy({ (0...14).contains($0) })
        }),s.box[1]+Int(local("feet").1)==190 else { throw CocoaError(.fileReadCorruptFile) }
        cache.countLimit=20
    }
    private func cell(_ index:Int)->CGImage {
        image.cropping(to:CGRect(x:index%8*160,y:index/8*204,width:160,height:204))!
    }
    private func pixels(_ index:Int)->Data {
        var rgba=Data(count:160*204*4)
        rgba.withUnsafeMutableBytes { raw in
            let context=CGContext(data:raw.baseAddress,width:160,height:204,bitsPerComponent:8,bytesPerRow:640,
                                  space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
            context.draw(cell(index),in:CGRect(x:0,y:0,width:160,height:204))
        }
        return rgba
    }
    func check(_ ids:Set<Int>) throws {
        for idx in ids {
            let valid=autoreleasepool {
                pixels(idx).withUnsafeBytes { raw ->Bool in
                    let p=raw.bindMemory(to:UInt8.self)
                    var visible=false
                    for i in 0..<(160*204) where p[4*i+3]>0 {
                        if i%160==0 || i%160==159 || i<160 || i>=160*203 { return false }
                        if p[4*i+3]>=16 { visible=true }
                    }
                    return visible
                }
            }
            if !valid { throw CocoaError(.fileReadCorruptFile) }
        }
    }
    private func local(_ key:String)->(Double,Double) {
        let pair=rig.anchors[key]!
        return (floor(Double(rig.box[2]-1)*pair[0]+0.5),floor(Double(rig.box[3]-1)*pair[1]+0.5))
    }

    // Same nearest-neighbour rig as the editor. Start at the exact visible
    // pose. Only the ten interior cells of the requested lift are generated.
    private func render(_ r:[Double])->Data {
        let x=rig.box[0],y=rig.box[1],w=rig.box[2],h=rig.box[3]
        let (fx,fy)=local("feet"),(ex,ey)=local("eyes"),(lx,ly)=local("left"),(rx,ry)=local("right")
        let strength=min(1,max(0.12,Double(h)/122)),bottom=Double(y)+fy-r[0]
        let reach=max(2,min(32,Double(w)*0.23,Double(h)*0.24))
        func weight(_ a:Double,_ b:Double)->Double {
            let f=max(0,1-(a*a+b*b)/(reach*reach))
            return f*f
        }
        func ease(_ t:Double)->Double {
            let u=max(0,min(1,t))
            return u*u*(3-2*u)
        }
        var result=Data(count:160*204*4)
        base.withUnsafeBytes { src in
            result.withUnsafeMutableBytes { dst in
                let p=src.bindMemory(to:UInt32.self),q=dst.bindMemory(to:UInt32.self)
                for j in 2..<202 {
                    let v=fy+(Double(j)-bottom)/r[1]
                    if v < -14 || v>Double(h) { continue }
                    let head=ease((fy-v)/max(1,fy-ey))
                    let dx=Int(floor(head*r[2]+head*head*(ex-fx)*0.025*r[2]+0.5))
                    let plant=ease((fy-v)/max(1,Double(h)*0.14))*strength
                    for i in 0..<w {
                        let dest=x+i+dx
                        if dest<2 || dest>=158 { continue }
                        let l=r[3]*weight(Double(i)-lx,v-ly+r[3]*0.5)
                        let right=r[4]*weight(Double(i)-rx,v-ry+r[4]*0.5)
                        let row=Int(floor(v+plant*(l+right)+0.5))
                        if row>=0 && row<h { q[j*160+dest]=p[(y+row)*160+x+i] }
                    }
                }
            }
        }
        return result
    }
    private func lift(_ index:Int)->Data {
        let from=(index-count)/10,n=(index-count)%10+1
        let a=rig.rig[from],b=rig.rig[carry]
        let t=Double(n)/11,u=t*t*(3-2*t)
        var pose=zip(a,b).map { $0+($1-$0)*u }
        // The hands rise first. Let the feet follow before the final sway.
        let v=max(0,(t-0.08)/0.92)
        pose[0]=a[0]+(b[0]-a[0])*v*v*(3-2*v)
        var result=render(pose)
        if n<5 {
            if start?.id != from {
                let body=render(a)
                var ornaments=pixels(from)
                ornaments.withUnsafeMutableBytes { dst in
                    body.withUnsafeBytes { src in
                        let p=src.bindMemory(to:UInt32.self),q=dst.bindMemory(to:UInt32.self)
                        for i in q.indices where p[i] != 0 { q[i]=0 }
                    }
                }
                start=(from,ornaments)
            }
            start!.decoration.withUnsafeBytes { src in
                result.withUnsafeMutableBytes { dst in
                    let p=src.bindMemory(to:UInt8.self),q=dst.bindMemory(to:UInt8.self)
                    for i in stride(from:0,to:q.count,by:4) where q[i+3]==0 && p[i+3]>0 {
                        for k in i..<i+4 { q[k]=UInt8(Int(p[k])*(5-n)/5) }
                    }
                }
            }
        }
        return result
    }
    func bitmap(_ index:Int)->FriendBitmap? {
        FriendBitmap(index<count ? pixels(index):lift(index),width:160,height:204,premultiplied:true)
    }
    func menuImage(_ index:Int)->CGImage { tileImage(pixels(index)) }
    private func tileImage(_ data:Data)->CGImage {
        let provider=CGDataProvider(data:data as CFData)!
        return CGImage(width:160,height:204,bitsPerComponent:8,bitsPerPixel:32,bytesPerRow:640,
                       space:CGColorSpaceCreateDeviceRGB(),
                       bitmapInfo:CGBitmapInfo(rawValue:CGImageAlphaInfo.premultipliedLast.rawValue),
                       provider:provider,decode:nil,shouldInterpolate:false,intent:.defaultIntent)!
    }
    func tile(_ index:Int)->Frames.Tile {
        let key=NSNumber(value:index)
        if let present=cache.object(forKey:key) { return present }
        let data=index<count ? pixels(index):lift(index)
        let texture=SKTexture(cgImage:tileImage(data))
        texture.filteringMode = .nearest
        let item=Frames.Tile(texture,Frames.Mask(data,160,204))
        cache.setObject(item,forKey:key)
        return item
    }
    func discardTextures() { cache.removeAllObjects();start=nil }
}
