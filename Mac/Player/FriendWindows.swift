import AppKit
import UniformTypeIdentifiers
import SpriteKit

@MainActor extension NSView {
    func beginFrames(_ action:Selector,fps:Int)->()->Void {
        if #available(macOS 14.0,*) {
            let link=displayLink(target:self,selector:action)
            let rate=Float(fps)
            link.preferredFrameRateRange=CAFrameRateRange(minimum:rate,maximum:rate,preferred:rate)
            link.add(to:.main,forMode:.common)
            return { link.invalidate() }
        }
        let tick=Timer(timeInterval:1.0/Double(fps),target:self,selector:action,userInfo:nil,repeats:true)
        RunLoop.main.add(tick,forMode:.common)
        return { tick.invalidate() }
    }
}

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
    var trying=false
    func saveSettings() {
        if trying { return }
        let prefs=UserDefaults.standard,id=scene.book.id
        prefs.set(!scene.pointerEnabled,forKey:"Friends.pass."+id)
        prefs.set(scene.slow,forKey:"Friends.slow."+id)
        if let saved=placement.saved { prefs.set(saved,forKey:anchor) }
    }
    private let shadows:FriendShadows?
    private var surface:NSView?
    private var plane:FriendPlane?
    private var stopTicks:(()->Void)?
    private var panel:FriendPanel?
    private var timer:Timer?
    private var placement:Placement
    private var origin=CGPoint.zero
    private var missed:TimeInterval?
    private var anchor:String { "Friends.anchor."+scene.book.id }
    private var area:CGRect? { NSScreen.screens.first.map { Placement.playArea($0.visibleFrame) } }
    var occupied:CGRect? { scene.active ? panel?.frame:nil }

    init(_ book:FriendBook,phase:Int,shadows:FriendShadows?) {
        self.shadows=shadows
        self.phase=phase
        let prefs=UserDefaults.standard
        placement=Placement(saved:prefs.array(forKey:"Friends.anchor."+book.id) as? [Double])
        scene=FriendStage(book,left:prefs.object(forKey:"Friends.left."+book.id) as? Bool ?? (phase%2 != 0))
        scene.ambient = !NSWorkspace.shared.accessibilityDisplayShouldReduceMotion
        scene.slow=prefs.bool(forKey:"Friends.slow."+book.id)
        scene.pointerEnabled = !prefs.bool(forKey:"Friends.pass."+book.id)
        let cg=book.menuImage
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
        let container=NSView(frame:bounds)
        container.addSubview(self)
        p.contentView=container
        panel=p
        p.setFrameOrigin(placement.visitorOrigin(in:area,left:scene.facingLeft,avoiding:taken))
        scene.chooseCanvas(shadows,scale:p.backingScaleFactor)
        scene.enter(phase:phase)
        installSurface()
        p.orderFrontRegardless()
        track()
    }
    // Only the projection changes on a move between screens. Keep the
    // panel, gesture owner, pending action and the current pose intact.
    override func viewDidChangeBackingProperties() {
        super.viewDidChangeBackingProperties()
        guard scene.active,let panel,let surface else { return }
        let useImage=scene.chooseCanvas(shadows,scale:panel.backingScaleFactor)
        if useImage != (plane != nil) { installSurface() }
        else if !(surface is SKView) { refresh() }
    }
    private func detachSurface() {
        stopTicks?()
        stopTicks=nil
        if let sk=surface as? SKView {
            sk.isPaused=true
            sk.presentScene(nil)
        }
        surface?.removeFromSuperview()
        surface=nil
        plane=nil
    }
    private func installSurface() {
        guard let parent=superview,scene.active else { return }
        detachSurface()
        if scene.canvas != nil {
            let output=FriendPlane()
            if output.present(scene.canvas) {
                let view=NSView(frame:bounds)
                view.layer=output.layer
                view.wantsLayer=true
                parent.addSubview(view,positioned:.below,relativeTo:self)
                plane=output
                surface=view
                refresh()
                return
            }
            scene.chooseCanvas(nil,scale:1)
        }
        let stage=SKView(frame:bounds)
        stage.allowsTransparency=true
        stage.disableDepthStencilBuffer=true
        stage.preferredFramesPerSecond=60
        parent.addSubview(stage,positioned:.below,relativeTo:self)
        surface=stage
        stage.presentScene(scene)
        stage.isPaused=scene.playbackPaused
    }
    @objc private func advance(_ sender:Any) {
        guard scene.active,plane != nil,!scene.playbackPaused else { return }
        scene.update(CACurrentMediaTime())
        refresh()
    }
    func refresh() {
        guard let plane,scene.active else { return }
        guard plane.present(scene.canvas) else {
            scene.chooseCanvas(nil,scale:1)
            installSurface()
            return
        }
        if scene.playbackPaused {
            stopTicks?()
            stopTicks=nil
        } else if stopTicks==nil {
            stopTicks=beginFrames(#selector(advance(_:)),fps:60)
        }
    }
    func leave() {
        guard scene.active else { return }
        timer?.invalidate()
        timer=nil
        if placement.pressed { placement=Placement(saved:placement.saved) }
        scene.leave()
        detachSurface()
        panel?.ignoresMouseEvents=true
        panel?.orderOut(nil)
        removeFromSuperview()
        panel?.contentView=nil
        panel=nil
    }
    func sit(at spot:CGPoint,in area:CGRect) {
        placement=Placement(saved:[(spot.x-area.minX)/max(1,area.width-80),
                                   (spot.y-area.minY)/max(1,area.height-102)])
        saveSettings()
        panel?.setFrameOrigin(spot)
        track()
    }
    func reposition(avoiding taken:[CGRect]?=nil) {
        guard scene.active,let area else { return }
        finish(cancel:true)
        if let taken {
            placement=Placement.newcomer(in:area,occupied:taken)
            saveSettings()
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
        defer { refresh() }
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
        refresh()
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
            if moved { saveSettings() }
        }
        track()
    }
}

