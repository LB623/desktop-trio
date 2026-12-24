import Foundation

enum Facing: String, CaseIterable {
    case auto, left, right
    var title: String {
        switch self {
        case .auto: return "自动（朝屏幕内侧）"
        case .left: return "朝左"
        case .right: return "朝右"
        }
    }

    func looksLeft(at origin: CGPoint, in area: CGRect, current: Bool) -> Bool {
        switch self {
        case .left: return true
        case .right: return false
        case .auto:
            let offset=origin.x+Placement.pivot-area.midX
            return abs(offset)<=18 ? current : offset>0
        }
    }
}

/// Positions are in AppKit points relative to the original right-facing
/// stage. Keep the same foot pivot when reversing, even with a crate.
struct Placement {
    static let size = CGSize(width:306,height:102)
    // Toys can extend 24 pt behind the worker. The upper strip is for
    // the paper loop and thought bubbles, with a fixed boot coordinate.
    static let performanceHeight:CGFloat=174
    static let spacing:CGFloat=144
    static func playArea(_ screen:CGRect)->CGRect {
        var result=screen.insetBy(dx:24,dy:0)
        result.size.height-=performanceHeight-size.height
        return result
    }
    static let soloWidth: CGFloat = 112
    static let pivot: CGFloat = 40
    static let extensionWidth = size.width-2*pivot
    static let panelSize = CGSize(width:size.width+extensionWidth,height:size.height)
    private(set) var saved: [Double]?
    private var start: CGPoint?
    private var initial = CGPoint.zero
    private var afterTurn: CGPoint?
    private(set) var moving = false
    var pressed: Bool { start != nil }

    init(saved: [Double]? = nil) {
        if let saved, saved.count == 2, saved.allSatisfy({ (0...1).contains($0) }) {
            self.saved=saved
        }
    }

    init(previous: [Double], in area: CGRect) {
        self.init(saved:previous)
        if let old=saved {
            saved=[old[0]*max(0,area.width-Self.soloWidth)/max(1,area.width-2*Self.pivot),old[1]]
        }
    }

    static func fit(_ p: CGPoint, in area: CGRect, wide: Bool, left: Bool = false) -> CGPoint {
        let width=wide ? size.width : soloWidth
        let lo=area.minX+(left ? width-2*pivot : 0)
        let hi=area.maxX-(left ? 2*pivot : width)
        return CGPoint(x:max(lo,min(p.x.rounded(),hi)),
                       y:max(area.minY,min(p.y.rounded(),area.maxY-size.height)))
    }

    // The saved location is independent of box visibility and which side the
    // props need. Temporary adjustments at a screen edge never feed back into it.
    func preferred(in area: CGRect) -> CGPoint {
        if let saved {
            return CGPoint(x:area.minX+saved[0]*max(0,area.width-2*Self.pivot),
                           y:area.minY+saved[1]*max(0,area.height-Self.size.height))
        }
        return CGPoint(x:area.minX+area.width*0.56-Self.size.width/2,y:area.minY+2)
    }

    func restore(in area: CGRect, wide: Bool, left: Bool = false) -> CGPoint {
        Self.fit(preferred(in:area),in:area,wide:wide,left:left)
    }

    mutating func press(at point: CGPoint, origin: CGPoint) {
        initial=origin
        start=point
        moving=false
    }

    // A hop may finish between mouse-down and the first actual drag.
    mutating func followUntilDrag(_ origin: CGPoint) {
        if pressed && !moving { initial=origin }
    }

    mutating func move(to point: CGPoint, in area: CGRect, wide: Bool, left: Bool = false, automatic: Bool = false) -> CGPoint? {
        guard let start else { return nil }
        let dx=point.x-start.x, dy=point.y-start.y
        guard moving || hypot(dx,dy)>=3 else { return nil }
        moving=true
        let desired=CGPoint(x:initial.x+dx,y:initial.y+dy)
        // Keep the old prop on screen while dragging. Once turned, recover any
        // distance that only the old orientation needed to reserve at the edge.
        let flip=automatic && Facing.auto.looksLeft(at:desired,in:area,current:left) != left
        afterTurn=flip ? Self.fit(desired,in:area,wide:wide,left:!left) : nil
        return Self.fit(desired,in:area,wide:wide,left:left)
    }

    mutating func finish(at origin: CGPoint, in area: CGRect) {
        if moving {
            let origin=afterTurn ?? origin
            let x=(origin.x-area.minX)/max(1,area.width-2*Self.pivot)
            let y=(origin.y-area.minY)/max(1,area.height-Self.size.height)
            saved=[max(0,min(1,x)),max(0,min(1,y))]
        }
        start=nil
        afterTurn=nil
        moving=false
    }
}

// Give a newcomer a free spot at the same scale, keeping room for the crate.
// Saved positions always take priority over this first entrance suggestion.
extension Placement {
    static func newcomer(in area: CGRect, occupied: [CGRect]) -> Placement {
        guard !occupied.isEmpty else { return Placement() }
        let slots=stride(from:area.minX+32,through:area.maxX-soloWidth,by:soloWidth+8)
        let xs=slots.sorted { abs($0-area.midX)<abs($1-area.midX) }
        for y in stride(from:area.minY+2,through:area.maxY-size.height,by:size.height+4) {
            for x in xs {
                let bounds=CGRect(x:x-32,y:y,width:soloWidth+32,height:size.height)
                if occupied.allSatisfy({ !$0.intersects(bounds) }) {
                    return Placement(saved:[(x-area.minX)/(area.width-2*pivot),
                                            (y-area.minY)/(area.height-size.height)])
                }
            }
        }
        return Placement()
    }
}
