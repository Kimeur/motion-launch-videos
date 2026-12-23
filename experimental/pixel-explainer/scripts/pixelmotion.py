"""pixelmotion: a small engine for pixel-art "how it works" explainer videos (vertical 9:16).

Draw in a 360x640 logical canvas; everything is rasterised at 3x (1080x1920). Shapes move in single real
pixels (smooth motion) while textures (dither, hatch, speckle) stay in chunky 3x3 cells anchored to the
shape they belong to, so the picture reads as pixel art and still glides.

Needs: Python 3.9+, Pillow, numpy, and ffmpeg on PATH. See ../reference/engine.md for the API.
"""
import functools, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 360, 640            # logical canvas: write all coordinates and sizes in these units
U = 3                      # real pixels per logical pixel
RW, RH = W * U, H * U      # output size: 1080 x 1920
YY, XX = np.mgrid[0:RH, 0:RW]
BAY = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16   # 4x4 ordered dither
BAYS = BAY[(YY // U) % 4, (XX // U) % 4]                                                       # screen-fixed dither field
RV = ((XX - RW / 2) / (RW * 0.64)) ** 2 + ((YY - RH / 2) / (RH * 0.61)) ** 2                   # radial field for vignettes
OUT = (20, 12, 18)         # outline colour
BLUE, YEL, RED, WHITE = (110, 203, 255), (255, 201, 60), (255, 90, 71), (245, 245, 245)        # motion / event / blocked / text
try: FONT = ImageFont.load_default_imagefont()      # Pillow's built-in 6x11 bitmap font: crisp at 3x, no font files
except Exception: FONT = ImageFont.load_default()


# ---------------------------------------------------------------- timing
def lerp(a, b, u):
    if isinstance(a, tuple): return tuple(x + (y - x) * u for x, y in zip(a, b))
    return a + (b - a) * u

def kf(keys, t):
    if t <= keys[0][0]: return keys[0][1]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            if b[0] == a[0]: return b[1]
            u = (t - a[0]) / (b[0] - a[0]); e = b[2] if len(b) > 2 else 'io'
            u = {'lin': u, 'in': u * u, 'out': 1 - (1 - u) ** 2, 'io': u * u * (3 - 2 * u)}[e]
            return lerp(a[1], b[1], u)
    return keys[-1][1]

def mix(c1, c2, u): return tuple(int(round(a + (b - a) * u)) for a, b in zip(c1, c2))


# ---------------------------------------------------------------- drawing
class SD:
    """ImageDraw in logical coordinates: scales by U, 1 logical px outlines, crisp bitmap text."""
    def __init__(s, img): s.img = img; s.d = ImageDraw.Draw(img); s.fontmode = '1'
    def _p(s, pts):
        if not isinstance(pts[0], (tuple, list)): pts = [(pts[i], pts[i + 1]) for i in range(0, len(pts), 2)]
        return [(x * U, y * U) for x, y in pts]
    def polygon(s, pts, fill=None, outline=None):
        P = s._p(pts)
        if fill is not None: s.d.polygon(P, fill=fill)
        if outline is not None: s.d.line(P + P[:2], fill=outline, width=U, joint='curve')
    def line(s, pts, fill=None, width=1): s.d.line(s._p(pts), fill=fill, width=max(1, int(round(width * U))), joint='curve')
    def _box(s, b): return [round(b[0] * U), round(b[1] * U), round(b[2] * U) + U - 1, round(b[3] * U) + U - 1]
    def rectangle(s, b, fill=None, outline=None):
        b = s._box(b)
        if b[2] >= b[0] and b[3] >= b[1]: s.d.rectangle(b, fill=fill, outline=outline, width=U)
    def ellipse(s, b, fill=None, outline=None):
        b = s._box(b)
        if b[2] > b[0] and b[3] > b[1]: s.d.ellipse(b, fill=fill, outline=outline, width=U)
    def point(s, xy, fill=None): s.rectangle([xy[0], xy[1], xy[0], xy[1]], fill=fill)
    def text(s, xy, txt, font=None, fill=None):
        m = Image.new('L', (len(txt) * 6 + 4, 13), 0); dd = ImageDraw.Draw(m); dd.fontmode = '1'; dd.text((0, 0), txt, font=font, fill=255)
        m = m.resize((m.width * U, m.height * U), Image.NEAREST); s.img.paste(fill, (int(round(xy[0] * U)), int(round(xy[1] * U))), mask=m)

def mask_of(sp):
    m = Image.new('L', (RW, RH), 0); ImageDraw.Draw(m).polygon([(x * U, y * U) for x, y in sp], fill=255); return m

def offscreen(sp):
    xs = [p[0] for p in sp]; ys = [p[1] for p in sp]
    return max(xs) < 0 or min(xs) >= W or max(ys) < 0 or min(ys) >= H

def paint(img, sp, A, B=None, g=('v', 0, 1), hatch=None, outline=OUT, anchor=None, speck=None):
    if offscreen(sp): return
    rp = [(x * U, y * U) for x, y in sp]; xs = [p[0] for p in rp]; ys = [p[1] for p in rp]
    x0, x1 = max(0, int(min(xs)) - 1), min(RW, int(max(xs)) + 2); y0, y1 = max(0, int(min(ys)) - 1), min(RH, int(max(ys)) + 2)
    if x1 <= x0 or y1 <= y0: return
    m = Image.new('L', (x1 - x0, y1 - y0), 0); ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in rp], fill=255)
    ax, ay = anchor or sp[0]; ax, ay = int(round(ax * U)), int(round(ay * U))
    yy, xx = YY[y0:y1, x0:x1], XX[y0:y1, x0:x1]; cx_, cy_ = (xx - ax) // U, (yy - ay) // U
    patch = np.empty((y1 - y0, x1 - x0, 3), np.uint8); patch[:] = A
    if B is not None:
        kind, a0, a1 = g
        if kind == 'v': lo, hi = min(ys), max(ys); u = (yy - lo) / max(1, hi - lo)
        else: lo, hi = min(xs), max(xs); u = (xx - lo) / max(1, hi - lo)
        patch[(a0 + (a1 - a0) * u) > BAY[cy_ % 4, cx_ % 4]] = B
    if hatch is not None: patch[(cx_ + cy_) % 7 == 0] = hatch
    if speck is not None: patch[((cx_ * 7 + cy_ * 13) % 31) == 0] = speck
    img.paste(Image.fromarray(patch), (x0, y0), mask=m)
    if outline: SD(img).polygon(sp, outline=outline)

