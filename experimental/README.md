# Experimental

Skills that work but are not part of the plugin yet. `tools/check.mjs` and `tools/sync.mjs` do not look here,
and installing the plugin does not install them.

## pixel-explainer

A short vertical pixel-art "how it works" film: an everyday opening scene, a dive into a cutaway, a rewind, a
slow walkthrough with two-line callouts and colour-coded arrows, and a real-speed replay, with synthesised
chiptune music and sound effects.

![poster](pixel-explainer/examples/door_latch-poster.png)

The example, [door_latch.py](pixel-explainer/examples/door_latch.py), explains why a door clicks shut
([preview](pixel-explainer/examples/door_latch-preview.mp4), 20.6 s).

**Why it is here and not in `plugins/`.** Every skill in the plugin is one HTML film driven by `seek(t)` on the
shared core, rendered by `scripts/render.mjs` with a critique, a loop check and three formats. This one is a
Python engine (Pillow + numpy + ffmpeg): 9:16 only, no critique, no loop check, no motion blur. It was built
that way first to find the format. Moving it into the plugin means porting `scripts/pixelmotion.py` to a
Canvas 2D engine on `shared/core.js` (the drawing calls map one to one; the dither and hatch fills become
canvas patterns) and giving it a `templates/film.html`, a `DESIGN.md` and a critique.

**Try it.** Python 3.9+, `pip install pillow numpy`, ffmpeg on PATH.

```
cp -r experimental/pixel-explainer ~/.claude/skills/        # or <project>/.claude/skills/
python experimental/pixel-explainer/examples/door_latch.py 0.2 9 13.4   # a contact sheet, a few seconds
python experimental/pixel-explainer/examples/door_latch.py              # the film, about 5 minutes on 4 cores
```

Then ask Claude for "a pixel explainer of how a zip tie works".
