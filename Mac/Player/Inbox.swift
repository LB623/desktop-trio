import Foundation
import Darwin

// A directory descriptor pins the chosen folder: no recursive traversal, no
// opening an arriving file, and no following links if the folder is renamed.
final class Inbox {
    private let queue=DispatchQueue(label:"local.dixianasa.arrivals",qos:.utility)
    private var source:DispatchSourceFileSystemObject?
    private var arrivals=Arrivals()
    private var scheduled=false
    private var descriptor:Int32 = -1
    private let report:(Freight?)->Void

    init(report:@escaping (Freight?)->Void) { self.report=report }

    static func listing(_ fd:Int32) -> Arrivals.Listing? {
        let copy=openat(fd,".",O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)
        guard copy>=0 else { return nil }
        guard let dir=fdopendir(copy) else { close(copy); return nil }
        defer { closedir(dir) }
        var snapshot=Arrivals.Listing()
        while true {
            errno=0
            guard let entry=readdir(dir) else { return errno==0 ? snapshot : nil }
            let name=withUnsafePointer(to:&entry.pointee.d_name) {
                $0.withMemoryRebound(to:CChar.self,capacity:1024) { String(cString:$0) }
            }
            guard Arrivals.accepted(name) else { continue }
            var st=stat()
            guard fstatat(fd,name,&st,AT_SYMLINK_NOFOLLOW)==0,
                  (st.st_mode & S_IFMT)==S_IFREG, (st.st_flags & UInt32(UF_HIDDEN))==0 else { continue }
            let creation=st.st_birthtimespec, write=st.st_mtimespec
            let id=Arrivals.ID(inode:UInt64(st.st_ino),birth:Int64(creation.tv_sec &* 1_000_000_000 &+ creation.tv_nsec))
            snapshot[id]=Arrivals.Info(bytes:st.st_size,modified:Int64(write.tv_sec &* 1_000_000_000 &+ write.tv_nsec))
        }
    }

    func start(_ folder:URL) {
        queue.async { [self] in
            let fd=open(folder.path,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC)
            guard fd>=0 else { report(nil); return }
            descriptor=fd
            let listen=DispatchSource.makeFileSystemObjectSource(fileDescriptor:fd,
                eventMask:[.write,.rename,.delete,.revoke],queue:queue)
            listen.setCancelHandler { close(fd) }
            listen.setEventHandler { [weak self] in
                guard let self,let event=self.source?.data else { return }
                if !event.isDisjoint(with:[.rename,.delete,.revoke]) { self.unavailable() }
                else { self.schedule() }
            }
            source=listen
            listen.resume()
            inspect()
        }
    }

    func stop() {
        queue.async { [self] in
            source?.cancel()
            source=nil
            arrivals=Arrivals()
        }
    }

    private func unavailable() {
        source?.cancel()
        source=nil
        report(nil)
    }

    private func schedule() {
        guard !scheduled else { return }
        scheduled=true
        queue.asyncAfter(deadline:.now()+1.0) { [weak self] in
            guard let self,self.source != nil else { return }
            self.scheduled=false
            self.inspect()
        }
    }

    private func inspect() {
        guard let snapshot=Self.listing(descriptor) else { unavailable(); return }
        if let batch=arrivals.observe(snapshot,at:ProcessInfo.processInfo.systemUptime) { report(batch) }
        if arrivals.needsFollowUp { schedule() }
    }
}
