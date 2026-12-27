import SpriteKit

// A transparent margin on the left lets either 306 pt performance share
// a fixed foot pivot. Changing direction never moves the window a frame early.
private let canvasSize = CGSize(width:2*Placement.panelSize.width,height:2*Placement.performanceHeight)


// All sprite positions are in 2× asset pixels. The view maps them to desktop points.
final class Stage: SKScene, SKViewDelegate {
    let actor: ActorPackage
    private(set) var skin: Skin
    private(set) var waiting: Skin?
    private var requiresRelease=false
    var clip: Clip { skin.atlas.clip }
    var onSkinChange: (String) -> Void = { _ in }
    private let cast = SKNode()
    private let worker = SKSpriteNode()
    private let crate = SKSpriteNode()
    private let shade = SKSpriteNode()
    private let grip = SKSpriteNode()
    private let arrow = SKSpriteNode()
    private let prompt, caught: SKTexture
    private let snores = [SKSpriteNode(),SKSpriteNode()]
    private let pupils = [SKSpriteNode(),SKSpriteNode()]
    private var previousTime: TimeInterval?
    private var displayed = -1
    private var needsWorkerTexture=false
    private(set) var boxOpacity: CGFloat
    private var pressPoint: CGPoint?
    private var moved=false
    private var tapEligible=false
    private var cap:CGPoint?
    private var contact: (x:Int,y:Int,left:Bool,start:TimeInterval?)?
    private let glint=SKSpriteNode()
    var feedbackVisible: Bool { !glint.isHidden }
    var pressed: Bool { pressPoint != nil }
    var wide: Bool { state.needsSpace || boxOpacity>0 }
    // A crate still waiting for room must not pull a fresh grab away from the cursor.
    var dragWide: Bool { !state.atHome || boxOpacity>0 }
    let toy=SoloToy()
    private(set) var palm:PalmLight?
    let echoes=KeyEcho()
    let locator=Locator()
    let sparks=Sparks()
    var neighborGap:()->CGFloat = { .infinity }
    func fits(_ key:Moment)->Bool {
        neighborGap()>=(key == .heat ? 136 : key == .type ? 92 : 106)
    }
    private(set) var manualNap=false
    var availableForMoment:Bool {
        hearsKeys && !pendingToy && !toy.playing && !toy.recovering && !pressed && state.canPlay &&
        state.motion == .home && route == nil && !state.expectingPartner &&
        !state.watchingPlane && !skin.moments.isEmpty
    }
    var hearsKeys:Bool {
        !gathering && !playbackPaused && !state.sleeping && !state.sleepRequested &&
        !state.dragging && !skin.moments.isEmpty
    }
    @discardableResult func react(_ act:Act)->Bool {
        guard availableForMoment,fits(act.key),let book=skin.moments[act.key] else { return false }
        nextPlay=max(nextPlay,state.time+10)
        toy.begin(book,moment:act.key)
        if act.twist { toy.boost() }
        presentPose()
        return true
    }
    let dream:DreamBubble
    private var pendingToy=false
    private var synced=false
    var visitReady:Bool {
        acceptsVisits && !pendingToy && !toy.playing && !toy.recovering && !pressed &&
        state.canPlay && state.motion == .home && route == nil
    }
    var acceptsVisits:Bool {
        palm==nil && !gathering && !playbackPaused && !state.sleeping && !state.sleepRequested &&
        !state.dragging && !state.called && state.pointerEnabled && (skin.visits != nil || !skin.lantern.isEmpty)
    }
    var canLight:Bool {
        visitReady && !state.expectingPartner && !state.watchingPlane && skin.lantern[.sender] != nil
    }
    func releaseLight(_ air:AirScene) {
        guard canLight,let launch=skin.lantern[.sender] else { return }
        clearSparks()
        let light=PalmLight(air:air,socket:launch.socket,left:state.facingLeft)
        palm=light
        cast.addChild(light)
        state.expectingPartner=true
        nextPlay=max(nextPlay,state.time+9)
        toy.begin(launch.book,role:.sender,visit:.firefly)
        presentPose()
    }
    func stopLight() {
        guard let light=palm else { return }
        refreshStill()
        state.expectingPartner=false
        state.paperSight=nil
        state.face(left:light.left)
        if light.phase == .hand && toy.role == .sender { toy.withdraw(skin) }
        light.removeFromParent()
        palm=nil
        nextPlay=max(nextPlay,state.time+6)
    }
    func beginVisit(_ role:VisitRole,of kind:Visit?=nil,at time:Double=0) {
        guard let book=skin.visitClip(role,for:kind)?.book else { return }
        synced=true
        nextPlay=max(nextPlay,state.time+9)
        toy.begin(book,role:role,at:time,visit:kind)
        presentPose()
    }
    func stepVisit(_ dt:Double) {
        guard synced,toy.role != nil,!playbackPaused else { return }
        toy.advance(dt,skin:skin)
        presentPose()
    }
    func leaveVisit(withdraw:Bool) {
        if withdraw && synced { toy.withdraw(skin) }
        synced=false
        state.expectingPartner=false
        presentPose()
    }
    private(set) var gathering=false
    private var restorePause=false
    private var nextPlay:Double
    var state: Interaction
    var pointer: () -> CGPoint = { .init(x: -800, y: -800) }

