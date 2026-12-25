import SwiftUI

/// The button on the machine: turned steel, with a groove round it that heats up for as long as
/// it's held. It's four renders of the same button, up and down, cold and hot: the finger fades
/// from up to down, and the hold uncovers the hot ones, clockwise from the top.
struct HoldButton: View {
    let model: PressModel
    static let size: CGFloat = 128

    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        ZStack {
            picture("button-up-cold")
            picture("button-up-hot").mask { heat }
            Group {
                picture("button-down-cold")
                picture("button-down-hot").mask { heat }
            }
            .opacity(model.isHeld ? 1 : 0)
            .animation(.easeOut(duration: model.isHeld ? 0.08 : 0.22), value: model.isHeld)

            // The groove warms and cools while it waits: something to press.
            if model.stage == .ready, !reduceMotion {
                picture("button-up-hot")
                    .mask { Circle().strokeBorder(lineWidth: Self.size * 0.16) }
                    .phaseAnimator([0.0, 0.34]) { glow, share in
                        glow.opacity(share)
                    } animation: { _ in
                        .easeInOut(duration: 1.5)
                    }
                    .transition(.opacity)
            }

            Text(verbatim: model.stage == .stamped ? "LET GO" : "HOLD")
                .font(.custom(Typeface.stamp, fixedSize: model.stage == .stamped ? 12 : 14))
                .kerning(0.6)
                .foregroundStyle(.white.opacity(0.92))
                .shadow(color: .black.opacity(0.7), radius: 1, y: 1)
                .id(model.stage == .stamped)
                .transition(.opacity)
                .animation(.easeOut(duration: 0.15), value: model.stage == .stamped)
        }
        .frame(width: Self.size, height: Self.size)
        .scaleEffect(model.isHeld ? 0.975 : 1)
        .animation(.easeOut(duration: model.isHeld ? 0.1 : 0.25), value: model.isHeld)
    }

    /// As much of the ring as has been held for.
    private var heat: some View {
        Circle()
            .trim(from: 0, to: model.progress)
            .stroke(style: StrokeStyle(lineWidth: Self.size * 0.16, lineCap: .butt))
            .rotationEffect(.degrees(-90))
            .padding(Self.size * 0.10)
    }

    private func picture(_ name: String) -> some View {
        Image(name)
            .resizable()
            .interpolation(.high)
    }
}
