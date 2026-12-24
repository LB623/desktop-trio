import Foundation

// Import a snapshot only once, at first launch. No suite is attached to R3,
// so clearing a preference here can never resurrect or overwrite an old value.
struct Preferences {
    static let oldDomain="local.dixianasa.dali-personality"
    static let imported="importedCast"
    static let box="Props.crate.visible"
    let actorID, characterID: String
    var anchor: String { "Actors.\(actorID).anchor" }
    var direction: String { "Actors.\(actorID).facing" }
    var active: String { "Actors.\(actorID).active" }
    var memory: String { "Characters.\(characterID).liftedTogether" }
    var skin: String { "Characters.\(characterID).skinID" }

    func migration(from old: [String:Any], in area: CGRect) -> [String:Any] {
        var values=[String:Any]()
        var position=Placement(saved:old["Characters.dali.anchor"] as? [Double])
        if position.saved==nil, let previous=old["Characters.dali.position"] as? [Double] {
            position=Placement(previous:previous,in:area)
        }
        values[anchor]=position.saved
        if let raw=old["Characters.dali.facing"] as? String {
            values[direction]=Facing(rawValue:raw)?.rawValue
        }
        values[memory]=old["Characters.dali.liftedTogether"] as? Bool
        values[Self.box]=old[Self.box] as? Bool
        return values
    }

    static func importOnce(_ defaults: UserDefaults, actors: [ActorPackage], in area: CGRect) {
        guard !defaults.bool(forKey:imported), let lead=actors.first(where:{ $0.characterID=="dali" }) else { return }
        let keys=Preferences(actorID:lead.actorID,characterID:lead.characterID)
        let old=defaults.persistentDomain(forName:oldDomain) ?? [:]
        var values=keys.migration(from:old,in:area)
        if let cast=defaults.persistentDomain(forName:"local.dixianasa.cast") {
            for key in [keys.anchor,keys.direction,keys.memory,keys.skin,box] {
                values[key]=cast[key]
            }
        }
        if let trio=defaults.persistentDomain(forName:"local.dixianasa.paper") ??
            defaults.persistentDomain(forName:"local.dixianasa.visit") ??
            defaults.persistentDomain(forName:"local.dixianasa.dream") ??
            defaults.persistentDomain(forName:"local.dixianasa.desk") ??
            defaults.persistentDomain(forName:"local.dixianasa.trio") {
            var allowed=[box,"Visits.manualOnly","Story.caught","Story.freight","Events.noTyping","Events.noPlug"]
            for actor in actors {
                let p=Preferences(actorID:actor.actorID,characterID:actor.characterID)
                allowed += [p.anchor,p.direction,p.memory,p.skin,p.active]
            }
            for key in allowed { values[key]=trio[key] }
        }
        for (key,value) in values where defaults.object(forKey:key)==nil {
            defaults.set(value,forKey:key)
        }
        defaults.set(true,forKey:imported)
    }
}
