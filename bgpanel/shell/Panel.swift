// 悬浮外壳，两种模式：
//   Panel <url>            侧边面板：半透明，能显示在全屏游戏之上。启动时隐藏，Control+Option+B 呼出和收起。
//   Panel --overlay [--always-show] <url>
//                          头像悬停浮层：盖满整块屏幕、完全透明、鼠标穿透。持续把鼠标位置告诉页面；
//                          炉石不在前台满 1.5 秒就隐藏，回到前台立即显示（--always-show 关闭这项检查）；
//                          Control+Option+B 手动隐藏浮层（期间炉石回到前台也不显示），再按一次恢复自动行为；
//                          Control+Option+L 切换标定模式；
//                          Control+Option+C 打开或收起阵容表（也可以点它的标题）；
//                          Control+Option+D 拔线（要先运行一次 tools/install_unplug.sh）；
//                          战斗阶段页面上有"拔线"按钮，点它等同于按 Control+Option+D。
import AppKit
import WebKit
import Carbon
import OverlayVisibility

let usage = """
用法：
  Panel <网址>                                侧边面板（启动时隐藏，Control+Option+B 呼出和收起）
  Panel --overlay [--always-show] <网址>      头像悬停浮层：炉石不在前台时自动隐藏，--always-show 则一直显示；
                                              Control+Option+B 手动隐藏或恢复，Control+Option+L 标定模式，
                                              Control+Option+D 拔线

"""

func warn(_ text: String) {
    FileHandle.standardError.write((text + "\n").data(using: .utf8)!)
}

var arguments = Array(CommandLine.arguments.dropFirst())
let overlayMode = arguments.first == "--overlay"
if overlayMode { arguments.removeFirst() }
let alwaysShow = overlayMode && arguments.first == "--always-show"
if alwaysShow { arguments.removeFirst() }
guard arguments.count == 1, let url = URL(string: arguments[0]), url.scheme != nil else {
    FileHandle.standardError.write(usage.data(using: .utf8)!)
    exit(2)
}

let hotKeySignature = OSType(0x42475050) // 'BGPP'
let toggleHotKeyID: UInt32 = 1       // Control+Option+B
let calibrationHotKeyID: UInt32 = 2  // Control+Option+L
let unplugHotKeyID: UInt32 = 3       // Control+Option+D
let compsHotKeyID: UInt32 = 4        // Control+Option+C
let unplugTool = "/usr/local/libexec/bgpanel-unplug" // installed by tools/install_unplug.sh

@MainActor
final class Shell: NSObject, WKNavigationDelegate {
    let window: NSPanel
    let webView: WKWebView
    let overlay: Bool
    let alwaysShow: Bool
    let url: URL
    private var pageLoaded = false
    private var lastPointer: [CGFloat]?
    private var timer: Timer?
    private var manuallyHidden = false           // overlay: hidden with Control+Option+B
    private var hearthstoneLeftAt: TimeInterval? // overlay: uptime when Hearthstone stopped being frontmost
    private var clickMonitor: Any?               // overlay: global left-click monitor for the unplug button
    private var unplugging = false               // overlay: an unplug is running; further presses are ignored

    init(window: NSPanel, webView: WKWebView, overlay: Bool, alwaysShow: Bool, url: URL) {
        self.window = window
        self.webView = webView
        self.overlay = overlay
        self.alwaysShow = alwaysShow
        self.url = url
        super.init()
        webView.navigationDelegate = self
    }

    func toggleVisible() {
        if overlay {
            manuallyHidden.toggle()
            updateOverlayVisibility()
            return
        }
        if window.isVisible {
            window.orderOut(nil)
        } else {
            window.orderFrontRegardless()
            lastPointer = nil // resend the pointer once visible again
        }
    }

    func handleHotKey(_ id: UInt32) {
        switch id {
        case toggleHotKeyID:
            toggleVisible()
        case calibrationHotKeyID where overlay:
            if pageLoaded {
                webView.evaluateJavaScript("window.bgToggleCalibration && window.bgToggleCalibration()") { _, _ in }
            }
        case unplugHotKeyID where overlay:
            unplug()
        case compsHotKeyID where overlay:
            if pageLoaded {
                webView.evaluateJavaScript("window.bgToggleComps && window.bgToggleComps()") { _, _ in }
            }
        default:
            break
        }
    }

    // ---- unplug (overlay mode) ----

    // Shows a short notice on the page; the text is passed as a JSON string, never spliced into the script.
    private func notice(_ text: String) {
        guard pageLoaded, let data = try? JSONSerialization.data(withJSONObject: [text]),
              let json = String(data: data, encoding: .utf8) else { return }
        webView.evaluateJavaScript("window.bgNotice && window.bgNotice(\(json)[0])") { _, _ in }
    }

