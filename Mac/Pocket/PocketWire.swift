import Foundation

// These numbers are the public USB format, independent of Swift enum order
// elsewhere in the player. Keep them paired with ESP32/include/Pocket.h.
enum Pocket {
    static let version:UInt8=1, artwork:UInt8=2, capacity=6
    enum Role:UInt8 { case guest=0,dali,aliu,laojiao,xiaoman,bunny,seal }
    enum Scene:UInt8 {
        case solo=0,open,deal,caught,work,peek,resume,close,fold,nap,rise
        case interlude,errand,reach,raise,ride,lower,release,hammer,fan
        case parcel,evict,cart,haul,stow,hatch
    }
    enum Move:UInt8 {
        case rest=0,blink,walk,turn,hop,pat,yawn,watch,nap,wake,grab,drop
        case hold,lift,type,cinema,coffee,cell,heat,forge,gum,plane,firefly
        case launch,receive,cheer
    }
    enum Prop:UInt8 { case none=0,table,plans,crate,egg,star,bubble,plane }
    struct RGB:Equatable { let r,g,b:UInt8 }
    struct LightInput:Equatable { let canSense,covered:Bool }
    struct Actor {
        let id:UInt8,role:Role
        var left=false,night=false,encore=false,airborne=false,paused=false,slow=false
        var move:Move = .rest
        var frame=0,duration=0,x=64,y=30
    }
    struct Show {
        var hidden=false,slow=false,bonus=false,seated=false,reverse=false,flightLeft=false
        var scene:Scene = .solo
        var frame=0,duration=0
        var focus:UInt8=0
        var prop:Prop = .none
        var owners:UInt8=0
        var x=64,y=30
        var actors=[Actor]()
        private(set) var light:RGB?=nil
        mutating func setLight(_ rgb:RGB?) { light=rgb }
        private(set) var portrait:[UInt8]?=nil
        mutating func setPortrait(_ bytes:[UInt8]?) {
            portrait=bytes?.count==40 ? bytes:nil
        }
    }
    struct Status:Equatable {
        let version,artwork:UInt8
        let challenge,session,sequence:UInt32
        let screen,presses:UInt8
    }
    struct Accessory {
        let challenge,session,sequence:UInt32
        let lamp,portrait:Bool
        let input:LightInput
        let counter:UInt8
    }

