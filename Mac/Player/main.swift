import AppKit
import SpriteKit

private let stageSize = CGSize(width:Placement.panelSize.width,height:Placement.performanceHeight)
// Keep a clear strip for the thought bubble, without changing the boot pivot.
private var soloArea:CGRect? {
    NSScreen.screens.first.map { Placement.playArea($0.visibleFrame) }
}

private final class Overlay: NSPanel {
    override var canBecomeKey: Bool { false }
    override var canBecomeMain: Bool { false }
}

// Keep SKView unmodified. This view receives only events delivered to our panel.
private final class DragSurface: NSView {
    weak var player: Player?
    override var needsPanelToBecomeKey: Bool { false }
    override var mouseDownCanMoveWindow: Bool { false }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
    override func mouseDown(with event: NSEvent) { player?.press(event) }
    override func mouseDragged(with event: NSEvent) { player?.move(event) }
    override func mouseUp(with event: NSEvent) {
        player?.move(event)
        player?.release(double:event.clickCount==2,send:event.modifierFlags.contains(.option))
    }
    override func cancelOperation(_ sender: Any?) { player?.release(cancel:true) }
}

@MainActor
private final class Player: NSObject {
    let stage: Stage
    private let keys: Preferences
    private var panel: Overlay!
    private var placement: Placement
    private var facing: Facing
    private let needsEntrance: Bool
    private let wardrobe=NSMenu(title:"换装")
    private(set) var active=false
    var occupied: CGRect {
        let pad=stage.actor.hasCrate ? Placement.extensionWidth : 32
        return CGRect(x:origin.x-pad,y:origin.y,width:2*pad+80,height:stageSize.height)
    }
    var neighbors: () -> [CGRect] = { [] }
    private let directionMenu=NSMenu(title:"朝向")
    private var localPointer=CGPoint(x:-800,y:-800)
    private var poll: Timer?
    private var missingUpSince: TimeInterval?
    private let box = NSMenuItem()
    private let playback = NSMenuItem()
    private let nap=NSMenuItem(),act=NSMenuItem()
    var passDream:((DreamBubble)->Void)?
    var sendVisit:((Visit)->Void)?
    var facingChanged:((Stage,Bool)->Void)?
    var participant:VisitActor { VisitActor(stage:stage,origin:origin) }
    var cloudCenter:CGPoint {
        panel.convertPoint(toScreen:CGPoint(x:stage.dream.position.x/2,y:stage.dream.position.y/2))
    }
    private func onCloud(_ pt:CGPoint)->Bool {
        stage.state.pointerEnabled && !stage.playbackPaused &&
        stage.dream.hit(CGPoint(x:pt.x+Placement.extensionWidth,y:pt.y))
    }
    private let action = NSMenuItem()
    private let hover = NSMenuItem()
    private let normal = NSMenuItem()
    private let half = NSMenuItem()

    init(actor: ActorPackage, props: Props, area: CGRect, initial: Placement) {
        let prefs=UserDefaults.standard
        let keys=Preferences(actorID:actor.actorID,characterID:actor.characterID)
        self.keys=keys
        let saved=Placement(saved:prefs.array(forKey:keys.anchor) as? [Double])
        needsEntrance=saved.saved==nil && initial.saved==nil
        placement=saved.saved==nil ? initial : saved
        facing=Facing(rawValue:prefs.string(forKey:keys.direction) ?? "") ?? .auto
        let left=facing.looksLeft(at:placement.preferred(in:area),in:area,current:false)
        stage=Stage(actor:actor,props:props,skinID:prefs.string(forKey:keys.skin),
                    showBox:prefs.bool(forKey:Preferences.box),facingLeft:left,
                    knowsPartner:prefs.bool(forKey:keys.memory))
        super.init()
        stage.rememberPartner = { prefs.set(true,forKey:keys.memory) }
        stage.onSkinChange = { prefs.set($0,forKey:keys.skin) }
        stage.sparks.enabled=Sparks.enabled(prefs.object(forKey:Sparks.preference) as? Bool,
                                           reduceMotion:NSWorkspace.shared.accessibilityDisplayShouldReduceMotion)
    }

    func enter() {
        active=true
        if panel==nil {
            if needsEntrance, let area=soloArea {
                placement=Placement.newcomer(in:area,occupied:neighbors())
                updateDirection()
            }
            present()
        } else {
            stage.pause(stage.playbackPaused)
            stage.view?.isPaused=false
            screenChanged()
        }
        panel.orderFrontRegardless()
        configurePointer()
    }

    func leave() {
        release(cancel:true)
        stage.stopLight()
        stage.dismissLocator()
        stage.echoes.clear()
        stage.clearSparks()
        active=false
        stage.endGather()
        stage.dream.clear()
        stage.dream.discardFade()
        poll?.invalidate()
        poll=nil
        panel.ignoresMouseEvents=true
        panel.orderOut(nil)
        stage.view?.isPaused=true
    }

    private func present() {
        let view = SKView(frame: CGRect(origin: .zero, size: stageSize))
        view.delegate=stage
        view.allowsTransparency = true
        view.preferredFramesPerSecond=stage.displayRate
        view.disableDepthStencilBuffer = true

        panel = Overlay(contentRect: view.frame,
                        styleMask: [.borderless, .nonactivatingPanel],
                        backing: .buffered, defer: false)
        panel.backgroundColor = .clear
        panel.isOpaque = false
        panel.hasShadow = false
        panel.hidesOnDeactivate = false
        panel.ignoresMouseEvents = true
        panel.level = .floating
        panel.collectionBehavior = [.canJoinAllSpaces, .stationary, .ignoresCycle, .fullScreenNone]
        panel.isMovable=false
        panel.becomesKeyOnlyIfNeeded=true
        let container=NSView(frame:view.frame)
        let surface=DragSurface(frame:view.frame)
        surface.player=self
        container.addSubview(view)
        container.addSubview(surface)
        panel.contentView=container
        positionStage()
        stage.pointer = { [weak self] in self?.localPointer ?? CGPoint(x:-800,y:-800) }
        stage.movePanel = { [weak self] point in
            DispatchQueue.main.async {
                guard let self, !self.placement.moving, self.stage.adjustedOrigin==point else { return }
                let previous=self.origin
                self.setOrigin(point)
                self.placement.followUntilDrag(self.origin)
                self.stage.state.movedOrigin(from:previous,to:self.origin)
                self.track()
            }
        }
        stage.onTurn = { [weak self] in
            DispatchQueue.main.async {
                guard let self, !self.placement.moving else { return }
                self.positionStage(animated:true)
            }
        }
        stage.onCompact = { [weak self] in
            DispatchQueue.main.async {
                guard let self, !self.placement.moving, !self.stage.wide else { return }
                self.positionStage(animated:true)
            }
        }
        view.presentScene(stage)
    }

    private var origin: CGPoint {
        CGPoint(x:panel.frame.minX+Placement.extensionWidth,y:panel.frame.minY)
    }

    private func setOrigin(_ point: CGPoint) {
        panel.setFrameOrigin(CGPoint(x:point.x-Placement.extensionWidth,y:point.y))
    }

    private func updateDirection() {
        guard let area=soloArea else { return }
        let left=facing.looksLeft(at:placement.preferred(in:area),in:area,current:stage.state.facingLeft)
        stage.face(left:left)
        facingChanged?(stage,left)
    }

    private func positionStage(animated: Bool = false) {
        guard let area=soloArea else { return }
        let destination=placement.restore(in:area,wide:stage.wide,left:stage.state.facingLeft)
        if animated && !stage.playbackPaused {
            stage.makeRoom(from:origin,to:destination)
        } else {
            stage.cancelRelocation()
            setOrigin(destination)
        }
    }

    func screenChanged() {
        guard active else { return }
        stage.refreshStill()
        release(cancel:true)
        updateDirection()
        positionStage()
    }

    private func configurePointer() {
        poll?.invalidate()
        poll=nil
        panel.ignoresMouseEvents=true
        guard active, stage.state.pointerEnabled else { return }
        track()
    }

