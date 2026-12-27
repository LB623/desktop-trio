import QuartzCore

// An 80×102 point visitor is exactly 160×204 pixels at 2×. Keep the
// immutable CGImage alive until Core Animation has consumed this frame.
@MainActor final class FriendPlane {
    let layer=CALayer()
    private weak var source:FriendCanvas?
    private var revision=0

    init() {
        layer.bounds=CGRect(x:0,y:0,width:80,height:102)
        layer.contentsScale=2
        layer.minificationFilter = .nearest
        layer.magnificationFilter = .nearest
        layer.isOpaque=false
        layer.actions=["contents":NSNull()]
    }

    @discardableResult func present(_ canvas:FriendCanvas?)->Bool {
        guard let canvas,let image=canvas.image,
              image.width==160,image.height==204,layer.contentsScale==2 else { return false }
        if source !== canvas || revision != canvas.revision || layer.contents == nil {
            layer.contents=image
            source=canvas
            revision=canvas.revision
        }
        return true
    }
}
