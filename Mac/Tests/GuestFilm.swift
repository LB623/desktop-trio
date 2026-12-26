import Metal
import SpriteKit

// Record the shipping table and independent stages, retaining one clock per
// scene. A separate control table never receives any of the guest's inputs.
func guestFilm(_ cast:Cast,_ url:URL,log:String) throws {
    let device=MTLCreateSystemDefaultDevice()!,queue=device.makeCommandQueue()!
    let touch=CGPoint(x:40,y:32)
    var report="frame,tick,elapsedMS,blendMS,event,scene,table,look,action,sample,boost,transition,dream,ink\n"
    var frame=0
    for (take,count) in [("guest",300),("shift",270),("lamp",300),("pull",240),("dream",450)] {
        let asleep=take=="dream",ensemble=take != "lamp" && take != "shift"
        let night=asleep || take=="lamp" || take=="pull"
        let table=ensemble ? try Theatre(resources:url,cast:cast) : nil
        let control=ensemble ? try Theatre(resources:url,cast:cast) : nil
        let ids=ensemble ? ["xiaoman"] : ["dali","xiaoman","aliu","laojiao"]
        let solos=ids.map { id in
            Stage(actor:cast.actors.first { $0.characterID==id }!,props:cast.props,
                  skinID:night && id=="xiaoman" ? "night":"classic",
                  facingLeft:ensemble || id=="laojiao" || id=="aliu",choose:{$0.upperBound})
        }
        let guest=solos.first { $0.actor.characterID=="xiaoman" }!
        let courier=SKScene(size:CGSize(width:152,height:80))
        courier.backgroundColor = .clear
        let star=SKSpriteNode()
        star.position=CGPoint(x:76,y:40)
        courier.addChild(star)
        let panels:[SKScene]=(table.map{ [$0] } ?? [])+solos.map { $0 as SKScene }
        let views=(asleep ? panels+[courier] : panels).map { Surface($0,device) }
        var buffers=views.map { Data(count:$0.texture.width*$0.texture.height*4) }
        let sole:CGFloat=14,groupX:CGFloat=77-Theatre.wing
        let start:CGFloat=take=="pull" ? 411:450
        var xs=ensemble ? [groupX,start-Placement.extensionWidth] :
            [39,197,355,513].map { CGFloat($0)-Placement.extensionWidth }
        var ys=[CGFloat](repeating:sole,count:panels.count)
        if asleep { xs.append(0);ys.append(0) }
        var flight:DreamFlight?
        var recovery=0,peak=false,strikes=0
        for n in 0..<count {
            try autoreleasepool {
                let t=300+Double(n)/60
                var event=""
                control?.update(t)
                let t0=DispatchTime.now().uptimeNanoseconds
                for view in views { view.renderer.update(atTime:t) }
                if let table,let control {
                    require(table.clock.beat==control.clock.beat && table.clock.frame==control.clock.frame &&
                            table.trace==control.trace && table.signals==control.signals,"guest interrupted the table")
                }
                if asleep {
                    if n==8 {
                        table!.ask(.nap)
                        control!.ask(.nap)
                        guest.sleep(delay:51)
                        event="nap"
                    }
                    if n==304 {
                        let a=guest.dream,b=table!.dreams.first { $0.owner=="dali" }!
                        require(a.available && b.available,"dreams not ready")
                        let from=CGPoint(x:xs[1]+a.position.x/2,y:sole+a.position.y/2)
                        let to=CGPoint(x:groupX+Theatre.wing+b.position.x/2,y:sole+b.position.y/2)
                        let point=CGPoint(x:a.position.x/2,y:102-a.position.y/2)
                        require(a.hit(point),"dream did not take a click")
                        flight=DreamFlight(source:a,target:b,from:from,to:to,ceiling:217)
                        event="swap"
                    }
                    if let f=flight,!f.finished {
                        f.advance(1)
                        if f.delivered { event="arrive" }
                        star.texture=f.texture
                        star.size=f.texture.size()
                        star.alpha=f.opacity
                        star.xScale=f.right ? 1 : -1
                        xs[2]=(f.point.x-38).rounded()
                        ys[2]=(f.point.y-20).rounded()
                    }
                } else if take=="shift" {
                    let acts=[Act(.coffee),Act(.type),Act(.cinema,true),Act(.heat)]
                    for (i,s) in solos.enumerated() where n==10+7*i {
                        require(s.react(acts[i]),"missed cue \(ids[i])")
                        event=ids[i]
                    }
                    if n>=30 && n<=112 && n%12==0 {
                        guest.echoes.strike(2,rate:0.7)
                        strikes+=2
                        event="key"
                    }
                    if n==93 {
                        let at=guest.toy.sample
                        require(guest.wear("night") && guest.toy.sample==at && guest.toy.moment == .type,"lost keyboard")
                        event="change"
                    }
                } else {
                    if n==16 {
                        require(guest.press(at:touch),"guest double tap")
                        guest.release(at:touch,double:true)
                        require(guest.toy.playing,"guest did not start")
                        event="start"
                    }
                    if n==97 && take=="lamp" {
                        require(guest.press(at:touch),"guest encore")
                        guest.release(at:touch)
                        require(guest.toy.boosted,"missed lamp")
                        event="encore"
                    }
                    if take=="lamp" {
                        if n==103 { solos[2].state.gesture(.yawn) }
                        if n==151 { solos[0].state.gesture(.helmet) }
                        if n==177 { solos[3].state.gesture(.watch) }
                    }
                    if guest.toy.playing && guest.toy.sample==155 {
                        peak=true
                        require(guest.toy.boosted==(take=="lamp"),"wrong ending")
                    }
                    if take=="pull" {
                        let age=n-114
                        if age==0 {
                            require(guest.toy.sample==98 && guest.press(at:touch),"no lamp to drag")
                            event="lift"
                        }
                        if (0...66).contains(age) {
                            let phase=Double(age)/66
                            let x=start-Placement.extensionWidth+3+(47*(1-cos(.pi*phase))).rounded()
                            guest.drag(by:x-xs[1])
                            xs[1]=x
                            ys[1]=sole+(64*sin(.pi*phase)).rounded()
                        } else if age==67 {
                            guest.release(at:touch)
                            event="land"
                        }
                        if guest.toy.recovering { recovery+=1 }
                    }
                }
                let cmd=queue.makeCommandBuffer()!
                for view in views { view.draw(cmd) }
                cmd.commit()
                cmd.waitUntilCompleted()
                require(cmd.status == .completed,"Metal guest")
                for i in views.indices { buffers[i].withUnsafeMutableBytes { views[i].read($0.baseAddress!) } }
                let t1=DispatchTime.now().uptimeNanoseconds
                var data=Data(count:w*h*4),ink=0
                data.withUnsafeMutableBytes { dest in
                    for i in views.indices {
                        let visible=buffers[i].withUnsafeBytes {
                            views[i].place($0.baseAddress!,dest.baseAddress!,x:Int(xs[i]*2),y:Int(ys[i]*2))
                        }
                        require(visible>0 || i==panels.count,"lost actor at \(take) \(n)")
                        ink+=visible
                    }
                }
                let elapsed=Double(t1-t0)*1e-6,blend=Double(DispatchTime.now().uptimeNanoseconds-t1)*1e-6
                let action=guest.toy.playing ? guest.toy.moment?.rawValue ?? "lamp" : guest.state.motion.rawValue
                let job=table.map{"\($0.clock.beat)-\($0.clock.frame)"} ?? "-"
                report+="\(frame),\(n),\(elapsed),\(blend),\(event),\(take),\(job),\(guest.skin.skinID),\(action),\(guest.toy.sample),\(guest.toy.boosted),\(guest.toy.recovering),\(guest.dream.theme),\(ink)\n"
                try FileHandle.standardOutput.write(contentsOf:data)
                frame+=1
            }
        }
        if take=="pull" { require(recovery==9 && !guest.state.dragging,"bad release \(recovery)") }
        if take=="guest" || take=="lamp" { require(peak && !guest.toy.playing,"lost ending") }
        if take=="shift" { require(strikes>10 && guest.skin.skinID=="night","lost wardrobe") }
        if asleep {
            require(flight?.delivered==true && guest.dream.theme=="dali" && table!.dreams[0].theme=="xiaoman","dream failed")
        }
    }
    try report.write(toFile:log,atomically:true,encoding:.utf8)
}
