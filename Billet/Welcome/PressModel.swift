import Observation
import SwiftUI
import UIKit

/// Runs the press: takes the finger, moves it on with every refresh of the screen, and passes on
/// what happened to the words, the button and the phone's motor.
@MainActor
@Observable
final class PressModel {
    private(set) var stage = Press.Stage.ready
    private(set) var line = Press.Line.invite
    private(set) var isHeld = false
    private(set) var progress = 0.0
    private(set) var hasArrived = false
    /// Rises by one when the film should fade to where it is now rather than run there.
    private(set) var cuts = 0

    @ObservationIgnored private(set) var press = Press()
    @ObservationIgnored var prefersStillness = false
    private let heavy = UIImpactFeedbackGenerator(style: .heavy)
    private let rigid = UIImpactFeedbackGenerator(style: .rigid)
    private let soft = UIImpactFeedbackGenerator(style: .soft)
    @ObservationIgnored private var demo: Task<Void, Never>?

    init() {
        let settings = ProcessInfo.processInfo.environment
        if let moment = settings["BILLET_OPEN"], !moment.isEmpty {
            press.open(at: moment)
            hasArrived = press.stage == .done
            follow()
        }
        if settings["BILLET_DEMO"] == "1" { startDemo() }
    }

    func hold() {
        guard press.stage == .ready || press.stage == .holding else { return }
        if prefersStillness {
            press.finish()
            hasArrived = true
            cuts += 1
            heavy.impactOccurred()
        } else {
            press.hold()
            for motor in [heavy, rigid, soft] { motor.prepare() }
            soft.impactOccurred(intensity: 0.6)
        }
        follow()
    }

    func letGo() {
        press.letGo()
        follow()
    }

    /// One press does it all, for VoiceOver and anyone who can't hold.
    func pressOnce() {
        hold()
        Task {
            try? await Task.sleep(for: .seconds(Beat.full + 0.5))
            letGo()
        }
    }

    func restart() {
        press.restart()
        hasArrived = false
        cuts += 1
        follow()
    }

    func advance(by step: Double) {
        for event in press.advance(by: step) {
            switch event {
            case .strain(let strength): soft.impactOccurred(intensity: 0.25 + 0.55 * strength)
            case .touchdown: rigid.impactOccurred(intensity: 0.6)
            case .bite:
                heavy.impactOccurred(intensity: 1)
                rigid.impactOccurred(intensity: 1)
            case .lift: soft.impactOccurred(intensity: 0.8)
            case .roller: soft.impactOccurred(intensity: 0.45)
            case .arrived: hasArrived = true
            }
        }
        follow()
    }

    /// Only what changed, so nothing is laid out again for no reason.
    private func follow() {
        if stage != press.stage { stage = press.stage }
        if line != press.line { line = press.line }
        if isHeld != press.isHeld { isHeld = press.isHeld }
        if progress != press.progress { progress = press.progress }
    }

    private func startDemo() {
        demo = Task {
            while !Task.isCancelled {
                try? await Task.sleep(for: .seconds(2.2))
                hold()
                try? await Task.sleep(for: .seconds(Beat.full + 0.75))
                letGo()
                try? await Task.sleep(for: .seconds(8))
                restart()
            }
        }
    }
}