    private static let digits=Array("0123456789ABCDEF".utf8)
    static func crc(_ bytes:[UInt8])->UInt16 {
        var value:UInt16=0xffff
        for byte in bytes {
            value ^= UInt16(byte)<<8
            for _ in 0..<8 { value = value&0x8000 != 0 ? (value<<1)^0x1021 : value<<1 }
        }
        return value
    }
    static func packet(_ show:Show,challenge:UInt32,session:UInt32,sequence:UInt32,tick:UInt32)->[UInt8] {
        var bytes:[UInt8]=[83,version,artwork] // S
        func put(_ n:UInt32) {
            for shift in stride(from:0,to:32,by:8) { bytes.append(UInt8(truncatingIfNeeded:n>>shift)) }
        }
        func timing(_ frame:Int,_ duration:Int) {
            let count=UInt16(clamping:duration)
            let step=count==0 ? UInt16(clamping:frame) : min(count-1,UInt16(clamping:frame))
            for n in [step,count] { bytes += [UInt8(truncatingIfNeeded:n),UInt8(n>>8)] }
        }
        func point(_ x:Int,_ y:Int) {
            bytes += [UInt8(max(0,min(127,x))),UInt8(max(0,min(31,y)))]
        }
        put(challenge); put(session); put(sequence); put(tick)
        let active=show.hidden ? Show(hidden:true) : show
        let flags = (active.hidden ? 1 : 0) | (active.slow ? 2 : 0) | (active.bonus ? 4 : 0)
        let pose = (active.seated ? 8 : 0) | (active.reverse ? 16 : 0) | (active.flightLeft ? 32 : 0)
        bytes += [UInt8(flags | pose),active.scene.rawValue]
        timing(active.frame,active.duration)
        let actors=active.actors.prefix(capacity)
        bytes += [actors.contains { $0.id==active.focus } ? active.focus : 0,active.prop.rawValue,
                  active.owners & UInt8((1<<actors.count)-1)]
        point(active.x,active.y)
        bytes.append(UInt8(actors.count))
        for a in actors {
            let look = (a.left ? 1 : 0) | (a.night ? 2 : 0) | (a.encore ? 4 : 0) | (a.airborne ? 8 : 0)
            let clock = (a.paused ? 16 : 0) | (a.slow ? 32 : 0)
            bytes += [a.id,a.role.rawValue,UInt8(look | clock),a.move.rawValue]
            timing(a.frame,a.duration)
            point(a.x,a.y)
        }
        return line(bytes)
    }
    // Prefix the ordinary S frame. Only its acceptance commits the colour.
    static func lamp(_ rgb:RGB,challenge:UInt32,session:UInt32,sequence:UInt32)->[UInt8] {
        var bytes:[UInt8]=[76,1] // L, extension version
        for n in [challenge,session,sequence] {
            for shift in stride(from:0,to:32,by:8) { bytes.append(UInt8(truncatingIfNeeded:n>>shift)) }
        }
        return line(bytes+[rgb.r,rgb.g,rgb.b])
    }
    static func portrait(_ pixels:[UInt8],challenge:UInt32,session:UInt32,sequence:UInt32)->[UInt8] {
        guard pixels.count==40 else { return [] }
        var bytes:[UInt8]=[80,1] // P, 16x20 pixels, MSB first
        for n in [challenge,session,sequence] {
            for shift in stride(from:0,to:32,by:8) { bytes.append(UInt8(truncatingIfNeeded:n>>shift)) }
        }
        return line(bytes+pixels)
    }
    private static func line(_ payload:[UInt8])->[UInt8] {
        var bytes=payload
        let sum=crc(bytes)
        bytes += [UInt8(sum>>8),UInt8(truncatingIfNeeded:sum)]
        var line:[UInt8]=[64,bytes[0]] // @S
        line.reserveCapacity(7+2*bytes.count)
        for n in bytes.dropFirst() { line += [digits[Int(n>>4)],digits[Int(n&15)]] }
        line.append(10)
        return line
    }

    // Ignore boot chatter, incomplete lines and stale USB bytes. No buffering
    // beyond one heartbeat, even if a different device occupies the port.
    struct Reader {
        private var line=[UInt8]()
        // A and H share the envelope length. Only H can start a session.
        private(set) var accessory:Accessory?
        mutating func read(_ byte:UInt8)->Status? {
            accessory=nil
            if byte==64 { line=[byte]; return nil }
            if line.isEmpty { return nil }
            if byte != 10 {
                if line.count>=38 { line.removeAll() } else { line.append(byte) }
                return nil
            }
            defer { line.removeAll(keepingCapacity:true) }
            guard line.count==38,line[1]==72 || line[1]==65 else { return nil }
            var b:[UInt8]=[line[1]]
            for i in stride(from:2,to:38,by:2) {
                guard let hi=digits.firstIndex(of:line[i]),let lo=digits.firstIndex(of:line[i+1]) else { return nil }
                b.append(UInt8(hi*16+lo))
            }
            let sum=crc(Array(b.prefix(17)))
            guard UInt16(b[17])<<8 | UInt16(b[18]) == sum else { return nil }
            func word(_ start:Int)->UInt32 {
                var n:UInt32=0
                for i in 0..<4 { n |= UInt32(b[start+i])<<(i*8) }
                return n
            }
            guard word(3) != 0 else { return nil }
            if b[0]==65 {
                let lamp=(b[2]&1) != 0
                let portrait=(b[2]&4) != 0
                guard b[1]==1,lamp || portrait,word(7) != 0,b[15]<=1 else { return nil }
                let sense=lamp && (b[2]&2) != 0
                accessory=Accessory(challenge:word(3),session:word(7),sequence:word(11),
                                    lamp:lamp,portrait:portrait,
                                    input:LightInput(canSense:sense,covered:sense && b[15]==1),counter:b[16])
                return nil
            }
            return Status(version:b[1],artwork:b[2],challenge:word(3),session:word(7),
                          sequence:word(11),screen:b[15],presses:b[16])
        }
    }
}
