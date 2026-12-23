# The format

A pixel-art mechanism explainer for vertical feeds. This file is what a frame-by-frame study of the format
found (a frame every half second, every on-screen word, the cut list, the sound's spectrogram), followed by how
the bundled example applies it.

## Anatomy, second by second

A film in this format runs about 20 s at 9:16 and has seven parts.

| Part | Share of the film | What happens | On screen |
|---|---|---|---|
| Hook | first ~1.2 s | An everyday scene; someone does the thing and gets the puzzling result. The camera is already pushing in. | no text |
| Dive | ~0.5 s | The camera drops into the object; the outside dissolves into a cutaway; the background goes dark. | no text |
| Rewind | ~1.2 s | The mechanism runs backwards to its start position. | a blinking rewind icon |
| Slow walkthrough | ~15 s | The mechanism runs once, very slowly, in six beats. | "SLOW 50X" badge; one caption per beat |
| Hard cut | one frame | The only cut in the film. | |
| Real speed | ~2 s | The whole thing again in about half a second, impacts ringed. | "REAL SPEED" badge |
| Loop | | The last frame holds; the film restarts on the hook. | |

The six beats follow the causal chain, in order: what comes in, what holds the hero part, what shape makes it
work, the hero part giving way, the hero part snapping back, and the reverse direction being refused.

## The example's timeline

`examples/door_latch.py`, 20.6 s:

| Time | Beat | Caption |
|---|---|---|
| 0.0-0.5 | A person pulls the door shut; it slams (shake, yellow ring). | |
| 0.65-1.0 | They push on it twice. It does not move (red rings). A "?!" bubble. | |
| 1.05-1.8 | Dive into the latch; the room crossfades to the cutaway; the person steps back out of frame. | |
| 1.8-2.9 | Rewind: the door swings back open. | rewind icon |
| 3.0-5.2 | The door comes in. | DOOR / SWINGS SHUT |
| 5.4-7.6 | The bolt's slope is pointed out. | BOLT / ANGLED FACE |
| 7.8-10.3 | The slope meets the strike plate and the bolt is pushed in. | STRIKE PLATE / PUSHES BOLT IN |
| 10.5-12.8 | The bolt rides along the plate, spring compressed. | SPRING / SQUEEZES |
| 13.0-15.2 | The bolt reaches the pocket and springs out (overshoot, yellow ring, yellow arrow). | BOLT / SNAPS OUT |
| 15.6-18.5 | The door is pulled back three times; the bolt's flat side stops it (red arrow, red rings). | PULL BACK / FLAT SIDE BLOCKS |
| 18.5-20.6 | Hard cut. The door closes at real speed, then one blocked tug. | REAL SPEED |

## Captions

- Two lines in a dark box with a thin pointer line ending in a small square on the part.
- Line one, white: the **part** (`BOLT`). Line two, yellow: the **action** (`SNAPS OUT`). Capitals. Two to
  four words in total. No sentences, no punctuation.
- One at a time. About 2.5 s each. The pointer follows the part as it moves.
- Put the box where it does not cover the action: top-left by default, bottom-left when the subject is in the
  upper half, top-right when you are pointing at something on the right.
- A persistent small badge top-left carries the mode: rewind icon, `>SLOW 50X`, `>REAL SPEED`.

## Colour

- **Subject against background by temperature:** a warm object on a cool dark ground, or the reverse. The
  example is an orange door on deep violet.
- **Three families, no more:** the moving body, the fixed body, the background. Each has a lit tone, a shade
  tone and a hatch tone.
- **The hero part is near-white** so the eye never loses it.
- **Signal colours are reserved:** blue = motion that is allowed, yellow = the event, red = blocked. Do not use
  them for objects.

## Camera

- Top-down or side-on, and the same viewpoint from the first frame to the last, so the dive is a zoom and not
  a cut.
- In the cutaway it drifts and slowly tightens the whole time, following the point of contact.
- Zoom in log space; ease the dive; keep everything else as a smoothed linear drift.
- Shake on impacts only, a quarter of a second, a few pixels.

## Sound

- A steady chiptune bed around 120 BPM (square-wave arpeggio, triangle bass), quieter under the hook.
- An effect on every impact: thud and click for the slam, a rising "boing" for the snap, a dull block for each
  refused pull, a pitch-falling whoosh for the rewind, a two-note blip as each caption appears.
- No voice. The film must make sense with the sound off.

## Choosing a subject

Good subjects have a single trick you can point at:

| Works well | Why |
|---|---|
| Door latch, zip tie, ratchet, cable clip, seat-belt buckle | one-way action from a sloped face and a flat face |
| Stapler, ballpoint click (shown side-on, simplified), retractable blade | a spring stores and releases |
| Tyre valve, bike pump, soap dispenser, one-way lid | a flap or ball lets flow one way |
| Zip, hook-and-loop, snap button | parts interlock in sequence |
| Pin-tumbler lock, combination dial | parts line up and then something moves |

Avoid mechanisms whose key motion leaves the drawing plane (a screw thread turning, most gear trains seen
edge-on), anything needing more than about five parts to be honest, and anything where being wrong could hurt
someone (medical devices, electrical safety) unless the user supplies the facts.

## Hooks

The hook shows the **consequence** the explanation will account for, done to or by a person:

- it will not come back out (zip tie, latch, ratchet);
- it stays where you put it (pen, blade, umbrella);
- it only works one way round (valve, plug, key).

Give the person one clear action and one clear reaction (a second try, a "?!"), then get them out of the way.