    // Runs the root-owned unplug tool through sudo without a password prompt (-n): it cuts the one connection
    // to the game server and lets it go at once. Its single line of output is shown as the notice.
    func unplug() {
        guard !unplugging else { return }
        guard FileManager.default.isExecutableFile(atPath: unplugTool) else {
            notice("拔线还没安装：先运行一次 tools/install_unplug.sh")
            return
        }
        unplugging = true
        notice("正在拔线…")
        DispatchQueue.global(qos: .userInitiated).async {
            let process = Process()
            process.executableURL = URL(fileURLWithPath: "/usr/bin/sudo")
            process.arguments = ["-n", unplugTool]
            let out = Pipe()
            process.standardOutput = out
            process.standardError = Pipe()
            process.standardInput = FileHandle.nullDevice
            var message = "拔线失败：没有免密码授权（重新运行安装脚本）"
            do {
                try process.run()
                let data = out.fileHandleForReading.readDataToEndOfFile()
                process.waitUntilExit()
                let line = String(data: data, encoding: .utf8)?
                    .split(separator: "\n").last.map(String.init) ?? ""
                if !line.isEmpty {
                    message = process.terminationStatus == 0 ? line : "没有拔线：" + line
                }
            } catch {
                message = "拔线失败：" + error.localizedDescription
            }
            DispatchQueue.main.async {
                self.unplugging = false
                self.notice(message)
            }
        }
    }

    // ---- pointer polling (overlay mode) ----

    func startPointerPolling() {
        let timer = Timer(timeInterval: 1.0 / 20.0, repeats: true) { [weak self] _ in
            MainActor.assumeIsolated {
                self?.updateOverlayVisibility()
                self?.sendPointer()
            }
        }
        RunLoop.main.add(timer, forMode: .common)
        self.timer = timer
        // The overlay lets clicks through to the game, so clicks are watched globally (position only) and the
        // page says whether one landed on its unplug button.
        clickMonitor = NSEvent.addGlobalMonitorForEvents(matching: .leftMouseDown) { [weak self] _ in
            MainActor.assumeIsolated { self?.handleClick() }
        }
    }

    private func handleClick() {
        guard pageLoaded, window.isVisible, !unplugging else { return }
        let frame = window.frame
        let mouse = NSEvent.mouseLocation
        guard frame.contains(mouse) else { return }
        let args = [mouse.x - frame.minX, frame.maxY - mouse.y, frame.width, frame.height]
            .map { "\(Double($0))" }.joined(separator: ",")
        webView.evaluateJavaScript("window.bgClick ? window.bgClick(\(args)) : false") { [weak self] result, _ in
            if (result as? Bool) == true {
                MainActor.assumeIsolated { self?.unplug() }
            }
        }
    }

    /// Overlay shown only while Hearthstone is frontmost (after a 1.5 s grace), unless hidden by hand
    /// or started with --always-show. Reads the frontmost app's bundle id only.
    private func updateOverlayVisibility() {
        let now = ProcessInfo.processInfo.systemUptime
        let inFront = NSWorkspace.shared.frontmostApplication?.bundleIdentifier == hearthstoneBundleID
        if inFront {
            hearthstoneLeftAt = nil
        } else if hearthstoneLeftAt == nil {
            hearthstoneLeftAt = now
        }
        let show = overlayShouldShow(manuallyHidden: manuallyHidden, hearthstoneInFront: inFront,
                                     secondsSinceHearthstoneLeft: now - (hearthstoneLeftAt ?? now),
                                     alwaysShow: alwaysShow)
        if show && !window.isVisible {
            window.orderFrontRegardless()
            lastPointer = nil // resend the pointer once visible again
            sendPointer()
        } else if !show && window.isVisible {
            window.orderOut(nil)
        }
    }

    private func sendPointer() {
        guard pageLoaded, window.isVisible else { return }
        let frame = window.frame
        let mouse = NSEvent.mouseLocation // global, bottom-left origin
        let pointer: [CGFloat] = frame.contains(mouse)
            ? [mouse.x - frame.minX, frame.maxY - mouse.y, frame.width, frame.height]
            : [-1, -1, frame.width, frame.height] // on another screen: outside
        if pointer == lastPointer { return }
        lastPointer = pointer
        let js = "window.bgPointer && window.bgPointer(\(pointer.map { "\(Double($0))" }.joined(separator: ",")))"
        webView.evaluateJavaScript(js) { _, _ in } // failures (page not ready) are ignored
    }

    // ---- WKNavigationDelegate ----

    func webView(_ webView: WKWebView, didStartProvisionalNavigation navigation: WKNavigation!) {
        pageLoaded = false
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        pageLoaded = true
        lastPointer = nil
    }

    func webView(_ webView: WKWebView, didFail navigation: WKNavigation!, withError error: Error) {
        retryLoad(after: error)
    }

    func webView(_ webView: WKWebView, didFailProvisionalNavigation navigation: WKNavigation!, withError error: Error) {
        retryLoad(after: error)
    }

    /// The shell may start a moment before the server is ready: try again every 2 seconds, indefinitely.
    private func retryLoad(after error: Error) {
        pageLoaded = false
        let nsError = error as NSError
        if nsError.domain == NSURLErrorDomain && nsError.code == NSURLErrorCancelled {
            return // superseded by a newer load, which reports for itself
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) { [weak self] in
            MainActor.assumeIsolated {
                guard let self else { return }
                self.webView.load(URLRequest(url: self.url))
            }
        }
    }
}