def extrude(img, sp, v, top, top2, side):
    if offscreen([(p[0] + dx, p[1] + dy) for p in sp for dx, dy in ((0, 0), v)]): return
    n = len(sp); area = sum(sp[i][0] * sp[(i + 1) % n][1] - sp[(i + 1) % n][0] * sp[i][1] for i in range(n))
    for i in range(n):
        p, q = sp[i], sp[(i + 1) % n]; ex, ey = q[0] - p[0], q[1] - p[1]
        nx, ny = (ey, -ex) if area > 0 else (-ey, ex)
        if nx * v[0] + ny * v[1] <= 0: continue
        quad = [p, q, (q[0] + v[0], q[1] + v[1]), (p[0] + v[0], p[1] + v[1])]
        if abs(ny) > abs(nx):
            paint(img, quad, top, top2, ('h', 0.0, 0.7)); SD(img).line([quad[3], quad[2]], fill=mix(top, (255, 255, 255), 0.5))
        else: paint(img, quad, side, mix(side, (0, 0, 0), 0.3), ('v', 0.0, 0.8))

def ell(x, y, rx, ry, n=28): return [(x + rx * math.cos(i * 2 * math.pi / n), y + ry * math.sin(i * 2 * math.pi / n)) for i in range(n)]

def vignette(img):
    a = np.asarray(img).copy(); m = (RV - 0.5) / 0.7 > BAYS; a[m] = (a[m] * 0.68).astype(np.uint8); return Image.fromarray(a)

