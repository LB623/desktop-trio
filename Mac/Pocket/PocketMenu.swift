import AppKit

// Only the names are enumerated. A port is opened after an explicit choice
// and never remembered across launches. The serial queue owns all I/O.
@MainActor final class PocketMenu:NSObject,NSMenuDelegate {
    let item=NSMenuItem(title:"口袋工地 · ESP32",action:nil,keyEquivalent:"")
    private let menu=NSMenu()
    private let status=NSMenuItem()
    private var port:PocketPort?
    var light:Pocket.LightInput? { port?.light }
    var onDisconnect:()->Void = {}
    private var state:PocketPort.State?
    private var clock:Timer?
    private var activity:NSObjectProtocol?
    private let snapshot:()->Pocket.Show
    private let press:()->Void

    init(snapshot:@escaping ()->Pocket.Show,press:@escaping ()->Void) {
        self.snapshot=snapshot
        self.press=press
        super.init()
        status.isEnabled=false
        menu.autoenablesItems=false
        menu.delegate=self
        item.submenu=menu
        menu.addItem(status)
        update(nil)
    }
    private func update(_ next:PocketPort.State?) {
        if state == .connected && next != .connected { onDisconnect() }
        state=next
        if next != .connected { keepTime(false) }
        status.title=next?.title ?? "选你的 ESP32 串口连接"
        item.title=next.map { "口袋工地 · "+$0.title } ?? "口袋工地 · ESP32"
    }
    func menuNeedsUpdate(_ menu:NSMenu) {
        menu.removeAllItems()
        menu.addItem(status)
        menu.addItem(.separator())
        var paths=PocketPort.ports()
        if let path=port?.path,!paths.contains(path) { paths.insert(path,at:0) }
        if paths.isEmpty {
            let help=menu.addItem(withTitle:"没找到串口，请检查数据线与 USB 配件许可",action:nil,keyEquivalent:"")
            help.isEnabled=false
        }
        for path in paths {
            let entry=menu.addItem(withTitle:path,action:#selector(connect(_:)),keyEquivalent:"")
            entry.representedObject=path
            entry.state=path==port?.path ? .on:.off
            entry.target=self
        }
        if port != nil {
            menu.addItem(.separator())
            if state == .waiting || state == .missing || state == .busy || state == .denied {
                menu.addItem(withTitle:"重新连接这个串口",action:#selector(retry),keyEquivalent:"").target=self
            }
            let live=snapshot()
            let title:String
            if live.hidden { title="桌面已收工，开工时继续同步" }
            else if live.actors.allSatisfy({ $0.role == .bunny || $0.role == .seal }) {
                title="外接键点播醒着的小动物，轮流表演"
            } else if live.scene == .solo,let light {
                title=light.canSense ? "外接键轮流点播，萤火点亮时可用手罩住灯":"外接键轮流点播，萤火点亮后会自己飞回"
            } else if live.scene == .solo { title="外接键点播工友的拿手戏" }
            else { title="外接键点播，蛋弹起时再按可换人" }
            let help=menu.addItem(withTitle:title,action:nil,keyEquivalent:"")
            help.isEnabled=false
            menu.addItem(withTitle:"断开小屏",action:#selector(disconnect),keyEquivalent:"").target=self
        }
    }
    @objc private func connect(_ sender:NSMenuItem) {
        guard let path=sender.representedObject as? String,path != port?.path else { return }
        start(path)
    }
    @objc private func retry() {
        if let path=port?.path { start(path) }
    }
    private func start(_ path:String) {
        disconnect()
        let link=PocketPort(path:path,change:{ [weak self] status in
            guard let self,self.port?.path==path else { return }
            self.update(status)
        },tap:{ [weak self] in
            guard let self,self.port?.path==path else { return }
            self.press()
        })
        port=link
        update(.waiting)
        refresh()
        link.start()
        let timer=Timer(timeInterval:0.04,target:self,selector:#selector(refresh),userInfo:nil,repeats:true)
        timer.tolerance=0.003
        RunLoop.main.add(timer,forMode:.common)
        clock=timer
    }
    @objc func refresh() {
        guard let port else { return }
        let show=snapshot()
        keepTime(state == .connected && !show.hidden)
        port.submit(show)
    }
    private func keepTime(_ on:Bool) {
        if on && activity==nil {
            activity=ProcessInfo.processInfo.beginActivity(options:.userInitiatedAllowingIdleSystemSleep,
                                                          reason:"让 ESP32 小屏跟随桌面动作")
        } else if !on,let activity {
            ProcessInfo.processInfo.endActivity(activity)
            self.activity=nil
        }
    }
    @objc func disconnect() {
        clock?.invalidate()
        clock=nil
        port?.stop()
        port=nil
        update(nil)
    }
}
