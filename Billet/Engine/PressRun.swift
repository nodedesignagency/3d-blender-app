import Foundation

/// When things happen in the film of the press, in its own seconds. The same moments are in
/// `design/still-03/move.py`, which renders it: change both.
enum Beat {
    /// The card waits under the press.
    static let rest = 0.90
    /// Past this the press is too heavy to stop.
    static let noReturn = 1.24
    static let hit = 1.36
    /// While it's held down the heat swells and sinks between these two.
    static let glow = 1.52
    static let lift = 1.80
    /// The card has stopped under the camera, and the light is about to cross the name.
    static let words = 5.62
    static let end = 7.36
    /// A roller goes by under the card at each of these.
    static let rollers = [4.17, 4.42, 4.60, 4.83]
}

/// Where the film is, from what the finger does. Holding brings the press down and letting go
/// lifts it; let go early and it backs off. Plain Swift, so it can be checked without a phone.
struct PressRun: Equatable {
    enum Stage: Equatable { case ready, falling, pressed, opening, done }
    enum Event: Equatable { case slam, lift, roller, arrived }

    private(set) var stage = Stage.ready
    private(set) var head = Beat.rest
    private(set) var isHeld = false
    private var sinking = false
    private var waited = 0.0

    /// How hot the button is, 0 to 1: it warms as the press comes down.
    var heat: Double {
        switch stage {
        case .ready, .falling: max(0, min(1, (head - Beat.rest) / (Beat.hit - Beat.rest)))
        case .pressed: 1
        case .opening, .done: 0
        }
    }

    mutating func hold() {
        guard !isHeld, stage == .ready || stage == .falling else { return }
        isHeld = true
        waited = 0
        // A hint may be part way down: carry on from there.
        stage = .falling
    }

    mutating func letGo() {
        isHeld = false
    }

    mutating func restart() {
        self = PressRun()
    }

    /// Straight to the finished card, for Reduce Motion.
    mutating func finish() {
        self = PressRun()
        stage = .done
        head = Beat.end
    }

    /// Opens on a moment, for pictures of it.
    mutating func open(at moment: String) {
        self = PressRun()
        switch moment {
        case "pressed": (stage, head, isHeld) = (.pressed, Beat.lift, true)
        case "open": (stage, head) = (.opening, 2.55)
        case "done": finish()
        default: break
        }
    }

    mutating func advance(by step: Double) -> [Event] {
        let step = min(step, 0.1)
        switch stage {
        case .ready:
            waited += step
            head = Beat.rest + Self.hint(after: waited)
            return []

        case .falling:
            guard isHeld || head >= Beat.noReturn else {
                head -= step * 1.5
                if head <= Beat.rest {
                    head = Beat.rest
                    stage = .ready
                    waited = 0
                }
                return []
            }
            head += step
            guard head >= Beat.hit else { return [] }
            stage = .pressed
            sinking = false
            return [.slam]

        case .pressed:
            guard isHeld else {
                head += step * 1.6
                guard head >= Beat.lift else { return [] }
                stage = .opening
                return [.lift]
            }
            head += sinking ? -step * 0.6 : step
            if head >= Beat.lift {
                head = Beat.lift
                sinking = true
            } else if sinking, head <= Beat.glow {
                head = Beat.glow
                sinking = false
            }
            return []

        case .opening:
            let before = head
            head += step
            var events = Beat.rollers.filter { before < $0 && $0 <= head }.map { _ in Event.roller }
            if before < Beat.words, head >= Beat.words { events.append(.arrived) }
            if head >= Beat.end {
                head = Beat.end
                stage = .done
            }
            return events

        case .done:
            return []
        }
    }

    /// Left alone, the press gives a little now and then: something to push.
    private static func hint(after seconds: Double) -> Double {
        let (first, every, length) = (2.6, 4.2, 0.9)
        guard seconds > first else { return 0 }
        let at = (seconds - first).truncatingRemainder(dividingBy: every)
        guard at < length else { return 0 }
        let rise = sin(.pi * at / length)
        return 0.13 * rise * rise
    }
}
