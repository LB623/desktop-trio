import AppKit
import CoreAudio

// A hint for the scene, not a playback or content detector. Never open a
// stream, enumerate audio clients, or rely on the default device's activity.
enum MediaState {
    @MainActor
    static func candidates()->[pid_t] {
        guard #available(macOS 14.2,*),
              let app=NSWorkspace.shared.frontmostApplication,
              let id=app.bundleIdentifier, app.processIdentifier>0 else { return [] }
        let pid=app.processIdentifier
        switch id {
        case "com.apple.QuickTimePlayerX","com.apple.TV","org.videolan.vlc",
             "com.colliderli.iina","io.mpv","com.apple.Safari","org.mozilla.firefox":
            return [pid]
        case "com.google.Chrome","com.microsoft.edgemac","com.brave.Browser",
             "company.thebrowser.Browser","com.vivaldi.Vivaldi":
            // Only helpers belonging to this browser's bundle family. Shared
            // WebKit services cannot be attributed to one app, so skip them.
            let helpers=NSRunningApplication.runningApplications(withBundleIdentifier:id+".helper")
            return [pid]+helpers.map(\.processIdentifier).filter { $0>0 }
        default:return []
        }
    }

    static func output(_ candidates:[pid_t])->Bool? {
        guard #available(macOS 14.2,*) else { return nil }
        guard !candidates.isEmpty else { return false }
        let system=AudioObjectID(kAudioObjectSystemObject)
        var lookup=AudioObjectPropertyAddress(mSelector:kAudioHardwarePropertyTranslatePIDToProcessObject,
                                             mScope:kAudioObjectPropertyScopeGlobal,
                                             mElement:kAudioObjectPropertyElementMain)
        guard AudioObjectHasProperty(system,&lookup) else { return nil }
        var running=AudioObjectPropertyAddress(mSelector:kAudioProcessPropertyIsRunningOutput,
                                              mScope:kAudioObjectPropertyScopeGlobal,
                                              mElement:kAudioObjectPropertyElementMain)
        var known=false
        for var pid in candidates {
            var client=AudioObjectID(kAudioObjectUnknown)
            var size=UInt32(MemoryLayout<AudioObjectID>.size)
            guard AudioObjectGetPropertyData(system,&lookup,UInt32(MemoryLayout<pid_t>.size),&pid,
                                             &size,&client)==noErr else { continue }
            if client==kAudioObjectUnknown { known=true; continue }
            var active:UInt32=0
            size=UInt32(MemoryLayout<UInt32>.size)
            guard AudioObjectHasProperty(client,&running),
                  AudioObjectGetPropertyData(client,&running,0,nil,&size,&active)==noErr else { continue }
            known=true
            if active != 0 { return true }
        }
        return known ? false : nil
    }
}
