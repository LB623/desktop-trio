import AppKit
import IOKit.ps

// The offscreen test targets do not link this adapter. The menu is the only
// route to granting a folder, and the detector gets no file URLs or names.
@MainActor
final class MacInputs {
    var sample:(Double,Reading)->Void = { _,_ in }
    var cargo:(Freight)->Void = { _ in }
    var breakChanged:(WorkBreak.Cause,Bool)->Void = { _,_ in }
    var folderChanged:()->Void = {}
    private var timer:Timer?
    private var watcher:Inbox?
    private var generation=0
    private var bookmarkKey="Events.folder"
    private var defaults:UserDefaults { .standard }
    private(set) var folder:URL?
    private(set) var inaccessible=false
    private var sleeping=false
    private var previousFull=false
    private var cached=Reading()
    private var nextStatus=0.0,nextScreen=0.0
    private var revision=0
    private var reading=false
    private var rebase=true
    var typingEnabled:Bool {
        get { !defaults.bool(forKey:"Events.noTyping") }
        set {
            defaults.set(!newValue,forKey:"Events.noTyping")
            rebase=true
            if timer != nil { schedule() }
        }
    }
    var powerEnabled:Bool {
        get { !defaults.bool(forKey:"Events.noPlug") }
        set {
            defaults.set(!newValue,forKey:"Events.noPlug")
            cached.supply=nil;cached.percent=nil;cached.charging=nil;cached.full=nil
            invalidateStatus()
        }
    }
    var mediaEnabled:Bool {
        get { !defaults.bool(forKey:"Events.noMedia") }
        set { defaults.set(!newValue,forKey:"Events.noMedia");cached.media=nil;invalidateStatus() }
    }
    var heatEnabled:Bool {
        get { !defaults.bool(forKey:"Events.noHeat") }
        set { defaults.set(!newValue,forKey:"Events.noHeat");cached.heat=nil;invalidateStatus() }
    }

    private func invalidateStatus() {
        revision+=1
        nextStatus=0
    }

