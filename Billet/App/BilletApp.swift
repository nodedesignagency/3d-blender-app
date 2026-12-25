import SwiftUI

@main
struct BilletApp: App {
    init() {
        Typeface.register()
    }

    var body: some Scene {
        WindowGroup {
            WelcomeView()
                .preferredColorScheme(.dark)
        }
    }
}
