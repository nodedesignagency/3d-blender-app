# 3d-blender-app

Billet: a welcome screen for an invented card app, in SwiftUI (iPhone, iOS 17+, no dependencies), with a film rendered in Blender. A billet is a blank piece of metal before it's worked. The name is made up, with no trademark check behind it.

1. **A steel card with your name in it.** A blank black card waits under a press. Nothing moves but a light sliding over the steel, and the groove round the HOLD button warming and cooling.
2. **Hold.** Anywhere will do. The press comes down under your finger, touches the card after a second, and squeezes; the groove heats up all the way round. A tap isn't enough: let go early and it backs off, from wherever it had got to.
3. **It bites** when the ring closes, with a thud in the hand, and the button says LET GO. Hold on and the heat swells round the card.
4. **Let go** and it lifts off a name, still hot. The name cools while the rollers bring the card towards you, each one a tick in the hand, and the camera climbs over it.
5. **Put your name on it.** A band of light crosses the steel as the words arrive.

This is only the welcome screen, so both buttons at the end go back to the start: a recording can loop. The name is part of the film, so it's always Milo.

## Run it

```bash
./scripts/run.sh                       # the booted simulator, or the newest iPhone
BILLET_OPEN=done ./scripts/run.sh      # opens on a moment: ready, holding, stamped, open or done
BILLET_DEMO=1 ./scripts/run.sh         # holds the press by itself, over and over, for a recording
```

The thuds need a real iPhone: the simulator has no haptics.

## Where things are

| Path | What |
| --- | --- |
| `Billet/Engine/Press.swift` | The press, from what the finger does. Plain Swift, so it runs on Linux. |
| `Billet/Engine/Reel.swift` | The film: pictures in one file, each with its moment, blended between neighbours. |
| `Billet/Welcome/` | The screen, the steel button, the hold, and the view that shows the film. |
| `Billet/Resources/press.reel` | The film, in five parts: idle, hold, stamp, glow and open. |
| `design/still-03/` | The press in Blender: `scene.py` builds it, `move.py` moves it, `button.py` makes the button, `icon.py` the icon. |
| `tools/reel/reel.py` | Packs `move.py`'s pictures into the film. |
| `tools/check/run.sh` | Checks the press, the film and the code without Xcode. |
| `tools/preview/run.sh` | Plays the real press and film in a browser, as `build/billet.mp4`. |
| `.github/workflows/app.yml` | Builds the app on a Mac and records it in the simulator. **Turned off**: it emailed the user whenever GitHub had no Mac free. Don't turn it on without asking. |

Earlier directions are in `design/`: the pay press, the music box and the nine belts.