def bg_dark(cx, cy, z):
    offx, offy = cx * z * 0.3, cy * z * 0.3; ox, oy = math.floor(offx), math.floor(offy)
    fx, fy = int(round((offx - ox) * U)), int(round((offy - oy) * U))
    yy, xx = np.mgrid[0:H + 2, 0:W + 2]; px, py = xx + ox, yy + oy
    a = np.empty((H + 2, W + 2, 3), np.uint8); a[:] = (27, 20, 40)
    band = 0.5 + 0.5 * np.sin((px * 0.7 + py) * 0.021); a[(band - 0.3) / 0.4 > BAY[py % 4, px % 4]] = (36, 27, 54)
    band2 = 0.5 + 0.5 * np.sin((px * -0.9 + py * 0.6) * 0.013 + 1.3); a[(band2 - 0.72) / 0.28 > BAY[py % 4, px % 4]] = (44, 32, 62)
    a[(((px % 24) == 0) & (py % 3 == 0)) | (((py % 24) == 0) & (px % 3 == 0))] = (52, 41, 74)
    a[((px % 96 == 48) & (np.abs(py % 96 - 48) <= 2)) | ((py % 96 == 48) & (np.abs(px % 96 - 48) <= 2))] = (96, 84, 124)
    big = np.ascontiguousarray(a.repeat(U, 0).repeat(U, 1)[fy:fy + RH, fx:fx + RW])
    big[(RV * 1.08 - 0.55) / 0.6 > BAYS] = (17, 12, 27)
    return Image.fromarray(big)

def arrow(dr, x, y, dirn, col):
    pts = [(-12, -4), (1, -4), (1, -9), (12, 0), (1, 9), (1, 4), (-12, 4)]
    rot = {'R': lambda p: p, 'L': lambda p: (-p[0], p[1]), 'D': lambda p: (-p[1], p[0]), 'U': lambda p: (p[1], -p[0])}[dirn]
    q = [(x + rot(p)[0], y + rot(p)[1]) for p in pts]
    dr.polygon([(a + 2, b + 2) for a, b in q], fill=(8, 5, 14)); dr.polygon(q, fill=col, outline=OUT)
    h = [rot(p) for p in ((-10, -2), (0, -2))]; dr.line([(x + h[0][0], y + h[0][1]), (x + h[1][0], y + h[1][1])], fill=mix(col, (255, 255, 255), 0.6))

def ring(dr, x, y, u, col):
    r = 8 + 24 * (1 - (1 - u) ** 2)
    dr.ellipse([x - r, y - r, x + r, y + r], outline=col)
    if u < 0.5: dr.ellipse([x - r + 3, y - r + 3, x + r - 3, y + r - 3], outline=mix(col, (0, 0, 0), 0.35))
    if u < 0.8:
        for i in range(10):
            a = i * math.pi / 5 + 0.3
            dr.line([(x + math.cos(a) * (r - 7), y + math.sin(a) * (r - 7)), (x + math.cos(a) * (r - 2), y + math.sin(a) * (r - 2))], fill=col)

def label(dr, x, y, parts):
    w = sum(len(s) for s, _ in parts) * 6 + 5
    dr.rectangle([x, y, x + w, y + 12], fill=(10, 8, 14), outline=(52, 44, 70)); cxp = x + 3
    for s, col in parts: dr.text((cxp, y + 1), s, font=FONT, fill=col); cxp += len(s) * 6


# ---------------------------------------------------------------- timing helpers
def smooth(fn, t, lo, hi, w=0.4, n=9):
    """fn(t) averaged over a window of +-w seconds that shrinks to zero at lo and hi.
    Turns stop-and-go keyframes into one continuous glide without changing the values at the ends."""
    w = max(0.0, min(w, t - lo, hi - t))
    vals = [fn(t + dt) for dt in np.linspace(-w, w, n)]
    if isinstance(vals[0], tuple): return tuple(sum(v[i] for v in vals) / n for i in range(len(vals[0])))
    return sum(vals) / n
def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def shake_at(t, shakes, dur=0.25):
    """Decaying screen shake in logical pixels from a list of (time, amplitude)."""
    s = 0.0
    for ts, amp in shakes:
        if ts <= t < ts + dur: s += amp * (1 - (t - ts) / dur) * math.sin((t - ts) * 90)
    return s


