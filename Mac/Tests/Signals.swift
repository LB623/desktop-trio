// Pure event rules and an actual directory dispatch source on generated files only.
// Do not import or link the app, desktop adapters, preferences or display code.
import Foundation
import Darwin
@_exported import CoreGraphics

private func expect(_ ok: Bool,_ why: String,line: UInt = #line) {
    if !ok {
        print("FAIL Signals.swift:\(line) \(why)")
        exit(1)
    }
}

private func keyboard() {
    var detector=TypingBurst()
    expect(!detector.sample(500,at:0),"initial total")
    for n in 1...7 { expect(!detector.sample(500+UInt32(n),at:Double(n)/4),"seven keys") }
    expect(detector.sample(508,at:2),"eight keys")
    let slow=detector.pace
    expect(abs(slow-0.62)<1e-9,"slow pace")
    for n in 1...960 {
        expect(!detector.sample(508+UInt32(n*4),at:2+Double(n)/4),"held burst retriggered")
    }
    expect(detector.pace==1,"fast pace")
    for t in [2.0,2.001] {
        var edge=TypingBurst()
        _=edge.sample(0,at:0)
        _=edge.sample(1,at:0.25)
        _=edge.sample(1,at:1.25)
        expect(edge.sample(8,at:0.25+t)==(t==2),"rolling window \(t)")
    }
    for gap in [14.9,15.0] {
        var edge=TypingBurst()
        _=edge.sample(0,at:0)
        expect(edge.sample(8,at:1),"first burst")
        for s in 2...15 { expect(!edge.sample(8,at:Double(s)),"idle") }
        expect(edge.sample(16,at:1+gap)==(gap==15),"re-arm \(gap)")
    }
    var invalid=TypingBurst()
    _=invalid.sample(.max,at:0)
    expect(!invalid.sample(9,at:1) && !invalid.sample(nil,at:1.25),"counter wrap or absent")
    expect(!invalid.sample(900,at:1.5) && !invalid.sample(970,at:4),"new baseline after a gap")
    expect(!invalid.sample(990,at:2),"clock moved backwards")
    var medium=TypingBurst()
    _=medium.sample(0,at:0)
    for i in 1...4 { _=medium.sample(UInt32(i*2),at:Double(i)/4) }
    expect(slow<medium.pace && medium.pace<detector.pace,"intermediate cadence")
    var durations=[Int]()
    for speed in [slow,medium.pace,detector.pace] {
        var clock=RehearsalClock(heights:[],caught:0)
        clock.pace=speed
        clock.detach()
        clock.ask(.hammer)
        var seen=[Int]()
        while clock.beat == .hammer && seen.count<480 {
            seen.append(clock.frame)
            clock.advance()
        }
        expect(Set(seen)==Set(0..<234),"hammer skipped a contact")
        expect(Array(seen.suffix(97))==Array(137..<234),"changed cap physics")
        let hits=[55,94,137].map { seen.firstIndex(of:$0)! }
        expect(hits[1]-hits[0]>=21 && hits[2]-hits[1]>=21,"strikes too fast")
        expect(clock.beat == .open && seen.count<480,"over eight seconds")
        durations.append(seen.count)
    }
    expect(durations[0]>durations[1] && durations[1]>durations[2],"tempo ignored")
    print("PASS 2 s sliding window, 7/8 keys, continuous 240 s, 14.9/15 s re-arm, baseline resets")
    print("PASS slow/medium/fast hammer frames",durations,"all 234 poses present, cap and landing unscaled")
}