    // Move the window only while both boots are in the air. A longer
    // correction takes two short hops, with a planted landing between them.
    private var route: (from: CGPoint, to: CGPoint)?
    private var leg: (from: CGPoint, to: CGPoint)?
    private(set) var adjustedOrigin: CGPoint?
    var movePanel: (CGPoint) -> Void = { _ in }
    var onCompact: () -> Void = {}
    var onTurn: () -> Void = {}

    func face(left: Bool) {
        if let palm {
            if left==palm.left { return }
            stopLight()
        }
        state.face(left:left)
    }
    func cancelRelocation() {
        route=nil
        leg=nil
        state.relocating=false
        adjustedOrigin=nil
    }
    func makeRoom(from: CGPoint, to: CGPoint) {
        // Rapid toggles can retarget the next landing, never halt a jump in midair.
        if let leg {
            route=(leg.to,to)
            return
        }
        cancelRelocation()
        guard from != to else { return }
        stopLight()
        route=(from,to)
        state.relocating=true
    }

    private func prepareHop() {
        guard let path=route, !pressed, !state.turning, state.motion == .home else { return }
        let distance=path.to.x-path.from.x
        let hops=max(1,ceil(abs(distance)/114))
        let landing=CGPoint(x:(path.from.x+distance/hops).rounded(),y:path.to.y)
        leg=(path.from,landing)
        state.startHop(forward:(distance>0) != state.facingLeft)
    }

    private func advanceHop() {
        guard let leg, let path=route, state.hopping else { return }
        let u=state.flight
        if u<=0 { return }
        let p=CGPoint(x:(leg.from.x+(leg.to.x-leg.from.x)*u).rounded(),
                      y:(leg.from.y+(leg.to.y-leg.from.y)*u).rounded())
        if p != adjustedOrigin {
            adjustedOrigin=p
            movePanel(p)
        }
        if u>=1 {
            self.leg=nil
            route=p == path.to ? nil : (p,path.to)
            state.relocating=route != nil
        }
    }

    var rememberPartner: () -> Void = {}

    convenience init(resources: URL, showBox: Bool = false, facingLeft: Bool = false, knowsPartner: Bool = false,
                     choose: @escaping (ClosedRange<Double>) -> Double = { Double.random(in:$0) }) throws {
        let cast=try Cast(resources:resources)
        self.init(actor:cast.actors[0],props:cast.props,showBox:showBox,facingLeft:facingLeft,
                  knowsPartner:knowsPartner,choose:choose)
    }

