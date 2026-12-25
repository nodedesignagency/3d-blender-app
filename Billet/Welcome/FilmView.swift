import ImageIO
import SwiftUI
import UIKit

/// The film of the press, filling the screen.
struct FilmScreen: UIViewRepresentable {
    let model: PressModel
    /// Read here so that SwiftUI updates the view when it changes.
    let cuts: Int

    func makeUIView(context: Context) -> FilmView { FilmView(model: model) }
    func updateUIView(_ view: FilmView, context: Context) { view.cut(to: cuts) }
    static func dismantleUIView(_ view: FilmView, coordinator: ()) { view.stop() }
}

/// Two pictures at a time, the second faded in over the first by how far it is between their
/// moments: that's what keeps slow movement from stepping. The idle light is another two, on top.
final class FilmView: UIView {
    private let model: PressModel
    private let pictures: Pictures?
    private let film = Pair()
    private let light = Pair()
    private var link: CADisplayLink?
    private var last: CFTimeInterval?
    private var lightShare = 1.0
    /// Where the light had got to when the finger came down: it fades from there.
    private var lightMoment = 0.0
    private var cuts = 0

    init(model: PressModel) {
        self.model = model
        pictures = Pictures(named: "press")
        super.init(frame: .zero)
        backgroundColor = .black
        isUserInteractionEnabled = false
        clipsToBounds = true
        layer.addSublayer(film.layer)
        layer.addSublayer(light.layer)
        show(waiting: true)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError("made in code") }

    override func layoutSubviews() {
        super.layoutSubviews()
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        film.fill(bounds)
        light.fill(bounds)
        CATransaction.commit()
    }

    override func didMoveToWindow() {
        super.didMoveToWindow()
        guard window != nil else { return stop() }
        guard link == nil else { return }
        let link = CADisplayLink(target: self, selector: #selector(tick))
        link.add(to: .main, forMode: .common)
        self.link = link
    }

    func stop() {
        link?.invalidate()
        link = nil
        last = nil
    }

    /// Fades to where the film is now.
    func cut(to number: Int) {
        guard number != cuts else { return }
        cuts = number
        let fade = CATransition()
        fade.type = .fade
        fade.duration = 0.5
        layer.add(fade, forKey: "cut")
        lightShare = model.press.shot.lightShare
        show(waiting: true)
    }

    @objc private func tick(_ link: CADisplayLink) {
        defer { last = link.targetTimestamp }
        guard let last else { return }
        let step = link.targetTimestamp - last
        model.advance(by: step)
        // The light leaves quickly under a finger, and comes back slowly.
        let wanted = model.press.shot.lightShare
        let pace = step / (wanted < lightShare ? 0.18 : 0.8)
        lightShare = wanted < lightShare ? max(wanted, lightShare - pace) : min(wanted, lightShare + pace)
        show(waiting: false)
    }

    private func show(waiting: Bool) {
        guard let pictures else { return }
        let shot = model.press.shot
        let main = pictures.reel.blend(shot.part, at: shot.moment)
        if shot.lightShare > 0 { lightMoment = shot.light }
        let sheen = pictures.reel.blend(.idle, at: lightMoment)
        pictures.prepare(needed(around: main, in: shot.part, light: sheen))

        CATransaction.begin()
        CATransaction.setDisableActions(true)
        film.show(main, from: pictures, waiting: waiting)
        // At either end of its path there's no light at all, so the film alone will do.
        let isLit = lightShare > 0.001 && lightMoment > 0
        if isLit { light.show(sheen, from: pictures, waiting: false) }
        light.layer.opacity = isLit && light.isReady ? Float(lightShare) : 0
        CATransaction.commit()
    }

    /// What's on screen, what's either side of it, and how the next part begins.
    private func needed(around blend: Reel.Blend, in part: Part, light: Reel.Blend) -> [Int] {
        guard let reel = pictures?.reel else { return [] }
        let strip = reel.pictures(of: part)
        var list = [blend.from, blend.to]
        list += (1...9).map { blend.to + $0 }.filter(strip.contains)
        list += (1...4).map { blend.from - $0 }.filter(strip.contains)
        switch part {
        case .hold where blend.from - strip.lowerBound < 3:
            list += [light.from, light.to, light.to + 1].filter(reel.pictures(of: .idle).contains)
        case .hold where strip.upperBound - blend.to < 20:
            list += reel.pictures(of: .stamp).prefix(6)
        case .stamp, .glow:
            list += Array(reel.pictures(of: .glow)) + reel.pictures(of: .open).prefix(6)
        default: break
        }
        return list
    }

    /// One picture, and the next one fading in over it.
    private final class Pair {
        let layer = CALayer()
        private let under = CALayer()
        private let over = CALayer()
        private var shown = (under: -1, over: -1)
        private(set) var isReady = false

        init() {
            for part in [under, over] {
                part.contentsGravity = .resizeAspectFill
                part.masksToBounds = true
                layer.addSublayer(part)
            }
        }

        func fill(_ bounds: CGRect) {
            for part in [layer, under, over] { part.frame = bounds }
        }

        func show(_ blend: Reel.Blend, from pictures: Pictures, waiting: Bool) {
            // Until a picture is unpacked, keep the last one rather than show nothing.
            if shown.under != blend.from {
                guard let picture = pictures.picture(blend.from, waiting: waiting) else { return }
                under.contents = picture
                shown.under = blend.from
                isReady = true
            }
            if shown.over != blend.to, let picture = pictures.picture(blend.to, waiting: waiting) {
                over.contents = picture
                shown.over = blend.to
            }
            over.opacity = shown.over == blend.to ? Float(blend.share) : 0
        }
    }
}

/// Unpacks pictures ahead of the film, off the main thread, and forgets the ones it's done with.
final class Pictures: @unchecked Sendable {
    let reel: Reel
    private let queue = DispatchQueue(label: "billet.pictures", qos: .userInteractive)
    private let lock = NSLock()
    private var ready: [Int: CGImage] = [:]
    private var wanted: Set<Int> = []
    private var asked: Set<Int> = []

