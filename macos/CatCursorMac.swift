import Cocoa
import CoreGraphics

// Cute 3D Pet Desktop Companion for macOS 13+ (Native Swift + AppKit)
// Shares the exact same 8 3D sprite atlases (data/cat3d-*.png) as Windows!

struct HeartParticle {
    var x: CGFloat
    var y: CGFloat
    var vx: CGFloat
    var vy: CGFloat
    var life: CGFloat
    var maxLife: CGFloat
    var scale: CGFloat
    var phase: CGFloat
}

enum PetState {
    case walk, pounce, sit, loaf, swat, roam, stretch, groom, scrollRoll, dizzy, goSleepCorner, cornerSleep
}

class PetView: NSView {
    var atlas: CGImage?
    var row: Int = 24
    var col: Int = 0
    var displaySize: CGFloat = 108
    var headroom: CGFloat = 44
    var state: PetState = .sit
    var fxClock: CGFloat = 0
    var bankAngle: CGFloat = 0
    var squashVal: CGFloat = 0
    var hearts: [HeartParticle] = []

    override var isOpaque: Bool { false }

    override func draw(_ dirtyRect: NSRect) {
        NSColor.clear.setFill()
        dirtyRect.fill()

        guard let ctx = NSGraphicsContext.current?.cgContext, let atlas = atlas else { return }
        ctx.interpolationQuality = .high

        let cell: CGFloat = 128
        // CGImage coordinates have origin at top-left
        let cropRect = CGRect(x: CGFloat(col) * cell, y: CGFloat(row) * cell, width: cell, height: cell)
        if let cropped = atlas.cropping(to: cropRect) {
            ctx.saveGState()
            if abs(bankAngle) > 0.05 || abs(squashVal) > 0.002 {
                // Feet pivot in macOS bottom-left coordinates
                let px = displaySize * 0.5
                let py = displaySize * 0.14
                ctx.translateBy(x: px, y: py)
                ctx.rotate(by: -bankAngle * .pi / 180.0)
                ctx.scaleBy(x: 1.0 - squashVal, y: 1.0 + squashVal)
                ctx.translateBy(x: -px, y: -py)
            }
            let destRect = CGRect(x: 0, y: 0, width: displaySize, height: displaySize)
            ctx.draw(cropped, in: destRect)
            ctx.restoreGState()
        }

        // Floating sleepy 'z' in Focus Mode
        if state == .cornerSleep {
            let zOff = (fxClock * 12).truncatingRemainder(dividingBy: 24)
            let alpha = max(0, 0.85 * (1.0 - zOff / 24.0))
            let attrs: [NSAttributedString.Key: Any] = [
                .font: NSFont.boldSystemFont(ofSize: 13),
                .foregroundColor: NSColor(calibratedRed: 0.52, green: 0.56, blue: 0.74, alpha: alpha)
            ]
            NSString(string: "z").draw(at: NSPoint(x: displaySize * 0.62, y: displaySize * 0.82 + zOff), withAttributes: attrs)
        }

        // Orbiting golden stars when Dizzy
        if state == .dizzy {
            for s in 0..<3 {
                let a = fxClock * 6.5 + CGFloat(s) * (.pi * 2.0 / 3.0)
                let sx = displaySize * 0.5 + cos(a) * (displaySize * 0.24)
                let sy = displaySize * 0.82 + sin(a) * 7.0
                drawStar(ctx: ctx, cx: sx, cy: sy, r: 7.5)
            }
        }

        // Floating pink petting hearts
        for h in hearts {
            let t = h.life / h.maxLife
            let alpha = max(0, 0.95 * (1.0 - t * t))
            drawHeart(ctx: ctx, cx: displaySize * 0.5 + h.x, cy: displaySize * 0.76 - h.y, size: 13 * h.scale, alpha: alpha)
        }
    }

