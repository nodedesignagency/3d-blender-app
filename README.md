# 3d-blender-app

Billet: a welcome screen for an invented card app, in SwiftUI (iPhone, iOS 17+, no dependencies), with a film rendered in Blender. A billet is a blank piece of metal before it's worked. The name is made up, with no trademark check behind it.

1. **Your name, in steel.** A blank black card waits under a press. Left alone, the press gives a little now and then.
2. **Hold** anywhere. The press starts down at once, the button heats up to orange, and it lands with a thud in the hand. Let go too early and it backs off. Keep holding and the heat swells round the card.
3. **Let go.** It lifts off a name, still hot. The name cools while the rollers bring the card towards you, each one a tick in the hand, and the camera climbs over it.
4. **Milo's is done. Now yours.** A band of light crosses the steel as the words arrive.

This is only the welcome screen, so Make my card and Log in both go back to the start: a recording can loop. The name is part of the film, so it's always Milo.

## Run it

```bash
./scripts/run.sh                       # the booted simulator, or the newest iPhone
BILLET_OPEN=done ./scripts/run.sh      # opens on a moment: ready, pressed, open or done
BILLET_DEMO=1 ./scripts/run.sh         # holds the press by itself, over and over, for a recording
```

The thuds need a real iPhone: the simulator has no haptics.

## Where things are

| Path | What |
| --- | --- |
| `Billet/Engine/PressRun.swift` | Where the film is, from what the finger does. Plain Swift, so it runs on Linux. |
| `Billet/Engine/Reel.swift` | The film: 222 pictures in one file, any of which can be shown at once. |
| `Billet/Welcome/` | The screen: the words, the button, the hold, and the view that shows the film. |
| `Billet/Resources/press.reel` | The film. At the moment it's the rough one, small and a little grainy. |
| `design/still-03/` | The press in Blender: `scene.py` builds it, `move.py` moves it. |
| `tools/reel/reel.py` | Packs `move.py`'s frames into the film. |
| `tools/check/run.sh` | Checks the press, the film and the code without Xcode. |
| `.github/workflows/app.yml` | Builds the app on a Mac on every push that touches it, and records it in the simulator. |

Earlier directions are in `design/`: the pay press, the music box and the nine belts.