    init(actor: ActorPackage, props: Props, skinID: String? = nil, showBox: Bool = false,
         facingLeft: Bool = false, knowsPartner: Bool = false,
         choose: @escaping (ClosedRange<Double>) -> Double = { Double.random(in:$0) }) {
        self.actor=actor
        dream=DreamBubble(actor.characterID,book:props.dreams)
        nextPlay=actor.firstShow
        skin=actor.skin(skinID) ?? actor.standard
        let spec=skin.atlas.clip
        let visible=actor.hasCrate && showBox
        boxOpacity=visible ? 1 : 0
        state=Interaction(clips:spec.clips,behavior:actor.behavior,showBox:visible,
                          facingLeft:facingLeft,knowsPartner:knowsPartner,choose:choose)
        prompt=props.up
        caught=props.caught
        super.init(size: canvasSize)
        scaleMode = .aspectFit
        backgroundColor = .clear
        addChild(locator)
        addChild(cast)
        cast.addChild(toy)
        cast.addChild(sparks)
        echoes.position=CGPoint(x:2*Placement.pivot,y:215)
        cast.addChild(echoes)
        addChild(dream)

        func place(_ node: SKSpriteNode,_ image: SKTexture,_ x: CGFloat,_ z: CGFloat) {
            node.texture=image
            node.size=image.size()
            node.anchorPoint=CGPoint(x:0,y:1)
            node.position=CGPoint(x:x,y:204)
            node.zPosition=z
            cast.addChild(node)
        }
        place(shade,props.shade,348,0)
        place(crate,props.crate,348,1)
        place(worker,skin.atlas.frames[0],0,2)
        worker.size=CGSize(width:spec.w,height:spec.h)
        for pupil in pupils {
            place(pupil,props.eye,0,3)
            pupil.anchorPoint=CGPoint(x:0.5,y:0.5)
        }
        for z in snores {
            place(z,props.sleep,0,3)
            z.anchorPoint=CGPoint(x:0.5,y:0.5)
        }
        place(grip,props.grip,578,3)
        place(arrow,prompt,574,4)
        glint.isHidden=true
        glint.name="contact"
        glint.zPosition=99
        cast.addChild(glint)
        presentPose()
    }

    required init?(coder: NSCoder) { fatalError("Use init(resources:)") }

    // Start all actors' pixel work inside the same menu action. The actual
    // selections, including changes that must wait for release, stay in wear.
    func prepareWear(_ skinID:String) {
        guard skinID != skin.skinID,!toy.recovering,let next=actor.skin(skinID) else { return }
        if toy.playing { toy.prepareWear(next);return }
        next.atlas.frames.prepareFrame(state.index)
    }

    // An accepted selection replaces any pending one. Re-selecting the current
    // outfit cancels a pending change. No input, motion or clock is reset.
    @discardableResult func wear(_ skinID: String) -> Bool {
        guard let next=actor.skin(skinID) else { return false }
        if palm != nil,next.lantern[.sender] == nil { stopLight() }
        waiting=next.skinID==skin.skinID ? nil : next
        requiresRelease = skin.rig != next.rig || skin.atlas.anchors != next.atlas.anchors
        presentPose()
        return true
    }