let app = NSApplication.shared
app.setActivationPolicy(.accessory)

let window: NSPanel
if overlayMode {
    guard let screen = NSScreen.main else {
        warn("找不到屏幕，无法显示浮层")
        exit(1)
    }
    let frame = screen.frame // the whole screen, not visibleFrame
    window = NSPanel(contentRect: frame, styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
    window.setFrame(frame, display: false)
    window.level = .screenSaver
    window.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .stationary, .ignoresCycle]
    window.isOpaque = false
    window.backgroundColor = .clear
    window.hasShadow = false
    window.ignoresMouseEvents = true
    window.hidesOnDeactivate = false
} else {
    let screenFrame = NSScreen.main?.visibleFrame ?? NSRect(x: 0, y: 0, width: 1440, height: 900)
    let panelWidth: CGFloat = 360
    let panelHeight = screenFrame.height * 0.8
    let panelRect = NSRect(
        x: screenFrame.maxX - panelWidth,
        y: screenFrame.minY + (screenFrame.height - panelHeight) / 2,
        width: panelWidth,
        height: panelHeight
    )
    window = NSPanel(
        contentRect: panelRect,
        styleMask: [.nonactivatingPanel, .resizable, .titled, .fullSizeContentView],
        backing: .buffered,
        defer: false
    )
    window.level = .screenSaver
    window.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .stationary]
    window.isMovableByWindowBackground = true
    window.alphaValue = 0.92
    window.titleVisibility = .hidden
    window.titlebarAppearsTransparent = true
}

let webView = WKWebView(frame: window.contentView!.bounds)
webView.autoresizingMask = [.width, .height]
if overlayMode {
    webView.setValue(false, forKey: "drawsBackground")
}
window.contentView!.addSubview(webView)
// Top-level code runs on the main thread; say so to the compiler.
let shell = MainActor.assumeIsolated { Shell(window: window, webView: webView, overlay: overlayMode, alwaysShow: alwaysShow,
                                                url: url) }
webView.load(URLRequest(url: url))

if overlayMode {
    window.orderFrontRegardless() // transparent and click-through: shown from the start
    MainActor.assumeIsolated { shell.startPointerPolling() }
}
// 侧边面板启动时不显示，避免挡住游戏；按快捷键才呼出。

// 全局快捷键：按 EventHotKeyID 的 id 分派
var eventType = EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyPressed))
InstallEventHandler(GetApplicationEventTarget(), { _, event, _ in
    var hotKeyID = EventHotKeyID()
    let err = GetEventParameter(event, EventParamName(kEventParamDirectObject), EventParamType(typeEventHotKeyID),
                                nil, MemoryLayout<EventHotKeyID>.size, nil, &hotKeyID)
    guard err == noErr, hotKeyID.signature == hotKeySignature else { return OSStatus(eventNotHandledErr) }
    MainActor.assumeIsolated { shell.handleHotKey(hotKeyID.id) }
    return noErr
}, 1, &eventType, nil, nil)

func registerHotKey(_ keyCode: Int, id: UInt32) -> (EventHotKeyRef?, OSStatus) {
    var ref: EventHotKeyRef?
    let status = RegisterEventHotKey(UInt32(keyCode), UInt32(controlKey | optionKey),
                                     EventHotKeyID(signature: hotKeySignature, id: id),
                                     GetApplicationEventTarget(), 0, &ref)
    return (ref, status)
}

var hotKeyRefs: [EventHotKeyRef?] = []
let (toggleRef, toggleStatus) = registerHotKey(kVK_ANSI_B, id: toggleHotKeyID)
hotKeyRefs.append(toggleRef)
if overlayMode {
    if toggleStatus != noErr {
        warn("快捷键 Control+Option+B 注册失败（\(toggleStatus)），无法手动隐藏浮层")
    }
    let (calibrationRef, calibrationStatus) = registerHotKey(kVK_ANSI_L, id: calibrationHotKeyID)
    hotKeyRefs.append(calibrationRef)
    if calibrationStatus != noErr {
        warn("快捷键 Control+Option+L 注册失败（\(calibrationStatus)），无法切换标定模式")
    }
    let (unplugRef, unplugStatus) = registerHotKey(kVK_ANSI_D, id: unplugHotKeyID)
    hotKeyRefs.append(unplugRef)
    if unplugStatus != noErr {
        warn("快捷键 Control+Option+D 注册失败（\(unplugStatus)），无法拔线")
    }
    let (compsRef, compsStatus) = registerHotKey(kVK_ANSI_C, id: compsHotKeyID)
    hotKeyRefs.append(compsRef)
    if compsStatus != noErr {
        warn("快捷键 Control+Option+C 注册失败（\(compsStatus)），阵容表只能用鼠标点开")
    }
} else if toggleStatus != noErr {
    warn("快捷键注册失败（\(toggleStatus)），面板将一直显示")
    window.orderFrontRegardless() // 没有快捷键就无法呼出，只能直接显示
}

app.run()
