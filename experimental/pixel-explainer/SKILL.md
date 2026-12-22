---
name: pixel-explainer
description: Make a short vertical pixel-art "how it works" explainer video (the viral 8-bit mechanism reel format) entirely in code - a relatable opening scene, a dive into a cutaway, a rewind, a SLOW 50X walkthrough with two-line callouts and colour-coded arrows, then a REAL SPEED replay, with synthesised chiptune music and sound effects. Use this skill whenever the user asks for a mechanism or "how X works" animation, a cutaway or cross-section explainer, an 8-bit or pixel-art science/engineering short for Reels, TikTok or Shorts, a product-internals demo, or shares a reel in this style and asks for one like it - even if they never say "pixel art" or "explainer". Python (Pillow + numpy) and ffmpeg only; no image models, no paid assets.
---

# Pixel explainer

A 15 to 25 second vertical film (1080x1920, 60 fps, with sound) that answers one question about one mechanism:
*why does a zip tie only go one way, why does a door click shut, how does a pen stay out.* Everything on screen is
drawn by a Python script you write on top of the bundled engine, and the whole film is a pure function of time,
so any moment can be rendered alone and checked.

The worked example, [`examples/door_latch.py`](examples/door_latch.py), is a complete film ("why a door clicks
shut"). Read it before writing your own; a new film is that file with a different mechanism in it.

## What to tell the user up front

Say these plainly before you start, because they set what "good" means here.

- **What code does well:** cutaways, moving parts that obey their geometry, labels, arrows, camera moves, music
  and sound effects. This is most of the film.
- **What it does less well:** detailed hand-drawn illustration (a realistic hand, a face). The opening scene is
  built from shaded shapes; it can be rich and charming, but it will not look painted.
- **You cannot hear.** The sound is synthesised blind. Ask the user to listen and tell you what to change.
- **You check stills, not playback.** You look at contact sheets. Say so when you report.
- **If the user shares someone else's video as the model,** copy the *format* (structure, pacing, visual
  grammar), never the subject, drawings or wording. Pick a different mechanism and tell them you did.

## Requirements

Python 3.9+, `pip install pillow numpy`, and `ffmpeg`/`ffprobe` on PATH. Nothing else. A 20 s film renders in
about 5 minutes on 4 cores. Tested on Linux; the engine uses only portable calls and the multiprocessing entry
point is guarded, so macOS and Windows should work, but say "untested there" if asked.

## Workflow

Work in this order. Each step ends with something you can look at.

### 1. Study the model, if there is one

If the user gives a reference clip as a file, run `python scripts/review.py ref.mp4 --study` and read the
sheets: you get a frame every half second, the hard cuts, and a spectrogram. Write down the timeline (what
happens each second, every on-screen word), the colour roles, and how the camera behaves. A link is not a file:
if the host is blocked or needs a login, ask the user for the file instead of guessing what it shows.
[`reference/format.md`](reference/format.md) is the result of doing this once, carefully; start from it.

### 2. Choose the mechanism and write the beats

Read [`reference/format.md`](reference/format.md). Then pick a mechanism that:

- reads in a **flat cross-section** (parts slide, pivot or flex in one plane; avoid things that rotate out of it);
- has **one hero part** that moves, and an **asymmetry** to reveal (goes one way, not the other; holds until X);
- everyone has **touched** (the hook needs no explanation).

Write six beats as two-line captions, part then action: `BOLT / ANGLED FACE`, `SPRING / SQUEEZES`,
`PULL BACK / FLAT SIDE BLOCKS`. Two to four words each. If you need more than six, the mechanism is too big
for this format; explain half of it.

Check the physics before you draw. The film teaches, so it has to be right: look the mechanism up if you are
not sure how it works, and say what you simplified.

### 3. Model the geometry, then let it drive the motion

Give the parts real dimensions in world units (millimetres work well) and compute dependent motion from the
driving one. In the example the only keyframed quantity is the door's position `d`; the bolt's extension `e` is
*calculated* from where its sloped face meets the strike plate. That is why nothing ever passes through
anything, and why the same model plays back correctly at "real speed" at the end. Keyframe a second part only
for things geometry cannot give you (the spring-driven snap, with a little overshoot).

### 4. Lay out the timeline

One table of keyframes for the driving motion, one for the camera, lists for shakes, rings and captions. Keep
them at the top of the file as data, like the example's `TIMELINE` block, so retiming is a one-line edit.
Use `smooth()` over the slow section so the mechanism glides through the captions instead of stopping at each.

### 5. Draw the cutaway first

Copy `examples/door_latch.py` into the user's project, keep `frame()` and the HUD, and replace `render()`'s
shapes with yours. The copy finds the engine through the `sys.path.insert` line at its top: point that at this
skill's `scripts/` folder from wherever the film now lives.
[`reference/engine.md`](reference/engine.md) is the drawing API; [`reference/craft.md`](reference/craft.md) is
how the look is built (the layer order, the extrusion trick that gives depth, dithered shading, hatching on cut
faces, the cavity floors) and the mistakes already made once.

Look early and often: `python yourfilm.py 4 9 13.2 16.7` writes a contact sheet of those seconds in a few
seconds. Do not start a full render until the stills are right.

### 6. Draw the opening scene

Same viewpoint as the cutaway, pulled far back, so the dive is one continuous zoom and a crossfade: no cut. Fill
it with a lived-in place (floor texture, a rug, light from a window, small props) and a simple character who
does the relatable thing and gets the puzzling result. `scene_ext()` and `person()` in the example are the
pattern. Move the character out of frame as the camera dives, or it fills the screen mid-zoom.

### 7. Sound

`Synth` gives a chiptune bed and effects with no samples. Put a sound on every impact and a soft blip on every
caption; duck the music under the opening. See `audio()` in the example.

### 8. Render, review, report

`python yourfilm.py` renders the MP4 with sound. Then `python scripts/review.py yourfilm.mp4 --range a b` for
any transition you changed, and read the sheets for: parts overlapping that should not, labels covering the
thing they point at, anything popping in or out, the character or props in odd places during the zoom.

When you report: what the film shows, what you checked and how (stills), what you could not check (sound,
real-time feel), and the weak spots you can see. Do not call it finished on the strength of a clean render.

## The rules that make it read

These came from studying the format frame by frame and from the user's corrections on the first film.

- **Hook inside the first second, no text.** A small frustration everyone knows.
- **One caption on screen at a time,** on for about 2.5 s. White line = the part. Yellow line = what it does.
- **Colour is a code and never changes:** blue arrow = allowed motion, yellow = the event (snap, click), red =
  the blocked direction. The hero part is the lightest thing on screen.
- **The camera never sits still** in the cutaway, and there is exactly one hard cut: into the real-speed replay.
- **Rewind, slow, real speed.** The rewind promises an explanation; "SLOW 50X" gives permission to dwell; the
  replay proves the six beats were one fast click.
- **It must work muted.**
- **Keep the top 15% and bottom 20% free of anything important;** the apps draw their own interface there.

## Files

- [`scripts/pixelmotion.py`](scripts/pixelmotion.py) - the engine: drawing, shading, HUD, sound, render.
- [`scripts/review.py`](scripts/review.py) - contact sheets of any video; `--study` for a reference clip.
- [`examples/door_latch.py`](examples/door_latch.py) - a complete film to copy.
- [`reference/format.md`](reference/format.md) - the format, second by second, and how to choose a subject.
- [`reference/engine.md`](reference/engine.md) - the engine's API.
- [`reference/craft.md`](reference/craft.md) - how the look and the smoothness are made, and known pitfalls.
