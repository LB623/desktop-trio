#if TRIO_TEST_MODULE
@testable import Trio
#endif
import SpriteKit
import Metal
import Foundation
import zlib

@main enum ViewportChecks {
    static let device=MTLCreateSystemDefaultDevice()!
    static let queue=device.makeCommandQueue()!
    static var checks=0,bad=0,diffs=0,gifts=0,interrupts=0
    static var lcdA:PocketScene!
    static var lcdB:PocketScene!
    static var totals=[FriendMove:Int]()
    static var replay=Data()
    static var stages=[FriendStage](),copies=[FriendStage]()
    static var views=[Surface]()
    static var map:FriendShadows!
    static var solos=[Stage]()
    static var transitions=0
    static var log="n,role,left,motion,sample,old,cpu,wire,paused,switch\n"

    static func checksum(_ bytes:Data)->UInt {
        bytes.withUnsafeBytes { crc32(0,$0.baseAddress!.assumingMemoryBound(to:UInt8.self),uInt($0.count)) }
    }

    static func half(_ s:FriendStage)->Data {
        let v=Surface(s,device)
        let cmd=queue.makeCommandBuffer()!
        v.renderer.update(atTime:1)
        v.renderer.render(withViewport:CGRect(x:0,y:0,width:80,height:102),commandBuffer:cmd,renderPassDescriptor:v.pass)
        cmd.commit()
        cmd.waitUntilCompleted()
        require(cmd.status == .completed,"1x render")
        var old=Data(count:160*204*4)
        old.withUnsafeMutableBytes { v.read($0.baseAddress!) }
        require(old.contains(where:{$0 != 0}),"empty 1x render")
        return old
    }

    static func switchScale(_ s:FriendStage,_ c:FriendStage,_ full:Data) {
        let pose=c.sample,action=c.motion,sleep=c.sleeping,pause=c.playbackPaused
        require(!c.chooseCanvas(map,scale:1) && c.canvas==nil,"non-Retina")
        require(half(c)==half(s),"1x fallback")
        require(!c.chooseCanvas(nil,scale:2) && !c.chooseCanvas(map,scale:1.5),"unknown or unavailable")
        require(c.chooseCanvas(map,scale:2),"2x restore")
        guard let image=c.canvas?.image else { fatalError("empty canvas after restore") }
        require((image.dataProvider!.data! as Data)==full,"2x restore image")
        require(c.sample==pose && c.motion==action && sleep==c.sleeping && pause==c.playbackPaused,"clock")
        let nodes=c.children[0].children.compactMap { $0 as? SKSpriteNode }
        require(nodes.count==2 && nodes.allSatisfy { $0.texture==nil },"retained SpriteKit upload")
        let revision=c.canvas?.revision
        require(c.chooseCanvas(map,scale:2) && c.canvas?.revision==revision,"duplicate draw")
        transitions+=1
    }

    static func read(_ v:Surface)->Data {
        let cmd=queue.makeCommandBuffer()!
        v.renderer.update(atTime:1)
        v.draw(cmd)
        cmd.commit()
        cmd.waitUntilCompleted()
        require(cmd.status == .completed,"render")
        var old=Data(count:160*204*4)
        old.withUnsafeMutableBytes { v.read($0.baseAddress!) }
        return old
    }

