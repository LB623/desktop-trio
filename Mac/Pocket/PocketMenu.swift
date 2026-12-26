import AppKit

// Only the names are enumerated. A port is opened after an explicit choice
// and never remembered across launches. The serial queue owns all I/O.
@MainActor final class PocketMenu:NSObject,NSMenuDelegate {
    let item=NSMenuItem(title:"口袋工地 · ESP32",action:nil,keyEquivalent:"")
    private let menu=NSMenu()
    private let status=NSMenuItem()
    private var port:PocketPort?
    private var state:PocketPort.State?
    private var clock:Timer?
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
        state=next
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
            let help=menu.addItem(withTitle:"按板上外接键点播，蛋弹起时再按可换人",action:nil,keyEquivalent:"")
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
        port.submit(snapshot())
    }
    @objc func disconnect() {
        clock?.invalidate()
        clock=nil
        port?.stop()
        port=nil
        update(nil)
    }
}
