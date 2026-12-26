import Foundation

// This executable is built without the app, windows or desktop input code.
@main enum WireChecks {
    static func main() {
        if CommandLine.arguments.count==2 {
            let path=CommandLine.arguments[1]
            precondition(path.hasPrefix("/dev/tty") && !path.hasPrefix("/dev/tty."))
            func event(_ line:String) { FileHandle.standardOutput.write(Data((line+"\n").utf8)) }
            let link=PocketPort(path:path,change:{ event("STATE \($0)") },tap:{ event("PRESS") })
            link.start()
            var s=Pocket.Show(scene:.deal,duration:180)
            s.actors=[Pocket.Actor(id:9,role:.dali,x:30),Pocket.Actor(id:4,role:.aliu)]
            let start=ProcessInfo.processInfo.systemUptime
            while true {
                let age=ProcessInfo.processInfo.systemUptime-start
                if age>12 { break }
                s.frame=Int(age*60)%180
                link.submit(s)
                RunLoop.current.run(until:Date(timeIntervalSinceNow:0.01))
            }
            link.stop()
            return
        }
        precondition(Pocket.crc(Array("123456789".utf8))==0x29b1)
        precondition(PocketPort.State.failure(EPERM) == .denied && PocketPort.State.failure(EACCES) == .denied)
        precondition(PocketPort.State.failure(ENODEV) == .missing && PocketPort.State.failure(EBUSY) == .busy)
        var reader=Pocket.Reader()
        let bytes=FileHandle.standardInput.readDataToEndOfFile()
        var replies=[Pocket.Status]()
        for byte in bytes { if let h=reader.read(byte) { replies.append(h) } }
        precondition(replies==[Pocket.Status(version:1,artwork:2,challenge:0x1234abcd,
                                             session:0x3ac7,sequence:87,screen:1,presses:12)])
        var s=Pocket.Show(slow:true,seated:true,scene:.ride,frame:43,duration:169,focus:4,
                          prop:.crate,owners:5,x:64,y:26)
        s.actors=[Pocket.Actor(id:9,role:.dali,night:true,move:.lift,frame:13,duration:29,x:30),
                  Pocket.Actor(id:4,role:.aliu,move:.hop,frame:43,duration:169),
                  Pocket.Actor(id:18,role:.laojiao,left:true,move:.lift,frame:13,duration:29,x:98)]
        func send(_ nonce:UInt32,_ session:UInt32,_ seq:UInt32,_ tick:UInt32) {
            let output=Pocket.packet(s,challenge:nonce,session:session,sequence:seq,tick:tick)
            FileHandle.standardOutput.write(Data(output))
        }
        send(UInt32(0x1234abcd),312,1,121)
        send(0x1234abcd,312,3,127) // 2 was lost
        send(0x1234abcd,312,2,124)
        send(0x1234abcd,91,4,130)
        send(1234,312,4,130)
        s.hidden=true
        send(0x1234abcd,312,4,130)
        s.hidden=false
        s.slow=false
        s.reverse=true
        send(1234,88,UInt32.max,UInt32.max-1)
        send(1234,88,0,2)
        send(1234,88,1,0)
        // Fill all seats. A paused visitor and a half-speed visitor share the
        // same wall clock as a normal, a static and a nearly finished action.
        s=Pocket.Show()
        s.actors=[Pocket.Actor(id:1,role:.dali,night:true,move:.walk,frame:40,duration:180,x:10),
                  Pocket.Actor(id:2,role:.aliu,move:.nap,frame:55,x:31),
                  Pocket.Actor(id:3,role:.laojiao,left:true,move:.plane,frame:225,duration:228,x:52),
                  Pocket.Actor(id:4,role:.xiaoman,paused:true,move:.pat,frame:17,duration:60,x:79),
                  Pocket.Actor(id:254,role:.bunny,paused:true,x:99),
                  Pocket.Actor(id:255,role:.seal,left:true,slow:true,move:.cheer,frame:130,duration:216,x:118)]
        send(701,42,1,600)
    }
}