    static func compare(_ sample:Bool=false) {
        autoreleasepool {
            let a=lcdA.snapshot(table:nil,solos:solos,friends:stages,pageTime:Double(checks)/60)
            let b=lcdB.snapshot(table:nil,solos:solos,friends:copies,pageTime:Double(checks)/60)
            func packet(_ show:Pocket.Show)->[UInt8] {
                Pocket.packet(show,challenge:101,session:34,sequence:UInt32(checks),tick:UInt32(checks/6))
            }
            require(packet(a)==packet(b) && a.portrait==b.portrait,"projection")
            if solos.isEmpty,stages.count==1,let portrait=stages[0].book.portrait {
                require(a.portrait==portrait && portrait.count==40,"portrait")
            }
            for i in stages.indices {
                let s=stages[i],c=copies[i]
                let old=read(views[i])
                guard let canvas=c.canvas,let image=canvas.image else { fatalError("unexpected SpriteKit fallback") }
                require(s.sample==c.sample && s.motion==c.motion && s.facingLeft==c.facingLeft,"state")
                require(image.width==160 && image.height==204 && !image.shouldInterpolate,"hand-off")
                let raw=image.dataProvider!.data! as Data
                let switchNow=sample || checks%151==0 || s.playbackPaused || s.flight?.progress==0.5
                if switchNow { switchScale(s,c,old) }
                log+="\(checks),\(s.book.id),\(s.facingLeft),\(s.motion),\(s.sample),\(checksum(old)),\(checksum(raw)),\(checksum(Data(packet(a)))),\(s.playbackPaused),\(switchNow)\n"
                if old != raw {
                    var pixels=0
                    for j in stride(from:0,to:old.count,by:4) where old[j..<(j+4)] != raw[j..<(j+4)] {
                        pixels+=1
                        if bad<3 && pixels<=4 {
                            print("delta",s.book.id,s.facingLeft,s.motion,s.sample,j/4%160,j/640,Array(old[j..<(j+4)]),Array(raw[j..<(j+4)]))
                        }
                    }
                    bad+=1
                    diffs+=pixels
                }
                if sample {
                    replay.append(old)
                    replay.append(raw)
                    for y in 0..<204 {
                        for x in 0..<160 {
                            let p=CGPoint(x:Double(x)/2,y:Double(y)/2)
                            require(s.hit(p)==c.hit(p),"alpha map")
                        }
                    }
                }
                totals[s.motion,default:0]+=1
                checks+=1
            }
        }
    }

    static func setup(_ pairs:[(FriendBook,Bool)],_ shadows:FriendShadows) {
        stages=pairs.map { FriendStage($0.0,left:$0.1) }
        copies=pairs.map { FriendStage($0.0,left:$0.1) }
        for s in copies { require(s.chooseCanvas(shadows,scale:2),"2x not selected") }
        for s in stages+copies { s.ambient=false;s.enter() }
        views=stages.map { Surface($0,device) }
    }

    static func leave() {
        for s in stages+copies {
            s.leave()
            require(!s.active && s.canvas?.image==nil && s.canvas?.mask==nil && !s.hit(.zero),"leave")
        }
        views=[]
        stages=[]
        copies=[]
    }

    static func beginDrag() {
        for (s,c) in zip(stages,copies) {
            var point:CGPoint?
            search:for y in 0..<102 {
                for x in 0..<80 {
                    let p=CGPoint(x:x,y:y)
                    if s.hit(p) { point=p;break search }
                }
            }
            require(point != nil && s.press(point!) && c.press(point!),"press")
            s.drag()
            c.drag()
            require(s.motion == .lift && c.motion == .lift,"drag")
            interrupts+=1
        }
    }

    static func play(_ book:FriendBook,_ left:Bool,_ shadows:FriendShadows) {
        setup([(book,left)],shadows)
        for motion in FriendMove.allCases where motion != .lift && motion != .carry {
            let frames=book.clips[motion]!
            for i in frames.indices {
                for s in stages+copies { s.exchangeStep(i==0 ? motion:nil) }
                require(stages[0].sample==i && stages[0].motion==motion,"sequence")
                compare(i==frames.count/2)
            }
            beginDrag()
            let count=stages[0].count
            for i in 0..<count {
                if i>0 { for s in stages+copies {s.exchangeStep()} }
                compare(i==4 && motion == .trick)
            }
            for _ in 0..<(motion == .trick ? book.clips[.carry]!.count:5) {
                for s in stages+copies { s.exchangeStep() }
                compare()
            }
            for s in stages+copies { s.release() }
            for _ in 0..<12 {
                compare()
                for s in stages+copies { s.exchangeStep() }
            }
        }
        for s in stages+copies { s.exchangeStep(.idle);s.nap(true) }
        for _ in 0..<120 {
            compare()
            for s in stages+copies { s.exchangeStep() }
        }
        for s in stages+copies { s.pause(true);s.update(3);s.update(4) }
        compare()
        for s in stages+copies { s.nap(false) }
        for _ in 0..<90 {
            compare()
            for s in stages+copies { s.exchangeStep() }
        }
        for s in stages+copies { s.leave();s.enter(phase:72) }
        compare()
        leave()
        print("tested",book.id,left,"samples",checks,"bad",bad,"pixels",diffs)
    }

