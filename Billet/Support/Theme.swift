import CoreText
import SwiftUI

/// Geist for the words, and Archivo for the name of the app and the button: the same letters
/// that are stamped into the card. Both are under the Open Font License.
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
    /// Arriving: quick off the mark, then settling.
    static func arrive(after delay: Double = 0) -> Animation {
        .timingCurve(0.23, 1, 0.32, 1, duration: 0.7).delay(delay)
    }

    static let leave = Animation.timingCurve(0.23, 1, 0.32, 1, duration: 0.24)
}

/// Words and buttons sharpen out of a blur, and leave the same way.
struct Sharpen: ViewModifier {
    let isShown: Bool
    var delay = 0.0
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    func body(content: Content) -> some View {
        content
            .opacity(isShown ? 1 : 0)
            .blur(radius: isShown || reduceMotion ? 0 : 9)
            .offset(y: isShown || reduceMotion ? 0 : 6)
            .animation(isShown ? Motion.arrive(after: delay) : Motion.leave, value: isShown)
            .accessibilityHidden(!isShown)
    }
}

extension View {
    func sharpens(when isShown: Bool, after delay: Double = 0) -> some View {
        modifier(Sharpen(isShown: isShown, delay: delay))
    }

    /// Apple's Liquid Glass; before iOS 26 there isn't any, and it's frosted instead.
    @ViewBuilder
    func liquidGlass(in shape: some Shape) -> some View {
        if #available(iOS 26.0, *) {
            glassEffect(Glass.regular.tint(Color.white.opacity(0.10)).interactive(), in: shape)
        } else {
            background(.white.opacity(0.10), in: shape)
                .background(.ultraThinMaterial, in: shape)
                .overlay { shape.stroke(.white.opacity(0.28), lineWidth: 0.75) }
        }
    }
}
