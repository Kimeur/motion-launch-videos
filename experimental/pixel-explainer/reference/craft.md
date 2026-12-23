# Craft: how the look and the motion are made

Everything here was arrived at by making the example film in five passes, each one answering a complaint about
the last ("too plain", "opening not detailed enough", "stiff arm", "not smooth"). The order below is the order
that would have saved the most time.

## 1. Depth comes from four cheap tricks

A flat cross-section looks like a diagram. These make it look like an object that has been cut open.

1. **Extrude the solids.** Before painting a part's front face, call `extrude` with a vector pointing back and
   a little to one side. You get a lit top face and a dark side face for free. Use the same vector for every
   solid in the scene, scaled by zoom.
2. **Give cavities a floor.** A hole in a cut face shows the inside of the part. Fill it with the darkest tone,
   then paint a lighter band along its *bottom* edge (the floor going back) and a thin dark band on its left
   edge (the wall). Do not outline these bands.
3. **Hard drop shadows.** Draw each solid's polygon again first, offset down-right, in a dark flat tone. Give
   the hero part its own smaller shadow inside the cavity.
4. **Hatch only what is cut.** Diagonal hatching means "this face is a cut". The hero part is usually left
   unhatched and near-white, so it reads as a whole object sitting in the opening.

Keep clearances honest. If the extrusion of a moving part is wider than the gap to its neighbour, the gap
disappears; the example uses a 3 mm sideways extrusion in a 4 mm gap for that reason.

## 2. Layer order

Painter's algorithm, back to front:

1. background (`bg_dark`, or the room);
2. drop shadows of every solid;
3. extrusions of every solid (all of them, before any front face);
4. front faces of the fixed parts, then their cavities, floors and small metal plates;
5. front face of the moving part, its cavity, floor and wall;
6. things inside the cavity: spring (shadow line, dark line, bright line, white dots on the crests), then the
   hero part (shadow, dithered body, shade band along the bottom, a different tone on any angled face, a white
   highlight line along the top, outline last);
7. arrows and rings;
8. captions and badges.

Draw all extrusions before any front face, or one part's side face will cover its neighbour's front.

## 3. Shading recipe

For each material pick three tones: lit, shade, hatch (about 15% and 30% darker, slightly more saturated).

- Cut faces: `paint(img, pts, LIT, SHADE, ('v', -0.1, 0.9), hatch=HATCH)`, then a one-pixel lighter line just
  inside the top edge.
- Top faces from `extrude`: lit, horizontal gradient.
- Metal details: light to mid grey, vertical gradient.
- Hero part: near-white to cream, `('v', -0.2, 1.0)`, `speck=` the cream.
- Skin, cloth, fur in the opening scene: a horizontal or vertical two-tone gradient each. Two tones are enough.

A gradient is a share of the darker colour compared against a 4x4 ordered-dither matrix, in 3x3-pixel cells.
The cells are anchored to the shape, so the texture travels with the part instead of crawling across it.

## 4. The opening scene

Aim for "a place someone lives", not "a diagram of a room". What worked, in order of value for effort:

- **Floor with variety:** planks in seven close tones chosen by a hash of their position, a highlight on each
  top edge, two or three grain lines, the odd knot. A second floor material (checker tiles) beyond the door.
- **Light:** `brighten` two slanted window patches on one floor and a dithered circular glow round a lamp, then
  `vignette` the corners. This does more for mood than any prop.
- **A rug** with a border, an inner panel, a row of diamonds and a fringe: nested `paint` calls.
- **Small props** from ellipses and rectangles: shoes, a plant (overlapping leaf quads with a midrib line), a
  side table and lamp, a sleeping cat (ellipse body, stripe lines, triangle ears, a thick curved line for the
  tail).
- **A person from above:** an ellipse for the shoulders, a circle of hair with a few strand lines and a bun, a
  collar, ears, and two-segment arms placed by simple inverse kinematics so the hand stays exactly on the
  handle while the body moves. Shorten the arm's segment length when it hangs at the side: from above, a
  hanging arm is foreshortened, and a full-length bent arm looks like a wing.

Keep props out of the path of anything that moves. In the example the cat had to move because the person
walked over it.

## 5. Smooth motion

Each of these was a visible improvement:

- **Rasterise at full resolution.** Drawing at 360x640 and scaling up makes every shape move in 3-pixel steps.
  The engine draws at 1080x1920 with coordinates rounded to one real pixel and keeps only the *textures* chunky.
- **60 fps.** Platforms may play 30; the file loses nothing by having more.
- **No stop-and-go.** Keyframes with ease-in-out on every segment make the camera and the mechanism halt at
  each caption. Use `'lin'` segments passed through `smooth()`, and keep easing for real starts and stops.
- **Shrink smoothing windows to zero at boundaries** (cuts, the end of the dive, the moment a part is caught),
  or the value jumps there. `smooth()` does this when you pass the right `lo` and `hi`.
- **Round offsets and widths to real pixels too:** extrusion vectors, shadow offsets, line widths and arrow
  bobbing, not just vertices.
- **Draw captions in:** the pointer grows over 0.2 s and the second line follows the first by 0.1 s.
- **Overshoot the snap.** A spring-driven part should pass its rest position by about 10% and settle within
  0.2 s.

## 6. Known pitfalls

| Symptom | Cause | Fix |
|---|---|---|
| A part passes through another | motion keyframed by hand | derive it from geometry (see the example's `e_of`) |
| Arrow hides the spring or the hero part | arrow anchored on the mechanism | anchor arrows on empty ground beside the moving body |
| Giant limbs at the bottom of the screen during the dive | the character is still standing there as the zoom passes | walk the character out of frame before the zoom reaches it; stop drawing it after the crossfade |
| Texture shimmers as a part moves | dither tied to the screen | pass an `anchor` that moves with the part (the default first vertex usually does) |
| Text looks soft | a TrueType default font | use the engine's `FONT` through `dr.text` |
| Value jumps at 1.8 s or at the cut | smoothing window crossing a boundary | pass `lo`/`hi` at the boundary |
| The gap between two parts vanishes | extrusion wider than the clearance | shorten the sideways component of the extrusion vector |
| Hook is unreadable | too wide, too much scene | the acting figure and the object should span most of the frame's width |
| Render takes far longer than expected | huge polygons painted while off-screen, or per-pixel Python loops | cull with `offscreen`; keep per-pixel work in numpy |
| File is very large | dithering at a low `crf` | raise `crf` to 20-23 |

## 7. Reviewing honestly

You will be looking at stills. They are good for composition, overlap, timing and continuity, and useless for
rhythm and sound. So:

- compare a still against the approved look after any refactor (render the same frame number before and after
  and compare the arrays; the example was verified this way);
- look at a dense sheet (10 frames per second) of every transition you touched;
- tell the user exactly which of these you did, and that you have not heard the sound.
