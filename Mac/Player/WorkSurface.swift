import AppKit
import SpriteKit

// Shared by the window and the offscreen checks. A presentation never
// advances the actor clock. Pause and a move to another display use the
// current pose, including any in-flight prop or pointer interaction.
@MainActor final class WorkPlane {
    let layer=CALayer()
    private let canvas=SceneCanvas()
    private var revision:Int?

    init() {
        layer.contentsScale=2
        layer.minificationFilter = .nearest
        layer.magnificationFilter = .nearest
        layer.isOpaque=false
        layer.actions=["contents":NSNull()]
    }
    func present(_ scene:SKScene,scale:CGFloat)->Bool {
        guard scale==2,layer.contentsScale==2,canvas.project(scene,scale:scale),
              let image=canvas.image,image.width==Int(scene.size.width),
              image.height==Int(scene.size.height) else { return false }
        if revision != canvas.revision || layer.contents==nil {
            layer.contents=image
            revision=canvas.revision
        }
        return true
    }
    func clear() {
        layer.contents=nil
        revision=nil
        canvas.clear()
    }
}

// Leave hit testing in the existing sibling input view. Only one view
// owns playback at a time, including while the panel changes displays.
@MainActor final class WorkSurface:NSView {
    private let scene:SKScene
    private var worker:Stage? { scene as? Stage }
    private var output:NSView?
    private var plane:WorkPlane?
    private var stopTicks:(()->Void)?
    private var retry:Timer?
    private var steady=0
    var isPaused=true {
        didSet {
            guard isPaused != oldValue else { return }
            if isPaused { detach() } else { mount() }
        }
    }

    init(_ scene:SKScene) {
        self.scene=scene
        super.init(frame:CGRect(x:0,y:0,width:scene.size.width/2,height:scene.size.height/2))
        worker?.requestFrame={ [weak self] in self?.start() }
    }
    required init?(coder:NSCoder) { fatalError() }

    override func viewDidMoveToWindow() {
        super.viewDidMoveToWindow()
        if window==nil { detach() }
        else if !isPaused && output==nil { mount() }
    }
    override func viewDidChangeBackingProperties() {
        super.viewDidChangeBackingProperties()
        guard let window,!isPaused else { return }
        if window.backingScaleFactor==2 && plane != nil { worker?.refreshStill();return }
        mount()
    }
    private func stop() {
        stopTicks?()
        stopTicks=nil
    }
    private func detach() {
        stop()
        retry?.invalidate()
        retry=nil
        steady=0
        if let view=output as? SKView {
            view.isPaused=true
            view.presentScene(nil)
        }
        output?.removeFromSuperview()
        output=nil
        plane?.clear()
        plane=nil
    }
    private func start() {
        guard !isPaused,plane != nil,stopTicks==nil,worker?.needsFrame != false else { return }
        // A still may be requested just before resume. Never leave a
        // temporary low-rate display link running after that transition.
        stopTicks=beginFrames(#selector(advance(_:)),fps:Int(worker?.clip.fps.rounded() ?? 60))
    }
    @objc private func advance(_ sender:Any) {
        guard !isPaused,let plane,let window else { return }
        if worker?.needsFrame==false { stop();return }
        scene.update(CACurrentMediaTime())
        guard plane.present(scene,scale:window.backingScaleFactor) else {
            mount(fallback:true)
            return
        }
        if worker?.needsFrame==false { stop() }
    }
    // Keep the existing surface attached until the new image is valid.
    private func mountPlane()->Bool {
        let candidate=WorkPlane()
        candidate.layer.bounds=bounds
        guard candidate.present(scene,scale:2) else { return false }
        let panel=NSView(frame:bounds)
        panel.layer=candidate.layer
        panel.wantsLayer=true
        addSubview(panel)
        guard candidate.layer.contentsScale==2 else {
            panel.removeFromSuperview()
            return false
        }
        detach()
        plane=candidate
        output=panel
        start()
        return true
    }
    private func mount(fallback:Bool=false) {
        guard !isPaused,let window else { return }
        let scale=window.backingScaleFactor
        if scale==2 && !fallback && mountPlane() { return }
        detach()
        // The new SKView has no previous drawable to preserve.
        worker?.refreshStill()
        let view=SKView(frame:bounds)
        view.allowsTransparency=true
        view.disableDepthStencilBuffer=true
        view.preferredFramesPerSecond=worker?.displayRate ?? 60
        view.delegate=worker
        addSubview(view)
        output=view
        view.presentScene(scene)
        view.isPaused=false
        // Let a whole gesture finish on its original renderer. Do not
        // oscillate between views on each sparkle or keystroke.
        if scale==2 {
            let timer=Timer(timeInterval:0.5,target:self,selector:#selector(reconsider),userInfo:nil,repeats:true)
            timer.tolerance=0.05
            RunLoop.main.add(timer,forMode:.common)
            retry=timer
        }
    }

    @objc private func reconsider() {
        guard !isPaused,window?.backingScaleFactor==2,retry != nil else { return }
        if !SceneCanvas.eligible(scene) { steady=0;return }
        steady+=1
        guard steady>=3,let view=output as? SKView else { return }
        steady=0
        view.isPaused=true
        if !mountPlane() { view.isPaused=false }
    }
}
