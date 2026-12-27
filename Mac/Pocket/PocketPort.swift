import Foundation
import Darwin

// One object per explicit menu selection. Opening an unrelated serial port
// can reset its device, so discovery only lists names and never probes them.
final class PocketPort {
    enum State:Equatable {
        case waiting, missing, connected, noLCD, busError, mismatch, busy, denied
        var title:String {
            switch self {
            case .waiting:return "等待 ESP32 回应"
            case .missing:return "连接已断开，等待原接口"
            case .connected:return "小屏同步中"
            case .noLCD:return "已接主板，未找到 0x3F 屏幕"
            case .busError:return "屏幕没有响应，检查接线"
            case .mismatch:return "请更新小屏固件"
            case .busy:return "串口不可用，请关闭串口监视器"
            case .denied:return "访问被拒，请解锁 Mac 并允许 USB 配件连接"
            }
        }
        static func failure(_ code:Int32)->State {
            switch code {
            case ENOENT, ENXIO, ENODEV: return .missing
            case EACCES, EPERM: return .denied
            default:return .busy
            }
        }
    }
    static func ports()->[String] {
        let usb=["cu.usbserial","cu.usbmodem","cu.SLAB_USBtoUART","cu.wchusbserial","cu.wchusb"]
        let names=(try? FileManager.default.contentsOfDirectory(atPath:"/dev")) ?? []
        return names.filter { name in usb.contains { name.hasPrefix($0) } }.sorted().map { "/dev/"+$0 }
    }

    let path:String
    private let queue=DispatchQueue(label:"workmates.usb",qos:.utility)
    private var timer:DispatchSourceTimer?
    private var fd:Int32 = -1
    private var retryAt=0.0, lastHello=0.0, lastSend=0.0
    private var decoder=Pocket.Reader()
    private var challenge:UInt32=0, session:UInt32=0, sequence:UInt32=0
    private var presses:UInt8?
    private var acknowledged:UInt32?
    private var partial=[UInt8]()
    private var partialHidden=false
    private var state:State?
    private let change:(State)->Void
    private let tap:()->Void
    private let lock=NSLock()
    private var current:(Pocket.Show,Double)?
    private var sensor:(event:Pocket.Accessory,time:Double)?
    private var inputEpoch:UInt64=0
    private var lightReadyAt:Double?
    private var portraitReadyAt:Double?
    private var scheduled=false
    private var lastSample:Double?
    private var stopped=false

    // No queued edge events. Only sample the current, freshly negotiated board.
    var light:Pocket.LightInput? {
        guard let event=negotiated(ProcessInfo.processInfo.systemUptime),event.lamp else { return nil }
        return event.input
    }
    private func negotiated(_ now:Double)->Pocket.Accessory? {
        lock.lock()
        defer { lock.unlock() }
        guard let (show,stamp)=current,!show.hidden,now-stamp<0.35,
              let sensor,now-sensor.time<1.1 else { return nil }
        return sensor.event
    }

    init(path:String,change:@escaping (State)->Void,tap:@escaping ()->Void) {
        self.path=path
        self.change=change
        self.tap=tap
    }
    deinit { timer?.cancel(); closePort() }

    func start() {
        queue.async { [weak self] in
            guard let self,!self.stopped,self.timer==nil else { return }
            let t=DispatchSource.makeTimerSource(queue:self.queue)
            t.schedule(deadline:.now(),repeating:.milliseconds(20),leeway:.milliseconds(3))
            t.setEventHandler { [weak self] in self?.poll(ProcessInfo.processInfo.systemUptime) }
            self.timer=t
            t.resume()
        }
    }

    func stop() {
        lock.lock()
        current=nil
        sensor=nil
        inputEpoch &+= 1
        lock.unlock()
        queue.async {
            self.stopped=true
            self.timer?.cancel()
            self.timer=nil
            self.closePort()
        }
    }