# ---------------------------------------------------------------- HUD
def caption(dr, t, t0, pos, line1, line2, target):
    """Two-line callout: white line names the part, yellow line says what it does. The pointer line draws in."""
    bx, by = pos; u = min(1.0, (t - t0) / 0.22); u = 1 - (1 - u) ** 3
    w = max(len(line1), len(line2)) * 6 + 5; tx, ty = target
    sx = bx + w if tx > bx + w else bx; sy = by + 23 if ty > by + 23 else by
    ex, ey = sx + (tx - sx) * u, sy + (ty - sy) * u
    dr.line([(sx + 1, sy + 1), (ex + 1, ey + 1)], fill=(8, 5, 14)); dr.line([(sx, sy), (ex, ey)], fill=(222, 222, 232))
    if u >= 1: dr.rectangle([tx - 2, ty - 2, tx + 2, ty + 2], fill=WHITE, outline=OUT)
    dr.rectangle([bx + 2, by + 2, bx + w + 2, by + 25], fill=(6, 4, 10))
    dr.rectangle([bx, by, bx + w, by + 23], fill=(10, 8, 14), outline=(52, 44, 70))
    dr.text((bx + 3, by + 1), line1, font=FONT, fill=WHITE)
    if t - t0 > 0.1: dr.text((bx + 3, by + 12), line2, font=FONT, fill=YEL)
def rewind_icon(dr, t, x=18, y=96):
    dr.rectangle([x, y, x + 24, y + 12], fill=(10, 8, 14), outline=(52, 44, 70))
    if int(t * 6) % 2 == 0:
        for ox in (0, 9): dr.polygon([(x + 5 + ox, y + 6), (x + 11 + ox, y + 2), (x + 11 + ox, y + 10)], fill=WHITE)
def brighten(img, mask, delta):
    """Add an (r, g, b) delta where the boolean mask is set: light pools, glows."""
    a = np.asarray(img).astype(np.int16); a[mask] += np.array(delta, np.int16)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- sound (all synthesised, no samples)
