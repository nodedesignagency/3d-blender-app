import SwiftUI

/// The welcome screen. Hold anywhere and the press comes down on a blank card; let go and it
/// lifts off a name. The button stays where it is throughout, and only its words change.
struct WelcomeView: View {
    @State private var model = PressModel()
    @GestureState private var isTouching = false
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        ZStack {
            PressScreen(model: model, cuts: model.cuts)
                .ignoresSafeArea()
                .accessibilityHidden(true)
            shade
            VStack(alignment: .leading, spacing: 0) {
                topBar
                Spacer(minLength: 0)
                words
                    .padding(.bottom, 24)
                mainButton
            }
            .padding(.horizontal, 24)
            .padding(.bottom, 16)
        }
        .background(.black)
        .contentShape(.rect)
        .gesture(press, including: model.stage == .done ? .subviews : .all)
        .onChange(of: isTouching) { _, isTouching in
            if isTouching { model.hold() } else { model.letGo() }
        }
        .onChange(of: reduceMotion, initial: true) { model.prefersStillness = reduceMotion }
        .dynamicTypeSize(...DynamicTypeSize.accessibility1)
    }

    /// Lifting the finger, or the system taking the touch away, both let go.
    private var press: some Gesture {
        DragGesture(minimumDistance: 0)
            .updating($isTouching) { _, isTouching, _ in isTouching = true }
    }

    /// Keeps the words readable over the rollers.
    private var shade: some View {
        VStack(spacing: 0) {
            LinearGradient(colors: [.black.opacity(0.55), .clear], startPoint: .top, endPoint: .bottom)
                .frame(height: 130)
            Spacer(minLength: 0)
            LinearGradient(
                stops: [
                    .init(color: .clear, location: 0),
                    .init(color: .black.opacity(0.72), location: 0.42),
                    .init(color: .black.opacity(0.94), location: 1),
                ],
                startPoint: .top, endPoint: .bottom)
                .frame(height: 360)
        }
        .ignoresSafeArea()
        .allowsHitTesting(false)
    }

    private var topBar: some View {
        HStack {
            Text(verbatim: "BILLET")
                .font(.custom(Typeface.stamp, size: 17, relativeTo: .headline))
                .kerning(0.3)
                .accessibilityLabel(Text(verbatim: "Billet"))
            Spacer()
            Button {
                model.restart()
            } label: {
                Text("Log in")
                    .font(.custom(Typeface.medium, size: 16, relativeTo: .subheadline))
                    .kerning(-0.2)
                    .frame(minWidth: 44, minHeight: 44, alignment: .trailing)
                    .contentShape(.rect)
            }
            .buttonStyle(.plain)
        }
        .foregroundStyle(.white)
        .frame(height: 44)
        // Out of the way while the press is working.
        .opacity(model.words == .none ? 0 : 1)
        .animation(model.words == .none ? Motion.leave : Motion.arrive(), value: model.words)
        .allowsHitTesting(model.words != .none)
    }

    private var words: some View {
        ZStack(alignment: .bottomLeading) {
            Passage(
                title: ["Your name,", "in steel."],
                line: "Hold to bring the press down on a blank card.",
                isShown: model.words == .invite)
            Passage(
                title: ["Milo's is done.", "Now yours."],
                line: "Black steel, with your name pressed into it.",
                isShown: model.words == .finished)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    private var mainButton: some View {
        let label: LocalizedStringKey =
            switch model.stage {
            case .ready: "Hold to press"
            case .falling: "Keep holding"
            case .pressed: model.isHeld ? "Let go" : "Keep holding"
            case .opening where model.words != .finished: "Let go"
            case .opening, .done: "Make my card"
            }
        // It leaves while the card is riding out, and comes back with the words.
        let isAway = model.stage == .opening && model.words != .finished
        let isHot = model.stage == .falling || model.stage == .pressed

        return Button {
            if model.words == .finished { model.restart() }
        } label: {
            Text(label)
                .font(.custom(Typeface.medium, size: 17, relativeTo: .headline))
                .kerning(-0.25)
                .foregroundStyle(Theme.ink)
                .contentTransition(.opacity)
                .frame(maxWidth: .infinity, minHeight: 58)
                .background {
                    Capsule().fill(Theme.paper)
                    // It heats up as the press comes down, and cools if you let go early.
                    Capsule().fill(Theme.ember)
                        .opacity(isHot ? 1 : 0)
                        .animation(.easeIn(duration: isHot ? 0.42 : 0.3), value: isHot)
                }
                .contentShape(.capsule)
        }
        .buttonStyle(PillStyle(isDown: isHot && model.isHeld))
        // Until the card is made, holding it is holding the press: the screen takes the touch.
        .allowsHitTesting(model.words == .finished)
        .opacity(isAway ? 0 : 1)
        .blur(radius: isAway ? 8 : 0)
        .animation(isAway ? Motion.leave : Motion.arrive(after: 0.15), value: isAway)
        .accessibilityHidden(isAway)
        .accessibilityAction { model.words == .finished ? model.restart() : model.pressOnce() }
        .accessibilityHint(model.words == .finished ? Text(verbatim: "") : Text("Presses a card"))
    }
}

/// A heading and the line under it. They sharpen out of a blur, the line just after the heading.
private struct Passage: View {
    let title: [String]
    let line: LocalizedStringKey
    let isShown: Bool

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            // Geist's lines are 1.3 apart, too loose for a heading, and SwiftUI won't close them up.
            VStack(alignment: .leading, spacing: -7) {
                ForEach(title, id: \.self) { line in
                    Text(verbatim: line)
                        .font(.custom(Typeface.medium, size: 38, relativeTo: .largeTitle))
                        .kerning(-1.7)
                }
            }
            .foregroundStyle(.white)
            .accessibilityAddTraits(.isHeader)
            .modifier(Sharpen(isShown: isShown, delay: 0))
            Text(line)
                .font(.custom(Typeface.regular, size: 16, relativeTo: .body))
                .kerning(-0.16)
                .foregroundStyle(.white.opacity(0.72))
                .modifier(Sharpen(isShown: isShown, delay: 0.07))
        }
        .fixedSize(horizontal: false, vertical: true)
        .accessibilityElement(children: .combine)
        .accessibilityHidden(!isShown)
    }
}

private struct Sharpen: ViewModifier {
    let isShown: Bool
    let delay: Double
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    func body(content: Content) -> some View {
        content
            .opacity(isShown ? 1 : 0)
            .blur(radius: isShown || reduceMotion ? 0 : 10)
            .offset(y: isShown || reduceMotion ? 0 : 6)
            .animation(isShown ? Motion.arrive(after: delay) : Motion.leave, value: isShown)
    }
}

private struct PillStyle: ButtonStyle {
    let isDown: Bool

    func makeBody(configuration: Configuration) -> some View {
        let pressed = isDown || configuration.isPressed
        configuration.label
            .scaleEffect(pressed ? 0.97 : 1)
            .animation(.easeOut(duration: 0.16), value: pressed)
    }
}

#Preview {
    WelcomeView()
        .preferredColorScheme(.dark)
}