private func events() {
    var e=DesktopEvents()
    func sample(_ now:Double,_ supply:Supply?,_ total:UInt32?=nil,ready:Bool=true)->DesktopEvents.Job? {
        e.sample(now:now,total:total,supply:supply,available:ready)
    }
    expect(sample(0,.external)==nil && sample(1,.external)==nil,"launch connected")
    expect(sample(2,nil)==nil && sample(3,.external)==nil,"no battery")
    expect(sample(4,.battery,40)==nil,"unplug")
    e.shipmentArrived(.parcel)
    expect(sample(4.25,.external,48) == .fan && e.pending == .parcel,"power first")
    expect(sample(4.5,.battery,50)==nil && sample(4.75,.external,52)==nil,"busy power repeat")
    e.finish(now:10)
    e.shipmentArrived(.parcel)
    e.shipmentArrived(.large)
    expect(e.pending == .large,"coalescing")
    expect(sample(188,.battery,66)==nil && sample(189.9,.external,78)==nil,"179.9 s cooldown")
    expect(sample(190,.external,78) == .delivery && e.pending==nil,"180 s and no late power")
    expect(e.completed==0,"counted before landing")
    e.landed()
    e.finish(now:200)
    expect(e.completed==1 && sample(380,.external,78)==nil,"busy key or power replayed")
    expect(sample(381,.battery,80)==nil && sample(382,.external,81) == .fan,"fresh plug")
    e.finish(now:383)
    e=DesktopEvents()
    _=sample(0,nil,10)
    e.shipmentArrived(.parcel)
    expect(sample(0.25,nil,18) == .parcel,"cargo before keys")
    e.finish(now:2)
    expect(sample(182,nil,18)==nil,"late burst")
    expect(sample(182.25,nil,26) == .hammer,"independent keyboard without battery")
    e.finish(now:185)
    e=DesktopEvents()
    _=sample(0,.battery,9)
    e.shipmentArrived(.large)
    expect(sample(1,.external,17,ready:false)==nil,"busy cards")
    expect(sample(1.25,.external,17) == .delivery,"only cargo retained")
    e.finish(now:5)
    expect(e.completed==0,"interrupted shipment counted")
    e.shipmentArrived(.large)
    e.forgetFolder()
    expect(e.pending==nil && sample(185,.external)==nil,"forgotten cargo")
    var clock=RehearsalClock(heights:[],caught:0)
    for _ in 0..<32 { clock.advance() }
    clock.sense(CGPoint(x:124,y:50))
    clock.ask(.parcel)
    clock.advance()
    expect(clock.beat == .caught,"pointer must clear the cards first")
    for _ in 0..<189 { clock.advance() }
    expect(clock.beat == .parcel,"waiting parcel missing")
    print("PASS AC transition only, repeats and absent battery, pointer > power > freight > typing, 179.9/180 s, coalescing and forget")

    e=DesktopEvents()
    let trips:[DesktopEvents.Job]=[.delivery,.evict,.cart,.haul,.stow]
    for (i,job) in trips.enumerated() {
        let start=200*Double(i)
        e.shipmentArrived(.large)
        expect(sample(start,nil)==job,"real trip \(i)")
        e.landed()
        e.finish(now:start+5)
        let allowed=e.allowedAt
        expect(e.nextTrial==job && e.previewTrips==i,"real altered trial")
        e.previewing(e.nextTrial)
        expect(sample(start+7,nil)==nil && e.preview==job,"preview interrupted")
        e.landed()
        e.finish(now:start+9)
        expect(e.completed==i+1 && e.previewTrips==i+1 && e.allowedAt==allowed,"trial altered real trip/cooldown")
    }
    expect(e.parked && e.nextTrial == .delivery,"trial cycle")
    e=DesktopEvents()
    e.previewing(.delivery)
    e.shipmentArrived(.large)
    expect(sample(5,.battery)==nil && e.pending == .large,"cargo during preview")
    e.finish(now:6)
    expect(e.previewTrips==0 && sample(6,.battery) == .delivery,"aborted preview")
    e.landed()
    e.finish(now:9)
    e.shipmentArrived(.parcel)
    e.suspend()
    expect(e.pending==nil && e.started==nil && e.preview==nil && e.completed==1,"suspend")
    expect(sample(190,.external,200)==nil,"resumed stale sample")
    var pause=WorkBreak()
    let reasons:[WorkBreak.Cause]=[.manual,.session,.display,.fullScreen,.sleep]
    for (i,cause) in reasons.enumerated() {
        expect(pause.set(cause,true)==(i==0) && pause.stopped,"pause overlap")
        expect(!pause.set(cause,true),"duplicate pause")
    }
    for (i,cause) in reasons.reversed().enumerated() {
        expect(pause.set(cause,false)==(i==reasons.count-1),"early resume")
        expect(pause.stopped == (i<reasons.count-1),"remaining pause")
    }
    print("PASS preview/real trip counts and cooldown isolated, interrupted preview, 5 overlapping pause causes")
}

