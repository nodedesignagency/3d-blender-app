// Plays the press by a script and prints what the screen would show, sixty times a second.
// tools/preview/run.sh turns it into a video.
import Foundation

let reel = Reel(try! Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1])))!
// A tap, which isn't enough; then a real hold; then the finished screen.
let touches: [(down: Double, up: Double)] = [(3.9, 4.1), (6.0, 8.6)]
var press = Press()
var arrived = false
var frames: [String] = []
let rate = 60.0
for frame in 0..<Int(17.2 * rate) {
    let now = Double(frame) / rate
    for touch in touches {
        if abs(now - touch.down) < 0.5 / rate { press.hold() }
        if abs(now - touch.up) < 0.5 / rate { press.letGo() }
    }
    if press.advance(by: 1 / rate).contains(.arrived) { arrived = true }
    let shot = press.shot, main = reel.blend(shot.part, at: shot.moment), light = reel.blend(.idle, at: shot.light)
    frames.append("""
    {"a":\(main.from),"b":\(main.to),"s":\(main.share),"la":\(light.from),"lb":\(light.to),"ls":\(light.share),"lm":\(shot.light),"lit":\(shot.lightShare),\
    "p":\(press.progress),"held":\(press.isHeld),"stage":"\(press.stage)","line":"\(press.line)","arrived":\(arrived)}
    """)
}
let sizes = (0..<reel.count).map { number -> String in
    let name = String(format: "%04d.jpg", number)
    try! reel[number].write(to: URL(fileURLWithPath: CommandLine.arguments[2] + "/" + name))
    return name
}
try! "FRAMES=[\(frames.joined(separator: ","))];PICTURES=\(sizes.count);".write(toFile: CommandLine.arguments[2] + "/frames.js", atomically: true, encoding: .utf8)
print("\(frames.count) frames, \(sizes.count) pictures")
