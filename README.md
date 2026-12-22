# The SCORE pack: Claude scored its own video

![A scene from the film: one dot becomes a grid, then draws a curve](demo.webp)

A silent motion film made in code, and a Python file that gives it a soundtrack. There are no samples and no sound files. `score.py` reads the film's own source code, finds the exact second of every motion, and synthesises a sound for it.

The film has 42 sounds in 19 kinds (thud, whoosh, hit, riser, chime and more), plus a quiet chord pad. All of it is numpy maths.

## What is inside

| File | What it is |
|---|---|
| `score.py` | The generator. Reads `film/index.html`, writes `audio/soundtrack.wav` and `t/cues.json` |
| `film/index.html` | The 17 s silent film (HyperFrames + GSAP). Lines that move something end with `// sfx:<sound>` |
| `finished/` | The finished reel, the silent film, the film with its soundtrack, the soundtrack as WAV, the cue list |
| `PROMPT.md` | A prompt to give Claude Code so it scores your own video the same way |

## Run it

You need Python 3 with numpy and scipy.

```
pip install numpy scipy
python3 score.py
```

You get `audio/soundtrack.wav` (48 kHz stereo) and `t/cues.json` (every sound, its time, frame and source line).

To render the film yourself (Node 18+):

```
cd film
npx --yes hyperframes@0.8.216 render -o ../film.mp4
ffmpeg -i ../film.mp4 -i ../audio/soundtrack.wav -c:v copy -c:a aac -shortest ../film-with-sound.mp4
```

## How the timing works

Every animation line that should make a sound carries a marker at the end:

```
tl.fromTo('#dot',{y:-900},{y:0,duration:0.45,ease:'power2.in'},0.2); // sfx:thud@end
```

- `0.2` is when the motion starts, `duration:0.45` is how long it runs.
- `sfx:thud` plays a thud when the motion starts; `@end` plays it when the motion lands (0.65 s here).
- `sfx:tick_row*11@0.08` plays 11 sounds, 0.08 s apart (for staggered animations).

Change a time in the film and run `score.py` again: the sound moves with it.

## Your own sounds

Each sound is a small function in `score.py` (`thud`, `whoosh`, `hit`, `chime` ...). Add one, give it a name in the table in `make()`, and use that name after `sfx:` in your film.

---
Made by Hafiz Khalid with Claude. More of my real work with AI: Instagram and YouTube @canyoutrustai, hmsk.life. MIT licence.