    // A single overwriteable slot. A stalled board must never build up a
    // queue of stale poses or block the next SpriteKit callback.
    func submit(_ show:Pocket.Show) {
        let now=ProcessInfo.processInfo.systemUptime
        lock.lock()
        if show.hidden { inputEpoch &+= 1 }
        current=(show,now)
        let wake = !scheduled
        scheduled=true
        lock.unlock()
        if wake {
            queue.async { [weak self] in
                guard let self else { return }
                self.lock.lock()
                self.scheduled=false
                self.lock.unlock()
                self.send(ProcessInfo.processInfo.systemUptime)
            }
        }
    }
    private func latest(_ now:Double)->(Pocket.Show,Double?) {
        lock.lock()
        let recent=current
        lock.unlock()
        if let (show,time)=recent,now-time<0.35 { return (show,time) }
        return (Pocket.Show(hidden:true),nil)
    }
    private func notify(_ next:State) {
        guard state != next else { return }
        state=next
        DispatchQueue.main.async { [weak self] in self?.change(next) }
    }
    private func closePort() {
        resetLight()
        if fd>=0 { Darwin.close(fd); fd = -1 }
        decoder=Pocket.Reader()
        challenge=0
        lastSample=nil
        presses=nil
        acknowledged=nil
        partial.removeAll()
    }
    private func discardPending() {
        resetLight()
        if challenge != 0 { tcflush(fd,TCOFLUSH) }
        partial.removeAll()
        challenge=0
        lastSample=nil
        presses=nil
        acknowledged=nil
    }
    private func resetLight() {
        lightReadyAt=nil
        portraitReadyAt=nil
        lock.lock()
        sensor=nil
        inputEpoch &+= 1
        lock.unlock()
    }
    private func deliverTap(_ now:Double) {
        // A queued main-thread callback cannot reach a new binding, even
        // when the replacement board uses the same serial device name.
        lock.lock()
        let epoch=inputEpoch
        lock.unlock()
        DispatchQueue.main.async { [weak self] in
            guard let self,ProcessInfo.processInfo.systemUptime-now<0.35 else { return }
            self.lock.lock()
            let valid=self.inputEpoch==epoch && self.current?.0.hidden==false
            self.lock.unlock()
            if valid { self.tap() }
        }
    }
    private func accessory(_ a:Pocket.Accessory,_ now:Double) {
        guard a.challenge==challenge,a.session==session,a.sequence==acknowledged,
              state == .connected,now-lastHello<0.35,!latest(now).0.hidden else { return }
        lock.lock()
        defer { lock.unlock() }
        if let prior=sensor,now-prior.time<1.1 {
            guard Int8(bitPattern:a.counter &- prior.event.counter)>0 else { return }
        } else {
            lightReadyAt=nil
            portraitReadyAt=nil
        }
        lightReadyAt=a.lamp ? (lightReadyAt ?? now):nil
        portraitReadyAt=a.portrait ? (portraitReadyAt ?? now):nil
        sensor=(a,now)
    }
    private func openPort(_ now:Double) {
        retryAt=now+1
        let port=Darwin.open(path,O_RDWR | O_NOCTTY | O_NONBLOCK | O_CLOEXEC)
        guard port>=0 else { notify(.failure(errno)); return }
        var config=termios()
        guard ioctl(port,TIOCEXCL)==0, tcgetattr(port,&config)==0 else {
            notify(.failure(errno)); Darwin.close(port); return
        }
        cfmakeraw(&config)
        config.c_cflag |= tcflag_t(CLOCAL | CREAD)
        config.c_cflag &= ~tcflag_t(CCTS_OFLOW | CRTS_IFLOW | CSTOPB)
        guard cfsetspeed(&config,speed_t(B115200))==0,tcsetattr(port,TCSANOW,&config)==0 else {
            notify(.failure(errno)); Darwin.close(port); return
        }
        fd=port
        lastHello=now
        notify(.waiting)
    }
    private func status(_ h:Pocket.Status,_ now:Double) {
        lastHello=now
        guard h.version==Pocket.version,h.artwork==Pocket.artwork else {
            discardPending(); notify(.mismatch); return
        }
        if challenge != h.challenge {
            discardPending()
            challenge=h.challenge
            session=UInt32.random(in:1...UInt32.max)
            sequence=0
        }
        guard h.session==session else { if acknowledged==nil { notify(.waiting) }; return }
        guard Int32(bitPattern:sequence &- h.sequence)>=0 else { return }
        if let prior=acknowledged, Int32(bitPattern:h.sequence &- prior)<0 { return }
        if let prior=presses, Int8(bitPattern:h.presses &- prior)<0 { return }
        acknowledged=h.sequence
        if let prior=presses, h.presses &- prior == 1, !latest(now).0.hidden {
            deliverTap(now)
        }
        presses=h.presses
        if h.screen != 1 { resetLight() }
        notify(h.screen==1 ? .connected : (h.screen==0 ? .noLCD : .busError))
    }
    private func poll(_ now:Double) {
        guard !stopped else { return }
        if fd<0,now>=retryAt { openPort(now) }
        guard fd>=0 else { return }
        var input=[UInt8](repeating:0,count:512)
        let n=Darwin.read(fd,&input,input.count)
        if n>0 {
            for b in input.prefix(n) {
                if let hello=decoder.read(b) { status(hello,now) }
                else if let a=decoder.accessory { accessory(a,now) }
            }
        } else if n==0 || (errno != EAGAIN && errno != EINTR) {
            closePort(); notify(.missing); retryAt=now+1; return
        }
        if now-lastHello>1.6 {
            discardPending()
            notify(.waiting)
            if !FileManager.default.fileExists(atPath:path) { closePort(); notify(.missing) }
            return
        }
        send(now)
    }
    private func send(_ now:Double) {
        guard !stopped,fd>=0,challenge != 0 else { return }
        let (show,stamp)=latest(now)
        if show.hidden {
            if lightReadyAt != nil || portraitReadyAt != nil { resetLight() }
            // A truncated line cannot be committed. The next '@' resynchronizes.
            if !partialHidden { partial.removeAll() }
        }
        if partial.isEmpty {
            // A delayed UI tick isn't a departure. Do not flash an empty
            // roster or feed the watchdog with expired samples. Explicit
            // hides are fresh snapshots and still go out immediately.
            guard let stamp else { return }
            guard stamp != lastSample || now-lastSend>=0.3 else { return }
            guard now-lastSend>=0.03 || show.hidden else { return }
            sequence &+= 1
            partialHidden=show.hidden
            partial=Pocket.packet(show,challenge:challenge,session:session,sequence:sequence,
                                  tick:UInt32(truncatingIfNeeded:UInt64(stamp*60)))
            if !show.hidden,!show.actors.isEmpty,let event=negotiated(now) {
                if event.lamp,let rgb=show.light,let ready=lightReadyAt,stamp>=ready {
                    partial=Pocket.lamp(rgb,challenge:challenge,session:session,sequence:sequence)+partial
                }
                if event.portrait,let pixels=show.portrait,let ready=portraitReadyAt,stamp>=ready,
                   show.actors.prefix(Pocket.capacity).contains(where:{ $0.id==251 && $0.role == .bunny }) {
                    partial=Pocket.portrait(pixels,challenge:challenge,session:session,sequence:sequence)+partial
                }
            }
            lastSend=now
            lastSample=stamp
        }
        if !partial.isEmpty {
            let k=partial.withUnsafeBytes { Darwin.write(fd,$0.baseAddress,$0.count) }
            if k>0 { partial.removeFirst(k) }
            else if k<0 && errno != EAGAIN && errno != EINTR {
                closePort(); notify(.missing); retryAt=now+1
            }
        }
    }
}
