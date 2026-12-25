import ImageIO
import SwiftUI
import UIKit

/// The film of the press, filling the screen.
struct PressScreen: UIViewRepresentable {
    let model: PressModel
    /// Read here so that SwiftUI updates the view when it changes.
    let cuts: Int

    func makeUIView(context: Context) -> FilmView {
        FilmView(model: model)
    }

    func updateUIView(_ view: FilmView, context: Context) {
        view.cut(to: cuts)
    }

    static func dismantleUIView(_ view: FilmView, coordinator: ()) {
        view.stop()
    }
}

/// Shows one picture of the reel at a time, on every refresh of the screen.
final class FilmView: UIView {
    private let model: PressModel
    private let pictures: Pictures?
    private var link: CADisplayLink?
    private var last: CFTimeInterval?
    private var shown = -1
    private var cuts = 0

    init(model: PressModel) {
        self.model = model
        pictures = Pictures(named: "press")
        super.init(frame: .zero)
        backgroundColor = .black
        layer.contentsGravity = .resizeAspectFill
        layer.masksToBounds = true
        isUserInteractionEnabled = false
        show(waiting: true)
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError("made in code") }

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
        fade.duration = 0.45
        layer.add(fade, forKey: "cut")
        show(waiting: true)
    }

    @objc private func tick(_ link: CADisplayLink) {
        defer { last = link.timestamp }
        guard let last else { return }
        model.advance(by: link.timestamp - last)
        show(waiting: false)
    }

    private func show(waiting: Bool) {
        guard let pictures else { return }
        let wanted = pictures.reel.picture(at: model.run.head)
        pictures.prepare(around: wanted)
        guard wanted != shown, let picture = pictures.picture(wanted, waiting: waiting) else { return }
        CATransaction.begin()
        CATransaction.setDisableActions(!waiting)
        layer.contents = picture
        CATransaction.commit()
        shown = wanted
    }
}

/// Unpacks pictures a little ahead of the film, off the main thread, and forgets the rest.
final class Pictures: @unchecked Sendable {
    let reel: Reel
    private let queue = DispatchQueue(label: "billet.pictures", qos: .userInteractive)
    private let lock = NSLock()
    private var ready: [Int: CGImage] = [:]
    private var wanted = 0..<0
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

    /// Two behind, for when the press backs off, and eight ahead.
    func prepare(around number: Int) {
        let range = max(0, number - 2)..<min(reel.count, number + 9)
        let missing: [Int] = lock.withLock {
            guard range != wanted else { return [] }
            wanted = range
            ready = ready.filter { range.contains($0.key) }
            let missing = range.filter { ready[$0] == nil && !asked.contains($0) }
            asked.formUnion(missing)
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