    init?(named name: String) {
        guard let url = Bundle.main.url(forResource: name, withExtension: "reel"),
              let data = try? Data(contentsOf: url, options: .mappedIfSafe),
              let reel = Reel(data)
        else {
            assertionFailure("\(name).reel isn't in the app, or is broken")
            return nil
        }
        self.reel = reel
    }

    func picture(_ number: Int, waiting: Bool) -> CGImage? {
        if let picture = lock.withLock({ ready[number] }) { return picture }
        guard waiting, let picture = Self.unpack(reel[number]) else { return nil }
        lock.withLock { ready[number] = picture }
        return picture
    }

    /// The first in the list are unpacked first.
    func prepare(_ list: [Int]) {
        let missing: [Int] = lock.withLock {
            let now = Set(list)
            guard now != wanted else { return [] }
            wanted = now
            ready = ready.filter { now.contains($0.key) }
            var missing: [Int] = []
            for number in list where ready[number] == nil && asked.insert(number).inserted { missing.append(number) }
            return missing
        }
        for number in missing {
            queue.async { [self] in
                let isWanted = lock.withLock { wanted.contains(number) }
                let picture = isWanted ? Self.unpack(reel[number]) : nil
                lock.withLock {
                    asked.remove(number)
                    if let picture, wanted.contains(number) { ready[number] = picture }
                }
            }
        }
    }

    private static func unpack(_ data: Data) -> CGImage? {
        guard let source = CGImageSourceCreateWithData(data as CFData, nil) else { return nil }
        let options = [kCGImageSourceShouldCacheImmediately: true] as CFDictionary
        return CGImageSourceCreateImageAtIndex(source, 0, options)
    }
}
