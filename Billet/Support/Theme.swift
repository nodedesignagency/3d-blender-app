import CoreText
import SwiftUI

/// Cold steel and what's hot. Orange is only ever heat: the name, and the button being held.
enum Theme {
    static let paper = Color(hex: 0xF1F1F3)
    static let ink = Color(hex: 0x0A0B0E)
    static let ember = Color(hex: 0xFF5A14)
}

extension Color {
    init(hex: UInt32) {
        self.init(
            red: Double((hex >> 16) & 0xFF) / 255,
            green: Double((hex >> 8) & 0xFF) / 255,
            blue: Double(hex & 0xFF) / 255)
    }
}

/// Geist for the words, and Archivo for the name of the app: the same letters that are stamped
/// into the card. Both are under the Open Font License.
enum Typeface {
    static let regular = "Geist-Regular"
    static let medium = "Geist-Medium"
    static let stamp = "Archivo-SemiBold"

    static func register() {
        for file in ["Geist-Regular", "Geist-Medium", "Archivo-Stamp"] {
            guard let url = Bundle.main.url(forResource: file, withExtension: "ttf") else {
                assertionFailure("\(file).ttf isn't in the app")
                continue
            }
            CTFontManagerRegisterFontsForURL(url as CFURL, .process, nil)
        }
    }
}

enum Motion {
    /// Words arriving: quick off the mark, then settling.
    static func arrive(after delay: Double = 0) -> Animation {
        .timingCurve(0.23, 1, 0.32, 1, duration: 0.7).delay(delay)
    }

    static let leave = Animation.timingCurve(0.23, 1, 0.32, 1, duration: 0.22)
}
