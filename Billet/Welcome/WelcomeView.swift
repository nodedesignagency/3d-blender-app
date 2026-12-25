import SwiftUI

/// The welcome screen. The button is part of the machine: hold it and the press comes down on a
/// blank card, squeezes, and bites; let go and it lifts off a name. Then the usual two ways in.
struct WelcomeView: View {
    @State private var model = PressModel()
    @GestureState private var isTouching = false
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    /// The press has the screen until it has let go of the card.
    private var isWorking: Bool { model.stage != .open && model.stage != .done }

    var body: some View {
        ZStack {
            FilmScreen(model: model, cuts: model.cuts)
                .ignoresSafeArea()
                .accessibilityHidden(true)
            shade
            VStack(spacing: 0) {
                Text(verbatim: "BILLET")
                    .font(.custom(Typeface.stamp, size: 15, relativeTo: .headline))
                    .kerning(1.6)
                    .foregroundStyle(.white)
                    .padding(.top, 12)
                    .accessibilityLabel(Text(verbatim: "Billet"))
                    .sharpens(when: model.stage == .ready || model.hasArrived)
                Spacer(minLength: 0)
                ZStack(alignment: .bottom) {
                    machine
                    waysIn
                }
            }
        }
        .background(.black)
        .contentShape(.rect)
        .gesture(press, including: isWorking ? .all : .subviews)
        .onChange(of: isTouching) { _, isTouching in
            if isTouching { model.hold() } else { model.letGo() }
        }
        .onChange(of: reduceMotion, initial: true) { model.prefersStillness = reduceMotion }
        .dynamicTypeSize(...DynamicTypeSize.accessibility1)
    }

    /// Anywhere on the screen will do. Lifting the finger, or the system taking the touch away,
    /// both let go.
    private var press: some Gesture {
        DragGesture(minimumDistance: 0)
            .updating($isTouching) { _, isTouching, _ in isTouching = true }
    }

    /// Keeps the words readable over the rollers.
    private var shade: some View {
        VStack(spacing: 0) {
            ZStack(alignment: .top) {
                LinearGradient(colors: [.black.opacity(0.5), .clear], startPoint: .top, endPoint: .bottom)
                    .frame(height: 120)
                // The press's own lettering ends up behind the name of the app.
                LinearGradient(
                    stops: [.init(color: .black, location: 0.62), .init(color: .clear, location: 1)],
                    startPoint: .top, endPoint: .bottom)
                    .frame(height: 170)
                    .opacity(isWorking ? 0 : 1)
                    .animation(.easeInOut(duration: 1.6).delay(1.6), value: isWorking)
            }
            Spacer(minLength: 0)
            LinearGradient(
                stops: [
                    .init(color: .clear, location: 0),
                    .init(color: .black.opacity(0.62), location: 0.4),
                    .init(color: .black.opacity(0.92), location: 1),
                ],
                startPoint: .top, endPoint: .bottom)
                .frame(height: 340)
        }
        .ignoresSafeArea()
        .allowsHitTesting(false)
    }

    // MARK: Before

    private var machine: some View {
        VStack(spacing: 14) {
            ZStack {
                guide("A steel card with your name in it", for: .invite)
                guide("Keep holding", for: .keepHolding)
                guide("Let go", for: .letGo)
                guide("Hold it until it glows all the way round", for: .tooSoon)
            }
            HoldButton(model: model)
        }
        .padding(.bottom, 8)
        .scaleEffect(isWorking ? 1 : 0.94)
        .sharpens(when: isWorking)
        .animation(Motion.leave, value: isWorking)
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(Text("Press a card"))
        .accessibilityHint(Text("A steel card with your name in it"))
        .accessibilityAddTraits(.isButton)
        .accessibilityAction { model.pressOnce() }
    }

    private func guide(_ words: LocalizedStringKey, for line: Press.Line) -> some View {
        Text(words)
            .font(.custom(Typeface.medium, size: 17, relativeTo: .body))
            .kerning(-0.25)
            .foregroundStyle(.white.opacity(0.9))
            .multilineTextAlignment(.center)
            .padding(.horizontal, 32)
            .sharpens(when: model.line == line)
    }

    // MARK: After

    private var waysIn: some View {
        VStack(spacing: 0) {
            Text("Put your name on it.")
                .font(.custom(Typeface.medium, size: 36, relativeTo: .largeTitle))
                .kerning(-1.6)
                .foregroundStyle(.white)
                .multilineTextAlignment(.center)
                .accessibilityAddTraits(.isHeader)
                .sharpens(when: model.hasArrived)
            Text("We’ll press it into steel and post it to you.")
                .font(.custom(Typeface.regular, size: 16, relativeTo: .body))
                .foregroundStyle(.white.opacity(0.66))
                .multilineTextAlignment(.center)
                .padding(.top, 6)
                .padding(.bottom, 26)
                .sharpens(when: model.hasArrived, after: 0.06)
            Button {
                model.restart()
            } label: {
                Text("Get my card")
                    .font(.custom(Typeface.medium, size: 17, relativeTo: .headline))
                    .kerning(-0.25)
                    .foregroundStyle(.white)
                    .frame(maxWidth: .infinity, minHeight: 58)
                    .contentShape(.capsule)
            }
            .buttonStyle(Pressable())
            .liquidGlass(in: Capsule())
            .sharpens(when: model.hasArrived, after: 0.12)
            Button {
                model.restart()
            } label: {
                Text("Log in")
                    .font(.custom(Typeface.medium, size: 16, relativeTo: .subheadline))
                    .kerning(-0.2)
                    .foregroundStyle(.white.opacity(0.75))
                    .frame(minWidth: 44, minHeight: 48)
                    .contentShape(.rect)
            }
            .buttonStyle(Pressable())
            .sharpens(when: model.hasArrived, after: 0.18)
        }
        .padding(.horizontal, 24)
        .allowsHitTesting(model.hasArrived)
    }
}

private struct Pressable: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .scaleEffect(configuration.isPressed ? 0.97 : 1)
            .animation(.easeOut(duration: 0.15), value: configuration.isPressed)
    }
}

#Preview {
    WelcomeView()
        .preferredColorScheme(.dark)
}
