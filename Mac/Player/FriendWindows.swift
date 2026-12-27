import AppKit
import SpriteKit

private final class FriendPanel:NSPanel {
    override var canBecomeKey:Bool { false }
    override var canBecomeMain:Bool { false }
}

// The window and input surface exist only for a visitor who has been invited.
// The panel has the same pixel grid and origin as the offscreen stage.
@MainActor private final class FriendView:NSView {
    let scene:FriendStage
    let phase:Int
    let portrait:NSImage
    private var panel:FriendPanel?
    private var timer:Timer?
    private var placement:Placement
    private var origin=CGPoint.zero
    private var missed:TimeInterval?
    private var anchor:String { "Friends.anchor."+scene.book.id }
    private var area:CGRect? { NSScreen.screens.first.map { Placement.playArea($0.visibleFrame) } }
    var occupied:CGRect? { scene.active ? panel?.frame:nil }

    init(_ book:FriendBook,phase:Int) {
        self.phase=phase
        let prefs=UserDefaults.standard
        placement=Placement(saved:prefs.array(forKey:"Friends.anchor."+book.id) as? [Double])
        scene=FriendStage(book,left:phase%2 != 0)
        scene.ambient = !NSWorkspace.shared.accessibilityDisplayShouldReduceMotion
        scene.slow=prefs.bool(forKey:"Friends.slow."+book.id)
        scene.pointerEnabled = !prefs.bool(forKey:"Friends.pass."+book.id)
        let cg=book.frames.tile(book.clips[.idle]![0][0]).texture.cgImage()
        let factor=24/CGFloat(max(cg.width,cg.height))
        portrait=NSImage(cgImage:cg,size:NSSize(width:CGFloat(cg.width)*factor,height:CGFloat(cg.height)*factor))
        super.init(frame:CGRect(x:0,y:0,width:80,height:102))
    }
    required init?(coder:NSCoder) { fatalError() }
    override var needsPanelToBecomeKey:Bool { false }
    override var mouseDownCanMoveWindow:Bool { false }
    override func acceptsFirstMouse(for event:NSEvent?)->Bool { true }

    func enter(avoiding taken:[CGRect]) {
        guard !scene.active,let area else { return }
        if placement.saved==nil { placement=Placement.newcomer(in:area,occupied:taken) }
        let p=FriendPanel(contentRect:bounds,styleMask:[.borderless,.nonactivatingPanel],
                          backing:.buffered,defer:false)
        p.backgroundColor = .clear
        p.isOpaque=false
        p.hasShadow=false
        p.hidesOnDeactivate=false
        p.ignoresMouseEvents=true
        p.level = .floating
        p.collectionBehavior=[.canJoinAllSpaces,.stationary,.ignoresCycle,.fullScreenNone]
        p.isMovable=false
        p.becomesKeyOnlyIfNeeded=true
        let stage=SKView(frame:bounds)
        stage.allowsTransparency=true
        stage.disableDepthStencilBuffer=true
        stage.preferredFramesPerSecond=60
        let container=NSView(frame:bounds)
        container.addSubview(stage)
        container.addSubview(self)
        p.contentView=container
        panel=p
        p.setFrameOrigin(placement.visitorOrigin(in:area,left:scene.facingLeft,avoiding:taken))
        scene.enter(phase:phase)
        stage.presentScene(scene)
        stage.isPaused=scene.playbackPaused
        p.orderFrontRegardless()
        track()
    }
    func leave() {
        guard scene.active else { return }
        timer?.invalidate()
        timer=nil
        if placement.pressed { placement=Placement(saved:placement.saved) }
        scene.leave()
        scene.view?.isPaused=true
        scene.view?.presentScene(nil)
        panel?.ignoresMouseEvents=true
        panel?.orderOut(nil)
        removeFromSuperview()
        panel?.contentView=nil
        panel=nil
    }
    func reposition(avoiding taken:[CGRect]?=nil) {
        guard scene.active,let area else { return }
        finish(cancel:true)
        if let taken {
            placement=Placement.newcomer(in:area,occupied:taken)
            UserDefaults.standard.set(placement.saved,forKey:anchor)
        }
        panel?.setFrameOrigin(placement.restore(in:area,wide:false,left:scene.facingLeft))
        track()
    }
    func makeRoom(for taken:[CGRect]) {
        guard scene.active,!placement.pressed,let area,let panel else { return }
        let spot=placement.visitorOrigin(in:area,left:scene.facingLeft,avoiding:taken)
        if spot != panel.frame.origin { panel.setFrameOrigin(spot);track() }
    }