    private func drawHeart(ctx: CGContext, cx: CGFloat, cy: CGFloat, size: CGFloat, alpha: CGFloat) {
        let r = size * 0.5
        let path = CGMutablePath()
        path.move(to: CGPoint(x: cx, y: cy - r * 0.8))
        path.addCurve(to: CGPoint(x: cx, y: cy + r * 0.35),
                      control1: CGPoint(x: cx - r * 1.4, y: cy - r * 0.1),
                      control2: CGPoint(x: cx - r * 1.1, y: cy + r * 1.1))
        path.addCurve(to: CGPoint(x: cx, y: cy - r * 0.8),
                      control1: CGPoint(x: cx + r * 1.1, y: cy + r * 1.1),
                      control2: CGPoint(x: cx + r * 1.4, y: cy - r * 0.1))
        ctx.addPath(path)
        ctx.setFillColor(NSColor(calibratedRed: 1.0, green: 0.46, blue: 0.62, alpha: alpha).cgColor)
        ctx.setStrokeColor(NSColor(white: 1.0, alpha: alpha).cgColor)
        ctx.setLineWidth(1.3)
        ctx.drawPath(using: .fillStroke)
    }

    private func drawStar(ctx: CGContext, cx: CGFloat, cy: CGFloat, r: CGFloat) {
        let path = CGMutablePath()
        for i in 0..<8 {
            let rad = (i % 2 == 0) ? r : r * 0.38
            let a = CGFloat(i) * .pi / 4.0
            let pt = CGPoint(x: cx + cos(a) * rad, y: cy + sin(a) * rad)
            if i == 0 { path.move(to: pt) } else { path.addLine(to: pt) }
        }
        path.closeSubpath()
        ctx.addPath(path)
        ctx.setFillColor(NSColor(calibratedRed: 1.0, green: 0.84, blue: 0.24, alpha: 0.95).cgColor)
        ctx.setStrokeColor(NSColor(calibratedRed: 0.55, green: 0.34, blue: 0.05, alpha: 0.8).cgColor)
        ctx.setLineWidth(1.1)
        ctx.drawPath(using: .fillStroke)
    }
}

class AppDelegate: NSObject, NSApplicationDelegate {
    var window: NSWindow!
    var petView: PetView!
    var statusItem: NSStatusItem!
    var timer: Timer?

    var currentSkin: String = UserDefaults.standard.string(forKey: "petSkin") ?? "black"
    var displaySize: CGFloat = CGFloat(UserDefaults.standard.integer(forKey: "petSize") == 0 ? 108 : UserDefaults.standard.integer(forKey: "petSize"))
    var focusMode = false
    var skinMenuItems: [String: NSMenuItem] = [:]
    var sizeMenuItems: [Int: NSMenuItem] = [:]
    var focusMenuItem: NSMenuItem?

    var catX: CGFloat = 400, catY: CGFloat = 400, catYaw: CGFloat = 45
    var velX: CGFloat = 0, velY: CGFloat = 0
    var circleChaseEnergy: CGFloat = 0
    var bankAngle: CGFloat = 0, targetBankAngle: CGFloat = 0
    var squashVal: CGFloat = 0, squashVel: CGFloat = 0
    var lastTickTime: CFTimeInterval = CACurrentMediaTime()
    var animFrame: CGFloat = 0, idleSec: CGFloat = 0
    var pounceProgress: CGFloat = 0, pounceCooldown: CGFloat = 0
    var swatProgress: CGFloat = 0, queuedSwat = false
    var actionProgress: CGFloat = 0, rollTimer: CGFloat = 0, dizzyTimer: CGFloat = 0
    var pounceDirX: CGFloat = 1, pounceDirY: CGFloat = 0
    var state: PetState = .sit

    var lastShakeDir = 0, shakeReversals = 0
    var shakeWindow: CGFloat = 0
    var petEnergy: CGFloat = 0, petCooldown: CGFloat = 0
    var idleActionTimer: CGFloat = 11
    var roamTargetX: CGFloat = 0, roamTargetY: CGFloat = 0
    var lastCursor = NSEvent.mouseLocation
    var pendingClick = false, pendingScroll = false

