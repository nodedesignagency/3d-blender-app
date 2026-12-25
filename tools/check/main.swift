// Checks the press without a phone:  tools/check/run.sh
import Foundation

func check(_ truth: Bool, _ what: String) {
    print(truth ? "ok   \(what)" : "FAIL \(what)")
    if !truth { exit(1) }
}

let tick = 1.0 / 60
@discardableResult
func play(_ press: inout Press, for seconds: Double, _ each: (Press) -> Void = { _ in }) -> [Press.Event] {
    (0..<Int((seconds / tick).rounded())).flatMap { _ -> [Press.Event] in
        let events = press.advance(by: tick)
        each(press)
        return events
    }
}
func isStrain(_ event: Press.Event) -> Bool { if case .strain = event { true } else { false } }

var press = Press()
var lights: Set<Bool> = []
play(&press, for: 12) { lights.insert($0.shot.light > 0) }
check(press.shot.part == .hold && press.shot.moment == 0 && lights == [true, false], "left alone, the press doesn't move: only the light does")

press.hold()
press.advance(by: tick).forEach { _ in }
check(press.shot.moment > 0, "it moves on the first frame of the touch")
play(&press, for: 0.12)
press.letGo()
var events = play(&press, for: 1)
check(events.isEmpty && press.stage == .ready && press.line == .tooSoon, "a tap does nothing but say to keep holding")
play(&press, for: 2)
check(press.line == .invite, "and then it asks again")

press.hold()
events = play(&press, for: 1.6)
check(!events.contains(.bite) && events.contains(.touchdown) && press.stage == .holding, "at 1.6 seconds it has touched the card and not bitten")
let far = press.progress
press.letGo()
play(&press, for: 0.2)
check(press.progress < far && press.progress > 0.5, "let go there and it backs off, bit by bit")
press.hold()
events = play(&press, for: 0.7)
check(events.contains(.bite), "catch it on the way up and it carries on from there")
var steady: [Double] = []
events = play(&press, for: 10) { if $0.shot.part == .glow { steady.append($0.shot.moment) } }
check(events.isEmpty && press.stage == .stamped && steady.allSatisfy { (0...1).contains($0) }, "held on for ten seconds, it stays down and glows")
let jumps = zip(steady, steady.dropFirst()).map { abs($1 - $0) }.max() ?? 1
check(jumps < 0.03, "the glow never jumps")
press.letGo()
events = play(&press, for: 7)
check(events == [.lift, .roller, .roller, .roller, .roller, .arrived], "letting go lifts it, the rollers tick, and the card arrives")
check(press.stage == .done && press.shot == Press.Shot(part: .open, moment: Beat.openEnd), "it stops on the last picture")
press.hold()
check(press.stage == .done, "the finished card can't be pressed again")
press.restart()
check(press == Press(), "it starts again")

press.hold()
events = play(&press, for: Beat.full + 0.05)
check(events.filter(isStrain).count == 9 && events.last == .bite, "nine firmer and firmer nudges, then the bite")
press.letGo()
events = play(&press, for: 0.15)
check(events.isEmpty, "let go on the bite and it still stays down long enough to feel")

let reel = Reel(try! Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])))!
check((0..<reel.count).allSatisfy { reel[$0].starts(with: [0xFF, 0xD8]) }, "all \(reel.count) pictures are JPEGs")
check(Part.allCases.allSatisfy { !reel.pictures(of: $0).isEmpty }, "every part has some")
let quarter = reel.blend(.glow, at: 0.25)
check(quarter.to == quarter.from + 1 && abs(quarter.share - 0.25) < 0.001, "a quarter of the way between two moments is a quarter of the next picture")
for (part, end) in [(Part.idle, 1.0), (.hold, Beat.full), (.stamp, Beat.stampEnd), (.glow, 1), (.open, Beat.openEnd)] {
    let strip = reel.pictures(of: part), last = reel.blend(part, at: end), past = reel.blend(part, at: 99), before = reel.blend(part, at: -1)
    check((last.share < 0.001 ? last.from : last.to) == strip.upperBound - 1 && past.to == strip.upperBound - 1 && before.from == strip.lowerBound, "\(part.rawValue): \(strip.count) pictures, ending on time")
}
// Play it through and make sure every picture was asked for before it was due.
press.restart()
var had: Set<Int> = [], late = 0
func watch(_ press: Press) {
    let shot = press.shot, blend = reel.blend(shot.part, at: shot.moment), light = reel.blend(.idle, at: shot.light)
    if !had.isEmpty { late += [blend.from, blend.to].filter { !had.contains($0) }.count }
    had = Set(reel.needed(around: blend, in: shot.part, light: light))
}
play(&press, for: 3, watch); press.hold(); play(&press, for: 1, watch); press.letGo(); play(&press, for: 0.6, watch); press.hold()
play(&press, for: 3, watch); press.letGo(); play(&press, for: 7, watch)
check(press.stage == .done && late == 0, "every picture is asked for before it's shown")
check(Reel(Data("REE2".utf8)) == nil && Reel(Data(count: 64)) == nil, "a broken file is refused")
