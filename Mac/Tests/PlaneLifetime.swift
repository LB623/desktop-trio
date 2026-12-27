#if TRIO_TEST_MODULE
@testable import Trio
#endif
import SpriteKit
import QuartzCore
import CryptoKit

// Hold real layer images past many later presentations. A mapped buffer
// must remain immutable until the last image using it has been released.
@main enum PlaneLifetime {
    struct Saved {
        let image:CGImage
        let digest:SHA256.Digest
        init(_ image:CGImage) {
            self.image=image
            digest=SHA256.hash(data:image.dataProvider!.data! as Data)
        }
        func verify() {
            require(SHA256.hash(data:image.dataProvider!.data! as Data)==digest,"changed historical frame")
        }
    }
    final class Witness {
        weak var image:CGImage?
        init(_ image:CGImage) { self.image=image }
    }

    static func memory(_ event:String)->task_vm_info_data_t {
        var info=task_vm_info_data_t()
        var count=mach_msg_type_number_t(MemoryLayout.size(ofValue:info)/MemoryLayout<natural_t>.size)
        let result=withUnsafeMutablePointer(to:&info) { ptr in
            ptr.withMemoryRebound(to:integer_t.self,capacity:Int(count)) {
                task_info(mach_task_self_,task_flavor_t(TASK_VM_INFO),$0,&count)
            }
        }
        require(result==KERN_SUCCESS,"task info")
        print("\(event),\(info.region_count),\(info.virtual_size),\(info.phys_footprint),\(info.resident_size),\(info.ledger_phys_footprint_peak)")
        return info
    }

    @MainActor static func main() throws {
        let resources=URL(fileURLWithPath:CommandLine.arguments[1])
        require(SceneCanvas.prepare(resources:resources),"sampling data")
        let cast=try Cast(resources:resources)
        guard let actor=cast.actors.first(where:{ $0.skins.count>=2 }) else { fatalError("two outfits required") }
        let stage=Stage(actor:actor,props:cast.props,choose:{ $0.upperBound })
        let plane=WorkPlane()
        plane.layer.bounds=CGRect(origin:.zero,size:CGSize(width:stage.size.width/2,height:stage.size.height/2))
        stage.pause(true)
        var history=[Saved](),witnesses=[Witness]()
        func current()->CGImage {
            guard let value=plane.layer.contents else { fatalError("missing image") }
            return value as! CGImage
        }
        func batch(_ index:Int,retain:Bool=false) {
            for i in 0..<360 {
                autoreleasepool {
                    let outfit=actor.skins[(i+1)%2].skinID
                    require(stage.wear(outfit) && stage.needsFrame,"missing still request")
                    stage.update(100+Double(360*index+i)/60)
                    require(stage.skin.skinID==outfit && !stage.needsFrame,"outfit or clock")
                    CATransaction.begin()
                    CATransaction.setDisableActions(true)
                    require(plane.present(stage,scale:2),"presentation")
                    CATransaction.commit()
                    let image=current()
                    require(plane.present(stage,scale:2) && current()===image,"duplicate still")
                    if i%30==0 {
                        witnesses.append(Witness(image))
                        if retain { history.append(Saved(image)) }
                    }
                }
            }
            CATransaction.flush()
        }

        print("event,regions,virtual,physical,rss,peak")
        batch(0)
        let warm=memory("warm")
        batch(1,retain:true)
        _=memory("held")
        for i in 2...5 {
            batch(i)
            for saved in history { saved.verify() }
            _=memory("batch\(i)")
        }
        autoreleasepool {
            let image=current(),pose=stage.state.index
            require(!plane.present(stage,scale:1) && current()===image,"1x fallback")
            let unsupported=SKShapeNode(circleOfRadius:2)
            stage.addChild(unsupported)
            require(!plane.present(stage,scale:2) && current()===image,"unsupported layer")
            unsupported.removeFromParent()
            // A foreign texture cannot be sampled off screen. It fails
            // after the output mapping has already been reserved.
            let texture=SKTexture(data:Data(count:64),size:CGSize(width:4,height:4))
            texture.filteringMode = .nearest
            let foreign=SKSpriteNode(texture:texture)
            stage.addChild(foreign)
            for _ in 0..<360 {
                autoreleasepool {
                    require(!plane.present(stage,scale:2) && current()===image,"invalid frame replaced existing image")
                }
            }
            foreign.removeFromParent()
            require(plane.present(stage,scale:2) && stage.state.index==pose,"handoff shifted pose")
        }
        plane.clear()
        CATransaction.flush()
        require(plane.layer.contents==nil && history.count==12,"clear")
        for saved in history { saved.verify() }
        history.removeAll()
        CATransaction.flush()
        let end=memory("drained")
        require(witnesses.allSatisfy({$0.image==nil}),"retained image")
        // 2,160 leaked full-size mappings would reserve over 2 GiB.
        require(end.virtual_size<=warm.virtual_size+128*1024*1024 && end.region_count<=warm.region_count+128,"mapping growth")
        print("PASS 2160 presentations, 2160 unchanged stills, 12 retained image digests, 72 releases, 360 invalid frames")
    }
}
