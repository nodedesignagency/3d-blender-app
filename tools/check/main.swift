// Checks the press without a phone:  tools/check/run.sh
import Foundation

func check(_ truth: Bool, _ what: String) {
    print(truth ? "ok   \(what)" : "FAIL \(what)")
    if !truth { exit(1) }
}

let tick = 1.0 / 60
func play(_ run: inout PressRun, for seconds: Double) -> [PressRun.Event] {
    (0..<Int((seconds / tick).rounded())).flatMap { _ in run.advance(by: tick) }
}

var run = PressRun()
_ = play(&run, for: 2)
check(run.head == Beat.rest, "the press waits")
_ = play(&run, for: 1)
check(run.head > Beat.rest && run.stage == .ready, "left alone, it gives a little")

run.hold()
let start = run.head
_ = run.advance(by: tick)
check(run.head > start && run.stage == .falling, "it moves on the first frame of the touch")
_ = play(&run, for: 0.1)
run.letGo()
var events = play(&run, for: 0.6)
check(events.isEmpty && run.stage == .ready && run.head == Beat.rest, "let go early and it backs off, with no slam")

run.hold()
events = play(&run, for: 0.5)
check(events == [.slam] && run.stage == .pressed, "held, it slams once")
var low = 9.0, high = 0.0
for _ in 0..<600 { _ = run.advance(by: tick); low = min(low, run.head); high = max(high, run.head) }
check(run.stage == .pressed && low >= Beat.hit && high <= Beat.lift, "held for ten seconds, it stays down and glows")
run.letGo()
events = play(&run, for: 8)
check(events == [.lift, .roller, .roller, .roller, .roller, .arrived], "letting go lifts it, the rollers tick, and the card arrives")
check(run.stage == .done && run.head == Beat.end, "it stops on the last picture")
run.hold()
check(run.stage == .done, "the finished card can't be pressed again")
run.restart()
check(run == PressRun(), "it starts again")

run.hold()
_ = play(&run, for: 0.38)
run.letGo()
events = play(&run, for: 8)
check(events.first == .slam && events.last == .arrived, "let go at the last moment and it still lands")

let file = URL(fileURLWithPath: CommandLine.arguments[1])
let reel = Reel(try! Data(contentsOf: file))!
check(reel.count == Int(reel.rate * 7.4), "the reel has \(reel.count) pictures at \(Int(reel.rate)) a second")
check((0..<reel.count).allSatisfy { reel[$0].starts(with: [0xFF, 0xD8]) }, "every one is a JPEG")
check(reel.picture(at: Beat.end) == reel.count - 1 && reel.picture(at: 99) == reel.count - 1 && reel.picture(at: -1) == 0, "no moment is off the end of it")
check(Reel(Data("REEL".utf8)) == nil && Reel(Data(count: 64)) == nil, "a broken file is refused")