    func start() {
        let center=NSWorkspace.shared.notificationCenter
        for name in [NSWorkspace.willSleepNotification, NSWorkspace.didWakeNotification,
                     NSWorkspace.screensDidSleepNotification,NSWorkspace.screensDidWakeNotification,
                     NSWorkspace.sessionDidResignActiveNotification,NSWorkspace.sessionDidBecomeActiveNotification,
                     NSWorkspace.activeSpaceDidChangeNotification,NSWorkspace.didActivateApplicationNotification] {
            center.addObserver(self,selector:#selector(workspace(_:)),name:name,object:nil)
        }
        if let data=defaults.data(forKey:bookmarkKey) {
            var stale=false
            do {
                let picked=try URL(resolvingBookmarkData:data,options:[.withoutUI,.withoutMounting],
                                   relativeTo:nil,bookmarkDataIsStale:&stale)
                folder=picked
                if stale { save(picked) }
            } catch { inaccessible=true }
        }
        watch()
        schedule()
        poll()
    }

    private func schedule() {
        timer?.invalidate()
        let interval=sleeping || !typingEnabled ? 0.25 : 1.0/16
        let clock=Timer(timeInterval:interval,target:self,selector:#selector(poll),userInfo:nil,repeats:true)
        clock.tolerance=interval/10
        RunLoop.main.add(clock,forMode:.common)
        timer=clock
    }

    func suspend(_ value:Bool) {
        sleeping=value
        cached=Reading()
        rebase=true
        invalidateStatus()
        if timer != nil { schedule() }
        watch()
    }

    func stop() {
        timer?.invalidate()
        timer=nil
        invalidateStatus()
        NSWorkspace.shared.notificationCenter.removeObserver(self)
        generation+=1
        watcher?.stop()
        watcher=nil
    }

    @objc private func workspace(_ note:Notification) {
        switch note.name {
        case NSWorkspace.willSleepNotification: breakChanged(.sleep,true)
        case NSWorkspace.didWakeNotification: breakChanged(.sleep,false)
        case NSWorkspace.screensDidSleepNotification: breakChanged(.display,true)
        case NSWorkspace.screensDidWakeNotification: breakChanged(.display,false)
        case NSWorkspace.sessionDidResignActiveNotification: breakChanged(.session,true)
        case NSWorkspace.sessionDidBecomeActiveNotification: breakChanged(.session,false)
        case NSWorkspace.didActivateApplicationNotification:
            // Break the viewing streak instantly, but keep the one-second
            // cadence even while switching quickly between applications.
            if !sleeping && mediaEnabled { cached.media=nil;revision+=1 }
        default: checkFullScreen()
        }
    }

    private func checkFullScreen() {
        let full=NSApp.currentSystemPresentationOptions.contains(.fullScreen)
        if full != previousFull { previousFull=full; breakChanged(.fullScreen,full) }
    }

    @objc private func poll() {
        let now=ProcessInfo.processInfo.systemUptime
        if now>=nextScreen { nextScreen=now+0.25;checkFullScreen() }
        guard !sleeping else { return }
        if now>=nextStatus && !reading {
            nextStatus=now+1
            refresh()
        }
        var fresh=cached
        // A nil sample severs the count history even after a short pause.
        if !rebase && typingEnabled {
            func total(_ type:CGEventType)->UInt32 {
                CGEventSource.counterForEventType(.combinedSessionState,eventType:type)
            }
            fresh.keys=total(.keyDown)
            fresh.activity=total(.leftMouseDown) &+ total(.rightMouseDown)
                &+ total(.otherMouseDown) &+ total(.scrollWheel)
        }
        rebase=false
        sample(now,fresh)
    }

    // Keep IOKit and HAL queries off the display thread. Only one read can
    // be in flight. A pause or menu change invalidates its eventual reply.
    private func refresh() {
        let power=powerEnabled,heat=heatEnabled,media=mediaEnabled
        guard power || heat || media else { return }
        let token=revision
        let candidates=media ? MediaState.candidates() : []
        reading=true
        DispatchQueue.global(qos:.utility).async { [weak self] in
            var result=Reading()
            if power { Self.readPower(&result) }
            if heat { result.heat=ProcessInfo.processInfo.thermalState.rawValue }
            if media { result.media=MediaState.output(candidates) }
            DispatchQueue.main.async { [weak self,result] in
                guard let self else { return }
                self.reading=false
                guard token==self.revision && !self.sleeping else { return }
                self.cached=result
            }
        }
    }

    nonisolated private static func readPower(_ result:inout Reading) {
        guard let info=IOPSCopyPowerSourcesInfo()?.takeRetainedValue(),
              let current=IOPSGetProvidingPowerSourceType(info)?.takeUnretainedValue() else { return }
        switch current as String {
        case kIOPSBatteryPowerValue:result.supply = .battery
        case kIOPSACPowerValue:result.supply = .external
        default:return
        }
        guard let sources=IOPSCopyPowerSourcesList(info)?.takeRetainedValue() as? [CFTypeRef] else { return }
        for source in sources {
            guard let battery=IOPSGetPowerSourceDescription(info,source)?.takeUnretainedValue() as? [String:Any],
                  battery[kIOPSTypeKey] as? String == kIOPSInternalBatteryType else { continue }
            if let n=battery[kIOPSCurrentCapacityKey] as? Int,
               let capacity=battery[kIOPSMaxCapacityKey] as? Int, capacity>0, n>=0 {
                result.percent=Int(min(100,100*Double(n)/Double(capacity)).rounded())
            }
            result.charging=battery[kIOPSIsChargingKey] as? Bool
            result.full=battery[kIOPSIsChargedKey] as? Bool
            return
        }
    }

    func choose() {
        let panel=NSOpenPanel()
        panel.title="选择来货文件夹"
        panel.message="只查看这一层新文件的大小和状态，不读正文，不移动文件。可随时关闭。"
        panel.prompt="选择"
        panel.canChooseFiles=false
        panel.canChooseDirectories=true
        panel.canCreateDirectories=false
        panel.allowsMultipleSelection=false
        panel.begin { [weak self] answer in
            guard answer == .OK, let self,let url=panel.url else { return }
            self.save(url)
            self.folder=url
            self.inaccessible=false
            self.watch()
        }
    }

    private func save(_ url:URL) {
        let data=try? url.bookmarkData(options:.minimalBookmark,includingResourceValuesForKeys:nil,relativeTo:nil)
        defaults.set(data,forKey:bookmarkKey)
    }

    func forget() {
        folder=nil
        inaccessible=false
        defaults.removeObject(forKey:bookmarkKey)
        watch()
    }

    private func watch() {
        generation+=1
        watcher?.stop()
        watcher=nil
        folderChanged()
        guard !sleeping,let folder else { return }
        let token=generation
        let inbox=Inbox { [weak self] batch in
            DispatchQueue.main.async { [weak self] in
                guard let self,token==self.generation else { return }
                if let batch { self.cargo(batch) }
                else {
                    self.inaccessible=true
                    self.folder=nil
                    self.defaults.removeObject(forKey:self.bookmarkKey)
                    self.watch()
                }
            }
        }
        watcher=inbox
        inbox.start(folder)
    }
}