    func applicationDidFinishLaunching(_ notification: Notification) {
        NSApp.setActivationPolicy(.accessory)

        let p = NSEvent.mouseLocation
        catX = p.x - 36
        catY = p.y - 6
        lastCursor = p

        petView = PetView(frame: NSRect(x: 0, y: 0, width: displaySize, height: displaySize + 44))
        petView.displaySize = displaySize

        window = NSWindow(
            contentRect: NSRect(x: catX, y: catY, width: displaySize, height: displaySize + 44),
            styleMask: .borderless,
            backing: .buffered,
            defer: false
        )
        window.isOpaque = false
        window.backgroundColor = .clear
        window.level = .screenSaver
        window.ignoresMouseEvents = true
        window.hasShadow = false
        window.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .stationary]
        window.contentView = petView
        window.orderFrontRegardless()

        loadSkin(currentSkin)
        setupMenuBar()
        setupGlobalMonitors()

        timer = Timer.scheduledTimer(withTimeInterval: 0.016, repeats: true) { [weak self] _ in
            self?.onTick()
        }
    }

    func assetPath(for skin: String) -> String? {
        if let res = Bundle.main.resourcePath {
            let p = (res as NSString).appendingPathComponent("cat3d-\(skin).png")
            if FileManager.default.fileExists(atPath: p) { return p }
        }
        let exeDir = (CommandLine.arguments[0] as NSString).deletingLastPathComponent
        let candidates = [
            (exeDir as NSString).appendingPathComponent("data/cat3d-\(skin).png"),
            (exeDir as NSString).appendingPathComponent("../data/cat3d-\(skin).png")
        ]
        return candidates.first { FileManager.default.fileExists(atPath: $0) }
    }

    func loadSkin(_ skin: String) {
        guard let path = assetPath(for: skin) ?? assetPath(for: "black"),
              let img = NSImage(contentsOfFile: path),
              let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else { return }
        petView.atlas = cg
        currentSkin = skin
        UserDefaults.standard.set(skin, forKey: "petSkin")
        for (k, item) in skinMenuItems { item.state = (k == skin) ? .on : .off }
    }

    func setSize(_ sz: Int) {
        displaySize = CGFloat(sz)
        petView.displaySize = displaySize
        UserDefaults.standard.set(sz, forKey: "petSize")
        window.setContentSize(NSSize(width: displaySize, height: displaySize + 44))
        petView.frame = NSRect(x: 0, y: 0, width: displaySize, height: displaySize + 44)
        for (k, item) in sizeMenuItems { item.state = (k == sz) ? .on : .off }
    }

    func setupMenuBar() {
        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
        statusItem.button?.title = "🐱"

        let menu = NSMenu()
        focusMenuItem = NSMenuItem(title: "Focus Mode — Sleep in Corner (⌥⇧C)", action: #selector(toggleFocus), keyEquivalent: "")
        focusMenuItem?.target = self
        menu.addItem(focusMenuItem!)
        menu.addItem(NSMenuItem.separator())

        let petSub = NSMenu()
        let pets: [(String, String)] = [
            ("black", "Mèo Đen (Mắt vàng)"),
            ("siamese", "Mèo Xiêm (Mắt xanh)"),
            ("orange", "Mèo Cam Mướp"),
            ("white", "Mèo Tam Thể Kem"),
            ("gray", "Mèo Xám Anh"),
            ("shiba", "Cún Shiba Inu"),
            ("panda", "Gấu Trúc Panda"),
            ("capybara", "Capybara đội quýt")
        ]
        for (idx, (id, title)) in pets.enumerated() {
            if idx == 5 { petSub.addItem(NSMenuItem.separator()) }
            let mi = NSMenuItem(title: title, action: #selector(selectSkin(_:)), keyEquivalent: "")
            mi.representedObject = id
            mi.target = self
            mi.state = (id == currentSkin) ? .on : .off
            skinMenuItems[id] = mi
            petSub.addItem(mi)
        }
        let petRoot = NSMenuItem(title: "Đổi thú cưng 3D (8 mẫu)", action: nil, keyEquivalent: "")
        menu.setSubmenu(petSub, for: petRoot)
        menu.addItem(petRoot)

        let sizeSub = NSMenu()
        for (sz, title) in [(48, "Siêu nhỏ (48px)"), (64, "Nhỏ (64px)"), (84, "Vừa (84px)"), (108, "To (108px)"), (140, "Khổng lồ (140px)")] {
            let mi = NSMenuItem(title: title, action: #selector(selectSize(_:)), keyEquivalent: "")
            mi.tag = sz
            mi.target = self
            mi.state = (Int(displaySize) == sz) ? .on : .off
            sizeMenuItems[sz] = mi
            sizeSub.addItem(mi)
        }
        let sizeRoot = NSMenuItem(title: "Kích thước", action: nil, keyEquivalent: "")
        menu.setSubmenu(sizeSub, for: sizeRoot)
        menu.addItem(sizeRoot)

        menu.addItem(NSMenuItem.separator())
        let quit = NSMenuItem(title: "Thoát Cute Pet 3D", action: #selector(quitApp), keyEquivalent: "q")
        quit.target = self
        menu.addItem(quit)

        statusItem.menu = menu
    }

    func setupGlobalMonitors() {
        NSEvent.addGlobalMonitorForEvents(matching: .leftMouseDown) { [weak self] _ in self?.pendingClick = true }
        NSEvent.addGlobalMonitorForEvents(matching: .scrollWheel) { [weak self] _ in self?.pendingScroll = true }
        NSEvent.addGlobalMonitorForEvents(matching: .keyDown) { [weak self] ev in
            if ev.modifierFlags.contains([.option, .shift]) && ev.charactersIgnoringModifiers?.lowercased() == "c" {
                self?.toggleFocus()
            }
        }
    }

    @objc func selectSkin(_ sender: NSMenuItem) { if let id = sender.representedObject as? String { loadSkin(id) } }
    @objc func selectSize(_ sender: NSMenuItem) { setSize(sender.tag) }
    @objc func quitApp() { NSApp.terminate(nil) }

    @objc func toggleFocus() {
        focusMode.toggle()
        focusMenuItem?.state = focusMode ? .on : .off
        if focusMode {
            state = .goSleepCorner
            animFrame = 0
        } else {
            state = .sit
            idleSec = 0
            spawnHearts(2)
        }
    }

    func angleDiff(_ a: CGFloat, _ b: CGFloat) -> CGFloat {
        return ((b - a + 540).truncatingRemainder(dividingBy: 360) + 360).truncatingRemainder(dividingBy: 360) - 180
    }

    func smoothTurn(_ cur: CGFloat, _ tgt: CGFloat, _ factor: CGFloat, _ maxDeg: CGFloat) -> CGFloat {
        let diff = angleDiff(cur, tgt)
        let step = max(-maxDeg, min(maxDeg, diff * factor))
        return ((cur + step).truncatingRemainder(dividingBy: 360) + 360).truncatingRemainder(dividingBy: 360)
    }

    func facePoint(_ dx: CGFloat, _ dyDown: CGFloat, instant: Bool) {
        if abs(dx) < 0.01 && abs(dyDown) < 0.01 { return }
        var tYaw = atan2(dyDown, -dx) * 180.0 / .pi
        if tYaw < 0 { tYaw += 360 }
        let prev = catYaw
        catYaw = instant ? smoothTurn(catYaw, tYaw, 0.28, 7.5) : smoothTurn(catYaw, tYaw, 0.11, 3.6)
        let dYaw = angleDiff(prev, catYaw)
        if state == .walk || state == .roam || state == .goSleepCorner {
            targetBankAngle = max(-4.5, min(4.5, -dYaw * 1.15))
        }
    }

    func spawnHearts(_ count: Int) {
        squashVel = -1.25
        for _ in 0..<count {
            petView.hearts.append(HeartParticle(
                x: CGFloat.random(in: -17...17), y: CGFloat.random(in: 0...8),
                vx: CGFloat.random(in: -7...7), vy: CGFloat.random(in: -40 ... -26),
                life: 0, maxLife: CGFloat.random(in: 0.95...1.3),
                scale: CGFloat.random(in: 0.85...1.3), phase: CGFloat.random(in: 0...(2 * .pi))
            ))
        }
    }

    func onTick() {
        let now = CACurrentMediaTime()
        let dt = CGFloat(min(0.05, max(0.004, now - lastTickTime)))
        lastTickTime = now
        if pounceCooldown > 0 { pounceCooldown = max(0, pounceCooldown - dt) }
        if petCooldown > 0 { petCooldown = max(0, petCooldown - dt) }
        petView.fxClock += dt
        targetBankAngle = 0
        if abs(squashVal) > 0.0008 || abs(squashVel) > 0.008 {
            squashVel += (-150.0 * squashVal - 14.0 * squashVel) * dt
            squashVal = max(-0.095, min(0.095, squashVal + squashVel * dt))
        } else {
            squashVal = 0; squashVel = 0
        }

        for i in stride(from: petView.hearts.count - 1, through: 0, by: -1) {
            petView.hearts[i].life += dt
            petView.hearts[i].x += (petView.hearts[i].vx + sin(petView.hearts[i].life * 6 + petView.hearts[i].phase) * 10) * dt
            petView.hearts[i].y += petView.hearts[i].vy * dt
            if petView.hearts[i].life >= petView.hearts[i].maxLife { petView.hearts.remove(at: i) }
        }

        let target = NSEvent.mouseLocation
        let moveDx = target.x - lastCursor.x
        let moveDy = target.y - lastCursor.y
        let cursorMoved = hypot(moveDx, moveDy)
        lastCursor = target

        let dx = target.x - catX
        let dyUp = target.y - catY // macOS Y goes UP; dyDown = -dyUp
        let dyDown = -dyUp
        let dist = hypot(dx, dyUp)

        // Petting hearts
        if dist < displaySize * 0.46 && cursorMoved > 2.2 && cursorMoved < 45 {
            petEnergy += cursorMoved
            if petEnergy >= 46 && petCooldown <= 0 {
                petEnergy = 0; petCooldown = 0.55; spawnHearts(3)
            }
        } else {
            petEnergy = max(0, petEnergy - dt * 45)
        }

        if focusMode, let vf = NSScreen.main?.visibleFrame {
            pendingScroll = false; pendingClick = false
            let sx = vf.maxX - displaySize * 0.58
            let sy = vf.minY + displaySize * 0.24
            let sdx = sx - catX, sdy = sy - catY, sdist = hypot(sdx, sdy)
            if state == .goSleepCorner {
                if sdist <= 8 { catX = sx; catY = sy; velX = 0; velY = 0; catYaw = 60; state = .cornerSleep; animFrame = 0 }
                else {
                    facePoint(sdx, -sdy, instant: false)
                    let sp = min(360, max(140, sdist * 2.8))
                    let blend = 1.0 - exp(-dt * 8.5)
                    velX += ((sdx / sdist) * sp - velX) * blend
                    velY += ((sdy / sdist) * sp - velY) * blend
                    catX += velX * dt; catY += velY * dt
                    let curSp = hypot(velX, velY)
                    animFrame = (animFrame + dt * (6.5 + curSp * 0.024)).truncatingRemainder(dividingBy: 8)
                }
            } else {
                velX = 0; velY = 0
                state = .cornerSleep
                animFrame = (animFrame + dt * 3.2).truncatingRemainder(dividingBy: 8)
            }
            bankAngle += (targetBankAngle - bankAngle) * (1.0 - exp(-dt * 10.0))
            renderFrame()
            return
        }

        // Shake detector
        if shakeWindow > 0 {
            shakeWindow -= dt
            if shakeWindow <= 0 { shakeReversals = 0; lastShakeDir = 0 }
        }
        if abs(moveDx) > 22 {
            let dir = moveDx > 0 ? 1 : -1
            if lastShakeDir != 0 && dir != lastShakeDir {
                shakeReversals += 1; shakeWindow = 0.55
                if shakeReversals >= 4 && state != .dizzy {
                    state = .dizzy; dizzyTimer = 2.1; animFrame = 0; shakeReversals = 0; lastShakeDir = 0
                }
            } else if lastShakeDir == 0 { shakeWindow = 0.55 }
            lastShakeDir = dir
        }

        if pendingScroll {
            pendingScroll = false
            if state != .dizzy { state = .scrollRoll; rollTimer = 0.65 }
        }

        let startWalk: CGFloat = 42, stopWalk: CGFloat = 22
        if dist > stopWalk + 2 && cursorMoved > 1.8 {
            circleChaseEnergy = min(60, circleChaseEnergy + cursorMoved)
        } else {
            circleChaseEnergy = max(0, circleChaseEnergy - dt * 55)
        }

        if pendingClick {
            pendingClick = false
            if state != .dizzy {
                idleSec = 0; idleActionTimer = CGFloat.random(in: 10...18)
                if state == .swat { queuedSwat = true }
                else if dist <= 95 { facePoint(dx, dyDown, instant: true); squashVel = 1.05; state = .swat; swatProgress = 0; queuedSwat = false }
                else if pounceCooldown <= 0 && state != .pounce {
                    squashVel = 1.20
                    state = .pounce; pounceProgress = 0; pounceCooldown = 1.4
                    pounceDirX = dx / max(1, dist); pounceDirY = dyUp / max(1, dist)
                }
            }
        }

        if (state == .roam || state == .stretch || state == .groom) && (dist > startWalk + 16 || cursorMoved > 16) {
            state = dist > startWalk ? .walk : .sit
            idleActionTimer = CGFloat.random(in: 10...18)
        }

        switch state {
        case .dizzy:
            dizzyTimer -= dt; animFrame = (animFrame + dt * 12).truncatingRemainder(dividingBy: 8)
            if dizzyTimer <= 0 { state = .sit; idleSec = 0 }
        case .scrollRoll:
            rollTimer -= dt; animFrame = (animFrame + dt * 18).truncatingRemainder(dividingBy: 8)
            if rollTimer <= 0 { squashVel = -1.15; state = dist > startWalk ? .walk : .sit; animFrame = 0 }
        case .swat:
            swatProgress += dt * 3.3
            if swatProgress >= 1 {
                if queuedSwat && dist <= 105 { queuedSwat = false; facePoint(dx, dyDown, instant: true); squashVel = 0.95; swatProgress = 0 }
                else { queuedSwat = false; state = dist > startWalk ? .walk : .sit; animFrame = 0 }
            }
        case .pounce:
            facePoint(pounceDirX, -pounceDirY, instant: false)
            pounceProgress += dt * 2.6
            let sp = sin(min(1, pounceProgress) * .pi) * 460
            if dist > stopWalk {
                velX = pounceDirX * sp; velY = pounceDirY * sp
                catX += velX * dt; catY += velY * dt
            } else { velX *= 0.8; velY *= 0.8 }
            if pounceProgress >= 1 { squashVel = -1.45; state = dist > stopWalk + 8 ? .walk : .sit; animFrame = 0 }
        case .stretch:
            velX = 0; velY = 0
            actionProgress += dt * 0.65
            if actionProgress >= 1 { state = .sit; idleSec = 0; idleActionTimer = CGFloat.random(in: 10...19) }
        case .groom:
            velX = 0; velY = 0
            actionProgress += dt * 0.48
            if actionProgress >= 1 { state = .sit; idleSec = 0; idleActionTimer = CGFloat.random(in: 10...19) }
        case .roam:
            let rdx = roamTargetX - catX, rdy = roamTargetY - catY, rdist = hypot(rdx, rdy)
            if rdist <= 6 { velX = 0; velY = 0; state = .sit; idleSec = 0; idleActionTimer = CGFloat.random(in: 11...20); animFrame = 0 }
            else {
                facePoint(rdx, -rdy, instant: false)
                let sp = min(155, max(70, rdist * 1.9))
                let blend = 1.0 - exp(-dt * 7.5)
                velX += ((rdx / rdist) * sp - velX) * blend
                velY += ((rdy / rdist) * sp - velY) * blend
                catX += velX * dt; catY += velY * dt
                let curSp = hypot(velX, velY)
                animFrame = (animFrame + dt * (5.5 + curSp * 0.024)).truncatingRemainder(dividingBy: 8)
            }
        case .walk:
            if dist <= stopWalk && circleChaseEnergy < 18 { state = .sit; idleSec = 0; animFrame = 0 }
            else if dist > 4 {
                facePoint(dx, dyDown, instant: false)
                var sp = min(360, max(105, (dist - stopWalk) * 3.1))
                if dist <= stopWalk { sp = 85 }
                let blend = 1.0 - exp(-dt * 8.5)
                velX += ((dx / dist) * sp - velX) * blend
                velY += ((dyUp / dist) * sp - velY) * blend
                catX += velX * dt; catY += velY * dt
                let curSp = hypot(velX, velY)
                animFrame = (animFrame + dt * (6.2 + curSp * 0.023)).truncatingRemainder(dividingBy: 8)
            }
        case .sit, .loaf:
            let damp = exp(-dt * 12.0)
            velX *= damp; velY *= damp
            catX += velX * dt; catY += velY * dt
            let shouldChase = (dist > startWalk) || (dist > stopWalk + 4 && circleChaseEnergy >= 20)
            if shouldChase {
                if dist > 220 && pounceCooldown <= 0 {
                    state = .pounce; pounceProgress = 0; pounceCooldown = 1.4
                    pounceDirX = dx / max(1, dist); pounceDirY = dyUp / max(1, dist)
                } else { state = .walk; idleSec = 0; idleActionTimer = CGFloat.random(in: 10...18) }
            } else {
                if dist > 10 {
                    var tYaw = atan2(dyDown, -dx) * 180.0 / .pi
                    if tYaw < 0 { tYaw += 360 }
                    if abs(angleDiff(catYaw, tYaw)) > 10 { catYaw = smoothTurn(catYaw, tYaw, 0.09, 2.6) }
                }
                if cursorMoved > 3 { idleSec = 0; if state == .loaf { state = .sit } }
                else { idleSec += dt; idleActionTimer -= dt }

                if idleActionTimer <= 0 && cursorMoved <= 2 {
                    let r = Double.random(in: 0...1); actionProgress = 0
                    if r < 0.35 { state = .stretch }
                    else if r < 0.65 { state = .groom }
                    else {
                        let a = CGFloat.random(in: 0...(2 * .pi)), rad = CGFloat.random(in: 38...72)
                        roamTargetX = target.x + cos(a) * rad; roamTargetY = target.y + sin(a) * rad
                        state = .roam; animFrame = 0
                    }
                } else if idleSec > 7 {
                    if state != .loaf { state = .loaf; animFrame = 0 }
                    animFrame = (animFrame + dt * 3.6).truncatingRemainder(dividingBy: 8)
                } else {
                    if state != .sit { state = .sit; animFrame = 0 }
                    animFrame = (animFrame + dt * 6.8).truncatingRemainder(dividingBy: 8)
                }
            }
        default: break
        }

        bankAngle += (targetBankAngle - bankAngle) * (1.0 - exp(-dt * 10.0))
        if abs(bankAngle) < 0.05 && abs(targetBankAngle) < 0.05 { bankAngle = 0 }
        renderFrame()
    }

    func renderFrame() {
        let dir16 = (Int(round(catYaw / 22.5)) % 16 + 16) % 16
        let dir8  = (Int(round(catYaw / 45.0)) % 8 + 8) % 8
        var row = 0, col = 0
        switch state {
        case .walk, .roam, .goSleepCorner: row = dir16; col = Int(animFrame) % 8
        case .pounce: row = 16 + dir16; col = min(7, max(0, Int(pounceProgress * 8)))
        case .sit: row = 32 + dir16; col = Int(animFrame) % 8
        case .loaf, .cornerSleep: row = 48 + dir8; col = Int(animFrame) % 8
        case .swat: row = 56 + dir16; col = min(7, max(0, Int(swatProgress * 8)))
        case .stretch: row = 72 + dir8; col = min(7, max(0, Int(actionProgress * 8)))
        case .groom: row = 80 + dir8; col = Int(actionProgress * 16) % 8
        case .scrollRoll: row = 88 + dir8; col = Int(animFrame) % 8
        case .dizzy: row = 96 + dir8; col = Int(animFrame) % 8
        }

        petView.row = row
        petView.col = col
        petView.state = state
        petView.bankAngle = bankAngle
        petView.squashVal = squashVal
        window.setFrameOrigin(NSPoint(x: catX - displaySize * 0.5, y: catY - displaySize * 0.38))
        petView.needsDisplay = true
    }
}

let app = NSApplication.shared
let delegate = AppDelegate()
app.delegate = delegate
app.run()
