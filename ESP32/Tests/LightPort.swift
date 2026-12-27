import Foundation
import Darwin

// Only the fresh PTY opened by LightChecks.py is passed through.
@main private enum LightPort {
    static func main() {
        let path=CommandLine.arguments[1]
        precondition(path.hasPrefix("/dev/tty") && !path.hasPrefix("/dev/tty."))
        func log(_ value:String) { FileHandle.standardOutput.write(Data((value+"\n").utf8)) }
        let link=PocketPort(path:path,change:{ log("PORT \($0)") },tap:{ log("TAP") })
        var stage=Pocket.Show()
        stage.actors=[Pocket.Actor(id:77,role:.guest,x:31),
                      Pocket.Actor(id:95,role:.bunny,move:.nap,frame:10,duration:180,x:94)]
        if CommandLine.arguments.contains("--portrait") {
            stage.actors[0]=Pocket.Actor(id:251,role:.bunny,x:31)
            stage.setPortrait(Array(0..<40))
        }
        let gold=Pocket.RGB(r:236,g:145,b:32), ember=Pocket.RGB(r:8,g:2,b:1)
        var enabled=true, previous:Pocket.LightInput?
        precondition(fcntl(STDIN_FILENO,F_SETFL,O_NONBLOCK)==0)
        link.start()
        defer { link.stop() }
        let start=ProcessInfo.processInfo.systemUptime
        while ProcessInfo.processInfo.systemUptime-start<30 {
            var c:UInt8=0
            if Darwin.read(STDIN_FILENO,&c,1)==1 {
                switch c {
                case 113:return
                case 104:stage.hidden.toggle()
                case 112:stage.actors[0].paused.toggle()
                case 108:enabled.toggle()
                case 114:stage.actors.removeFirst()
                case 97:stage.setPortrait(Array(40..<80))
                case 109:stage.setPortrait(Array(0..<39))
                default:preconditionFailure()
                }
            }
            let sense=link.light
            if previous != sense {
                log(sense.map { "LIGHT \($0.canSense ? 1:0) \($0.covered ? 1:0)" } ?? "OFF")
                previous=sense
            }
            if !stage.actors[0].paused { stage.actors[0].frame=(stage.actors[0].frame+1)%180 }
            // Deliberately request a colour before negotiation and through
            // hide/reconnect to ensure the transport itself gates it.
            stage.setLight(!enabled ? nil : sense?.covered==true ? ember : gold)
            link.submit(stage)
            RunLoop.current.run(until:Date(timeIntervalSinceNow:0.01))
        }
        preconditionFailure("LightChecks.py timed out")
    }
}