private func classification() {
    let id=Arrivals.ID(inode:1,birth:100)
    for bytes:Int64 in [99_999_999,100_000_000,100_000_001] {
        var a=Arrivals()
        let file=[id:Arrivals.Info(bytes:bytes,modified:6)]
        expect(a.observe([:],at:0)==nil,"empty baseline")
        expect(a.observe(file,at:1)==nil && a.needsFollowUp,"first observation")
        expect(a.observe(file,at:2)==nil && a.observe(file,at:2.94)==nil,"coalescing delay")
        expect(a.observe(file,at:3)==(bytes<100_000_000 ? .parcel:.large),"boundary \(bytes)")
        expect(a.observe(file,at:5)==nil && !a.needsFollowUp,"duplicate report")
    }
    var a=Arrivals()
    _=a.observe([:],at:0)
    var files=[id:Arrivals.Info(bytes:1,modified:1)]
    for i in 1...20 {
        files[id]=Arrivals.Info(bytes:5,modified:Int64(i))
        expect(a.observe(files,at:Double(i))==nil,"same-size rewrite")
    }
    expect(a.observe(files,at:21)==nil,"stable first entry")
    files[.init(inode:2,birth:102)]=Arrivals.Info(bytes:3,modified:21)
    expect(a.observe(files,at:21.1)==nil && a.observe(files,at:21.9)==nil,"batch")
    expect(a.observe(files,at:22.9) == .large && !a.needsFollowUp,"combined arrival")
    for suffix in ["crdownload","PART","partial","download","tmp","TEMP","filepart","aria2","opdownload","icloud","swp"] {
        expect(!Arrivals.accepted("file."+suffix),"temporary suffix \(suffix)")
    }
    expect(!Arrivals.accepted(".partfile") && !Arrivals.accepted("~save") && !Arrivals.accepted("draft~"),"hidden and backups")
    print("PASS 99,999,999 / 100,000,000 / 100,000,001 bytes, rewrite, delayed batch and temporary filters")
}

private final class Reports {
    private let lock=NSLock()
    private var values=[String]()
    func add(_ freight:Freight?) {
        lock.lock()
        values.append(freight.map { $0 == .large ? "large":"parcel" } ?? "unavailable")
        lock.unlock()
    }
    var events:[String] {
        lock.lock()
        defer {lock.unlock()}
        return values
    }
}