    static func gift(_ a:FriendBook,_ b:FriendBook,_ shadows:FriendShadows,slow:Bool) {
        setup([(a,true),(b,false)],shadows)
        for group in [stages,copies] {
            group[0].face(left:false)
            group[1].face(left:true)
            for s in group { s.slow=slow }
        }
        let lhs=Keepsakes(),rhs=Keepsakes()
        func seats(_ group:[FriendStage])->[GiftSeat] {
            [GiftSeat(stage:group[0],origin:.zero),GiftSeat(stage:group[1],origin:CGPoint(x:105,y:6))]
        }
        let left=seats(stages),right=seats(copies)
        require(lhs.start(left,day:42) && rhs.start(right,day:42),"gift start")
        var frame=0
        while lhs.playing {
            require(lhs.flight?.center==rhs.flight?.center && lhs.flight?.scale==rhs.flight?.scale,"gift position")
            if lhs.flight != nil { gifts+=1 }
            compare()
            if !slow || frame%2==1 {
                lhs.advance(left,day:42)
                rhs.advance(right,day:42)
            }
            frame+=1
            require(frame<1200,"gift did not finish")
        }
        require(!rhs.playing,"sync")
        for s in stages+copies { s.exchangeStep(.idle) }
        require(lhs.start(left,day:43,preview:true) && rhs.start(right,day:43,preview:true),"gift restart")
        while lhs.flight==nil {
            lhs.advance(left,day:43)
            rhs.advance(right,day:43)
        }
        beginDrag()
        require(!lhs.playing && !rhs.playing && lhs.flight==nil && rhs.flight==nil,"cancel flight")
        for i in 0..<48 {
            for s in stages+copies {
                if i==7 { s.release() }
                s.exchangeStep()
            }
            compare()
        }
        leave()
    }

    static func menu(_ book:FriendBook) {
        let new=book.menuImage,old=book.frames.tile(book.clips[.idle]![0][0]).texture.cgImage()
        func bytes(_ image:CGImage)->Data {
            let w=image.width,h=image.height
            let context=CGContext(data:nil,width:w,height:h,bitsPerComponent:8,bytesPerRow:w*4,
                space:CGColorSpaceCreateDeviceRGB(),bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue)!
            context.draw(image,in:CGRect(x:0,y:0,width:w,height:h))
            return Data(bytes:context.data!,count:w*h*4)
        }
        require(new.width==old.width && new.height==old.height && bytes(new)==bytes(old),"menu "+book.id)
    }

    @MainActor static func main() throws {
        let root=URL(fileURLWithPath:CommandLine.arguments[1])
        let file=URL(fileURLWithPath:CommandLine.arguments[2])
        var books=try FriendBook.load(root)+[Personal.load(file,root:root).book]
        if CommandLine.arguments.count==5 {
            let url=URL(fileURLWithPath:CommandLine.arguments[4])
            books.append(try Personal.load(url,root:root).book)
        }
        let cast=try Cast(resources:root)
        lcdA=PocketScene(cast)
        lcdB=PocketScene(cast)
        let data=try Data(contentsOf:URL(fileURLWithPath:CommandLine.arguments[3]))
        let shadows=FriendShadows(data:data)!
        map=shadows
        var corrupt=data
        corrupt[29] ^= 4
        require(FriendShadows(data:corrupt)==nil && FriendShadows(data:data.dropLast())==nil,"corrupt map")
        for book in books {
            menu(book)
            for left in [false,true] {
                autoreleasepool { play(book,left,shadows) }
            }
        }
        let builtins=books.filter { $0.gift != nil }
        for i in builtins.indices {
            autoreleasepool {
                gift(builtins[i],builtins[(i+1)%builtins.count],shadows,slow:i%2==1)
            }
        }
        solos=cast.actors.map { actor in
            Stage(actor:actor,props:cast.props,facingLeft:actor.characterID=="xiaoman",choose:{$0.upperBound})
        }
        for custom in books where custom.portrait != nil {
            setup((builtins+[custom]).enumerated().map { ($0.element,$0.offset%2==0) },shadows)
            for tick in 0...540 {
                for s in stages+copies { s.exchangeStep(tick==0 ? .trick:nil) }
                if tick==10 { beginDrag() }
                if tick==30 { for s in stages+copies {s.release()} }
                compare()
            }
            leave()
        }
        try log.write(to:URL(fileURLWithPath:"checks.csv"),atomically:true,encoding:.utf8)
        print("switches",transitions)
        print("checked",checks,"bad",bad,"pixels",diffs,"flights",gifts,"interrupts",interrupts)
        print(totals)
        try replay.write(to:URL(fileURLWithPath:"guests.bgra"))
        require(bad==0 && diffs==0 && totals.count==10 && gifts>0,"parity")
    }
}