@MainActor final class FriendDesk:NSObject,NSMenuDelegate {
    let item=NSMenuItem(title:"窗边朋友",action:nil,keyEquivalent:"")
    private let menu=NSMenu()
    private let root:URL
    private let shadows:FriendShadows?
    private var visitors=[FriendView]()
    private var personal:Personal?
    private var trial:(previous:Personal?,roster:FriendRoster)?
    private var installedIDs:[String] { visitors.map { $0.scene.book.id } }
    private var roster:FriendRoster
    private let individual:Bool
    private let prefs=UserDefaults.standard
    private var suspended=true
    private var giftPanel:FriendPanel?
    private var giftScene:GiftStage?
    private var giftTimer:Timer?
    private var previous=0.0,credit=0.0
    private var nextVisit=0.0
    private lazy var gifts=Keepsakes(data:prefs.data(forKey:"Friends.receipts")) { data in
        UserDefaults.standard.set(data,forKey:"Friends.receipts")
    }
    private var automatic:Bool { !prefs.bool(forKey:"Friends.quiet") }
    private var seats:[GiftSeat] {
        visitors.compactMap { pet in
            pet.occupied.map { GiftSeat(stage:pet.scene,origin:$0.origin) }
        }
    }
    var only:Bool { roster.only }
    var active:[FriendStage] { visitors.map(\.scene).filter(\.active) }
    var occupied:[CGRect] { visitors.compactMap(\.occupied) }
    var neighbors:()->[CGRect] = { [] }
    var workersChanged:()->Void = {}
    private enum Action {
        case design,load,adopt,undo,export,world(String),join,only,trick,nap,slow,pause,through,place,all,workers,dismiss,sit,preview,automatic
    }