    private func presentPose() {
        refreshStill()
        if let next=waiting,!toy.recovering {
            let released=state.motion == .back || state.motion == .home || state.motion == .thumb
            if !requiresRelease || (released && state.liftPixels==0 && !state.grabbed && !state.dragging) {
                skin=next
                waiting=nil
                displayed = -1
                if toy.playing { toy.advance(0,skin:skin) }
                onSkinChange(next.skinID)
            }
        }
        let left=state.facingLeft
        cast.xScale=left ? -1 : 1
        cast.position.x=2*(left ? Placement.size.width : Placement.extensionWidth)
        worker.isHidden=toy.playing || toy.recovering
        let index=state.index
        if displayed != index {
            let feet=skin.atlas.anchors[index]
            echoes.position.x=((feet[0][0]+feet[1][0])/2+9).rounded()
            needsWorkerTexture=true
            worker.position.x=clip.x[index]
            displayed=index
        }
        // The pickup and performance layers replace the whole body.
        // Advance their anchors as usual and resolve the actual outfit
        // when visible, even if the pose number itself has not changed.
        if needsWorkerTexture && !worker.isHidden {
            worker.texture=skin.atlas.frames[index]
            needsWorkerTexture=false
        }
        if !worker.isHidden && !playbackPaused {
            let next=state.nextPose
            if next != index { skin.atlas.frames.prepareFrame(next) }
        }
        for (i,iris) in pupils.enumerated() {
            iris.isHidden = worker.isHidden || index >= clip.eyes.count
            if !iris.isHidden {
                let eye=clip.eyes[index]
                let h=eye[4], w = i == 0 ? 1.0 : 0.8
                iris.size=CGSize(width:10*w,height:10*h)
                iris.position=CGPoint(x:(eye[i*2]+2*state.gaze.x*w).rounded(),
                                      y:204-(eye[i*2+1]+2*h*state.gaze.y).rounded())
            }
        }
        dream.show(age:state.dreamAge,x:Placement.extensionWidth+Placement.pivot)
        for (i,z) in snores.enumerated() {
            let phase=(state.snore ?? -1)-Double(i)*0.50
            z.isHidden=phase < 0
            if z.isHidden { continue }
            let u=phase.truncatingRemainder(dividingBy:1)
            z.alpha=min(1,u*6,(1-u)*4)
            z.position=CGPoint(x:(179+u*30+3*sin(u*6)).rounded(),y:(132+52*u).rounded())
            z.setScale((11+13*u).rounded()/24)
            // Keep the Z readable when its position is reflected.
            if left { z.xScale = -z.xScale }
        }
        let lift=CGFloat(state.liftPixels)
        crate.position.y = 204+lift
        crate.alpha=boxOpacity
        shade.alpha=boxOpacity*(1-lift*0.015)
        let icon = state.grabbed ? caught : prompt
        if arrow.texture !== icon { arrow.texture = icon }
        arrow.position.y=(204-94+lift+2*state.bob).rounded()
        arrow.alpha=boxOpacity*state.cue*max(0,1-lift/12)
        grip.position.y=204-152+lift
        grip.alpha=boxOpacity*state.cue*(state.grabbed ? 1 : 0.72)
        sparks.update(state,skin:skin)
    }

    // A double click can follow a short single-tap reaction. Keep just one
    // request, and begin it after the planted frame rather than cutting a pose.
    func perform() {
        guard palm==nil,!gathering,skin.toy != nil,!state.dragging,!state.relocating,state.atHome else { return }
        clearSparks()
        if playbackPaused { pause(false) }
        if toy.playing { toy.boost();return }
        state.wake()
        pendingToy=true
        startToy()
    }
    func sleep(delay:Int=0) {
        guard !gathering else { return }
        stopLight()
        manualNap=true
        clearSparks()
        echoes.clear()
        pendingToy=false
        state.requestSleep(delay:delay)
        if playbackPaused { pause(false) }
    }
    func wake() {
        manualNap=false
        state.wake()
        if playbackPaused { pause(false) }
        dream.dismiss()
    }
    func prepareToGather() {
        stopLight()
        echoes.clear()
        clearSparks()
        gathering=true
        pendingToy=false
        if playbackPaused && (toy.playing || state.motion == .nap || state.motion == .wake || !state.atHome) {
            restorePause=true
            pause(false)
        }
        state.wake()
        dream.dismiss()
    }
    func endGather() {
        gathering=false
        if restorePause { pause(true) }
        restorePause=false
    }
    private func startToy() {
        guard !gathering,!state.expectingPartner,let book=skin.toy,state.canPlay,!pressed,!toy.playing else { return }
        guard pendingToy || (!state.watchingPlane && state.time>=nextPlay && !state.looking && !state.boxEnabled) else { return }
        pendingToy=false
        nextPlay=state.time+Double.random(in:35...52)
        toy.begin(book)
        presentPose()
    }

