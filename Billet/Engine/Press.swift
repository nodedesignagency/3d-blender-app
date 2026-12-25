import Foundation

/// The parts of the film. `design/still-03/move.py` renders them, by the same clocks.
enum Part: String, CaseIterable {
    /// The press waits, and a soft light slides across the steel.
    case idle
    /// By how long it has been held: the press comes down, then squeezes and the heat grows.
    case hold
    /// The bite at full pressure.
    case stamp
    /// Held on: the heat low at 0, high at 1.
    case glow
    /// Let go: it lifts, and the card rides out.
    case open
}

/// When things happen, in seconds. The same moments are at the top of `move.py`: change both.
enum Beat {
    /// Held this long, the press touches the card. From there it squeezes.
    static let touchdown = 1.05
    /// Held this long, it bites. Before that, letting go lets it back up.
    static let full = 1.75
    static let stampEnd = 0.55
    /// The card has stopped under the camera, and a light is about to cross the name.
    static let words = 3.80
    static let openEnd = 5.56
    /// A roller goes by under the card at each of these.
    static let rollers = [2.37, 2.62, 2.80, 3.03]
}

/// The press, from what the finger does. Everything in the hold hangs on one number, how long it
/// has been held, so it can stop, go back and carry on from anywhere. Plain Swift, so it can be
/// checked without a phone.
struct Press: Equatable {
    enum Stage: Equatable { case ready, holding, stamped, open, done }
    enum Event: Equatable {
        /// The press is moving under the finger; stronger as it goes.
        case strain(Double)
        case touchdown, bite, lift, roller, arrived
    }
    /// The one line above the button.
    enum Line: Equatable { case invite, keepHolding, letGo, tooSoon, nothing }

    private(set) var stage = Stage.ready
    private(set) var isHeld = false
    private(set) var line = Line.invite
    /// Seconds held, going back down once the finger lifts.
    private var held = 0.0
    /// Seconds into the stage.
    private var time = 0.0
    private var sinceLetGo = 9.0

    /// How far round the button the heat has got, 0 to 1.
    var progress: Double {
        switch stage {
        case .ready: 0
        case .holding: min(1, held / Beat.full)
        case .stamped: 1
        case .open, .done: 0
        }
    }

    // MARK: The finger

    mutating func hold() {
        guard !isHeld, stage == .ready || stage == .holding else { return }
        isHeld = true
        stage = .holding
        sinceLetGo = 9
    }

    mutating func letGo() {
        guard isHeld else { return }
        isHeld = false
        sinceLetGo = 0
    }

    mutating func restart() { self = Press() }

    /// Straight to the finished card, for Reduce Motion.
    mutating func finish() {
        self = Press()
        (stage, time, line) = (.done, Beat.openEnd, .nothing)
    }

    /// Opens on a moment, for pictures of it.
    mutating func open(at moment: String) {
        self = Press()
        switch moment {
        case "holding": (stage, held, line) = (.holding, 0.8, .keepHolding); isHeld = true
        case "stamped": (stage, held, line) = (.stamped, Beat.full, .letGo); (isHeld, time) = (true, 1)
        case "open": (stage, time, line) = (.open, 0.7, .nothing)
        case "done": finish()
        default: break
        }
    }

    // MARK: Time

    mutating func advance(by step: Double) -> [Event] {
        let step = min(step, 0.1)
        time += step
        sinceLetGo += step
        var events: [Event] = []

        switch stage {
        case .ready:
            if line == .tooSoon, sinceLetGo > 2.4 { line = .invite }

        case .holding where isHeld:
            let before = held
            held += step
            if held > 0.22 { line = .keepHolding }
            // Nine of them on the way down, each a little firmer.
            let notch = Beat.full / 10
            if held < Beat.full, Int(before / notch) < Int(held / notch) { events.append(.strain(held / Beat.full)) }
            if before < Beat.touchdown, held >= Beat.touchdown { events.append(.touchdown) }
            if held >= Beat.full {
                (stage, time, held, line) = (.stamped, 0, Beat.full, .letGo)
                events.append(.bite)
            }

        case .holding:
            line = .tooSoon
            // It gives for a moment, lifts, and settles rather than stopping dead.
            held -= step * min(2.2 * min(1, sinceLetGo / 0.15), 0.4 + 7 * held)
            if held <= 0 { (stage, time, held) = (.ready, 0, 0) }

        case .stamped:
            // It stays down until the finger lifts, and long enough to be felt.
            guard !isHeld, time > 0.28 else { break }
            (stage, time, line) = (.open, 0, .nothing)
            events.append(.lift)

        case .open:
            let before = time - step
            events += Beat.rollers.filter { before < $0 && $0 <= time }.map { _ in .roller }
            if before < Beat.words, time >= Beat.words { events.append(.arrived) }
            if time >= Beat.openEnd { (stage, time) = (.done, Beat.openEnd) }

        case .done:
            time = Beat.openEnd
        }
        return events
    }

    // MARK: What the film shows

    struct Shot: Equatable {
        var part: Part
        var moment: Double
        /// The light that slides over the steel while nobody touches it: where it has got to,
        /// and how much of it to show.
        var light = 0.0
        var lightShare = 0.0
    }

    var shot: Shot {
        switch stage {
        case .ready:
            return Shot(part: .hold, moment: 0, light: Self.light(at: time), lightShare: 1)
        case .holding:
            return Shot(part: .hold, moment: held, lightShare: 0)
        case .stamped where time < Beat.stampEnd:
            return Shot(part: .stamp, moment: time)
        case .stamped:
            // Two slow waves that never quite line up, starting from where the bite left it.
            let waving = time - Beat.stampEnd
            let wave = 0.14 * sin(waving * 5.1) + 0.09 * sin(waving * 8.3)
            return Shot(part: .glow, moment: 0.56 + wave)
        case .open, .done:
            return Shot(part: .open, moment: time)
        }
    }

    /// Across in three seconds, then nothing for a while.
    private static func light(at seconds: Double) -> Double {
        let (first, every, length) = (0.8, 5.6, 3.0)
        guard seconds > first else { return 0 }
        let at = (seconds - first).truncatingRemainder(dividingBy: every) / length
        guard at < 1 else { return 0 }
        return at * at * (3 - 2 * at)
    }
}
