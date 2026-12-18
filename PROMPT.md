# Prompt: let Claude score your own video

Paste this into Claude Code inside your video project (works best with HyperFrames, Remotion or any code-based animation). Put `score.py` from this pack next to it.

---

I have a motion video built in code. Give it a soundtrack made only in code, with no samples and no sound library.

1. Read the animation source and find every visible motion: things landing, appearing, wiping, growing, hitting.
2. Mark each of those lines with `// sfx:<sound>` (add `@end` when the sound belongs to where the motion lands, and `*N@step` for staggered motions).
3. Use `score.py` as the base: it reads those markers, takes the exact time from the line itself and synthesises each sound with numpy. Add new sound functions when a motion needs a sound that is not there yet.
4. Keep the mix clean: impacts short and punchy, transitions as noise sweeps, one quiet pad under everything. No clipping, peak below -1 dB.
5. Write the soundtrack as a 48 kHz stereo WAV and mux it onto the rendered video.
6. Tell me how many sounds you placed and list each with its time, frame and source line.

---
