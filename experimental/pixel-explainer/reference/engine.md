# Engine API (`scripts/pixelmotion.py`)

`from pixelmotion import *` after putting `scripts/` on `sys.path` (see the top of the example).

## Coordinates

There are three spaces. Keeping them straight is most of using the engine.

| Space | Units | Used for |
|---|---|---|
| World | yours (the example uses millimetres) | the mechanism's geometry |
| Logical screen | 360 x 640 (`W`, `H`) | everything you pass to the engine |
| Real pixels | 1080 x 1920 (`RW`, `RH`), `U = 3` per logical pixel | what the engine rasterises |

Your film supplies the world-to-logical mapping (the camera). The example's is:

```python
def S(p): return (round((CXS + (p[0] - cx) * z + sh) * U) / U, round((CYS + (p[1] - cy) * z + sh * 0.6) * U) / U)
```

Round to a third of a logical pixel (one real pixel), never to whole logical pixels: whole-pixel rounding makes
everything move in 3-pixel jumps, which reads as stutter.

Images are `PIL.Image` in RGB at real size: `Image.new('RGB', (RW, RH), colour)`.

## Timing

| Function | Purpose |
|---|---|
| `kf(keys, t)` | Keyframes: `[(time, value), (time, value, ease), ...]`. Values are numbers or tuples. `ease` belongs to the segment *ending* at that key: `'io'` (default, smoothstep), `'in'`, `'out'`, `'lin'`. Two keys a hair apart (`18.4999`, `18.5`) make a cut. |
| `smooth(fn, t, lo, hi, w=0.4)` | `fn` averaged over +-`w` seconds, the window shrinking to zero at `lo` and `hi`. Use it on `'lin'` keys for a continuous glide; never let the window cross a cut. |
| `ease(u)` | Clamped smoothstep of `u` in 0..1. |
| `shake_at(t, [(time, amplitude), ...])` | Decaying shake offset in logical pixels. |
| `lerp(a, b, u)`, `mix(c1, c2, u)` | Numbers/tuples; colours. |

## Drawing

`SD(img)` is `ImageDraw` in logical coordinates. Outlines and lines are one logical pixel wide by default.

```python
dr = SD(img)
dr.polygon(points, fill=None, outline=None)
dr.line(points, fill=None, width=1)
dr.rectangle([x0, y0, x1, y1], fill=None, outline=None)   # inclusive, like a pixel rectangle
dr.ellipse([x0, y0, x1, y1], fill=None, outline=None)
dr.point((x, y), fill)
dr.text((x, y), 'TEXT', font=FONT, fill=colour)          # 6 px per character, 11 px tall, never anti-aliased
```

### `paint(img, points, A, B=None, g=('v', 0, 1), hatch=None, outline=OUT, anchor=None, speck=None)`

The shaded fill, and the reason the film looks like pixel art.

- `A` is the base colour. With `B`, the polygon gets an ordered-dither gradient from `A` to `B`.
- `g = (axis, a0, a1)`: axis `'v'` (top to bottom of the shape's bounding box) or `'h'` (left to right); the
  share of `B` runs from `a0` to `a1`. Values outside 0..1 are fine and useful: `('v', -0.1, 0.9)` keeps the
  top clean, `('v', 0.75, -0.25)` puts the shade at the top.
- `hatch=colour` draws diagonal lines every 7 cells: the drafting convention for a **cut face**.
- `speck=colour` scatters single cells: a little grain on a large pale part.
- `anchor` is the logical point the texture is pinned to (default: the first vertex). Textures move with it.
- `outline=None` for inner shading shapes that should not have an edge.

### `extrude(img, points, v, top, top2, side)`

Depth. For every edge of the polygon that faces along the screen vector `v`, draws the face you would see if
the shape were a solid going back into the screen: upward-facing edges get a lit `top` to `top2` face with a
highlight on its far edge, sideways edges get the darker `side`. Call it **before** painting the front face.
The example uses `v = (3 * z, -7 * z)`: back and slightly right.

### Other shapes

| Function | Purpose |
|---|---|
| `ell(x, y, rx, ry, n=28)` | Points of an ellipse, in whatever space you give it, to pass through your camera. |
| `offscreen(points)` | True when a logical polygon is wholly outside the frame. `paint` and `extrude` already skip these. |
| `mask_of(points)` | Real-size `L` mask of a logical polygon. |
| `brighten(img, boolean_mask, (r, g, b))` | Add light where the mask is set: window patches, lamp glow. Returns a new image. |
| `bg_dark(cx, cy, z)` | The cutaway's ground: dithered diagonal bands, a dotted grid, small crosses, dark corners, with slow parallax. Edit its colours for a different temperature. |
| `vignette(img)` | Dithered darkening of the corners, for the opening scene. |
| `BAY`, `BAYS`, `RV`, `XX`, `YY` | The 4x4 dither matrix, the same tiled over the screen, a radial field, and real-pixel grids, for effects of your own. |

## HUD

| Function | Purpose |
|---|---|
| `caption(dr, t, t0, (x, y), line1, line2, target)` | The two-line callout; `target` is the logical point it points at, `t0` when it appeared (the pointer draws in over 0.22 s). |
| `label(dr, x, y, [(text, colour), ...])` | A one-line badge: `[('>SLOW ', WHITE), ('50X', YEL)]`. |
| `rewind_icon(dr, t)` | The blinking rewind badge. |
| `arrow(dr, x, y, 'U'/'D'/'L'/'R', colour)` | A chunky arrow with shadow and highlight. Add a small sine to its position so it bobs. |
| `ring(dr, x, y, u, colour)` | An impact ring, `u` from 0 to 1 over its life (0.6 s works). |

Signal colours: `BLUE`, `YEL`, `RED`, `WHITE`. Outline: `OUT`.

## Sound: `Synth(duration)`

```python
s = Synth(DUR)
s.chiptune(chords, gain=0.075)       # chords: 4-note MIDI tuples, one per bar; gain may be a function of time
s.add(time, s.thud(), 0.9)           # place any signal at a time with a gain
s.write('film.wav')
```

Effects: `thud()`, `click()`, `blip()`, `boing()`, `block()`, `whoosh(dur)`, `scrape(dur)`. Building blocks for
your own: `sq(freq, dur, duty)`, `tri(freq, dur)`, `noise(dur, lowpass)`, `env(dur, attack, release)`,
`Synth.hz(midi_note)`. `write` soft-limits and fades the last 0.15 s.

Gains that sat well together in the example: music 0.075 (0.045 under the hook), slam 0.9, snap click 0.7,
blocked 0.4, caption blip 0.1. Nobody has measured loudness; ask the user to listen.

## Output

| Function | Purpose |
|---|---|
| `cli(frame, fps, dur, name, audio_fn=None)` | The standard entry point. No arguments: full render to `<name>.mp4`. Numbers: a contact sheet of those seconds to `<name>-test.png`. `--keep-wav` keeps the soundtrack. |
| `render_video(frame, n, fps, out, audio=None, crf=17, workers=None)` | Renders `frame(0..n-1)` on all cores straight into ffmpeg (H.264, yuv420p, faststart). |
| `sheet(frame, fps, times, path)` | Contact sheet from the frame function, without rendering. |

`frame(i)` must be a module-level function that depends only on `i`: no state carried between frames. That is
what lets frames render in parallel and any second be inspected alone. Call `cli` under
`if __name__ == '__main__':`.

A 60 fps, 20 s film is about 25 MB at `crf=17`, because dithering is expensive to compress. Raise `crf` (20 to
23) for a smaller file; the texture softens a little.
