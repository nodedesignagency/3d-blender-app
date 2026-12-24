# 3d-blender-app: working notes

A social-media piece to win clients: one SwiftUI welcome screen with a 3D animation made in Blender. How it looks and moves is the point. No idea is chosen yet, and there is no app code.

- **What the user likes:** dark machined metal, long-lens product render, blue, red and gold light, engraved pieces, a hot glowing seam.
- **Not a copy of their references** (24 Dec). `design/still-01/scene.py` is a press over a printed belt that cuts pay into three pieces. The user turned it down as too close to the reference. Keep its metal, light and engraving; no press, belt, big letters or that camera angle again.
- **Turned down flat (24 Dec): the music box,** a habit app told by a drum of pins (`design/still-02/`). They had picked it from words and hated the picture. Show rough sketches before asking them to choose.
- **What they want:** the world of the press picture, conveyor belts and machines, doing something different. Their other references: a curved roller conveyor with a red rail on white, and oil barrels riding into a machine that gives out money. What works is one thing going in and another coming out, understood in a second.
- **Waiting for their pick:** `design/belts/board.png`, three rough sketches. The crusher (a press turns forgotten subscriptions into coins), what's in it (a cola can goes in, ten sugar cubes come out), the gate (a scam message is knocked off the belt). `python design/belts/scene.py crush|sugar|scam out.png 34 20` takes about 6 seconds each; `node design/belts/board.js` puts them on phones.
- Ideas are discussed first, with rough sketches, then one good picture, then the build. Simple English, short.
- Blender runs in the cloud: `pip install bpy`, then `python design/still-01/scene.py out.png 40 40` (scale %, samples) takes about 15 seconds. `-slab` renders only the slab.
- Ask before spending Magnific credits, and say the price. None spent so far.
- Blender lessons: a big flat face shaded smooth leaves a seam across it; a word cut into a smooth top drags its light about, so shade the top flat first; blue light turns gold green, so keep it off gold with light linking.
