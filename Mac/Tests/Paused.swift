import Foundation
import SpriteKit

struct Paused {
    static func run(_ res: URL) throws {
        let stage=try Stage(resources:res)
        let box=CGPoint(x:229,y:78), grip=CGPoint(x:296,y:80)
        var now=30.0
        var point=box
        stage.pointer={point}
        var known=0
        stage.rememberPartner={known+=1}
        func watch(_ p:CGPoint,_ frames:Int) {
            point=p
            for _ in 0..<frames {
                now+=1.0/60
                stage.update(now)
            }
        }
        precondition(!stage.state.boxEnabled && stage.boxOpacity==0)
        watch(box,140)
        precondition(stage.state.motion == .home)
        stage.setBox(true)
        watch(box,300)
        precondition(stage.state.motion == .hold && !stage.hit(CGPoint(x:42,y:44)))
        watch(grip,8)
        watch(CGPoint(x:296,y:48),55)
        precondition(stage.state.liftPixels==28 && known==0)
        stage.pause(true)
        stage.setBox(false)
        watch(box,80)
        precondition(stage.playbackPaused && !stage.wide && stage.state.liftPixels==0 && known==1)
        precondition(stage.hit(CGPoint(x:43,y:42)) && !stage.hit(box))
        stage.setBox(true)
        precondition(stage.boxOpacity==1 && stage.playbackPaused)
        stage.setBox(false)
        stage.pause(false)
        watch(box,240)
        precondition(!stage.wide && known==1)
        print("PASS paused at 14 pt, hide to safe idle, toggle while paused, resume, no hidden crate triggers")
        let mask=try HitMap(res.appendingPathComponent("Characters/dali/Skins/classic/hit.bin"),
                            count:stage.clip.x.count*stage.clip.w*stage.clip.h/8)
        var maskChecks=0
        for i in 0..<720 {
            let p=i<310 ? box : CGPoint(x:400,y:-180)
            if i==0 {stage.setBox(true)}
            watch(p,1)
            let idx=stage.state.index
            for row in stride(from:0,to:204,by:7) {
                for col in stride(from:0,to:612,by:9) {
                    let expectedX=col-Int(stage.clip.x[idx])
                    let n=(idx*204+row)*256+expectedX
                    let expected=(0..<256).contains(expectedX) && (mask[n/8] & (1 << (n%8))) != 0
                    precondition(stage.hit(CGPoint(x:Double(col)/2,y:Double(row)/2)) == expected)
                    maskChecks+=1
                }
            }
        }
        print("PASS hit mask follow, probe count",maskChecks)
    }
}