    // These entry points are shared by the panel and the offscreen input tests.
    // The press is latched until a render tick, even for down/up in one frame.
    @discardableResult func press(at point: CGPoint) -> Bool {
        guard !pressed, hit(point) else { return false }
        clearSparks()
        nextPlay=max(nextPlay,state.time+8)
        pressPoint=point
        tapEligible=state.canTap && !playbackPaused && palm==nil
        moved=false
        if !playbackPaused {
            dream.dismiss()
            state.contact(at:point)
            let x=sourceColumn(point)-Int(clip.x[displayed])
            contact=(x,Int(floor(point.y*2)),state.facingLeft,nil)
            if sparks.enabled,tapEligible,!toy.playing,!toy.recovering,!gathering,
               skin.rig=="worker",displayed<clip.eyes.count {
                let eye=clip.eyes[displayed]
                let column=CGFloat(sourceColumn(point))
                if Helmet.contains(x:column-eye[0],y:floor(point.y*2)-eye[1]) {
                    cap=CGPoint(x:min(eye[0]+29,max(eye[0]-35,column)),y:204-eye[1]+49)
                }
            }
        }
        return true
    }

    func drag(by dx: CGFloat) {
        guard pressed else { return }
        if !moved {
            cancelRelocation()
            moved=true
            pendingToy=false
            if !playbackPaused { stopLight() }
            if toy.playing && !playbackPaused { toy.interrupt(); presentPose() }
            if !playbackPaused { state.beginDrag() }
        }
        state.dragBy(dx)
    }

    var joinVisit:(Stage)->Bool = { _ in false }
    func release(at point: CGPoint, cancel: Bool = false, double:Bool=false) {
        guard let start=pressPoint else { return }
        pressPoint=nil
        if moved {
            state.endDrag(at:point)
            if !cancel,!playbackPaused,!gathering,state.pointerEnabled,skin.rig=="worker",
               state.motion == .pickup || state.motion == .swing { sparks.drop() }
        }
        else if !cancel && !playbackPaused && (double || !joinVisit(self)) {
            if toy.playing { toy.boost() }
            else if double && skin.toy != nil { perform() }
            else if tapEligible {
                state.tap(at:start)
                if !double,let cap,state.motion == .tapHead { sparks.knock(cap,art:skin.art) }
            }
        }
        cap=nil
        if cancel { clearContact();clearSparks() }
        moved=false
    }

    func clearSparks() {
        cap=nil
        sparks.clear()
    }

    private func sourceColumn(_ point: CGPoint) -> Int {
        let column=Int(floor(2*point.x))
        return state.facingLeft ? Int(4*Placement.pivot)-1-column : column
    }

    func hit(_ point: CGPoint) -> Bool {
        guard state.pointerEnabled, displayed>=0 else { return false }
        return ink(sourceColumn(point)-Int(clip.x[displayed]),Int(floor(2*point.y)))
    }

    private func ink(_ x: Int,_ y: Int) -> Bool {
        if toy.recovering { return toy.bodyHit(x+Int(clip.x[displayed]),y) }
        if toy.playing { return toy.hit(x+Int(clip.x[displayed]),y) }
        guard (0..<clip.w).contains(x),(0..<clip.h).contains(y) else { return false }
        let bit=(displayed*clip.h+y)*clip.w+x
        return (skin.atlas.masks[bit/8] & (1 << (bit%8))) != 0
    }

    private func clearContact() {
        contact=nil
        glint.isHidden=true
    }

