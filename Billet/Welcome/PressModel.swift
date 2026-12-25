import Observation
import SwiftUI
import UIKit

/// Runs the press: takes the finger, moves the film on with every screen refresh, and tells the
/// words, the button and the phone's motor what happened.
@MainActor
@Observable
final class PressModel {
    enum Words: Equatable { case invite, none, finished }

    private(set) var stage = PressRun.Stage.ready
    private(set) var isHeld = false
    private(set) var words = Words.invite
    /// Rises by one when the film should fade to where it is now rather than run there.
    private(set) var cuts = 0

    @ObservationIgnored private(set) var run = PressRun()
    @ObservationIgnored var prefersStillness = false
    private let heavy = UIImpactFeedbackGenerator(style: .heavy)
    private let rigid = UIImpactFeedbackGenerator(style: .rigid)
    private let soft = UIImpactFeedbackGenerator(style: .soft)
    @ObservationIgnored private var demo: Task<Void, Never>?

    init() {
        let settings = ProcessInfo.processInfo.environment
        if let moment = settings["BILLET_OPEN"], !moment.isEmpty {
            run.open(at: moment)
            words = run.stage == .done ? .finished : run.stage == .ready ? .invite : .none
            follow()
        }
        if settings["BILLET_DEMO"] == "1" { startDemo() }
    }

    func hold() {
        guard run.stage == .ready || run.stage == .falling else { return }
        if prefersStillness {
            run.finish()
            cuts += 1
            words = .finished
            heavy.impactOccurred()
            follow()
            return
        }
        run.hold()
        words = .none
        for motor in [heavy, rigid, soft] { motor.prepare() }
        soft.impactOccurred(intensity: 0.7)
        follow()
    }

    func letGo() {
        run.letGo()
        follow()
    }

    /// One press does it all, for VoiceOver and anyone who can't hold.
    func pressOnce() {
        hold()
        Task {
            try? await Task.sleep(for: .seconds(0.9))
            letGo()
        }
    }

    func restart() {
        run.restart()
        cuts += 1
        words = .invite
        follow()
    }

    func advance(by step: Double) {
        for event in run.advance(by: step) {
            switch event {
            case .slam:
                heavy.impactOccurred(intensity: 1)
                rigid.impactOccurred(intensity: 1)
            case .lift: soft.impactOccurred(intensity: 0.8)
            case .roller: soft.impactOccurred(intensity: 0.45)
            case .arrived: words = .finished
            }
        }
        // Let go too early, and it's back where it started.
        if run.stage == .ready, words == .none { words = .invite }
        follow()
    }

    /// Only what changed, so the words aren't laid out again on every frame.
    private func follow() {
        if stage != run.stage { stage = run.stage }
        if isHeld != run.isHeld { isHeld = run.isHeld }
    }

    private func startDemo() {
        demo = Task {
            while !Task.isCancelled {
                try? await Task.sleep(for: .seconds(1.8))
                hold()
                try? await Task.sleep(for: .seconds(1.1))
                letGo()
                try? await Task.sleep(for: .seconds(8.5))
                restart()
            }
        }
    }
}