    private func local(_ point:CGPoint)->CGPoint { CGPoint(x:point.x,y:102-point.y) }
    @objc func track() {
        guard scene.active,let panel else { return }
        if !scene.pointerEnabled || scene.playbackPaused {
            panel.ignoresMouseEvents=true
            timer?.invalidate()
            timer=nil
            return
        }
        let pos=panel.mouseLocationOutsideOfEventStream
        let interval:TimeInterval=bounds.insetBy(dx:-48,dy:-48).contains(pos) ? 1/120:1/30
        if timer?.timeInterval != interval {
            timer?.invalidate()
            let poll=Timer(timeInterval:interval,target:self,selector:#selector(track),userInfo:nil,repeats:true)
            RunLoop.main.add(poll,forMode:.common)
            timer=poll
        }
        if placement.pressed {
            if NSEvent.pressedMouseButtons & 1 != 0 { missed=nil }
            else if let t=missed {
                if ProcessInfo.processInfo.systemUptime-t>0.1 { finish(cancel:true) }
            } else { missed=ProcessInfo.processInfo.systemUptime }
            return
        }
        let point=local(pos)
        scene.approach(point)
        let pass = !scene.hit(point)
        if panel.ignoresMouseEvents != pass { panel.ignoresMouseEvents=pass }
    }
    override func mouseDown(with event:NSEvent) {
        guard let panel,scene.press(local(event.locationInWindow)) else { track();return }
        missed=nil
        origin=panel.frame.origin
        placement.press(at:panel.convertPoint(toScreen:event.locationInWindow),origin:panel.frame.origin)
        panel.ignoresMouseEvents=false
    }
    private func move(_ event:NSEvent) {
        guard let panel,let area,placement.pressed,
              let dest=placement.move(to:panel.convertPoint(toScreen:event.locationInWindow),
                                     in:area,wide:false,left:scene.facingLeft) else { return }
        scene.drag()
        panel.setFrameOrigin(dest)
    }
    override func mouseDragged(with event:NSEvent) { move(event) }
    override func mouseUp(with event:NSEvent) {
        move(event)
        finish(double:event.clickCount==2)
    }
    override func cancelOperation(_ sender:Any?) { finish(cancel:true) }
    func finish(cancel:Bool=false,double:Bool=false) {
        guard placement.pressed,let panel else { return }
        scene.release(cancel:cancel,double:double)
        if cancel || area==nil {
            placement=Placement(saved:placement.saved)
            if let area { panel.setFrameOrigin(Placement.fit(origin,in:area,wide:false,left:scene.facingLeft)) }
        } else if let area {
            let moved=placement.moving
            placement.finish(at:panel.frame.origin,in:area)
            if moved { UserDefaults.standard.set(placement.saved,forKey:anchor) }
        }
        track()
    }
}

@MainActor final class FriendDesk:NSObject,NSMenuDelegate {
    let item=NSMenuItem(title:"窗边朋友",action:nil,keyEquivalent:"")
    private let menu=NSMenu()
    private let root:URL
    private var visitors=[FriendView]()
    private var roster:FriendRoster
    private let individual:Bool
    private let prefs=UserDefaults.standard
    private var suspended=true
    var only:Bool { roster.only }
    var active:[FriendStage] { visitors.map(\.scene).filter(\.active) }
    var occupied:[CGRect] { visitors.compactMap(\.occupied) }
    var neighbors:()->[CGRect] = { [] }
    var workersChanged:()->Void = {}
    private enum Action {
        case join,only,trick,nap,slow,pause,through,place,all,workers,dismiss
    }

