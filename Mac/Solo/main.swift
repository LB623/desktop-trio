import AppKit

// This edition has its own defaults domain and no worker, desktop input,
// media, folder or serial controller. Only window visibility is observed.
@MainActor private final class Companion:NSObject,NSApplicationDelegate,NSMenuDelegate {
    private var desk:FriendDesk!
    private var status:NSStatusItem!
    private var hidden=Set<Notification.Name>()
    private var resting=false
    private let changes:[Notification.Name:Notification.Name]=[
        NSWorkspace.didWakeNotification:NSWorkspace.willSleepNotification,
        NSWorkspace.screensDidWakeNotification:NSWorkspace.screensDidSleepNotification,
        NSWorkspace.sessionDidBecomeActiveNotification:NSWorkspace.sessionDidResignActiveNotification
    ]

    func applicationDidFinishLaunching(_ note:Notification) {
        guard let root=Bundle.main.resourceURL,let list=try? FriendBook.load(root),
              list.count==1,let pet=list.first else {
            fputs("角色素材不完整，请重新安装。\n",stderr)
            NSApp.terminate(nil)
            return
        }
        desk=FriendDesk(root,solo:pet)
        status=NSStatusBar.system.statusItem(withLength:NSStatusItem.variableLength)
        status.button?.title=pet.name
        let menu=NSMenu()
        menu.delegate=self
        menu.autoenablesItems=false
        status.menu=menu
        let center=NSWorkspace.shared.notificationCenter
        for name in Array(changes.keys)+Array(changes.values)+[NSWorkspace.activeSpaceDidChangeNotification] {
            center.addObserver(self,selector:#selector(changed(_:)),name:name,object:nil)
        }
        update()
    }
    private func update() {
        desk.suspend(resting || !hidden.isEmpty || NSApp.currentSystemPresentationOptions.contains(.fullScreen))
    }
    @objc private func changed(_ note:Notification) {
        if let reason=changes[note.name] { hidden.remove(reason) }
        else if changes.values.contains(note.name) { hidden.insert(note.name) }
        update()
    }
    func applicationDidChangeScreenParameters(_ notification:Notification) { desk?.screenChanged() }
    func menuNeedsUpdate(_ menu:NSMenu) {
        menu.removeAllItems()
        if !desk.active.isEmpty {
            desk.menuNeedsUpdate(menu)
            menu.addItem(.separator())
        }
        menu.addItem(withTitle:resting ? "回来玩":"收工",action:#selector(toggle),keyEquivalent:"").target=self
        menu.addItem(withTitle:"退出",action:#selector(quit),keyEquivalent:"q").target=self
    }
    @objc private func toggle() { resting.toggle();update() }
    @objc private func quit() { NSApp.terminate(nil) }
    func applicationWillTerminate(_ note:Notification) {
        NSWorkspace.shared.notificationCenter.removeObserver(self)
        desk?.suspend(true)
    }
}

@main private struct Solo {
    @MainActor static func main() {
        let app=NSApplication.shared
        let companion=Companion()
        app.setActivationPolicy(.accessory)
        app.delegate=companion
        withExtendedLifetime(companion) { app.run() }
    }
}