    // A small pixel highlight on the actual ink, never the transparent margin,
    // shadow or crate. This cue runs in real time, independently of playback speed.
    private func showContact(_ now: TimeInterval) {
        guard var touch=contact else { return }
        guard state.pointerEnabled else { clearContact(); return }
        if touch.start == nil { touch.start=now; contact=touch }
        let age=(now-touch.start!)*60
        guard age<12 else { clearContact(); return }
        let u=age/12
        let radius=7+Int(14*(1-(1-u)*(1-u)))
        let side=56, mid=side/2
        let x=touch.left == state.facingLeft ? touch.x : 4*Int(Placement.pivot)-1-touch.x-2*Int(clip.x[displayed])
        let y=touch.y
        var pixels=Data(count:side*side*4)
        pixels.withUnsafeMutableBytes { (raw: UnsafeMutableRawBufferPointer) in
            let bytes=raw.bindMemory(to:UInt8.self)
            for j in 0..<side {
                let dy=abs(j-mid)
                for i in 0..<side {
                    let dx=abs(i-mid)
                    let along=max(dx,dy), across=min(dx,dy)
                    let ray=along-radius
                    let lit=(0...6).contains(ray) && across <= (ray<4 ? 2 : 1)
                    let edge=(-1...7).contains(ray) && across <= (ray<4 ? 3 : 2)
                    let falloff=dx*dx+dy*dy
                    guard edge || falloff<169, ink(x+i-mid,y+j-mid) else { continue }
                    let k=(j*side+i)*4
                    let rgb:(Int,Int,Int), a:Int
                    if lit {
                        rgb=across<2 ? (255,251,197) : (255,178,42)
                        a=241
                    } else if edge {
                        rgb=(116,57,36)
                        a=180
                    } else {
                        rgb=(255,218,105)
                        a=Int(Double(169-falloff)*0.75*(1-u))
                    }
                    bytes[k]=UInt8(rgb.0*a/255)
                    bytes[k+1]=UInt8(rgb.1*a/255)
                    bytes[k+2]=UInt8(rgb.2*a/255)
                    bytes[k+3]=UInt8(a)
                }
            }
        }
        guard let provider=CGDataProvider(data:pixels as CFData),
              let image=CGImage(width:side,height:side,bitsPerComponent:8,bitsPerPixel:32,
                                bytesPerRow:side*4,space:CGColorSpaceCreateDeviceRGB(),
                                bitmapInfo:CGBitmapInfo(rawValue:CGImageAlphaInfo.premultipliedLast.rawValue),
                                provider:provider,decode:nil,shouldInterpolate:false,intent:.defaultIntent)
            else { clearContact(); return }
        let texture=FrameSource.texture(cgImage:image)
        texture.filteringMode = .nearest
        glint.texture=texture
        glint.size=texture.size()
        glint.position=CGPoint(x:Int(clip.x[displayed])+x,y:clip.h-y)
        glint.alpha=min(1,(1-u)*1.55)
        glint.isHidden=false
    }

    func setBox(_ visible: Bool) {
        guard actor.hasCrate else { return }
        state.setBox(visible)
        defer { nextPlay=max(nextPlay,state.time+8) }
        if !visible && leg == nil { cancelRelocation() }
        guard playbackPaused else { return }
        // A paused scene has no future display tick. Settle an interrupted job
        // privately, then draw only its safe end pose without resuming playback.
        if !visible && state.needsSpace {
            state.endDrag(at:CGPoint(x:-800,y:-800))
            let known=state.personality.knowsPartner
            let slow=state.slow
            state.slow=false
            while state.needsSpace {
                state.tick(point:CGPoint(x:-800,y:-800),interval:1/clip.fps,hz:clip.fps)
            }
            state.slow=slow
            if !known && state.personality.knowsPartner { rememberPartner() }
        }
        boxOpacity=visible && state.needsCrate ? 1 : 0
        presentPose()
    }

    private(set) var playbackPaused = false

    // Leave the existing cadence in place for control changes. A paused
    // worker can keep its last drawable until there is something new to show.
    private var pendingStill=false
    var requestFrame:()->Void = {}
    func refreshStill() {
        if playbackPaused { pendingStill=true;requestFrame() }
    }
    var needsFrame:Bool { !playbackPaused || pendingStill || locator.target != nil }
    func view(_ view:SKView,shouldRenderAtTime time:TimeInterval)->Bool {
        needsFrame
    }

    func resetForRest() {
        stopLight()
        dismissLocator()
        clearSparks()
        manualNap=false
        echoes.clear()
        endGather()
        cancelRelocation()
        clearContact()
        previousTime=nil
        pressPoint=nil
        let old=state
        synced=false
        toy.end()
        toy.clearTools()
        pendingToy=false
        nextPlay=actor.firstShow
        dream.clear()
        dream.discardFade()
        state=Interaction(clips:clip.clips,behavior:actor.behavior,showBox:old.boxEnabled,
                          facingLeft:old.facingLeft,knowsPartner:old.personality.knowsPartner)
        state.slow=old.slow
        state.setPointer(old.pointerEnabled)
        boxOpacity=state.boxEnabled ? 1 : 0
        presentPose()
    }

