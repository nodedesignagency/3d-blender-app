# 3d-blender-app: working notes

A social-media piece to win clients: one SwiftUI welcome screen with a 3D animation made in Blender. How it looks and moves is the point. No idea is chosen yet, and there is no app code.

- **What the user likes:** dark machined metal, long-lens product render, blue, red and gold light, engraved pieces, a hot glowing seam.
- **Not a copy of their references** (24 Dec). `design/still-01/scene.py` is a press over a printed belt that cuts pay into three pieces. The user turned it down as too close to the reference. Keep its metal, light and engraving; no press, belt, big letters or that camera angle again.
- **Turned down flat (24 Dec): the music box,** a habit app told by a drum of pins (`design/still-02/`). They had picked it from words and hated the picture. Show rough sketches before asking them to choose.
- **What they want:** the world of the press picture, conveyor belts and machines, doing something different. Their other references: a curved roller conveyor with a red rail on white, and oil barrels riding into a machine that gives out money. What works is one thing going in and another coming out, understood in a second.
- **The belts are the right direction** ("better now but give me more ideas", 24 Dec). Waiting for their pick from nine rough sketches in `design/belts/`. `board.png`: 1 the crusher (forgotten subscriptions into coins), 2 what's in it (a cola can into ten sugar cubes), 3 the gate (a scam knocked off the belt). `board-2.png`: 4 the freezer (a phone into a block of ice, screen time), 5 the boulder (into numbered blocks, AI planner), 6 talk (a sound wave into notes), 7 hello (into hola, translator), 8 the sheep (awake into asleep, sleep), 9 the fridge (ingredients into burgers, cooking).
- `python design/belts/scene.py <idea> out.png 27 14` sketches one in a few seconds; `node design/belts/board.js` puts them all on phones.
- Ideas are discussed first, with rough sketches, then one good picture, then the build. Simple English, short.
- Blender runs in the cloud: `pip install bpy`, then `python design/still-01/scene.py out.png 40 40` (scale %, samples) takes about 15 seconds. `-slab` renders only the slab.
- Ask before spending Magnific credits, and say the price. None spent so far.
- Blender lessons: a big flat face shaded smooth leaves a seam across it; a word cut into a smooth top drags its light about, so shade the top flat first; blue light turns gold green, so keep it off gold with light linking.
