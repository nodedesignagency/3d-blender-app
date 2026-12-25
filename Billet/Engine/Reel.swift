import Foundation

/// The film as one file: every picture on its own, so any of them can be shown at once, in
/// either direction. `tools/reel/reel.py` packs it: "REEL", pictures a second, how many, where
/// each one starts and where the last one ends (all little-endian 32-bit), then the pictures.
struct Reel {
    let rate: Double
    let count: Int
    private let data: Data
    private let starts: [Int]

    init?(_ data: Data) {
        func number(_ index: Int) -> Int {
            let at = data.startIndex + 4 + index * 4
            return (0..<4).reduce(0) { $0 | Int(data[at + $1]) << (8 * $1) }
        }
        guard data.count > 16, data.prefix(4) == Data("REEL".utf8) else { return nil }
        let count = number(1)
        guard count > 0, data.count >= 12 + (count + 1) * 4 else { return nil }
        let starts = (0...count).map { number(2 + $0) }
        guard starts[count] == data.count, zip(starts, starts.dropFirst()).allSatisfy(<) else { return nil }
        self.rate = Double(number(0))
        self.count = count
        self.data = data
        self.starts = starts
    }

    subscript(picture: Int) -> Data {
        data[(data.startIndex + starts[picture])..<(data.startIndex + starts[picture + 1])]
    }

    func picture(at seconds: Double) -> Int {
        max(0, min(count - 1, Int((seconds * rate).rounded())))
    }
}
