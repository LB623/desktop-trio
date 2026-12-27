import SpriteKit

private func read<T: Decodable>(_ file: URL) throws -> T {
    try JSONDecoder().decode(T.self,from:Data(contentsOf:file))
}

private func texture(_ url: URL, size: CGSize? = nil) throws -> SKTexture {
    guard let source=CGImageSourceCreateWithURL(url as CFURL,nil),
          let image=CGImageSourceCreateImageAtIndex(source,0,nil),
          size == nil || size == CGSize(width:image.width,height:image.height)
    else { throw CocoaError(.fileReadCorruptFile,userInfo:[NSURLErrorKey:url]) }
    let t=SKTexture(cgImage:image)
    t.filteringMode = .nearest
    return t
}

struct Clip: Decodable {
    let fps: Double
    let cols, rows, w, h: Int
    let x: [CGFloat]
    let clips: [String:[Int]]
    let eyes: [[CGFloat]]

    // This player samples poses by breath phase, lift height and swing angle.
    // Check those ranges, and the timing marks used by the walk and hops.
    var valid: Bool {
        let minimum: [Motion:Int] = [.home:25,.hold:20,.nap:61,.lift:29,.approach:172,
                                     .release:16,.hopBack:23,.hopForward:23]
        guard fps==60, w==256, h==204, (1...32).contains(cols), (1...32).contains(rows),
              x.allSatisfy({ (-256...612).contains($0) && $0.rounded()==$0 }),
              eyes.allSatisfy({ $0.count==5 && (0...1).contains($0[4]) }) else { return false }
        for motion in Motion.allCases {
            if (motion == .yawn || motion == .watch) && clips[motion.rawValue] == nil { continue }
            guard let span=clips[motion.rawValue], span.count==2,
                  span[0]>=0, span[1]>=(minimum[motion] ?? 1), span[0]<=x.count-span[1]
            else { return false }
            if motion == .home || motion == .blink {
                guard span[0]+span[1]<=eyes.count else { return false }
            }
        }
        return true
    }
}

// The first two points are boot anchors and the last two are palms. The handle
// is fixed in stage coordinates. A new rig must still reach it on every lift.
final class Atlas {
    let clip: Clip
    let anchors: [[[Double]]]
    let masks: Data
    let frames: Frames

    init(_ folder: URL) throws {
        let c: Clip=try read(folder.appendingPathComponent("scene.json"))
        let joints: [[[Double]]]=try read(folder.appendingPathComponent("anchors.json"))
        guard c.valid, joints.count==c.x.count, joints.allSatisfy({ pose in
            pose.count==4 && pose.allSatisfy { $0.count==2 && (0...612).contains($0[0]) && (0...204).contains($0[1]) }
        }) else { throw CocoaError(.fileReadCorruptFile) }
        for action in [Motion.hold,.ready,.lift] {
            let range=c.clips[action.rawValue]!
            for step in 0..<range[1] {
                let hands=joints[range[0]+step]
                let rise=action == .lift ? Double(step) : 0
                guard abs(hands[2][0]-384)<1, abs(hands[2][1]+rise-165.2)<1,
                      abs(hands[3][0]-398.1)<1, abs(hands[3][1]+rise-161.5)<1
                else { throw CocoaError(.fileReadCorruptFile) }
            }
        }
        masks=try Data(contentsOf:folder.appendingPathComponent("hit.bin"),options:.mappedIfSafe)
        guard masks.count*8 == c.w*c.h*c.x.count else { throw CocoaError(.fileReadCorruptFile) }
        clip=c
        anchors=joints
        frames=try Frames(folder,count:c.x.count)
    }

    func matchesFeetAndTiming(of other: Atlas) -> Bool {
        clip.clips==other.clip.clips && anchors.count==other.anchors.count
            && zip(anchors,other.anchors).allSatisfy { $0[0]==$1[0] && $0[1]==$1[1] }
    }
}

struct Skin {
    let skinID, title, rig, art: String
    let atlas: Atlas
    var toy: ToyBook? = nil
    var visits: VisitClips? = nil
    var lantern=[VisitRole:VisitClips.Clip]()
    func visitClip(_ role:VisitRole,for kind:Visit?)->VisitClips.Clip? {
        if kind == .firefly { return lantern[role] }
        if role == .retort || role == .reply { return visits?.reply }
        return visits?.clip(role)
    }
    var moments=[Moment:ToyBook]()
}

struct ActorPackage {
    let actorID, characterID, name: String
    let behavior: Behavior
    let skins: [Skin]
    let hasCrate: Bool
    var standard: Skin { skins[0] }
    var firstShow:Double {
        guard standard.toy != nil else { return .infinity }
        return ["dali":13,"aliu":10,"laojiao":16][characterID] ?? 19
    }
    func skin(_ id: String?) -> Skin? { skins.first { $0.skinID==id } }
}

struct Props {
    let dreams: DreamBook
    let crate, shade, eye, up, caught, grip, sleep: SKTexture
    var pages: [SKTexture] { [crate,shade,eye,up,caught,grip,sleep] }

    init(_ folder: URL) throws {
        func load(_ name: String) throws -> SKTexture {
            try texture(folder.appendingPathComponent(name+".png"))
        }
        dreams=try DreamBook(folder.deletingLastPathComponent().appendingPathComponent("Dreams"))
        crate=try load("crate")
        shade=try load("shade")
        eye=try load("eye")
        up=try load("up")
        caught=try load("caught")
        grip=try load("grip")
        sleep=try load("sleep")
    }
}