    init(_ root:URL,solo:FriendBook?=nil) {
        self.root=root
        individual=solo != nil
        let defaults=UserDefaults.standard
        roster=FriendRoster(ids:(try? FriendBook.names(root)) ?? [],saved:defaults.stringArray(forKey:"Friends.invited") ?? [],
                            only:defaults.bool(forKey:"Friends.only"))
        super.init()
        menu.delegate=self
        menu.autoenablesItems=false
        menu.addItem(withTitle:"邀请小动物",action:nil,keyEquivalent:"").isEnabled=false
        item.submenu=menu
        item.isHidden=roster.ids.isEmpty
        if let solo {
            roster.focus(solo.id)
            visitors=[FriendView(solo,phase:0)]
        } else if !roster.selected.isEmpty { prepare() }
    }
    // Most launches restore only the workers. Leave both pose banks unmapped
    // until a saved visitor returns or the submenu is actually opened.
    private func prepare() {
        guard visitors.isEmpty else { return }
        guard let books=try? FriendBook.load(root),books.map(\.id)==roster.ids else {
            roster.dismiss()
            return
        }
        visitors=books.enumerated().map { FriendView($0.element,phase:79*$0.offset) }
    }
    private func apply() {
        for pet in visitors where suspended || !roster.selected.contains(pet.scene.book.id) { pet.leave() }
        if !suspended {
            for pet in visitors where roster.selected.contains(pet.scene.book.id) && !pet.scene.active {
                pet.enter(avoiding:neighbors()+occupied)
            }
        }
    }
    func suspend(_ stop:Bool) { suspended=stop;apply() }
    func makeRoom() {
        var taken=neighbors()
        for pet in visitors where pet.scene.active {
            pet.makeRoom(for:taken)
            if let frame=pet.occupied { taken.append(frame) }
        }
    }
    func screenChanged() {
        for pet in visitors { pet.finish(cancel:true) }
        makeRoom()
    }
    func nap(_ sleeping:Bool) {
        for pet in visitors where pet.scene.active {
            pet.finish(cancel:true)
            pet.scene.nap(sleeping)
            pet.track()
        }
    }
    func refresh() {
        item.isEnabled = !suspended
        item.title=roster.selected.isEmpty ? "窗边朋友":"窗边朋友 · \(roster.selected.count) 只"
    }
    func menuNeedsUpdate(_ menu:NSMenu) {
        prepare()
        menu.removeAllItems()
        guard !visitors.isEmpty else {
            menu.addItem(withTitle:"角色素材不完整，请重新安装",action:nil,keyEquivalent:"").isEnabled=false
            return
        }
        func add(_ target:NSMenu,_ title:String,_ action:Action,_ pet:FriendView?=nil,_ tick:Bool=false) {
            let button=target.addItem(withTitle:title,action:#selector(command(_:)),keyEquivalent:"")
            button.target=self
            button.state=tick ? .on:.off
            button.representedObject=(action,pet)
        }
        for pet in visitors {
            let s=pet.scene,b=s.book
            let detail:NSMenu
            if individual {
                detail=menu
            } else {
                let row=menu.addItem(withTitle:b.name+" · "+b.species,action:nil,keyEquivalent:"")
                row.image=pet.portrait
                row.state=s.active ? .on:.off
                detail=NSMenu()
                detail.autoenablesItems=false
                row.submenu=detail
                add(detail,s.active ? "让"+b.name+"回家":"叫"+b.name+"来",.join,pet)
                add(detail,"只看"+b.name,.only,pet)
                if !s.active { continue }
                detail.addItem(.separator())
            }
            add(detail,"双击 · "+b.trick,.trick,pet)
            detail.items.last?.isEnabled = !s.playbackPaused && !s.sleeping && !s.dragging
            add(detail,s.sleeping ? "叫醒"+b.name:"打个盹",.nap,pet)
            add(detail,s.playbackPaused ? "继续动":"暂停",.pause,pet)
            add(detail,"半速",.slow,pet,s.slow)
            add(detail,"鼠标穿透",.through,pet,!s.pointerEnabled)
            add(detail,"找个空位",.place,pet)
        }
        if individual { return }
        menu.addItem(.separator())
        add(menu,"都来玩",.all)
        add(menu,only ? "叫工友回来":"只看小动物",.workers)
        if !roster.selected.isEmpty { add(menu,"送小动物回家",.dismiss) }
    }
    @objc private func command(_ button:NSMenuItem) {
        guard !suspended,let (action,pet)=button.representedObject as? (Action,FriendView?) else { return }
        let old=roster
        switch action {
        case .all: roster.showAll()
        case .workers: roster.toggleWorkers()
        case .dismiss: roster.dismiss()
        default:
            guard let pet else { return }
            let s=pet.scene,id=s.book.id
            switch action {
            case .join: roster.toggle(id)
            case .only: roster.focus(id)
            case .nap: pet.finish(cancel:true);s.nap(!s.sleeping);pet.track()
            case .trick: s.play(.trick)
            case .pause: pet.finish(cancel:true);s.pause(!s.playbackPaused);pet.track()
            case .through:
                pet.finish(cancel:true)
                s.pointerEnabled.toggle()
                prefs.set(!s.pointerEnabled,forKey:"Friends.pass."+id)
                pet.track()
            case .slow: s.slow.toggle();prefs.set(s.slow,forKey:"Friends.slow."+id)
            case .place: pet.reposition(avoiding:neighbors()+visitors.filter { $0 !== pet }.compactMap(\.occupied))
            default: return
            }
        }
        if old != roster {
            prefs.set(roster.saved,forKey:"Friends.invited")
            prefs.set(only,forKey:"Friends.only")
            apply()
            workersChanged()
        }
    }
}
