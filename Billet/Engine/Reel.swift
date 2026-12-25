import Foundation

/// The film as one file. Every picture is on its own, with its moment, so any of them can be
/// shown at once and in either direction; between two moments, the two pictures are blended.
///
/// `tools/reel/reel.py` packs it: "REE2", how many parts, then for each part its name (eight
/// bytes), how many pictures, and for each picture its moment (a 32-bit float), where it starts
/// and how long it is. All little-endian. Then the pictures.
struct Reel {
    /// Two neighbouring pictures and how far it is from the first to the second.
    struct Blend: Equatable {
        var from: Int
        var to: Int
        var share: Double
    }

    private struct Strip {
        var moments: [Double] = []
        var first = 0
    }

    private let data: Data
    private var strips: [Part: Strip] = [:]
    private var places: [Range<Int>] = []

    var count: Int { places.count }

    init?(_ data: Data) {
        guard data.count > 8, data.prefix(4) == Data("REE2".utf8) else { return nil }
        self.data = data
        var at = 4
        func number() -> Int? {
            guard at + 4 <= data.count else { return nil }
            let start = data.startIndex + at
            at += 4
            return (0..<4).reduce(0) { $0 | Int(data[start + $1]) << (8 * $1) }
        }
        guard let parts = number(), parts < 64 else { return nil }
        for _ in 0..<parts {
            guard at + 8 <= data.count else { return nil }
            let letters = data[(data.startIndex + at)..<(data.startIndex + at + 8)].filter { $0 != 0 }
            at += 8
            guard let part = Part(rawValue: String(decoding: letters, as: UTF8.self)), let pictures = number(), pictures > 0
            else { return nil }
            var strip = Strip(first: places.count)
            for _ in 0..<pictures {
                guard let moment = number(), let start = number(), let length = number(),
                      length > 0, start + length <= data.count
                else { return nil }
                strip.moments.append(Double(Float(bitPattern: UInt32(moment))))
                places.append(start..<(start + length))
            }
            strips[part] = strip
        }
        guard strips.count == Part.allCases.count else { return nil }
    }

    subscript(picture: Int) -> Data {
        let place = places[picture]
        return data[(data.startIndex + place.lowerBound)..<(data.startIndex + place.upperBound)]
    }

    func blend(_ part: Part, at moment: Double) -> Blend {
        guard let strip = strips[part] else { return Blend(from: 0, to: 0, share: 0) }
        let moments = strip.moments
        guard let next = moments.firstIndex(where: { $0 > moment }) else {
            let last = strip.first + moments.count - 1
            return Blend(from: last, to: last, share: 0)
        }
        guard next > 0 else { return Blend(from: strip.first, to: strip.first, share: 0) }
        let share = (moment - moments[next - 1]) / (moments[next] - moments[next - 1])
        return Blend(from: strip.first + next - 1, to: strip.first + next, share: share)
    }

    /// The pictures of a part, for unpacking them ahead of time.
    func pictures(of part: Part) -> Range<Int> {
        guard let strip = strips[part] else { return 0..<0 }
        return strip.first..<(strip.first + strip.moments.count)
    }

    /// What to have unpacked, most urgent first: what's on screen, what's either side of it, and
    /// how the next part begins.
    func needed(around blend: Blend, in part: Part, light: Blend) -> [Int] {
        let strip = pictures(of: part)
        var list = [blend.from, blend.to]
        for step in 1...9 { list.append(blend.to + step) }
        for step in 1...4 { list.append(blend.from - step) }
        list = list.filter { strip.contains($0) }
        if part == .hold, blend.from - strip.lowerBound < 3 {
            let idle = pictures(of: .idle)
            list += [light.from, light.to, light.to + 1].filter { idle.contains($0) }
        }
        if part == .hold, strip.upperBound - blend.to < 20 { list += Array(pictures(of: .stamp).prefix(6)) }
        if part == .stamp || part == .glow {
            list += Array(pictures(of: .glow))
            list += Array(pictures(of: .open).prefix(6))
        }
        return list
    }
}