struct Cast {
    private struct Roster: Decodable {
        struct Entry: Decodable { let actorID, characterID: String }
        let actors: [Entry]
        let crateOwner: String?
    }
    private struct Character: Decodable {
        struct Outfit: Decodable {
            let skinID, title, rig: String
            let from, art: String?
        }
        let characterID, name, defaultSkinID: String
        let abilities: [String]
        let skins: [Outfit]
    }

    let actors: [ActorPackage]
    let props: Props
    let pages: [SKTexture]

    // Workers only prepare metadata and file mappings. Texture creation
    // stays on the caller, after the actors are restored to roster order.
    private final class Preparation {
        let lock=NSLock()
        var atlases=[URL:Atlas]()
        var loaded=[Int:Result<ActorPackage,Error>]()
    }

    init(resources: URL) throws {
        let roster: Roster=try read(resources.appendingPathComponent("roster.json"))
        let root=resources.appendingPathComponent("Characters")
        guard !roster.actors.isEmpty,Set(roster.actors.map(\.actorID)).count==roster.actors.count else {
            throw CocoaError(.fileReadCorruptFile)
        }
        let stage=Preparation()
        func load(_ entry:Roster.Entry) throws ->ActorPackage {
            let folder=root.appendingPathComponent(entry.characterID)
            let profile: Character=try read(folder.appendingPathComponent("character.json"))
            let behavior: Behavior=try read(folder.appendingPathComponent("behavior.json"))
            let owner=entry.actorID==roster.crateOwner
            guard profile.characterID==entry.characterID, behavior.valid,
                  !entry.actorID.isEmpty,
                  !owner || profile.abilities.contains("carry"),
                  Set(profile.skins.map(\.skinID)).count==profile.skins.count,
                  let standard=profile.skins.first(where: { $0.skinID==profile.defaultSkinID })
            else { throw CocoaError(.fileReadCorruptFile) }

            var skins=[Skin]()
            let copies=ToyTrackCache()
            for look in [standard]+profile.skins.filter({ $0.skinID != standard.skinID }) {
                let url=root.appendingPathComponent(look.from ?? profile.characterID)
                    .appendingPathComponent("Skins").appendingPathComponent(look.skinID)
                do {
                    let atlas=try stage.lock.withLock {
                        let atlas=try stage.atlases[url] ?? Atlas(url)
                        guard (behavior.firstChoices+behavior.habits+behavior.touches).allSatisfy({
                            atlas.clip.clips[$0.rawValue] != nil
                        }) else { throw CocoaError(.fileReadCorruptFile) }
                        if let first=skins.first, !atlas.matchesFeetAndTiming(of:first.atlas) {
                            throw CocoaError(.fileReadCorruptFile)
                        }
                        stage.atlases[url]=atlas
                        return atlas
                    }
                    let key=look.art ?? entry.characterID
                    let pack=resources.appendingPathComponent("Toys").appendingPathComponent(key)
                    var skin=Skin(skinID:look.skinID,title:look.title,rig:look.rig,art:key,atlas:atlas)
                    if FileManager.default.fileExists(atPath:pack.path) { skin.toy=try ToyBook(pack,copies) }
                    let visits=resources.appendingPathComponent("Visits").appendingPathComponent(key)
                    if FileManager.default.fileExists(atPath:visits.path) { skin.visits=try VisitClips(visits,copies) }
                    let lamp=resources.appendingPathComponent("Lantern").appendingPathComponent(key)
                    if FileManager.default.fileExists(atPath:lamp.path) {
                        // The action pack supplies the socket, independent of the cast name.
                        let sender=FileManager.default.fileExists(atPath:lamp.appendingPathComponent("send/socket.json").path)
                        skin.lantern[sender ? .sender:.receiver]=try VisitClips.Clip(lamp.appendingPathComponent(sender ? "send":"catch"),copies)
                        skin.lantern[sender ? .reply:.retort]=try VisitClips.Clip(lamp.appendingPathComponent("reply"),copies)
                    }
                    let moments=resources.appendingPathComponent("Moments").appendingPathComponent(key)
                    for key in Moment.allCases {
                        let folder=moments.appendingPathComponent(key.rawValue)
                        if FileManager.default.fileExists(atPath:folder.path) { skin.moments[key]=try ToyBook(folder,copies) }
                    }
                    skins.append(skin)
                } catch {
                    // A damaged optional outfit cannot displace a working one.
                    fputs("忽略不兼容的外观 \(url.path)\n",stderr)
                }
            }
            guard !skins.isEmpty else { throw CocoaError(.fileReadCorruptFile) }
            return ActorPackage(actorID:entry.actorID,characterID:profile.characterID,
                name:profile.name,behavior:behavior,skins:skins,hasCrate:owner)
        }
        let width=min(4,roster.actors.count)
        DispatchQueue.concurrentPerform(iterations:width) { lane in
            for i in stride(from:lane,to:roster.actors.count,by:width) {
                let package=autoreleasepool { Result { try load(roster.actors[i]) } }
                stage.lock.withLock { stage.loaded[i]=package }
            }
        }
        actors=try roster.actors.indices.map { i in
            guard let package=stage.loaded[i] else { throw CocoaError(.fileReadCorruptFile) }
            return try package.get()
        }
        props=try Props(resources.appendingPathComponent("Props"))
        pages=stage.atlases.values.map { $0.frames[12] }+props.pages
    }
}
