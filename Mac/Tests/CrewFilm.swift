import SpriteKit
import Metal

// All origins belong to the synthetic stage. The second copy is a control
// that receives the same actor inputs and never sees the marker.
@main private enum CrewFilm {
    @MainActor static func main() throws {
        let url=URL(fileURLWithPath:CommandLine.arguments[1])
        let out=URL(fileURLWithPath:CommandLine.arguments[2])
        let cast=try Cast(resources:url)
#if TRIO_WORK_FILM
        require(SceneCanvas.prepare(resources:url),"geometry sampling")
        let projection=PocketScene(cast)
        var packets=Data()
#endif
        if CommandLine.arguments.contains("--fallback") {
            try missingOutfit(cast,out)
            return
        }
        try crewChecks(cast,url,out)
        if CommandLine.arguments.contains("--check") { return }
        let device=MTLCreateSystemDefaultDevice()!,queue=device.makeCommandQueue()!
        var report="frame,take,n,elapsedMS,blendMS,target,x,y,alpha,pose,rate,active,night,ink,away,wearMS\n"
        var frame=0
        let outfits=CommandLine.arguments.contains("--outfits")
        let takes=outfits ? [("tailor",306),("team",350),("pause",176),("drag",208),("hatch",492),
                             ("errand",570),("lift",515),("doze",476)] :
                            [("table",342),("solo",209),("everyone",341),("pause",176),
                             ("drag",208),("hatch",492),("errand",570),("nap",373),("lift",515),("doze",476)]
        for (take,count) in takes {
            let group=["table","tailor","hatch","errand","doze"].contains(take)
            let ids=group ? ["xiaoman"]:take=="solo" ? ["xiaoman"]:take=="lift" ? ["dali"]:
                ["dali","xiaoman","aliu","laojiao"]
            let theatre=group ? try Theatre(resources:url,cast:cast):nil
            let reference=group ? try Theatre(resources:url,cast:cast):nil
            let tables=[theatre,reference].compactMap { $0 }
            let night=outfits ? !["tailor","team"].contains(take):["solo","pause","drag","nap","hatch"].contains(take)
            var hand=CGPoint(x:235,y:76)
            func makeStage(_ id:String)->Stage {
                let a=cast.actors.first { $0.characterID==id }!
                let s=Stage(actor:a,props:cast.props,skinID:night ? "night":"classic",
                            showBox:take=="lift",facingLeft:id=="aliu" || id=="laojiao" || group,
                            choose:{$0.upperBound})
                if take=="lift" { s.pointer={hand} }
                return s
            }
            let solos=ids.map(makeStage),controls=ids.map(makeStage)
            let pairs=Array(zip(solos,controls))
            let all=solos+controls
            let seated=outfits && group ? Theatre.company.map(makeStage):[]
            let clothing=(seated+solos).compactMap { Workwear($0,active:true,table:theatre) }
            let panels:[SKScene]=(theatre.map { [$0] } ?? [])+solos.map { $0 as SKScene }
            let surfaces=panels.map { Surface($0,device) }
            var buffers=surfaces.map { Data(count:$0.texture.width*$0.texture.height*4) }
#if TRIO_WORK_FILM
            let comparison=WorkFilm(surfaces)
            defer { comparison.finish(take) }
#endif
            let origins:[CGFloat]=group ? [470]:take=="solo" ? [280]:take=="lift" ? [165]:[39,197,355,513]
            var xs:[CGFloat]=(group ? [4]:[])+origins.map { $0-Placement.extensionWidth }
            var ys=[CGFloat](repeating:14,count:panels.count)
            for table in tables {
                for id in Theatre.company { table.wear(id,night ? "night":"classic") }
            }
            let touch=CGPoint(x:40,y:32)
            var located=0,locked=0,lifted=0
            func point(_ id:String) {
                for s in solos { s.dismissLocator() }
                theatre?.locator.clear()
                if let s=solos.first(where:{$0.actor.characterID==id}) { s.locate() }
                else if let theatre,theatre.onStage(id) { theatre.locator.show(id) }
                else { require(false,"unavailable \(id) in \(take)") }
            }
            for n in 0..<count {
                try autoreleasepool {
                    let t=300+Double(n)/60
                    var wearMS=0.0
                    // Keep the reference in its starting colours. Its timing,
                    // footprints and contact points must stay identical.
                    @MainActor func change(_ id:String?=nil) {
                        let start=DispatchTime.now().uptimeNanoseconds
                        let selection=id.map { target in clothing.filter { $0.stage.actor.characterID==target } } ?? clothing
                        require(selection.count==(id==nil ? clothing.count:1),"costume selection")
                        let shift=Workwear.nextShift(selection)
#if TRIO_BATCH_WEAR
                        if selection.count>1 {
                            for suit in selection { suit.stage.prepareWear(shift) }
                        }
#endif
                        for suit in selection { suit.change(to:shift) }
                        wearMS=Double(DispatchTime.now().uptimeNanoseconds-start)/1e6
                    }
                    switch take {
                    case "tailor":
                        if let id=[43:"aliu",113:"laojiao",183:"dali",253:"xiaoman"][n] {
                            change(id);point(id)
                        }
                    case "team":
                        for (i,pair) in pairs.enumerated() where n==18+i*12 {
                            for s in [pair.0,pair.1] { s.perform() }
                        }
                        if n==44 { point("aliu") }
                        if n==104 || n==287 { change() }
                    case "table":
                        if n==30 { point("aliu") }
                        if n==146 { point("xiaoman") }
                        if n==226 { point("laojiao") }
                        if n==256 { for table in tables { table.point=CGPoint(x:170,y:55) } }
                    case "solo":
                        if n==5 { point("xiaoman") }
                        if n==30 { for s in all { s.perform() } }
                    case "everyone":
                        if n==20 { point("dali") }
                        if n==90 { point("aliu") }
                        if n==166 { point("laojiao") }
                        if n==222 { point("xiaoman") }
                        for (i,pair) in pairs.enumerated() where n==15+14*i {
                            for s in [pair.0,pair.1] {
                                require(s.react(Act([.coffee,.type,.cinema,.heat][i])),"solo action")
                            }
                        }
                        if n==105 { for s in all where s.actor.characterID=="xiaoman" { s.wear("night") } }
                    case "pause":
                        if n==22 { for s in all where s.actor.characterID=="xiaoman" { s.pause(true) } }
                        if outfits && (n==32 || n==129) { change("xiaoman") }
                        if n==40 { point("xiaoman") }
                        if n==75 { for s in all where s.actor.characterID=="aliu" { s.state.gesture(.yawn) } }
                        if n==159 { for s in all where s.actor.characterID=="xiaoman" { s.pause(false) } }
                    case "drag":
                        if n==35 { point("xiaoman") }
                        if outfits && (n==64 || n==107) { change("xiaoman") }
                        if (51...118).contains(n) {
                            let x=197-Placement.extensionWidth+round(42*(1-cos(.pi*Double(n-51)/67)))
                            ys[1]=14+round(85*sin(.pi*Double(n-51)/67))
                            for s in [solos[1],controls[1]] {
                                if n==51 { require(s.press(at:touch),"missed drag") }
                                s.drag(by:x-xs[1])
                                if n==118 { s.release(at:touch) }
                            }
                            xs[1]=x
                        }
                    case "nap":
                        if n==5 { for s in all { s.sleep() } }
                        if n==190 { point("xiaoman") }
                        if n==251 { point("dali") }
                    case "hatch":
                        if outfits && (n==123 || n==180) { change("aliu") }
                        if n==9 { point("aliu") }
                        if n==15 { for table in tables { table.ask(.hatch) } }
                        if theatre!.clock.beat == .hatch {
                            if theatre!.clock.frame==11 { point("laojiao") }
                            if theatre!.clock.frame==149 { point("dali") }
                        }
                    case "doze":
                        if n==12 { for table in tables { table.ask(.nap) } }
                        if outfits && n==274 { change() }
                        if n==36 || n==213 { point("laojiao") }
                        if n==313 { point("aliu") }
                        if n==349 { for table in tables { table.ask(.cards) } }
                    case "errand":
                        if n==18 { for table in tables { table.ask(.errand) } }
                        if outfits && (n==321 || n==408) { change("dali") }
                        if theatre!.clock.beat == .errand {
                            let i=theatre!.clock.frame
                            if i==1 || i==111 { point("dali") }
                            if i==251 { point("aliu");for t in tables { t.gesture("aliu") } }
                            if i==328 { point("laojiao");for t in tables { t.gesture("laojiao") } }
                        }
                    default:
                        if outfits && (n==294 || n==362) { change() }
                        if n==160 || n==313 { point("dali") }
                        if n==283 { hand=CGPoint(x:296,y:81) }
                        if n==301 { hand.y=51 }
                        if n==391 { hand=CGPoint(x:-800,y:-800) }
                    }
                    reference?.update(t)
                    for s in controls { s.update(t) }
                    let start=DispatchTime.now().uptimeNanoseconds
                    for s in surfaces { s.renderer.update(atTime:t) }
                    let cmd=queue.makeCommandBuffer()!
                    for view in surfaces { view.draw(cmd) }
                    cmd.commit()
                    cmd.waitUntilCompleted()
                    require(cmd.status == .completed,"Metal")
#if TRIO_WORK_FILM
                    comparison.read(surfaces,&buffers,take,n)
#else
                    for i in surfaces.indices { buffers[i].withUnsafeMutableBytes { surfaces[i].read($0.baseAddress!) } }
#endif
                    let mid=DispatchTime.now().uptimeNanoseconds
                    var data=Data(count:w*h*4),ink=0
                    data.withUnsafeMutableBytes { dst in
                        for i in surfaces.indices {
                            let pixels=buffers[i].withUnsafeBytes {
                                surfaces[i].place($0.baseAddress!,dst.baseAddress!,x:Int(xs[i]*2),y:Int(ys[i]*2))
                            }
                            require(pixels>0,"missing actor \(take) \(n)")
                            ink+=pixels
                        }
                    }
                    let end=DispatchTime.now().uptimeNanoseconds
                    if let a=theatre,let b=reference {
                        require(a.clock.frame==b.clock.frame && a.clock.beat==b.clock.beat &&
                                a.trace==b.trace && a.signals==b.signals,"table clock")
                        let p=CGPoint(x:(a.locator.position.x/2),y:102-a.locator.position.y/2)
                        require(a.hit(p)==b.hit(p),"table hit")
                    }
                    for (s,c) in pairs {
                        require(s.state.index==c.state.index && s.state.time==c.state.time && s.state.dragging==c.state.dragging &&
                                s.toy.sample==c.toy.sample && (outfits || s.skin.skinID==c.skin.skinID),"solo drift \(take) \(n)")
                        let p=CGPoint(x:s.locator.position.x/2-Placement.extensionWidth,y:102-s.locator.position.y/2)
                        require(s.hit(p)==c.hit(p) && s.hit(touch)==c.hit(touch),"actor hit")
                        if s.state.dragging || s.state.grabbed || s.toy.recovering {
                            locked+=1
                            require(!CrewMember.canLeave(s),"unsafe departure")
                        }
                        if s.state.liftPixels==28 { lifted+=1 }
                    }
                    let marks=(theatre.map { [$0.locator] } ?? [])+solos.map(\.locator)
                    let active=marks.indices.filter { marks[$0].target != nil }
                    require(active.count<=1,"duplicate pin")
                    let idx=active.first ?? 0,mark=marks[idx]
                    let who=solos.first { $0.actor.actorID==mark.target }
                    let code=who?.actor.characterID ?? mark.target ?? "-"
                    if !active.isEmpty { located+=1 }
                    let x=mark.position.x+2*(xs[idx]+(group && idx==0 ? Theatre.wing:0))
                    let y=mark.position.y+2*ys[idx]
                    let duty=cast.actors.map { a in ids.contains(a.characterID) || group && Theatre.company.contains(a.characterID) ? "1":"0" }.joined()
                    let looks=cast.actors.map { a in
                        if let theatre,Theatre.company.contains(a.characterID) {
                            return theatre.outfit(a.characterID).skinID=="night" ? "1":"0"
                        }
                        return solos.first { $0.actor.actorID==a.actorID }?.skin.skinID=="night" ? "1":"0"
                    }.joined()
                    let pose=theatre.map { $0.clock.beat.rawValue } ?? solos[0].state.motion.rawValue
                    let away=theatre?.onStage("dali")==false
                    report+="\(frame),\(take),\(n),\(Double(mid-start)/1e6),\(Double(end-mid)/1e6),\(code),\(x),\(y),\(mark.isHidden ? 0:mark.alpha),\(pose),\(who?.displayRate ?? 60),\(duty),\(looks),\(ink),\(away),\(wearMS)\n"
#if TRIO_WORK_FILM
                    let snapshot=projection.snapshot(table:theatre,solos:solos,pageTime:t)
                    require(!snapshot.actors.isEmpty,"empty pocket")
                    packets.append(contentsOf:Pocket.packet(snapshot,challenge:701,session:23,
                                                           sequence:UInt32(frame+1),tick:UInt32(frame)))
#endif
                    try FileHandle.standardOutput.write(contentsOf:data)
                    frame+=1
                }
            }
            require(located>=100 && (take != "drag" || locked>=60) && (take != "lift" || lifted>40),"coverage \(take) \(located) \(locked) \(lifted)")
        }
#if TRIO_WORK_FILM
        try packets.write(to:out.appendingPathComponent("packets.txt"))
#endif
        try report.write(to:out.appendingPathComponent("crew.csv"),atomically:true,encoding:.utf8)
    }
}