private func directoryTests(_ root:URL) throws {
    let fm=FileManager.default
    let folder=root.appendingPathComponent("fixtures",isDirectory:true)
    try fm.createDirectory(at:folder,withIntermediateDirectories:false)
    func make(_ name:String) throws -> URL {
        let url=folder.appendingPathComponent(name,isDirectory:true)
        try fm.createDirectory(at:url,withIntermediateDirectories:false)
        return url
    }
    @discardableResult func file(_ dir:URL,_ name:String,_ bytes:Int64=3,hidden:Bool=false,keepOpen:Bool=false)->Int32 {
        let url=dir.appendingPathComponent(name)
        let fd=open(url.path,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0o600)
        expect(fd>=0 && ftruncate(fd,bytes)==0,"sparse fixture \(name)")
        if hidden { expect(fchflags(fd,UInt32(UF_HIDDEN))==0,"hidden fixture") }
        if !keepOpen { close(fd) }
        return fd
    }
    func list(_ folder:URL)->Arrivals.Listing {
        let fd=open(folder.path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW)
        expect(fd>=0,"open fixture folder")
        defer {close(fd)}
        return Inbox.listing(fd)!
    }
    func move(_ dir:URL,_ from:String,_ to:String) throws {
        try fm.moveItem(at:dir.appendingPathComponent(from),to:dir.appendingPathComponent(to))
    }
    let filter=try make("filters"),write=try make("writing"),batch=try make("batch")
    let hidden=try make("finished"),large=try make("large"),small=try make("small")
    let chosen=try make("chosen"),lost=try make("lost"),new=try make("again")
    file(filter,"before",25)
    file(hidden,"transfer.part")
    let initial=list(filter)
    expect(initial.count==1 && list(hidden).isEmpty,"existing file and incomplete download")
    var observers=[Inbox]()
    func watch(_ dir:URL)->Reports {
        let results=Reports()
        let inbox=Inbox(report:results.add)
        observers.append(inbox)
        inbox.start(dir)
        return results
    }
    let ignore=watch(filter),ready=watch(hidden),joined=watch(batch),growing=watch(write)
    let big=watch(large),little=watch(small),renamed=watch(lost),closed=watch(chosen)
    Thread.sleep(forTimeInterval:0.42)
    try move(filter,"before","after")
    file(filter,".invisible")
    file(filter,"OS-hidden",hidden:true)
    file(filter,"active.crdownload")
    file(filter,"draft~")
    let nested=filter.appendingPathComponent("nested")
    try fm.createDirectory(at:nested,withIntermediateDirectories:false)
    file(nested,"inner")
    let link=filter.appendingPathComponent("link")
    try fm.createSymbolicLink(at:link,withDestinationURL:nested.appendingPathComponent("inner"))
    expect(list(filter)==initial,"rename, hidden, nested, or link misclassified")
    try move(hidden,"transfer.part","finished.zip")
    file(large,"100MB",100_000_000)
    file(small,"almost",99_999_999)
    file(batch,"one"); file(batch,"two")
    file(chosen,"pending")
    try move(folder,"lost","unavailable")
    let fd=file(write,"moving",keepOpen:true)
    for i in 1...22 {
        Thread.sleep(forTimeInterval:0.2)
        expect(ftruncate(fd,Int64(1000*i))==0,"extend fixture")
        if i==7 {
            observers.last!.stop()
            file(chosen,"post-stop")
        }
        expect(growing.events.isEmpty,"reported while still writing")
    }
    close(fd)
    expect(ignore.events.isEmpty && closed.events.isEmpty,"initial, ignored or stopped arrival")
    expect(renamed.events==["unavailable"],"watched folder renamed")
    expect(ready.events==["parcel"] && joined.events==["large"],"completed temporary file or batch")
    expect(big.events==["large"] && little.events==["parcel"],"real sparse boundary")
    file(new,"prior")
    let reselected=watch(new)
    Thread.sleep(forTimeInterval:0.4)
    file(new,"fresh")
    let deadline=DispatchTime.now().uptimeNanoseconds+7_000_000_000
    while (growing.events.isEmpty || reselected.events.isEmpty) && DispatchTime.now().uptimeNanoseconds<deadline {
        Thread.sleep(forTimeInterval:0.08)
    }
    for observer in observers { observer.stop() }
    expect(growing.events==["parcel"] && reselected.events==["parcel"],"stable file or re-selection")
    expect(ignore.events.isEmpty && closed.events.isEmpty,"late arrival after stop")
    try fm.removeItem(at:link)
    print("PASS Inbox actual dispatch sources, synthetic folders only. Baseline and same-inode rename ignored, .part promoted, hidden flags, links and nested files skipped")
    print("PASS 22 writes over 4.4 s, sparse size boundary, combined arrivals, folder rename, close while pending and select again")
}

@main struct Signals {
    static func main() throws {
        let root=URL(fileURLWithPath:CommandLine.arguments[1],isDirectory:true)
        let scratch=URL(fileURLWithPath:"Review/过程",isDirectory:true).standardizedFileURL
        expect(root.lastPathComponent.hasPrefix("trio-signals.") &&
               root.resolvingSymlinksInPath().deletingLastPathComponent().path==scratch.path &&
               FileManager.default.fileExists(atPath:scratch.appendingPathComponent(".offscreen-run").path),"scratch directory")
        print("Fixture directory retained",root.path)
        keyboard()
        events()
        classification()
        try directoryTests(root)
        print("PASS isolated rule and directory checks")
    }
}