class Synth:
    def __init__(s, dur, sr=44100): s.dur, s.sr, s.n = dur, sr, int(dur * sr); s.out = np.zeros(s.n)
    def add(s, t0, sig, g=1.0):
        i = int(t0 * s.sr); j = min(s.n, i + len(sig))
        if j > i >= 0: s.out[i:j] += sig[:j - i] * g
    def tt(s, dur): return np.arange(int(dur * s.sr)) / s.sr
    def sq(s, f, dur, duty=0.5): x = s.tt(dur); return np.where((x * f) % 1 < duty, 1.0, -1.0)
    def tri(s, f, dur): x = s.tt(dur); return 2 * np.abs(2 * ((x * f) % 1) - 1) - 1
    def noise(s, dur, lp=1):
        x = np.random.RandomState(7).uniform(-1, 1, int(dur * s.sr))
        return np.convolve(x, np.ones(lp) / lp, 'same') if lp > 1 else x
    def env(s, dur, a=0.004, r=None): x = s.tt(dur); return np.minimum(1, x / a) * np.exp(-x / (r or dur / 3))
    @staticmethod
    def hz(midi): return 440 * 2 ** ((midi - 69) / 12)
    # effects
    def thud(s): return np.sin(2 * np.pi * 70 * s.tt(0.3) * np.exp(-s.tt(0.3) * 4)) * s.env(0.3, r=0.08) + s.noise(0.3, 30) * s.env(0.3, r=0.03) * 1.5
    def click(s): return s.noise(0.03) * s.env(0.03, r=0.006)
    def blip(s): return np.concatenate([s.sq(880, 0.05) * s.env(0.05, r=0.03), s.sq(1320, 0.07) * s.env(0.07, r=0.04)])
    def boing(s):
        x = s.tt(0.35); return np.sin(2 * np.pi * np.cumsum(300 + 700 * np.exp(-x * 9) + 40 * np.sin(x * 60)) / s.sr) * s.env(0.35, r=0.1)
    def block(s): return s.sq(98, 0.12) * s.env(0.12, r=0.04) * 0.6 + s.noise(0.12, 12) * s.env(0.12, r=0.02)
    def whoosh(s, dur=1.1):
        x = s.tt(dur); return np.sin(2 * np.pi * np.cumsum(900 - 500 * x / dur + 120 * np.sin(x * 50)) / s.sr) * np.minimum(1, x / 0.05) * np.minimum(1, (dur - x) / 0.1)
    def scrape(s, dur=1.8):
        x = s.tt(dur); return s.noise(dur, 6) * np.minimum(1, x / 0.3) * np.minimum(1, (dur - x) / 0.3)
    def chiptune(s, chords, step=0.25, pattern=(0, 2, 1, 3, 2, 3, 1, 2), gain=0.075):
        """Square-wave arpeggio + triangle bass + noise hat. chords: 4-note MIDI tuples, one per bar of 8 steps.
        step 0.25 s = 120 BPM eighth notes. gain may be a number or a function of time (duck it under the hook)."""
        for b in range(int(s.dur / step) + 1):
            tb = b * step; ch = chords[(b // 8) % len(chords)]; g = gain(tb) if callable(gain) else gain
            s.add(tb, s.sq(s.hz(ch[pattern[b % 8]] + 12), step * 0.88, 0.25) * s.env(step * 0.88, r=0.09), g)
            if b % 4 == 0: s.add(tb, s.tri(s.hz(ch[0] - 12), 0.45) * s.env(0.45, r=0.25), g * 2.2)
            if b % 4 == 2: s.add(tb, s.noise(0.05) * s.env(0.05, r=0.012), g * 0.7)
    def write(s, path):
        o = np.tanh(s.out * 1.6) * 0.8; o *= np.minimum(1, (s.dur - np.arange(s.n) / s.sr) / 0.15)
        with wave.open(path, 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(s.sr); w.writeframes((np.stack([o, o], 1) * 32767).astype('<i2').tobytes())


# ---------------------------------------------------------------- output
def _bytes(frame, i): return frame(i).tobytes()
def render_video(frame, n, fps, out, audio=None, crf=17, workers=None):
    """frame(i) -> PIL RGB image of size (RW, RH). Frames render in parallel and stream straight into ffmpeg."""
    from multiprocessing import Pool
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{RW}x{RH}', '-r', str(fps), '-i', '-']
    if audio: cmd += ['-i', audio, '-c:a', 'aac', '-b:a', '160k', '-shortest']
    cmd += ['-c:v', 'libx264', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-crf', str(crf), '-movflags', '+faststart', out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(workers) as pool:
        for j, b in enumerate(pool.imap(functools.partial(_bytes, frame), range(n), chunksize=2)):
            p.stdin.write(b)
            if j % 200 == 0: print(f'frame {j}/{n}', flush=True)
    p.stdin.close()
    if p.wait() != 0: raise SystemExit('ffmpeg failed')
    print('wrote', out)
def sheet(frame, fps, times, path, scale=1 / 3):
    """Contact sheet of the frames at the given times (seconds): the fast way to look before a full render."""
    ims = [frame(int(round(t * fps))).resize((int(RW * scale), int(RH * scale)), Image.BILINEAR) for t in times]
    s = Image.new('RGB', (ims[0].width * len(ims), ims[0].height))
    for j, im in enumerate(ims): s.paste(im, (im.width * j, 0))
    s.save(path); print('wrote', path)
def cli(frame, fps, dur, name, audio_fn=None):
    """python film.py                 full render -> <name>.mp4 (with sound when audio_fn is given)
       python film.py 0.2 9 13.4      contact sheet of those seconds -> <name>-test.png"""
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if args: return sheet(frame, fps, [float(a) for a in args], f'{name}-test.png')
    wav = None
    if audio_fn: wav = f'{name}.wav'; audio_fn(wav)
    render_video(frame, int(dur * fps), fps, f'{name}.mp4', audio=wav)
    if wav and '--keep-wav' not in sys.argv: os.remove(wav)