    func pause(_ paused: Bool) {
        previousTime=nil
        if paused { echoes.clear() }
        if paused { clearContact();clearSparks() }
        dream.isPaused=paused
        self.playbackPaused = paused
        pendingStill=paused
        requestFrame()
        view?.preferredFramesPerSecond=displayRate
    }

    var displayRate:Int { playbackPaused && locator.target==nil ? 10 : Int(clip.fps.rounded()) }
    func locate() {
        locator.show(actor.actorID)
        requestFrame()
        if playbackPaused { view?.preferredFramesPerSecond=displayRate }
    }
    func dismissLocator() {
        guard locator.target != nil else { return }
        locator.clear()
        refreshStill()
        if playbackPaused { view?.preferredFramesPerSecond=displayRate }
    }

    override func update(_ currentTime: TimeInterval) {
        pendingStill=false
        defer {
            if locator.target != nil {
                let x:CGFloat=state.sleeping ? (state.facingLeft ? 43 : -43):0
                let y:CGFloat=state.sleeping ? 198:toy.playing ? 282:237
                // The last turning pose has already planted the mirrored
                // boot. Its helmet stays centred on the fixed stage pivot.
                let foot=state.motion == .turn ? 2*Placement.pivot:echoes.position.x
                let center=cast.convert(CGPoint(x:foot,y:0),to:self)
                locator.update(currentTime,at:center,offset:CGPoint(x:x,y:y))
                if playbackPaused && locator.target==nil { view?.preferredFramesPerSecond=displayRate }
            }
        }
        guard !playbackPaused else { return }
        let dt=currentTime-(previousTime ?? currentTime)
        previousTime=currentTime
        if hearsKeys { echoes.advance(max(0,dt)*60) } else { echoes.clear() }
        if !state.sleeping && !state.sleepRequested { manualNap=false }

        let elapsed=min(1,max(0,dt*clip.fps))*(state.slow ? 0.5 : 1)
        defer {
            if let palm,!palm.advance(dt*clip.fps>=0.75 ? (state.slow ? 0.5 : 1) : elapsed,in:self) {
                stopLight()
            }
        }
        dream.releaseFrame(elapsed)
        toy.settle(dt*clip.fps>=0.75 ? (state.slow ? 0.5 : 1) : elapsed)
        if toy.playing {
            let ticks=dt*clip.fps
            if !synced || toy.role==nil {
                toy.advance(max(0,ticks>=0.75 ? 1 : ticks)*(state.slow ? 0.5 : 1),skin:skin,echo:echoes)
            }
            presentPose()
            showContact(currentTime)
            return
        }
        let wasWide=wide
        let wasTurning=state.turning
        prepareHop()
        let point = state.pointerEnabled ? (pressPoint ?? pointer()) : CGPoint(x: -800, y: -800)
        let known=state.personality.knowsPartner
        if gathering { state.wake() }
        state.tick(point:point,interval:dt,hz:clip.fps)
        advanceHop()
        if state.boxEnabled || !state.atHome || state.dragging || state.sleeping || pressed {
            nextPlay=max(nextPlay,state.time+8)
        }
        startToy()
        if !known && state.personality.knowsPartner { rememberPartner() }
        let fade=min(1.0/60,max(0,dt)) * 7.5 * (state.slow ? 0.5 : 1)
        let changed=wasTurning && !state.turning
        let reveal=state.needsCrate && !changed && route == nil && !state.hopping && (!pressed || boxOpacity>0)
        boxOpacity=max(0,min(1,boxOpacity+(reveal ? fade : -fade)))
        if boxOpacity < 0.00001 { boxOpacity=0 }
        if boxOpacity > 0.99999 { boxOpacity=1 }
        if changed { onTurn() }
        else if wasWide && !wide { onCompact() }
        presentPose()
        showContact(currentTime)
    }
}