    init(_ root:URL,solo:FriendBook?=nil) {
        self.root=root
        shadows=FriendShadows(resources:root)
        individual=solo != nil
        let defaults=UserDefaults.standard
        var ids=(try? FriendBook.names(root)) ?? []
        if solo==nil {
            personal=try? Personal.load(Personal.slot,root:root)
            if let personal { ids.append(personal.book.id) }
        }
        roster=FriendRoster(ids:ids,saved:defaults.stringArray(forKey:"Friends.invited") ?? [],
                            only:defaults.bool(forKey:"Friends.only"))
        super.init()
        menu.delegate=self
        menu.autoenablesItems=false
        menu.addItem(withTitle:"邀请小动物",action:nil,keyEquivalent:"").isEnabled=false
        item.submenu=menu
        item.isHidden=roster.ids.isEmpty
        if let solo {
            roster.focus(solo.id)
            visitors=[FriendView(solo,phase:0,shadows:shadows)]
        } else if !roster.selected.isEmpty { prepare() }
    }
    // Most launches restore only the workers. Leave both pose banks unmapped
    // until a saved visitor returns or the submenu is actually opened.
    private func prepare() {
        guard visitors.isEmpty else { return }
        guard var books=try? FriendBook.load(root) else { roster.dismiss();return }
        if let personal { books.append(personal.book) }
        guard books.map(\.id)==roster.ids else {
            roster.dismiss()
            return
        }
        visitors=books.enumerated().map { FriendView($0.element,phase:79*$0.offset,shadows:shadows) }
    }
    private func apply() {
        for pet in visitors where suspended || !roster.selected.contains(pet.scene.book.id) { pet.leave() }
        if !suspended {
            for pet in visitors where roster.selected.contains(pet.scene.book.id) && !pet.scene.active {
                pet.enter(avoiding:neighbors()+occupied)
            }
        }
        if !individual {
            gifts.present(seats,day:Keepsakes.day())
            refreshGifts()
        }
    }
    private func refreshGifts() {
        giftTimer?.invalidate()
        giftTimer=nil
        let now=ProcessInfo.processInfo.systemUptime
        if !gifts.playing {
            hideGift()
            guard automatic,active.filter({ $0.book.gift != nil }).count>=2,
                  !NSWorkspace.shared.accessibilityDisplayShouldReduceMotion else { return }
            nextVisit=now+6
        }
        previous=now
        credit=0
        let timer=Timer(timeInterval:gifts.playing ? 1.0/60:1,target:self,selector:#selector(exchange),
                        userInfo:nil,repeats:true)
        timer.tolerance=gifts.playing ? 0:0.2
        RunLoop.main.add(timer,forMode:.common)
        giftTimer=timer
    }
    private func hideGift() {
        giftPanel?.orderOut(nil)
        giftPanel?.contentView=nil
        giftPanel=nil
        giftScene=nil
    }
    @objc private func exchange() {
        defer { for pet in visitors { pet.refresh() } }
        let now=ProcessInfo.processInfo.systemUptime
        if !gifts.playing {
            if (giftTimer?.timeInterval ?? 1)<1 { refreshGifts();return }
            guard now>=nextVisit else { return }
            if gifts.start(seats,day:Keepsakes.day()) { refreshGifts() }
            return
        }
        credit+=min(3,max(0,now-previous)*60)*(gifts.slow ? 0.5:1)
        previous=now
        while credit>=1 && gifts.playing {
            credit-=1
            gifts.advance(seats,day:Keepsakes.day())
        }
        guard gifts.playing else { refreshGifts();return }
        guard let flight=gifts.flight else { return }
        if giftPanel==nil {
            guard let image=NSImage(contentsOf:root.appendingPathComponent("Friends/"+flight.gift+".png"))
            else { gifts.cancel();refreshGifts();return }
            let scene=GiftStage(image:image)
            let view=SKView(frame:CGRect(x:0,y:0,width:16,height:16))
            view.allowsTransparency=true
            view.presentScene(scene)
            let p=FriendPanel(contentRect:view.bounds,styleMask:[.borderless,.nonactivatingPanel],
                              backing:.buffered,defer:false)
            p.backgroundColor = .clear
            p.isOpaque=false
            p.hasShadow=false
            p.hidesOnDeactivate=false
            p.ignoresMouseEvents=true
            p.level = .floating
            p.collectionBehavior=[.canJoinAllSpaces,.stationary,.ignoresCycle,.fullScreenNone]
            p.contentView=view
            giftScene=scene
            giftPanel=p
        }
        if let p=giftPanel,let scene=giftScene {
            p.setFrameOrigin(scene.place(flight))
            if !p.isVisible { p.orderFrontRegardless() }
        }
    }
    private func arrangement()->(FriendView,FriendView,CGPoint,CGRect)? {
        guard let screen=NSScreen.screens.first else { return nil }
        let area=Placement.playArea(screen.visibleFrame)
        let ready=visitors.filter { $0.scene.readyForGift }
        guard let left=ready.first(where:{ l in
            ready.contains { $0 !== l && $0.scene.slow==l.scene.slow }
        }),let right=ready.first(where:{ $0 !== left && $0.scene.slow==left.scene.slow }) else { return nil }
        let busy=neighbors()+visitors.filter { $0 !== left && $0 !== right }.compactMap(\.occupied)
        let xs=stride(from:area.minX+4,through:area.maxX-228,by:24).sorted { abs($0+112-area.midX)<abs($1+112-area.midX) }
        for y in stride(from:area.minY+2,through:area.maxY-102,by:106) {
            for x in xs {
                let space=CGRect(x:x,y:y,width:224,height:102)
                if busy.contains(where:{ $0.intersects(space) }) { continue }
                return (left,right,space.origin,area)
            }
        }
        return nil
    }
    private func sitTogether() {
        guard let (left,right,spot,area)=arrangement() else { return }
        for (i,pet) in [left,right].enumerated() {
            pet.scene.face(left:i==1)
            prefs.set(pet.scene.facingLeft,forKey:"Friends.left."+pet.scene.book.id)
            pet.sit(at:CGPoint(x:spot.x+CGFloat(i*144),y:spot.y),in:area)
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
    private func swap(_ value:Personal?) {
        for pet in visitors where pet.scene.book.portrait != nil { pet.leave() }
        visitors.removeAll { $0.scene.book.portrait != nil }
        personal=value
        if let value {
            let pet=FriendView(value.book,phase:0,shadows:shadows)
            pet.trying=trial != nil
            visitors.append(pet)
        }
    }
    private func pick() throws {
        let panel=NSOpenPanel()
        panel.title="试用一位自己创作的伙伴"
        panel.prompt="试用"
        panel.canChooseDirectories=false
        panel.allowsMultipleSelection=false
        panel.allowedContentTypes=[UTType(filenameExtension:"trio") ?? .data]
        guard panel.runModal() == .OK,let url=panel.url else { return }
        let value=try Personal.load(url,root:root)
        if trial==nil { trial=(personal,roster) }
        swap(value)
        roster=FriendRoster(ids:installedIDs,saved:[value.book.id],only:true)
    }
    private func exportPersonal() throws {
        guard let personal else { return }
        let panel=NSSavePanel()
        panel.title="导出自己的伙伴与编辑源图"
        panel.nameFieldStringValue=personal.book.id+".trio"
        panel.allowedContentTypes=[UTType(filenameExtension:"trio") ?? .data]
        guard panel.runModal() == .OK,let url=panel.url else { return }
        try personal.save(to:url)
    }
    private func warn(_ text:String) {
        let alert=NSAlert()
        alert.messageText=text
        alert.addButton(withTitle:"好")
        alert.runModal()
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
        if !individual {
            add(menu,"打开角色工坊…",.design)
            add(menu,"试用 .trio 作品…",.load)
            if trial != nil,let personal {
                add(menu,"保留"+personal.book.name+"，替换自定义伙伴",.adopt)
                add(menu,"取消试用，恢复原阵容",.undo)
            }
            if personal != nil { add(menu,"导出我的作品…",.export) }
            menu.addItem(.separator())
            let worlds=Set(visitors.compactMap { $0.scene.book.gift?.world })
            for world in worlds.sorted() {
                let members=visitors.filter { $0.scene.book.gift?.world==world }
                let ids=Set(members.map { $0.scene.book.id })
                add(menu,"只看"+world,.world(world),nil,only && roster.selected==ids)
            }
            if !worlds.isEmpty { menu.addItem(.separator()) }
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
        if visitors.filter({ $0.scene.book.gift != nil }).count>=2 {
            add(menu,"自动送见面礼和回礼",.automatic,nil,automatic)
            if active.count>=2 {
                let reason=Keepsakes.reason(seats,arrange:true) ?? (arrangement()==nil ? "窗边空间不足":nil)
                add(menu,"让两只坐到一起"+(reason.map { " · "+$0 } ?? ""),.sit)
                menu.items.last?.isEnabled = reason==nil
                let wait=Keepsakes.reason(seats)
                add(menu,"预演隔天回礼"+(wait.map { " · "+$0 } ?? "（不记账）"),.preview)
                menu.items.last?.isEnabled = wait==nil && !gifts.playing
            }
            menu.addItem(.separator())
        }
        add(menu,"都来玩",.all)
        add(menu,only ? "叫工友回来":"只看小动物",.workers)
        if !roster.selected.isEmpty { add(menu,"送小动物回家",.dismiss) }
    }
    @objc private func command(_ button:NSMenuItem) {
        guard !suspended,let (action,pet)=button.representedObject as? (Action,FriendView?) else { return }
        let old=roster
        var force=false
        switch action {
        case .design:
            if !NSWorkspace.shared.open(root.appendingPathComponent("Studio.html")) {
                warn("无法打开角色工坊，请检查应用是否完整。")
            }
            return
        case .load:
            do { try pick();force=trial != nil }
            catch { warn("无法试用。请从角色工坊重新导出完整的 .trio 作品，使用尚未被内置角色占用的标识。");return }
        case .undo:
            guard let prior=trial else { return }
            trial=nil
            swap(prior.previous)
            roster=prior.roster
            force=true
        case .adopt:
            guard let personal,trial != nil else { return }
            do { try personal.save(to:Personal.slot) }
            catch { warn("无法保存作品，原来的伙伴仍然保留。");return }
            trial=nil
            if let current=visitors.first(where:{ $0.trying }) {
                current.trying=false
                current.saveSettings()
            }
            force=true
        case .export:
            do { try exportPersonal() } catch { warn("导出失败，请另选一个可写位置。") }
            return
        case .automatic:
            prefs.set(automatic,forKey:"Friends.quiet")
            if !automatic { gifts.cancel() }
            refreshGifts()
        case .world(let title):
            roster.invite(visitors.filter { $0.scene.book.gift?.world==title }.map { $0.scene.book.id })
        case .sit: sitTogether()
        case .preview:
            if gifts.start(seats,day:Keepsakes.day(),preview:true) { refreshGifts() }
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
            case .trick: s.play(.trick);pet.refresh()
            case .pause: pet.finish(cancel:true);s.pause(!s.playbackPaused);pet.track()
            case .through:
                pet.finish(cancel:true)
                s.pointerEnabled.toggle()
                pet.saveSettings()
                pet.track()
            case .slow: s.slow.toggle();pet.saveSettings()
            case .place: pet.reposition(avoiding:neighbors()+visitors.filter { $0 !== pet }.compactMap(\.occupied))
            default: return
            }
        }
        if force || old != roster {
            if trial==nil {
                prefs.set(roster.saved,forKey:"Friends.invited")
                prefs.set(only,forKey:"Friends.only")
            }
            apply()
            workersChanged()
        }
        if case .world = action { sitTogether() }
    }
}