    private func scheduleTracking(nearby: Bool) {
        // Double the sampling rate near the character. Never intercept desktop events.
        let interval: TimeInterval=nearby ? 1/120 : 1/60
        guard poll?.timeInterval != interval else { return }
        poll?.invalidate()
        let timer=Timer(timeInterval:interval,target:self,selector:#selector(track),userInfo:nil,repeats:true)
        RunLoop.main.add(timer,forMode:.common)
        poll=timer
    }

    private func local(_ p: CGPoint) -> CGPoint {
        CGPoint(x:p.x-Placement.extensionWidth,y:Placement.size.height-p.y)
    }

    @objc private func track() {
        guard active, stage.state.pointerEnabled else { return }
        if placement.pressed {
            // Only check the left button after a press on our own character.
            // A drag may end outside the panel or be cancelled by macOS.
            if NSEvent.pressedMouseButtons & 1 != 0 {
                missingUpSince=nil
            } else if let since=missingUpSince {
                if ProcessInfo.processInfo.systemUptime-since>0.1 { release() }
            } else { missingUpSince=ProcessInfo.processInfo.systemUptime }
            return
        }
        let p=panel.mouseLocationOutsideOfEventStream
        scheduleTracking(nearby:CGRect(origin:.zero,size:stageSize).insetBy(dx:-48,dy:-48).contains(p))
        localPointer=local(p)
        let passThrough = !stage.hit(localPointer) && !onCloud(localPointer)
        if panel.ignoresMouseEvents != passThrough { panel.ignoresMouseEvents=passThrough }
    }

    func press(_ event: NSEvent) {
        guard !placement.pressed else { return }
        localPointer=local(event.locationInWindow)
        if onCloud(localPointer) { passDream?(stage.dream);return }
        guard stage.press(at:localPointer) else { track(); return }
        missingUpSince=nil
        placement.press(at:panel.convertPoint(toScreen:event.locationInWindow),origin:origin)
        panel.ignoresMouseEvents=false
    }

    func move(_ event: NSEvent) {
        guard placement.pressed,let area=soloArea else { return }
        let point=panel.convertPoint(toScreen:event.locationInWindow)
        guard let p=placement.move(to:point,in:area,wide:stage.dragWide,
                                   left:stage.state.facingLeft,automatic:facing == .auto) else { return }
        stage.drag(by:p.x-origin.x)
        setOrigin(p)
    }

    func release(cancel: Bool = false, double:Bool=false, send:Bool=false) {
        guard placement.pressed else { return }
        let moved=placement.moving
        localPointer=local(panel.mouseLocationOutsideOfEventStream)
        let trick=send && !moved && !cancel ? Visit.allCases.first { $0.sender==id } : nil
        stage.release(at:localPointer,cancel:cancel || trick != nil,double:double)
        if let trick { sendVisit?(trick) }
        if stage.state.dragging { stage.state.endDrag(at:localPointer) }
        if !cancel,let area=soloArea {
            placement.finish(at:origin,in:area)
            if moved {
                UserDefaults.standard.set(placement.saved,forKey:keys.anchor)
                if facing == .auto { updateDirection() }
                if stage.wide && !stage.dragWide && !stage.state.turning { positionStage(animated:true) }
            }
        } else {
            placement=Placement(saved:placement.saved)
            positionStage()
        }
        track()
    }

    var id:String { stage.actor.characterID }
    var activeKey:String { keys.active }
    var busy:Bool {
        stage.pressed || stage.state.dragging || !stage.state.atHome || stage.toy.playing ||
            stage.state.motion == .nap || stage.state.motion == .wake
    }
    func prepareForShow() {
        stage.prepareToGather()
        if stage.actor.hasCrate { stage.setBox(false) }
    }

    // A drag can begin on an actor in the shared scene. Continue it on the
    // individual panel only after the hands and both feet have been released.
    func pull(to p:CGPoint, from start:CGPoint, anchor:CGPoint, ended:Bool) {
        guard active,let area=soloArea else { return }
        if !placement.pressed {
            placement.press(at:start,origin:anchor)
            stage.cancelRelocation()
            if !stage.playbackPaused { stage.state.beginDrag() }
        }
        if let dest=placement.move(to:p,in:area,wide:stage.dragWide,
                                  left:stage.state.facingLeft,automatic:facing == .auto) {
            stage.state.dragBy(dest.x-origin.x)
            setOrigin(dest)
        }
        if ended {
            stage.state.endDrag(at:local(panel.mouseLocationOutsideOfEventStream))
            release()
        }
    }

    func controls(in menu: NSMenu, portraits:[String:NSImage]) {
        func add(_ action: Selector, _ title: String, to entry: NSMenuItem = NSMenuItem()) {
            entry.title = title
            entry.action = action
            entry.target = self
            menu.addItem(entry)
        }
        if let name=["dali":"打铁造星","aliu":"吹泡泡糖","laojiao":"折纸飞机","xiaoman":"萤火检修员"][id],stage.skin.toy != nil {
            add(#selector(talent),name,to:act)
        }
        add(#selector(doze),"睡一会儿",to:nap)
        let look=NSMenuItem(title:"\(stage.actor.name)换装",action:nil,keyEquivalent:"")
        for skin in stage.actor.skins {
            let entry=NSMenuItem(title:skin.title,action:#selector(changeSkin(_:)),keyEquivalent:"")
            entry.target=self
            entry.representedObject=skin.skinID
            entry.image=portraits[skin.skinID]
            wardrobe.addItem(entry)
        }
        look.submenu=wardrobe
        if stage.actor.skins.count>1 { menu.addItem(look) }
        if id=="aliu" || id=="laojiao" {
            add(#selector(personalCue),id=="aliu" ? "打个哈欠" : "搭手望风")
        }
        let direction=NSMenuItem(title:"朝向",action:nil,keyEquivalent:"")
        for choice in Facing.allCases {
            let entry=NSMenuItem(title:choice.title,action:#selector(setFacing(_:)),keyEquivalent:"")
            entry.target=self
            entry.representedObject=choice.rawValue
            directionMenu.addItem(entry)
        }
        direction.submenu=directionMenu
        menu.addItem(direction)
        if stage.actor.hasCrate {
            add(#selector(toggleBox), "显示箱子", to: box)
            add(#selector(callWorker), "扶箱子", to: action)
        }
        add(#selector(resetPosition), "回到屏幕底部")
        add(#selector(toggleHover), "鼠标互动与拖动", to: hover)
        add(#selector(toggle), "暂停", to: playback)
        menu.addItem(.separator())
        add(#selector(rate(_:)), "原速", to: normal)
        add(#selector(rate(_:)), "半速", to: half)
        refreshMenu()
    }

    @objc private func personalCue() {
        stage.pause(false)
        stage.state.gesture(id=="aliu" ? .yawn : .watch)
    }

    @objc private func changeSkin(_ sender: NSMenuItem) {
        guard let id=sender.representedObject as? String, stage.wear(id) else { return }
        track()
        refreshMenu()
    }

    @objc private func talent() {
        guard active else { return }
        stage.perform()
    }
    @objc private func doze() {
        guard active else { return }
        if stage.state.sleeping { stage.wake() } else { stage.sleep() }
    }

    func refreshMenu() {
        nap.isHidden=stage.gathering
        act.isHidden=stage.gathering
        nap.title=stage.state.sleeping ? "叫醒"+stage.actor.name : "睡一会儿"
        act.action=stage.state.atHome && (!stage.toy.playing || stage.toy.open) ? #selector(talent) : nil
        for entry in wardrobe.items {
            let id=entry.representedObject as? String
            entry.state=id==stage.skin.skinID ? .on : id==stage.waiting?.skinID ? .mixed : .off
        }
        for entry in directionMenu.items {
            entry.state=(entry.representedObject as? String)==facing.rawValue ? .on : .off
        }
        hover.state = stage.state.pointerEnabled ? .on : .off
        box.title=stage.state.boxEnabled ? "收起箱子" : "显示箱子"
        action.isHidden = !stage.state.boxEnabled
        action.title = stage.state.called ? "让\(stage.actor.name)松手" : "叫\(stage.actor.name)去扶箱子"
        action.action = stage.state.canCall || stage.state.called ? #selector(callWorker) : nil
        playback.title = stage.playbackPaused ? "继续" : "暂停"
        normal.state = stage.state.slow ? .off : .on
        half.state = stage.state.slow ? .on : .off
    }

    @objc private func setFacing(_ sender: NSMenuItem) {
        guard let raw=sender.representedObject as? String,let choice=Facing(rawValue:raw) else { return }
        release()
        facing=choice
        UserDefaults.standard.set(raw,forKey:keys.direction)
        updateDirection()
        if stage.wide && !stage.dragWide && !stage.state.turning { positionStage(animated:true) }
        refreshMenu()
    }

    @objc private func toggleBox() {
        release()
        let enabled = !stage.state.boxEnabled
        stage.setBox(enabled)
        UserDefaults.standard.set(enabled,forKey:Preferences.box)
        if enabled || !stage.wide { positionStage(animated:true) }
        refreshMenu()
    }

    @objc private func resetPosition() {
        release(cancel:true)
        placement=Placement.newcomer(in:soloArea ?? .zero,occupied:neighbors())
        UserDefaults.standard.removeObject(forKey:keys.anchor)
        updateDirection()
        positionStage()
    }

    @objc private func callWorker() {
        stage.state.call(!stage.state.called)
        stage.pause(false)
        refreshMenu()
    }

    @objc private func toggleHover() {
        release()
        stage.state.setPointer(!stage.state.pointerEnabled)
        stage.clearSparks()
        configurePointer()
        refreshMenu()
    }

    @objc private func toggle() {
        release()
        stage.pause(!stage.playbackPaused)
        refreshMenu()
    }

    @objc private func rate(_ sender: NSMenuItem) {
        stage.state.slow = sender === half
        refreshMenu()
    }

}

private final class GroupSurface:NSView {
    weak var company:Company?
    override var needsPanelToBecomeKey: Bool { false }
    override var mouseDownCanMoveWindow: Bool { false }
    override func acceptsFirstMouse(for event:NSEvent?) -> Bool { true }
    override func mouseDown(with event:NSEvent) { company?.press(event.locationInWindow) }
    override func mouseDragged(with event:NSEvent) { company?.drag(event.locationInWindow,ended:false) }
    override func mouseUp(with event:NSEvent) { company?.drag(event.locationInWindow,ended:true) }
    override func cancelOperation(_ sender:Any?) { company?.finishDrag() }
}

// A tiny click-through surface follows the flight only while a dream travels.
// The visible portion is the same sprite as the one in the offscreen test.
@MainActor
private final class Courier:NSObject {
    private var panel:Overlay?
    private var view:SKView?
    private var path:DreamFlight?
    private let star=SKSpriteNode()
    private var timer:Timer?
    private var step=1.0
    var running:Bool { path != nil }

    func start(_ flight:DreamFlight,slow:Bool) {
        guard !running else { return }
        if panel==nil {
            let rect=CGRect(x:0,y:0,width:76,height:40)
            let window=Overlay(contentRect:rect,styleMask:[.borderless,.nonactivatingPanel],backing:.buffered,defer:false)
            window.backgroundColor = .clear
            window.isOpaque=false
            window.hasShadow=false
            window.ignoresMouseEvents=true
            window.hidesOnDeactivate=false
            window.level=NSWindow.Level(rawValue:NSWindow.Level.floating.rawValue+1)
            window.collectionBehavior=[.canJoinAllSpaces,.stationary,.ignoresCycle,.fullScreenNone]
            let canvas=SKView(frame:rect)
            canvas.allowsTransparency=true
            canvas.preferredFramesPerSecond=60
            canvas.disableDepthStencilBuffer=true
            window.contentView=canvas
            let scene=SKScene(size:CGSize(width:152,height:80))
            scene.backgroundColor = .clear
            star.position=CGPoint(x:76,y:40)
            star.anchorPoint=CGPoint(x:0.69,y:0.5)
            scene.addChild(star)
            canvas.presentScene(scene)
            panel=window
            view=canvas
        }
        path=flight
        step=slow ? 0.5 : 1
        view?.isPaused=false
        draw(flight)
        panel?.orderFrontRegardless()
        let clock=Timer(timeInterval:1/60,target:self,selector:#selector(tick),userInfo:nil,repeats:true)
        RunLoop.main.add(clock,forMode:.common)
        timer=clock
    }
    private func draw(_ flight:DreamFlight) {
        let texture=flight.texture
        star.texture=texture
        star.size=texture.size()
        star.xScale=flight.right ? 1 : -1
        star.alpha=flight.opacity
        panel?.setFrameOrigin(CGPoint(x:(flight.point.x-38).rounded(),y:(flight.point.y-20).rounded()))
    }
    @objc private func tick() {
        guard let path else { stop();return }
        path.advance(step)
        if path.finished { stop() } else { draw(path) }
    }
    func stop() {
        timer?.invalidate()
        timer=nil
        path?.cancel()
        path=nil
        star.alpha=0
        panel?.orderOut(nil)
        view?.isPaused=true
    }
}

// Only the local flight envelope sits above the workers, never the desktop.
@MainActor
private final class AirWindow {
    private var panel:Overlay?
    private var view:SKView?
    func hide() {
        guard let panel,panel.isVisible else { return }
        panel.orderOut(nil)
        view?.isPaused=true
    }
    func display(_ air:AirScene) {
        guard air.showing else { hide();return }
        if panel==nil {
            let frame=CGRect(x:0,y:0,width:AirScene.side,height:AirScene.side)
            let p=Overlay(contentRect:frame,styleMask:[.borderless,.nonactivatingPanel],backing:.buffered,defer:false)
            p.isOpaque=false
            p.backgroundColor = .clear
            p.hasShadow=false
            p.hidesOnDeactivate=false
            p.ignoresMouseEvents=true
            p.level=NSWindow.Level(rawValue:NSWindow.Level.floating.rawValue+1)
            p.collectionBehavior=[.canJoinAllSpaces,.stationary,.ignoresCycle,.fullScreenNone]
            let v=SKView(frame:frame)
            v.allowsTransparency=true
            v.disableDepthStencilBuffer=true
            v.preferredFramesPerSecond=60
            p.contentView=v
            v.presentScene(air)
            panel=p
            view=v
        }
        let half=AirScene.side/2
        panel?.setFrameOrigin(CGPoint(x:air.point.x.rounded()-half,y:air.point.y.rounded()-half))
        if panel?.isVisible != true { view?.isPaused=false;panel?.orderFrontRegardless() }
    }
}

@MainActor
private final class Company:NSObject, NSApplicationDelegate, NSMenuDelegate {
    private var players=[Player]()
    private var status:NSStatusItem!
    private var loading:Cast?
    private var parked:(Cast,CrewPlan)?
    private var play:Theatre!
    private var stage:SKView!
    private var panel:Overlay!
    private var poll:Timer?
    private var waiting:RehearsalClock.Job?
    private var solo=false
    private struct Badge {
        let player:Player
        let entry,locate,only,toggle,settings,costume:NSMenuItem
        let portraits:[String:NSImage]
    }
    private var attendees=[Badge]()
    private let crew=NSMenuItem(),everyone=NSMenuItem(),stageSettings=NSMenuItem()
    private let free=NSMenuItem(), cards=NSMenuItem(), errand=NSMenuItem(), delivery=NSMenuItem()
    private let watch=NSMenuItem(), yawn=NSMenuItem(), shift=NSMenuItem()
    private let half=NSMenuItem(), hint=NSMenuItem(), interaction=NSMenuItem()
    private let prefs=UserDefaults.standard
    private let inputs=MacInputs()
    private let show=DeskShow()
    private let media=NSMenuItem(),heat=NSMenuItem(),surprises=NSMenuItem(),replay=NSMenuItem()
    private let sparks=NSMenuItem()
    private var queued:Prompt?
    private var rest=WorkBreak()
    private var returning=[Player]()
    private let snooze=NSMenuItem()
    private let hatch=NSMenuItem()
    private var pocket:PocketMenu?
    private var friends:FriendDesk!
    private var projection:PocketScene!
    private let courier=Courier()
    private var visits:Visits!
    private let airWindow=AirWindow()
    private var afterSplit=[Visit]()
    private var pendingEnding=PlaneEnding.pocket
    private let retort=NSMenuItem(),snatch=NSMenuItem()
    private let relay=NSMenuItem(), spontaneous=NSMenuItem()
    private var invitations=[NSMenuItem]()
    private let pauseWork=NSMenuItem(), keys=NSMenuItem(), power=NSMenuItem()
    private let choose=NSMenuItem(), forget=NSMenuItem(), sample=NSMenuItem()
    private let hammer=NSMenuItem(), fan=NSMenuItem(), parcel=NSMenuItem()
    private let tripKey="Story.freight"
    private let countKey="Story.caught"
    private var grab:(actor:Player,start:CGPoint,origin:CGPoint,point:CGPoint,dragged:Bool,ended:Bool)?
    private var center:CGPoint {
        let area=NSScreen.screens.first?.visibleFrame ?? .zero
        return CGPoint(x:(area.midX-153-Theatre.wing).rounded(),y:area.minY+2)
    }

    func applicationDidFinishLaunching(_ notification:Notification) {
        do {
            let resources=Bundle.main.resourceURL!
            let cast=try Cast(resources:resources)
            visits=try Visits(resources:resources)
            Preferences.importOnce(prefs,actors:cast.actors,in:NSScreen.screens.first?.visibleFrame ?? .zero)
            visits.automatic = !prefs.bool(forKey:"Visits.manualOnly")
            play=try Theatre(resources:resources,cast:cast,caught:prefs.integer(forKey:countKey),
                             completed:prefs.integer(forKey:tripKey))
            // FriendDesk verifies the saved selection. A missing visitor must
            // still fall back to the workers, even with an old "only" flag.
            friends=FriendDesk(resources)
            if friends.only {
                present(cast)
                return
            }
            loading=cast
            SKTexture.preload(cast.pages) { [weak self] in
                DispatchQueue.main.async {
                    guard let self,let ready=self.loading else { return }
                    self.loading=nil
                    self.present(ready)
                }
            }
        } catch {
            fputs("无法加载角色资源 \(error)\n",stderr)
            NSApp.terminate(nil)
        }
    }

    private func present(_ cast:Cast) {
        let menu=NSMenu()
        menu.delegate=self
        menu.autoenablesItems=false
        hint.isEnabled=false
        func add(_ item:NSMenuItem,_ title:String,_ action:Selector,_ parent:NSMenu?=nil) {
            self.add(item,title,action,parent ?? menu)
        }
        add(pauseWork,"收工",#selector(toggleRest))
        add(snooze,"全员午睡",#selector(sleepAll))
        menu.addItem(.separator())
        let roster=NSMenu()
        roster.autoenablesItems=false
        crew.submenu=roster
        menu.addItem(crew)
        friends.neighbors={ [weak self] in
            guard let self,!self.rest.stopped else { return [] }
            var taken=self.players.filter(\.active).map(\.occupied)
            if !self.solo { taken.append(CGRect(origin:self.center,size:Theatre.points)) }
            return taken
        }
        friends.workersChanged={ [weak self] in
            guard let self else { return }
            self.setRest(.friendsOnly,self.friends.only)
            self.friends.makeRoom()
            self.pocket?.refresh()
        }
        menu.addItem(friends.item)
        let settings=NSMenu()
        let link=menu.addItem(withTitle:"桌面联动",action:nil,keyEquivalent:"")
        link.submenu=settings
        projection=PocketScene(cast)
        let display=PocketMenu(snapshot:{ [weak self] in
            guard let self else { return Pocket.Show(hidden:true) }
            guard !self.rest.friendsStopped,self.play != nil else {
                self.projection.disconnect()
                return Pocket.Show(hidden:true)
            }
            return self.projection.snapshot(table:self.solo || self.friends.only ? nil : self.play,
                solos:self.friends.only ? [] : self.players.filter(\.active).map(\.stage),
                visits:self.friends.only ? nil : self.visits,friends:self.friends.active,light:self.pocket?.light)
        },press:{ [weak self] in
            guard let self,!self.rest.friendsStopped,self.grab==nil,self.waiting==nil,self.queued==nil,
                  self.afterSplit.isEmpty,!self.visits.engaged else { return }
            self.projection.press(table:self.solo || self.friends.only ? nil : self.play,
                solos:self.friends.only ? [] : self.players.filter(\.active).map(\.stage),friends:self.friends.active,
                visits:self.visits,light:self.pocket?.light)
            self.pocket?.refresh()
        })
        display.onDisconnect={ [weak self] in self?.projection.disconnect() }
        pocket=display
        menu.addItem(display.item)
        show.surprises = !prefs.bool(forKey:"Events.noSurprises")
        let scenes=NSMenu()
        scenes.autoenablesItems=false
        replay.title="点播小剧场"
        replay.submenu=scenes
        menu.addItem(replay)
        add(hatch,"今天谁带娃 · 蛋弹起时点人",#selector(job(_:)),scenes)
        scenes.addItem(.separator())
        for cue in Prompt.allCases {
            let item=NSMenuItem()
            item.tag=cue.rawValue
            add(item,cue.title,#selector(rehearse(_:)),scenes)
        }
        add(keys,"跟打和工作陪伴（只计次数）",#selector(linked(_:)),settings)
        keys.toolTip="只看按键、点击、滚动的累计次数，不读取内容。"
        add(media,"偷看视频（根据前台应用出声推测）",#selector(linked(_:)),settings)
        media.toolTip="仅判断常见播放器或浏览器是否在出声。音乐也可能触发，静音时可能错过。"
        add(power,"充电、低电量和充满",#selector(linked(_:)),settings)
        add(heat,"热了扇风（系统热状态）",#selector(linked(_:)),settings)
        add(surprises,"忙里偷闲，随机加戏",#selector(linked(_:)),settings)
        add(sparks,"轻点帽子和落地特效",#selector(toggleSparks),settings)
        sparks.toolTip="各自活动时，轻点安全帽会迸出星光，拖起后脚踩实才扬尘。"
        settings.addItem(.separator())
        add(choose,"选择来货文件夹…",#selector(linked(_:)),settings)
        add(forget,"关闭文件夹联动",#selector(linked(_:)),settings)
        let trials=NSMenu()
        sample.title="试演联动"
        sample.submenu=trials
        menu.addItem(sample)
        add(hammer,"大力敲钉子",#selector(job(_:)),trials)
        add(fan,"风扇吹跑图纸",#selector(job(_:)),trials)
        add(parcel,"抱走小件",#selector(job(_:)),trials)
        menu.addItem(.separator())
        add(cards,"围桌打牌",#selector(job(_:)))
        add(delivery,"试送一箱",#selector(job(_:)))
        add(errand,"大力去拿工具",#selector(job(_:)))
        add(yawn,"叫阿溜打哈欠",#selector(cue(_:)))
        add(watch,"叫老焦望风",#selector(cue(_:)))
        add(free,"各自活动 · 双击玩绝招",#selector(job(_:)))
        let visitsMenu=NSMenu()
        visitsMenu.autoenablesItems=false
        menu.addItem(withTitle:"隔空串门",action:nil,keyEquivalent:"").submenu=visitsMenu
        add(retort,"纸飞机大战 · 大力扔回去",#selector(invite(_:)),visitsMenu)
        add(snatch,"纸飞机大战 · 阿溜半路截胡",#selector(invite(_:)),visitsMenu)
        snatch.toolTip="把阿溜放在两人中间，三人脚底大致齐平。够不着时飞机会直奔老焦。"
        visitsMenu.addItem(.separator())
        add(relay,"连着来一圈",#selector(invite(_:)),visitsMenu)
        visitsMenu.addItem(.separator())
        for kind in Visit.allCases {
            let entry=NSMenuItem()
            entry.tag=kind.rawValue
            add(entry,kind.title,#selector(invite(_:)),visitsMenu)
            invitations.append(entry)
        }
        visitsMenu.addItem(.separator())
        add(spontaneous,"让他们自己串门",#selector(toggleVisits),visitsMenu)
        menu.addItem(.separator())
        let house=NSMenu()
        house.autoenablesItems=false
        stageSettings.title="小剧场设置"
        stageSettings.submenu=house
        menu.addItem(stageSettings)
        let plan=CrewPlan(cast.actors,independent:prefs.bool(forKey:CrewPlan.preference)) { actor in
            let keys=Preferences(actorID:actor.actorID,characterID:actor.characterID)
            return prefs.object(forKey:keys.active) as? Bool
        }
        solo=plan.solo
        if friends.only { parked=(cast,plan) }
        else { installCrew(cast,plan) }
        menu.addItem(.separator())
        menu.addItem(hint)
        add(NSMenuItem(),"退出底下那仨",#selector(quit))
        status=NSStatusBar.system.statusItem(withLength:NSStatusItem.variableLength)
        status.button?.image=NSImage(systemSymbolName:"figure.2",accessibilityDescription:"底下那仨")
        status.button?.title="那仨"
        status.button?.imagePosition = .imageLeading
        status.button?.toolTip="底下那仨 · 从工友名单选人，或在窗边朋友里叫小动物来"
        status.menu=menu
        play.changed={ [weak self] n in
            guard let self else { return }
            self.prefs.set(n,forKey:self.countKey)
        }
        play.finished={ [weak self] in
            DispatchQueue.main.async { self?.separate() }
        }
        play.progress={ [weak self] n in
            guard let self else { return }
            self.prefs.set(n,forKey:self.tripKey)
        }
        inputs.breakChanged={ [weak self] in self?.setRest($0,$1) }
        inputs.sample={ [weak self] now,reading in
            guard let self,!self.rest.stopped else { return }
            let free=self.waiting==nil && self.grab==nil && self.afterSplit.isEmpty
            let table:Theatre?=self.solo ? nil : self.play
            let solos=self.solo ? self.players.filter(\.active).map(\.stage) : []
            if let cue=self.queued,self.solo,!self.canRehearse(cue,wake:false) { self.queued=nil }
            if let cue=self.queued,free,self.show.preview(cue,table:table,solos:solos) { self.queued=nil }
            self.play.input(now:now,keys:nil,supply:nil,available:free && !self.solo && self.queued==nil)
            self.show.sample(reading,now:now,table:table,solos:solos,free:free && self.queued==nil)
        }
        inputs.folderChanged={ [weak self] in self?.play.forgetFolder() }
        inputs.cargo={ [weak self] in self?.play.arrive($0) }
        if friends.only { rest.set(.friendsOnly,true);inputs.suspend(true) }
        inputs.start()
        if !rest.stopped { resume() }
        friends.suspend(rest.friendsStopped)
        menuNeedsUpdate(menu)
    }

    private func add(_ item:NSMenuItem,_ title:String,_ action:Selector,_ parent:NSMenu) {
        item.title=title
        item.action=action
        item.target=self
        parent.addItem(item)
    }

    // Resource and story validation already ran. Only build the individual
    // scenes, menu images and controls when their owner is first requested.
    private func installCrew(_ cast:Cast,_ plan:CrewPlan) {
        let area=soloArea ?? .zero
        let roster=crew.submenu!,house=stageSettings.submenu!
        for actor in cast.actors {
            let spot:[String:CGFloat]=["dali":-Placement.spacing,"aliu":0,"laojiao":Placement.spacing]
            let initial:Placement
            if let dx=spot[actor.characterID], !prefs.bool(forKey:Preferences.box) {
                initial=Placement(saved:[(area.width/2+dx-40)/max(1,area.width-80),2/max(2,area.height-102)])
            } else { initial=Placement() }
            let player=Player(actor:actor,props:cast.props,area:area,initial:initial)
            player.neighbors = { [weak self, weak player] in
                guard let self else { return [] }
                var taken=self.players.filter { $0.active && $0 !== player }.map(\.occupied)
                taken.append(contentsOf:self.friends.occupied)
                if !self.solo { taken.append(CGRect(origin:self.center,size:Theatre.points)) }
                return taken
            }
            player.stage.neighborGap = { [weak player] in
                guard let player,player.active else {return .infinity}
                let here=player.occupied
                return player.neighbors().filter { abs($0.minY-here.minY)<130 }
                    .map { abs($0.midX-here.midX) }.min() ?? .infinity
            }
            player.passDream={ [weak self] bubble in self?.exchange(bubble) }
            player.sendVisit={ [weak self] kind in
                guard let self else { return }
                self.requestVisits([kind],ending:kind == .plane ? self.visits.nextEnding : .pocket)
            }
            player.stage.joinVisit={ [weak self] stage in self?.visits.join(stage) ?? false }
            player.facingChanged={ [weak self] stage,left in self?.visits.rememberFacing(stage,left:left) }
            players.append(player)
            let entry=roster.addItem(withTitle:actor.name,action:nil,keyEquivalent:"")
            let detail=NSMenu()
            detail.autoenablesItems=false
            entry.submenu=detail
            let locate=NSMenuItem(),only=NSMenuItem(),toggle=NSMenuItem()
            add(locate,"",#selector(pointOut(_:)),detail)
            add(toggle,"",#selector(togglePlayer(_:)),detail)
            add(only,"只看"+actor.name,#selector(selectCrew(_:)),detail)
            for item in [entry,locate,toggle,only] { item.representedObject=actor.actorID }
            let settings=detail.addItem(withTitle:"动作与设置",action:nil,keyEquivalent:"")
            let controls=NSMenu()
            var portraits=[String:NSImage]()
            for skin in actor.skins {
                if let face=CrewMember.portrait(skin) {
                    portraits[skin.skinID]=NSImage(cgImage:face,size:NSSize(width:26,height:22))
                }
            }
            player.controls(in:controls,portraits:portraits)
            settings.submenu=controls
            let costume=NSMenuItem()
            if Theatre.company.contains(actor.characterID),actor.skin("night") != nil {
                add(costume,actor.name+"换装",#selector(outfit(_:)),house)
                costume.representedObject=actor.actorID
            }
            attendees.append(Badge(player:player,entry:entry,locate:locate,only:only,toggle:toggle,
                                   settings:settings,costume:costume,portraits:portraits))
            if plan.returning.contains(actor.actorID) { returning.append(player) }
        }
        add(half,"小剧场半速",#selector(rate),house)
        add(interaction,"小剧场鼠标互动",#selector(enable),house)
        roster.addItem(.separator())
        add(shift,"当班工友换装",#selector(outfit(_:)),roster)
        add(everyone,"全员上场 · 各自活动",#selector(selectCrew(_:)),roster)
        Workwear.restore(players.map(\.stage),at:play)
        if solo { play.rest(detached:true) }
    }

    private func installTable() {
        guard panel==nil else { return }
        stage=SKView(frame:CGRect(origin:.zero,size:Theatre.points))
        stage.allowsTransparency=true
        stage.disableDepthStencilBuffer=true
        stage.preferredFramesPerSecond=60
        panel=Overlay(contentRect:stage.frame,styleMask:[.borderless,.nonactivatingPanel],backing:.buffered,defer:false)
        panel.backgroundColor = .clear
        panel.isOpaque=false
        panel.hasShadow=false
        panel.hidesOnDeactivate=false
        panel.ignoresMouseEvents=true
        panel.level = .floating
        panel.collectionBehavior=[.canJoinAllSpaces,.stationary,.ignoresCycle,.fullScreenNone]
        panel.isMovable=false
        panel.becomesKeyOnlyIfNeeded=true
        let container=NSView(frame:stage.frame)
        let surface=GroupSurface(frame:stage.frame)
        surface.company=self
        container.addSubview(stage)
        container.addSubview(surface)
        panel.contentView=container
        play.install(in:stage,solo:false,friendsOnly:false)
    }

    func applicationWillTerminate(_ notification:Notification) {
        friends?.suspend(true)
        pocket?.disconnect()
        stopVisits();courier.stop();inputs.stop()
    }

    private func stopVisits() {
        afterSplit.removeAll()
        visits?.stop()
        airWindow.hide()
    }

    private func available(_ kind:Visit)->Bool {
        if solo,let a=players.first(where:{$0.id==kind.sender && $0.active}),
           let b=players.first(where:{$0.id==kind.receiver && $0.active}),
           !Visits.haveRoom(a.participant.origin,b.participant.origin) { return false }
        return [kind.sender,kind.receiver].allSatisfy { id in
            guard let p=players.first(where:{$0.id==id}) else { return false }
            if solo || !Theatre.company.contains(id) { return p.active && p.stage.acceptsVisits }
            return prefs.object(forKey:p.activeKey) as? Bool != false && p.stage.acceptsVisits
        }
    }
    @objc private func toggleVisits() {
        visits.automatic.toggle()
        prefs.set(!visits.automatic,forKey:"Visits.manualOnly")
        schedule()
    }
    @objc private func invite(_ item:NSMenuItem) {
        if item===retort || item===snatch { requestVisits([.plane],ending:item===snatch ? .intercept : .retort) }
        else if item===relay { requestVisits(available(.firefly) ? Visit.allCases:Visit.trio) }
        else if let kind=Visit(rawValue:item.tag) { requestVisits([kind]) }
    }
    private func requestVisits(_ list:[Visit],ending:PlaneEnding = .pocket) {
        guard !rest.stopped,grab==nil,waiting==nil,afterSplit.isEmpty,!visits.engaged,
              list.allSatisfy(available) else { return }
        if solo {
            visits.request(list,ending:ending)
            schedule()
        } else {
            guard play.clock.job != .nap else { return }
            afterSplit=list
            pendingEnding=ending
            gather(.free)
        }
    }

    private var sleepers:[Player] { players.filter(\.active) }
    private var allAsleep:Bool {
        (solo ? !sleepers.isEmpty : play.clock.job == .nap) && sleepers.allSatisfy { $0.stage.state.sleeping }
    }
    private var everyoneAsleep:Bool {
        (friends.only || allAsleep) && friends.active.allSatisfy(\.sleeping)
    }
    @objc private func sleepAll() {
        guard !rest.friendsStopped,grab==nil,waiting==nil else { return }
        let wake=everyoneAsleep
        friends.nap(!wake)
        if friends.only || (!wake && allAsleep) { return }
        queued=nil
        courier.stop()
        stopVisits()
        schedule()
        if !solo { gather(wake ? .cards : .nap) }
        for (i,member) in sleepers.enumerated() {
            if wake { member.stage.wake() }
            else { member.stage.sleep(delay:["aliu":0,"dali":37,"laojiao":78][member.id] ?? 51+i*11) }
        }
    }
    private func exchange(_ cloud:DreamBubble) {
        guard !rest.stopped,waiting==nil,cloud.available,!courier.running else { return }
        var spots=[(DreamBubble,CGPoint)]()
        if !solo {
            for b in play.dreams where b.available {
                let center=CGPoint(x:Theatre.wing+b.position.x/2,y:b.position.y/2)
                spots.append((b,panel.convertPoint(toScreen:center)))
            }
        }
        for p in sleepers where p.stage.dream.available && p.stage.state.pointerEnabled {
            spots.append((p.stage.dream,p.cloudCenter))
        }
        guard let i=spots.firstIndex(where:{$0.0===cloud}),let area=NSScreen.screens.first?.visibleFrame else { return }
        let other=spots[(i+1)%spots.count]
        let path=DreamFlight(source:cloud,target:other.0,from:spots[i].1,to:other.1,ceiling:area.maxY)
        let slow=solo ? players.first(where:{$0.stage.dream===cloud})?.stage.state.slow==true : play.slow
        courier.start(path,slow:slow)
    }

    private func setRest(_ cause:WorkBreak.Cause,_ value:Bool) {
        let before=rest.friendsStopped
        let changed=rest.set(cause,value)
        if before != rest.friendsStopped {
            friends.suspend(rest.friendsStopped)
            if !changed { pocket?.refresh() }
        }
        guard changed else { return }
        queued=nil
        show.reset()
        courier.stop()
        stopVisits()
        inputs.suspend(rest.stopped)
        if !rest.stopped { resume();pocket?.refresh();return }
        pocket?.refresh()
        poll?.invalidate()
        poll=nil
        grab=nil
        waiting=nil
        panel?.ignoresMouseEvents=true
        panel?.orderOut(nil)
        stage?.isPaused=true
        for p in players where p.active {
            returning.append(p)
            p.leave()
            p.stage.resetForRest()
        }
        play.rest(detached:solo)
    }

    private func resume() {
        if let (cast,plan)=parked {
            parked=nil
            installCrew(cast,plan)
        }
        play.resetTime()
        if !solo {
            installTable()
            stage.isPaused=false
            panel.setFrameOrigin(center)
            panel.orderFrontRegardless()
        }
        for p in returning {
            if p === lead { p.stage.setBox(prefs.bool(forKey:Preferences.box)) }
            p.enter()
        }
        returning.removeAll()
        friends.makeRoom()
        schedule()
    }

    @objc private func toggleRest() { setRest(.manual,!rest.causes.contains(.manual)) }
    private func canRehearse(_ cue:Prompt,wake:Bool)->Bool {
        if !solo {return true}
        return sleepers.contains { p in
            let s=p.stage
            return (wake || (!s.playbackPaused && !s.state.sleeping && !s.state.sleepRequested)) &&
                   s.skin.moments[cue.prop] != nil && s.fits(cue.prop)
        }
    }
    @objc private func rehearse(_ item:NSMenuItem) {
        guard !rest.stopped,let cue=Prompt(rawValue:item.tag),canRehearse(cue,wake:allAsleep) else { return }
        queued=cue
        if allAsleep {
            for member in sleepers { member.stage.wake() }
            if !solo { play.ask(.cards) }
        }
    }
    @objc private func linked(_ item:NSMenuItem) {
        if item===keys {
            inputs.typingEnabled.toggle()
            if !inputs.typingEnabled {
                play.echoes.clear()
                for member in players { member.stage.echoes.clear() }
                play.disable(.hammer)
            }
        }
        if item===media { inputs.mediaEnabled.toggle() }
        if item===heat { inputs.heatEnabled.toggle() }
        if item===surprises {
            show.surprises.toggle()
            prefs.set(!show.surprises,forKey:"Events.noSurprises")
        }
        if item===power {
            inputs.powerEnabled.toggle()
            if !inputs.powerEnabled { play.disable(.fan) }
        }
        if item===choose { inputs.choose() }
        if item===forget { inputs.forget() }
    }

    private var lead:Player { players.first { $0.id=="dali" }! }
    private func local(_ p:CGPoint)->CGPoint { CGPoint(x:p.x-Theatre.wing,y:102-p.y) }
    private func schedule() {
        poll?.invalidate()
        poll=nil
        guard !rest.stopped else { return }
        let interval:TimeInterval
        if solo && waiting==nil && grab==nil {
            guard visits.needsClock(active:sleepers.count) else { return }
            interval=visits.engaged ? 1.0/60 : 0.1
        } else { interval=1.0/120 }
        let timer=Timer(timeInterval:interval,target:self,selector:#selector(track),userInfo:nil,repeats:true)
        RunLoop.main.add(timer,forMode:.common)
        poll=timer
    }

    @objc private func track() {
        guard !rest.stopped else { return }
        if let g=grab {
            if !g.ended && NSEvent.pressedMouseButtons & 1 == 0 { finishDrag() }
            if solo && grab != nil { drag(panel.mouseLocationOutsideOfEventStream,ended:false) }
            return
        }
        if solo {
            if let job=waiting { gather(job) }
            else if let screen=NSScreen.screens.first {
                let wasBusy=visits.engaged
                visits.step(players.filter(\.active).map(\.participant),screen:screen.visibleFrame,idleTicks:6)
                airWindow.display(visits.air)
                if wasBusy != visits.engaged { schedule() }
            }
            return
        }
        play.point=local(panel.mouseLocationOutsideOfEventStream)
        let pass=play.hit(play.point)==nil && play.cloud(at:play.point)==nil
        if pass != panel.ignoresMouseEvents { panel.ignoresMouseEvents=pass }
    }

    func press(_ p:CGPoint) {
        if let cloud=play.cloud(at:local(p)) { exchange(cloud);return }
        guard !rest.stopped,grab==nil,let id=play.press(local(p)),let player=players.first(where:{$0.id==id}) else { return }
        let start=panel.convertPoint(toScreen:p)
        let base=play.footOrigin(id)
        grab=(player,start,CGPoint(x:center.x+Theatre.wing+base.x,y:center.y+base.y),start,false,false)
    }

    func drag(_ p:CGPoint,ended:Bool) {
        guard var g=grab,!g.ended else { return }
        let pt=panel.convertPoint(toScreen:p)
        if !g.dragged && hypot(pt.x-g.start.x,pt.y-g.start.y)<3 {
            if ended { grab=nil }
            return
        }
        if !g.dragged {
            g.dragged=true
            play.detach()
        }
        g.point=pt
        g.ended=ended
        if ended { panel.ignoresMouseEvents=true }
        grab=g
        if solo { continuePull() }
    }

    private func continuePull() {
        guard let g=grab,g.dragged else { return }
        g.actor.pull(to:g.point,from:g.start,anchor:g.origin,ended:g.ended)
        if g.ended { grab=nil; schedule() }
    }

    func finishDrag() {
        guard let g=grab else { return }
        if !g.dragged { grab=nil; return }
        grab?.ended=true
        panel.ignoresMouseEvents=true
        if solo { continuePull() }
    }

    private func separate(selecting:Bool=false) {
        guard !rest.stopped,!solo,play.clock.beat == .free else { return }
        courier.stop()
        solo=true
        panel.ignoresMouseEvents=true
        panel.orderOut(nil)
        stage.isPaused=true
        let available=selecting || players.contains { $0.active || (Theatre.company.contains($0.id) && prefs.object(forKey:$0.activeKey) as? Bool != false) }
        for p in players where Theatre.company.contains(p.id) {
            if p.id=="dali" { p.stage.setBox(prefs.bool(forKey:Preferences.box)) }
            if !available || prefs.object(forKey:p.activeKey) as? Bool != false || p===grab?.actor { p.enter() }
        }
        friends.makeRoom()
        continuePull()
        if !afterSplit.isEmpty {
            visits.request(afterSplit,ending:pendingEnding)
            afterSplit.removeAll()
        }
        schedule()
    }

    private func performJob(_ job:RehearsalClock.Job) {
        if job == .delivery || RehearsalClock.durations[job.rawValue] != nil {
            play.preview(job)
        } else { play.ask(job) }
    }

    private func gather(_ job:RehearsalClock.Job) {
        guard !rest.stopped else { return }
        if solo {
            let actors=players.filter { Theatre.company.contains($0.id) && $0.active }
            if waiting==nil {
                stopVisits()
                courier.stop()
                for p in actors { p.prepareForShow() }
                waiting=job
                schedule()
            }
            for p in actors where !p.stage.gathering || p.stage.state.boxEnabled || (p.stage.playbackPaused && p.busy) {
                p.prepareForShow()
            }
            guard !actors.contains(where: \.busy), grab==nil else { waiting=job; return }
            for p in actors { p.leave() }
            waiting=nil
            solo=false
            Workwear.restore(players.map(\.stage),at:play)
            play.resetTime()
            performJob(job)
            installTable()
            stage.isPaused=false
            panel.setFrameOrigin(center)
            friends.makeRoom()
            track()
            panel.orderFrontRegardless()
            schedule()
        } else if grab==nil {
            performJob(job)
        }
    }

    @objc private func job(_ sender:NSMenuItem) {
        guard !rest.stopped else { return }
        queued=nil
        afterSplit.removeAll()
        if sender===free && solo {
            for p in players { p.stage.endGather() }
            waiting=nil
            lead.stage.setBox(prefs.bool(forKey:Preferences.box))
            schedule()
            return
        }
        let target:RehearsalClock.Job
        if sender===hatch { target = .hatch }
        else if sender===delivery { target=play.events.nextTrial }
        else if sender===hammer { target = .hammer }
        else if sender===fan { target = .fan }
        else if sender===parcel { target = .parcel }
        else if sender===free { target = .free }
        else if sender===errand && !play.clock.walkingOut { target = .errand }
        else { target = .cards }
        if target != .free {
            // Calling the three back explicitly also makes the next split
            // usable after "only Xiaoman" or a partial solo roster.
            prefs.set(false,forKey:CrewPlan.preference)
            for p in players where Theatre.company.contains(p.id) { prefs.set(true,forKey:p.activeKey) }
        }
        gather(target)
    }
    @objc private func rate() { play.slow.toggle() }
    @objc private func enable() { play.interactive.toggle(); track() }
    private var sparksEnabled:Bool {
        players.first?.stage.sparks.enabled ?? Sparks.enabled(prefs.object(forKey:Sparks.preference) as? Bool,
            reduceMotion:NSWorkspace.shared.accessibilityDisplayShouldReduceMotion)
    }
    @objc private func toggleSparks() {
        let enabled = !sparksEnabled
        prefs.set(enabled,forKey:Sparks.preference)
        for player in players {
            player.stage.clearSparks()
            player.stage.sparks.enabled=enabled
        }
    }
    @objc private func cue(_ item:NSMenuItem) { play.gesture(item===yawn ? "aliu" : "laojiao") }
    private func workwear(_ player:Player)->Workwear? {
        Workwear(player.stage,active:player.active,table:solo ? nil:play)
    }

    @objc private func outfit(_ item:NSMenuItem) {
        guard !rest.stopped else { return }
        if item===shift {
            let people=players.compactMap(workwear)
            let look=Workwear.nextShift(people)
            for person in people { person.change(to:look) }
        } else if let player=member(item),let person=workwear(player) {
            person.change(to:person.next.skinID)
        }
        track()
    }

    func menuNeedsUpdate(_ menu:NSMenu) {
        guard play != nil,friends != nil else { return }
        friends.refresh()
        let job=waiting ?? play.clock.job
        cards.state=job == .cards ? .on : .off
        free.state=job == .free ? .on : .off
        errand.title=play.clock.walkingOut ? "叫大力归队" : "大力去拿工具"
        let resting=rest.stopped
        let freeToVisit = !resting && waiting==nil && grab==nil && afterSplit.isEmpty && !visits.engaged &&
            (solo || play.clock.job != .nap)
        for (kind,entry) in zip(Visit.allCases,invitations) {
            entry.isEnabled=freeToVisit && available(kind)
            if kind == .firefly {
                if !players.contains(where:{$0.id==kind.sender && $0.active}) { entry.title="萤火接力 · 先叫小满上场" }
                else if solo && !lead.active { entry.title="萤火接力 · 先叫大力上场" }
                else if solo,let guest=players.first(where:{$0.id==kind.sender}),
                        !Visits.haveRoom(guest.participant.origin,lead.participant.origin) { entry.title="萤火接力 · 把两人拉开些" }
                else { entry.title=kind.title }
            }
        }
        relay.isEnabled=freeToVisit && Visit.trio.allSatisfy(available)
        retort.isEnabled=freeToVisit && available(.plane)
        let inLine:Bool
        if solo,retort.isEnabled,let middle=players.first(where:{$0.id=="aliu" && $0.active}),
           let foreman=players.first(where:{$0.id=="laojiao" && $0.active}) {
            inLine=Visits.canReach(middle.participant.origin,from:lead.participant.origin,to:foreman.participant.origin)
        } else { inLine=true }
        snatch.title=inLine ? "纸飞机大战 · 阿溜半路截胡" : "截胡需把阿溜放在两人中间，三人站齐"
        snatch.isEnabled=inLine && retort.isEnabled && players.contains { p in
            p.id=="aliu" && p.stage.acceptsVisits && (solo ? p.active : prefs.object(forKey:p.activeKey) as? Bool != false)
        }
        spontaneous.state=visits.automatic ? .on : .off
        snooze.title=everyoneAsleep ? "叫醒大家" : "全员午睡"
        snooze.isEnabled = !rest.friendsStopped && (friends.only || !solo || !sleepers.isEmpty) && waiting==nil
        pauseWork.title=rest.causes.contains(.manual) ? "继续开工" : "收工"
        keys.state=inputs.typingEnabled ? .on : .off
        power.state=inputs.powerEnabled ? .on : .off
        media.state=inputs.mediaEnabled ? .on : .off
        heat.state=inputs.heatEnabled ? .on : .off
        surprises.state=show.surprises ? .on : .off
        sparks.state=sparksEnabled ? .on : .off
        replay.title=queued.map { "已点播 · "+$0.title } ?? "点播小剧场"
        replay.isEnabled = !resting && waiting==nil && grab==nil &&
            (!solo || sleepers.contains { !$0.stage.playbackPaused || allAsleep })
        for item in replay.submenu?.items ?? [] {
            guard item.action == #selector(rehearse(_:)),let cue=Prompt(rawValue:item.tag) else {continue}
            item.isEnabled=canRehearse(cue,wake:allAsleep)
            item.title=cue.title+(item.isEnabled ? "" : " · 先把人拉开些")
        }
        let gathered = !solo || Theatre.company.allSatisfy { id in sleepers.contains { $0.id==id } }
        hatch.isEnabled=replay.isEnabled && !play.clock.performing && !visits.engaged && gathered
        if !gathered { hatch.title="今天谁带娃 · 先叫齐三人" }
        else if !play.interactive { hatch.title="今天谁带娃 · 自动选人" }
        else { hatch.title=play.clock.choosing ? "蛋落谁家？点一个工友" : "今天谁带娃 · 蛋弹起时点人" }
        choose.title=inputs.inaccessible ? "文件夹不可用，重新选择…" :
            (inputs.folder == nil ? "选择来货文件夹…" : "更换来货文件夹…")
        forget.isHidden=inputs.folder==nil && !inputs.inaccessible
        let titles:[RehearsalClock.Job:String]=[.delivery:"阿溜搭便车",.evict:"拎下阿溜",.cart:"小车出场",
                                               .haul:"推车送货",.stow:"阿溜躺一会儿"]
        let preview=play.events.preview
        let title=preview.flatMap { titles[$0] } ?? titles[play.events.nextTrial]!
        delivery.title="试送一箱 · "+title
        delivery.state=preview?.isLarge == true ? .on : .off
        for item in [cards,free,errand,half,interaction,watch,yawn] { item.isEnabled = !resting }
        sample.isEnabled = !resting && !play.clock.performing && grab==nil
        delivery.isEnabled=sample.isEnabled
        yawn.isHidden=play.clock.beat != .errand
        watch.isHidden=yawn.isHidden
        let people=players.compactMap(workwear)
        shift.isHidden=people.isEmpty
        shift.title=Workwear.nextShift(people)=="night" ? "当班工友换上夜班装":"当班工友换回日班装"
        half.isHidden=solo
        interaction.isHidden=solo
        interaction.state=play.interactive ? .on : .off
        half.state=play.slow ? .on : .off
        stageSettings.isHidden=solo
        stageSettings.isEnabled=parked==nil
        var present=0
        let unlocked=canSelectCrew
        for row in attendees {
            let p=row.player
            p.refreshMenu()
            let info=CrewMember(p.stage,active:p.active,table:solo ? nil:play,stopped:resting)
            if info.onDuty { present+=1 }
            row.entry.title=info.title
            row.entry.image=row.portraits[info.skin]
            if let person=workwear(p),person.group != nil {
                let next=person.next
                row.costume.title=info.name+(person.atNight ? "换回":"换上")+next.title
                row.costume.image=row.portraits[next.skinID]
                row.costume.isHidden=false
                row.costume.isEnabled = !resting
            } else { row.costume.isHidden=true }
            row.entry.state=info.onDuty ? .on:.off
            row.locate.title=info.locateTitle
            row.locate.isHidden = !info.onDuty
            row.locate.isEnabled=info.canLocate
            row.toggle.title=info.toggleTitle
            row.toggle.isHidden = !solo && Theatre.company.contains(p.id)
            row.toggle.isEnabled=canToggle(p)
            if solo && p.active && sleepers.count==1 { row.toggle.title+=" · 至少留一位" }
            else if !row.toggle.isEnabled { row.toggle.title+=" · 等动作结束" }
            row.only.isEnabled=unlocked && !(solo && p.active && sleepers.count==1)
            row.only.title="只看"+info.name+(unlocked ? "" : " · 等动作结束")
            row.settings.isHidden = !info.individual
        }
        crew.isEnabled = !resting
        crew.title=resting ? "工友名单" : "工友名单 · \(present) 人当班"
        everyone.isEnabled=unlocked && (!solo || present<players.count)
        if rest.friendsStopped { hint.title="已收工，恢复后不补演" }
        else if friends.only {
            hint.title=everyoneAsleep ? "点小动物叫醒它":"轻点、双击或拖动小动物。工友可在窗边朋友里叫回"
            crew.title="工友名单 · 暂时休息"
        }
        else if allAsleep { hint.title=present==1 ? "点小人叫醒，想换梦就点梦泡":"点梦泡换梦，点小人叫醒" }
        else if present==1 { hint.title="双击玩绝招，想找搭档就打开工友名单" }
        else { hint.title=solo ? "⌥ 点人串门，双击玩绝招，起手再点加码" : "靠近抓现行，拖走一个就能各自活动" }
    }

    private func member(_ item:NSMenuItem)->Player? {
        guard let key=item.representedObject as? String else { return nil }
        return players.first { $0.stage.actor.actorID==key }
    }

    @objc private func pointOut(_ item:NSMenuItem) {
        guard !rest.stopped,let p=member(item) else { return }
        let info=CrewMember(p.stage,active:p.active,table:solo ? nil:play,stopped:false)
        guard info.canLocate else { return }
        play.locator.clear()
        for person in players { person.stage.dismissLocator() }
        if info.individual { p.stage.locate() }
        else { play.locator.show(p.id) }
    }

    private func canToggle(_ p:Player)->Bool {
        guard !rest.stopped,waiting==nil,grab==nil,afterSplit.isEmpty,!visits.engaged,
              solo || !Theatre.company.contains(p.id) else { return false }
        return !p.active || ((!solo || sleepers.count>1) && CrewMember.canLeave(p.stage))
    }

    private var canSelectCrew:Bool {
        guard !rest.stopped,waiting==nil,grab==nil,afterSplit.isEmpty,!visits.engaged,
              CrewMember.canSplit(solo ? nil:play) else { return false }
        return sleepers.allSatisfy { CrewMember.canLeave($0.stage) }
    }

    @objc private func selectCrew(_ item:NSMenuItem) {
        guard canSelectCrew else { return }
        let one=member(item)
        guard item===everyone || one != nil else { return }
        queued=nil
        courier.stop()
        for p in players { prefs.set(one==nil || p===one,forKey:p.activeKey) }
        prefs.set(true,forKey:CrewPlan.preference)
        // Switching from the table uses its safe hand-off before opening any
        // solo panels. Only the explicitly selected actors may enter.
        if !solo {
            play.detach()
            separate(selecting:true)
        }
        for p in players {
            let selected=one==nil || p===one
            if selected && !p.active { p.enter() }
            if !selected && p.active { p.leave() }
        }
        if let one { one.stage.locate() }
        friends.makeRoom()
        schedule()
        pocket?.refresh()
    }

    @objc private func togglePlayer(_ item:NSMenuItem) {
        guard let p=member(item),canToggle(p) else { return }
        courier.stop()
        if p.active { p.leave() } else { p.enter() }
        prefs.set(p.active,forKey:p.activeKey)
        if solo { prefs.set(true,forKey:CrewPlan.preference) }
        friends.makeRoom()
        schedule()
        pocket?.refresh()
    }

    func applicationDidChangeScreenParameters(_ notification:Notification) {
        guard status != nil,!rest.friendsStopped else { return }
        guard !rest.stopped else { friends.screenChanged();return }
        courier.stop()
        stopVisits()
        schedule()
        finishDrag()
        panel?.setFrameOrigin(center)
        for p in players { p.screenChanged() }
        friends.screenChanged()
    }

    @objc private func quit() { NSApp.terminate(nil) }
}

@main
private struct VisitLive {
    @MainActor static func main() {
        let application=NSApplication.shared
        let company=Company()
        application.setActivationPolicy(.accessory)
        application.delegate=company
        withExtendedLifetime(company) { application.run() }
    }
}
