"""Why a door clicks shut: a complete 20.6 s film made with pixelmotion. Copy this file to start a new one.

    python door_latch.py                 render door_latch.mp4 (1080x1920, 60 fps, with sound; a few minutes)
    python door_latch.py 0.2 9 13.4      contact sheet of those seconds -> door_latch-test.png

Read top to bottom: TIMELINE (what moves when), PALETTE, the opening scene, the character, the cutaway
(render), and frame() which adds arrows, rings, captions and the speed badge.
World units are millimetres, seen from above: the door closes downwards (+y) onto a jamb at x >= 0.
"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import numpy as np
from PIL import Image
from pixelmotion import *

FPS, DUR = 60, 20.6
SC = W / 270; CXS, CYS = 180, 327        # zoom unit and the screen point the camera centre maps to

# ---------------------------------------------------------------- TIMELINE
# d = how far the door edge is from closed (mm, negative = open). Keys are (time, value[, ease]).
DK = [(0, -420), (0.5, 0, 'in'), (0.65, 0), (0.72, -3), (0.80, 0), (0.90, -3), (0.98, 0), (1.8, 0),
      (2.9, -80), (3.0, -80), (5.2, -52), (7.6, -45, 'lin'), (10.4, -33), (12.8, -3), (13.5, -3),
      (14.4, 0), (15.6, 0), (16.0, -3), (16.5, -3), (16.58, -1.5), (16.66, -3), (17.1, -3), (17.18, -1.5),
      (17.26, -3), (17.7, -3), (17.78, -1.5), (17.86, -3), (18.4999, -3), (18.5, -80, 'lin'), (18.85, -80),
      (19.1, 0, 'in'), (19.45, 0), (19.52, -3), (20.6, -3)]
# camera keys: (time, (centre x, centre y, log zoom)). 18.5 is the one hard cut.
L = math.log
CK = [(0, (-310, -60, L(0.26))), (1.05, (-290, -50, L(0.29)), 'lin'), (1.8, (-23, 6, L(2.4))),
      (2.9, (-23, -8, L(2.3))), (5.2, (-23, -6, L(2.5))), (7.6, (-23, -8, L(3.0))), (10.4, (-23, -4, L(3.0))),
      (12.8, (-23, 14, L(2.9))), (15.2, (-23, 16, L(3.0))), (18.4999, (-22, 14, L(3.0))),
      (18.5, (-23, 2, L(2.1)), 'lin'), (20.6, (-23, 6, L(2.3)), 'lin')]
J0 = -14                                  # y of the jamb's top corner, where the bolt's slope first touches
# impacts: (time, shake amplitude) and (time, colour, anchor name)
SHAKES = [(0.5, 4), (0.72, 1.5), (0.90, 1.5), (16.0, 1.5), (16.66, 2), (17.26, 2), (17.86, 2), (19.1, 3), (19.52, 2)]
RINGS = [(0.5, 'Y', 'tip'), (13.12, 'Y', 'tip'), (16.0, 'R', 'hit'), (16.66, 'R', 'hit'), (17.26, 'R', 'hit'),
         (17.86, 'R', 'hit'), (19.1, 'Y', 'tip'), (19.52, 'R', 'hit')]
# captions: (start, end, part, action, box position, anchor it points at)
CAPS = [(3.0, 5.2, 'DOOR', 'SWINGS SHUT', (18, 122), 'door'), (5.4, 7.6, 'BOLT', 'ANGLED FACE', (18, 122), 'slope'),
        (7.8, 10.3, 'STRIKE PLATE', 'PUSHES BOLT IN', (206, 150), 'corner'), (10.5, 12.8, 'SPRING', 'SQUEEZES', (18, 474), 'spring'),
        (13.0, 15.2, 'BOLT', 'SNAPS OUT', (18, 474), 'tip'), (15.6, 18.5, 'PULL BACK', 'FLAT SIDE BLOCKS', (18, 122), 'hit')]

# ---------------------------------------------------------------- PALETTE  (A = lit, B = shade, H = hatch)
DOOR_A, DOOR_B, DOOR_H = (232, 150, 62), (196, 112, 44), (168, 92, 36)
DOOR_TOP, DOOR_TOP2, DOOR_SIDE = (255, 196, 110), (244, 172, 84), (136, 72, 30)
DOORX_A, DOORX_B = (214, 132, 56), (188, 108, 44)
JAMB_A, JAMB_B, JAMB_H = (124, 116, 166), (92, 86, 134), (74, 68, 112)
JAMB_TOP, JAMB_TOP2, JAMB_SIDE = (176, 168, 214), (150, 142, 192), (60, 54, 92)
JAMBX_A, JAMBX_B = (160, 152, 190), (136, 128, 168)
CAV, CAV_FA, CAV_FB, CAV_W = (16, 11, 26), (58, 44, 84), (34, 25, 54), (28, 20, 44)
BOLT_A, BOLT_B, BOLT_S, BOLT_HI = (255, 246, 220), (232, 212, 168), (196, 170, 120), (255, 255, 255)
SPR, SPR_D = (104, 232, 255), (28, 108, 150)
MET_A, MET_B = (214, 216, 228), (150, 152, 170)
WALL_A, WALL_B, WALL_TOP = (206, 198, 180), (180, 170, 152), (232, 226, 210)

RINGS = RINGS + [(0.72, 'R', 'hit'), (0.90, 'R', 'hit')]
HANDLES = [[(-84, 44), (-74, 44), (-74, 52), (-84, 52)], [(-132, 52), (-72, 52), (-72, 63), (-132, 63)],
           [(-84, -8), (-74, -8), (-74, 0), (-84, 0)], [(-132, -19), (-72, -19), (-72, -8), (-132, -8)]]
SKIN_A, SKIN_B, SHIRT_A, SHIRT_B, HAIR_A, HAIR_B = (246, 190, 150), (214, 148, 112), (60, 158, 160), (38, 112, 124), (74, 46, 32), (112, 72, 46)
CK2 = [CK[0]] + [(k[0], k[1], 'io' if abs(k[0] - 1.8) < 1e-6 else 'lin') for k in CK[1:]]


def e_of(t, d):
    for a, b in [(0.5, 1.8), (13.3, 18.5), (19.1, 99)]:
        if a <= t < b: return 14
    if 10.4 <= t < 13.1: return 4
    if 13.1 <= t < 13.3:
        u = (t - 13.1) / 0.2; c = 1.70158
        return 4 + 10 * (1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2)
    if d >= -3: return 4 + 10 * min(1, max(0, (d + 3) / 3))
    return min(14, max(4, J0 - 15 - d))

def scene_ext(S, P, R, z, so, cx, cy):
    img = Image.new('RGB', (RW, RH), (120, 76, 46)); dr = SD(img)
    def sh(sp, col=(62, 38, 26)): dr.polygon([(x + so[0], y + so[1]) for x, y in sp], fill=col)
    # room: planks with grain and knots
    y = math.floor((cy - CYS / z) / 90) * 90
    while (y - cy) * z + CYS < H:
        row = int(y // 90); x = math.floor((cx - CXS / z) / 280) * 280 + (140 if row % 2 else 0) - 280
        while (x - cx) * z + CXS < W:
            hsh = (int(x // 140) * 73 + row * 151) % 7
            col = [(132, 84, 50), (120, 75, 44), (140, 91, 55), (113, 70, 41), (126, 81, 50), (146, 97, 60), (108, 66, 39)][hsh]
            a, b = S((x, y)), S((x + 280, y + 90))
            dr.rectangle([a[0], a[1], b[0], b[1]], fill=col, outline=(80, 47, 28))
            dr.line([(a[0] + 1, a[1] + 1), (b[0] - 1, a[1] + 1)], fill=mix(col, (255, 220, 170), 0.25))
            for gi in range(3):
                gy = a[1] + 3 + ((hsh * 5 + gi * 9) % max(4, b[1] - a[1] - 5)); gx0 = a[0] + 4 + (hsh * 11 + gi * 17) % 30; gx1 = b[0] - 4 - (hsh * 7 + gi * 13) % 34
                if gx1 > gx0: dr.line([(gx0, gy), (gx1, gy)], fill=mix(col, (0, 0, 0), 0.13))
            if hsh in (2, 5):
                kx, ky = (a[0] + b[0]) // 2 + hsh * 3, (a[1] + b[1]) // 2
                dr.ellipse([kx - 3, ky - 2, kx + 3, ky + 2], outline=mix(col, (0, 0, 0), 0.3)); dr.point((kx, ky), fill=mix(col, (0, 0, 0), 0.4))
            x += 280
        y += 90
    # hallway: checker tiles above the wall
    wy = S((0, J0 + 40))[1]
    if wy > 0:
        y = J0 + 40 - 200
        while (y + 200 - cy) * z + CYS > 0:
            x = math.floor((cx - CXS / z) / 200) * 200
            while (x - cx) * z + CXS < W:
                odd = (int(x // 200) + int((y - J0 - 40) // 200)) % 2
                col = (98, 110, 136) if odd else (124, 136, 160)
                a, b = S((x, y)), S((x + 200, y + 200))
                dr.rectangle([a[0], a[1], b[0], b[1]], fill=col, outline=(58, 66, 90))
                dr.line([(a[0] + 1, a[1] + 1), (b[0] - 1, a[1] + 1)], fill=mix(col, (255, 255, 255), 0.25)); dr.line([(a[0] + 1, a[1] + 1), (a[0] + 1, b[1] - 1)], fill=mix(col, (255, 255, 255), 0.25))
                dr.line([(a[0] + 2, b[1] - 1), (b[0] - 1, b[1] - 1)], fill=mix(col, (0, 0, 0), 0.2))
                if (int(x // 200) * 31 + int(y // 200) * 17) % 5 == 0: dr.line([(a[0] + 8, a[1] + 14), (a[0] + 20, a[1] + 26)], fill=mix(col, (0, 0, 0), 0.18))
                x += 200
            y -= 200
    # light: window patches on the tiles, lamp glow in the room
    arr = np.asarray(img).astype(np.int16)
    for ox in (0, 380):
        sp = P([(-760 + ox, -1000), (-460 + ox, -1000), (-250 + ox, -330), (-550 + ox, -330)])
        if not offscreen(sp):
            m = np.asarray(mask_of(sp)) > 0; arr[m] += np.array((44, 36, 6), np.int16)
    lx, ly = S((-690, 650)); dist = np.hypot(XX - lx * U, YY - ly * U) / max(1.0, 330 * z * U)
    m = (1 - dist) * 0.95 > BAY[(YY // U) % 4, (XX // U) % 4]; arr[m] += np.array((40, 30, 4), np.int16)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)); dr = SD(img)
    # rug
    sp = P(R(-520, 150, 70, 560)); sh(sp)
    paint(img, sp, (150, 50, 62), (120, 36, 54), ('v', 0, 0.9))
    paint(img, P(R(-498, 172, 48, 538)), (150, 50, 62), None, outline=(236, 182, 88))
    paint(img, P(R(-470, 200, 20, 510)), (36, 70, 104), (28, 54, 86), ('h', 0.1, 0.8), outline=(236, 182, 88))
    paint(img, P(R(-440, 230, -10, 480)), (172, 66, 70), (150, 50, 62), ('h', 0.8, 0.1), outline=(236, 182, 88))
    for i in range(6):
        ccx = -400 + i * 70; paint(img, P([(ccx, 355), (ccx + 26, 325), (ccx + 52, 355), (ccx + 26, 385)]), (236, 182, 88), (204, 140, 60), ('v', 0, 1))
    for x in range(-516, 70, 16):
        for yy, dy in ((560, 12), (150, -12)):
            a = S((x, yy)); dr.line([a, (a[0], a[1] + int(round(dy * z)))], fill=(238, 218, 176))
    # shoes by the wall
    for sx0 in (-770, -722):
        sp = P(ell(sx0, 150, 20, 46, 14)); sh(sp); paint(img, sp, (58, 66, 104), (38, 44, 74), ('h', 0, 1))
        paint(img, P(ell(sx0, 132, 12, 20, 10)), (22, 22, 34), None, outline=None); paint(img, P(R(sx0 - 14, 176, sx0 + 14, 190)), (234, 234, 240))
    # side table with lamp
    sp = P(R(-790, 560, -600, 750)); sh(sp); paint(img, sp, (96, 56, 36), (70, 40, 26), ('v', 0, 1)); paint(img, P(R(-778, 572, -612, 738)), (112, 66, 42), (96, 56, 36), ('h', 0, 1), outline=(70, 40, 26))
    sp = P(ell(-690, 650, 70, 70)); sh(sp, (58, 34, 22)); paint(img, sp, (255, 238, 178), (240, 196, 110), ('v', 0.1, 1.0)); paint(img, P(ell(-690, 650, 26, 26, 14)), (255, 252, 226), (255, 238, 178))
    sp = P(R(-770, 700, -712, 730)); paint(img, sp, (70, 120, 150), (50, 92, 124)); paint(img, P(R(-766, 704, -716, 716)), (236, 236, 226), None, outline=None)
    # cat asleep on the floor, left of the rug
    _S, _P = S, P; S = lambda p: _S((p[0] - 265, p[1] - 95)); P = lambda pts: [S(p) for p in pts]
    sp = P(ell(-380, 470, 78, 58, 20)); sh(sp)
    tail = [S((-380 + 92 * math.cos(a0), 470 + 70 * math.sin(a0))) for a0 in [i * 0.2 + 0.4 for i in range(12)]]
    dr.line(tail, fill=OUT, width=max(3, int(26 * z)) + 2); dr.line(tail, fill=(214, 124, 50), width=max(3, int(26 * z)))
    paint(img, sp, (232, 146, 62), (204, 112, 44), ('v', 0.0, 1.0))
    for i in range(4):
        a = S((-420 + i * 28, 432)); b = S((-414 + i * 28, 468)); dr.line([a, b], fill=(170, 88, 34), width=max(1, int(8 * z)))
    for ex in (-338, -296):
        paint(img, P([(ex - 16, 418), (ex, 384), (ex + 14, 420)]), (232, 146, 62), None)
    paint(img, P(ell(-316, 436, 38, 34, 16)), (240, 158, 72), (214, 124, 50), ('v', 0.2, 1.0))
    for ex in (-330, -302):
        a = S((ex - 7, 438)); b = S((ex + 7, 438)); dr.line([a, b], fill=OUT)
    a = S((-316, 450)); dr.rectangle([a[0] - 1, a[1], a[0] + 1, a[1] + 1], fill=(255, 150, 150))
    S, P = _S, _P
    # plant
    sp = P(ell(160, 240, 64, 64, 20)); sh(sp); paint(img, sp, (190, 100, 64), (150, 72, 46), ('v', 0, 1)); paint(img, P(ell(160, 240, 50, 50, 18)), (60, 40, 30), None)
    for i in range(9):
        an = i * 0.7 + 0.2; rr = 62 if i % 2 else 40
        lp = [(160 + (rr - 44) * math.cos(an), 240 + (rr - 44) * math.sin(an)), (160 + rr * math.cos(an - 0.45), 240 + rr * math.sin(an - 0.45)),
              (160 + (rr + 52) * math.cos(an), 240 + (rr + 52) * math.sin(an)), (160 + rr * math.cos(an + 0.45), 240 + rr * math.sin(an + 0.45))]
        g = [(58, 150, 82), (44, 120, 68), (86, 180, 100)][i % 3]
        paint(img, P(lp), g, mix(g, (0, 0, 0), 0.3), ('v', 0, 1), outline=(20, 64, 40)); dr.line([S(lp[0]), S(lp[2])], fill=mix(g, (255, 255, 255), 0.3))
    return img

def person(img, S, Dw, z, so, t):
    if t > 1.75: return
    dr = SD(img)
    d = kf(DK, t)
    by = kf([(0, 215), (0.5, 335, 'out'), (0.66, 335), (0.72, 316), (0.8, 330), (0.9, 314), (0.98, 330), (1.04, 332), (1.32, 720, 'in')], t); bx = -200
    th = math.asin(max(-1, min(1, d / 800)))
    hd = Dw((-104, 60)); ps = Dw((-170, 58)); sr = (bx + 168, by + 8); rest = (sr[0] + 26, sr[1] - 84); sm = lambda u_: (lambda q: q * q * (3 - 2 * q))(max(0.0, min(1.0, u_))); ur = sm((t - 1.02) / 0.25)
    wl = sm((t - 0.5) / 0.16) * (1 - ur); lrest = (bx - 194, by - 76); lpush = Dw((-330, 58)); lhand = (lrest[0] + (lpush[0] - lrest[0]) * wl, lrest[1] + (lpush[1] - lrest[1]) * wl)
    if t < 0.5: hand = hd
    elif t < 0.62: u = (t - 0.5) / 0.12; u = u * u * (3 - 2 * u); hand = (hd[0] + (ps[0] - hd[0]) * u, hd[1] + (ps[1] - hd[1]) * u)
    elif t < 1.02: hand = ps
    else: u = min(1, (t - 1.02) / 0.25); u = u * u * (3 - 2 * u); hand = (ps[0] + (rest[0] - ps[0]) * u, ps[1] + (rest[1] - ps[1]) * u)
    def P(pts): return [S(p) for p in pts]
    def limb(p, q, w0, w1, A, B):
        dx, dy = q[0] - p[0], q[1] - p[1]; L_ = math.hypot(dx, dy) or 1; nx, ny = -dy / L_, dx / L_
        quad = [(p[0] + nx * w0, p[1] + ny * w0), (q[0] + nx * w1, q[1] + ny * w1), (q[0] - nx * w1, q[1] - ny * w1), (p[0] - nx * w0, p[1] - ny * w0)]
        paint(img, P(quad), A, B, ('h', 0.1, 0.95))
    def arm(s, h, bend, L=300):
        dx, dy = h[0] - s[0], h[1] - s[1]; D = min(math.hypot(dx, dy), (2 * L - 4)) or 1; ux, uy = dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)
        hh = math.sqrt(max(0, L ** 2 - (D / 2) ** 2)); el = (s[0] + ux * D / 2 - uy * hh * bend, s[1] + uy * D / 2 + ux * hh * bend)
        h2 = (s[0] + ux * D, s[1] + uy * D) if math.hypot(dx, dy) > (2 * L - 4) else h
        paint(img, P(ell(el[0], el[1], 36, 36, 12)), SHIRT_A, SHIRT_B, ('h', 0.1, 0.95))
        limb(s, el, 40, 36, SHIRT_A, SHIRT_B); limb(el, h2, 30, 24, SKIN_A, SKIN_B)
        fx, fy = h2[0] - el[0], h2[1] - el[1]; fl = math.hypot(fx, fy) or 1; fx, fy = fx / fl, fy / fl
        hc = (h2[0] + fx * 26, h2[1] + fy * 26)
        hp = [(hc[0] + fx * 44 * math.cos(a0) - fy * 34 * math.sin(a0), hc[1] + fy * 44 * math.cos(a0) + fx * 34 * math.sin(a0)) for a0 in [i * 2 * math.pi / 14 for i in range(14)]]
        paint(img, P(hp), SKIN_A, SKIN_B, ('h', 0.2, 1.0))
        for k_ in (-0.45, 0.0, 0.45):
            a = S((hc[0] + fx * 12 - fy * 34 * k_, hc[1] + fy * 12 + fx * 34 * k_)); b = S((hc[0] + fx * 40 - fy * 26 * k_, hc[1] + fy * 40 + fx * 26 * k_)); dr.line([a, b], fill=(170, 108, 84))
        th_ = (hc[0] - fy * 36 - fx * 6, hc[1] + fx * 36 - fy * 6); paint(img, P(ell(th_[0], th_[1], 14, 14, 8)), SKIN_A, SKIN_B)
    body = ell(bx, by + 18, 196, 100, 30)
    dr.polygon([(x + so[0] * 3, y + so[1] * 3) for x, y in P(body)], fill=(60, 30, 34))
    arm((bx - 168, by + 8), lhand, -0.85, 115 + 185 * wl)
    paint(img, P(body), SHIRT_A, SHIRT_B, ('v', 0.0, 1.0))
    for sx_ in (-1, 1):
        a = S((bx + sx_ * 120, by - 40)); b = S((bx + sx_ * 150, by + 80)); dr.line([a, b], fill=SHIRT_B)
    paint(img, P(ell(bx, by - 6, 74, 56, 16)), (236, 244, 244), (190, 210, 214), ('v', 0.2, 1.0))
    arm(sr, hand, 0.9, 300 - 185 * ur)
    for sx_ in (-1, 1): paint(img, P(ell(bx + sx_ * 84, by - 20, 16, 24, 10)), SKIN_A, SKIN_B)
    paint(img, P(ell(bx, by - 104, 16, 16, 8)), SKIN_A, SKIN_B)
    head = ell(bx, by - 22, 88, 92, 26); paint(img, P(head), HAIR_A, HAIR_B, ('v', 0.75, -0.25))
    for i in range(5):
        a0 = -2.5 + i * 0.42; a = S((bx + 28 * math.cos(a0), by - 14 + 28 * math.sin(a0))); b = S((bx + 78 * math.cos(a0 + 0.25), by - 22 + 80 * math.sin(a0 + 0.25))); dr.line([a, b], fill=HAIR_B)
    paint(img, P(ell(bx + 6, by + 44, 30, 26, 12)), HAIR_A, (52, 32, 24), ('v', 0, 1))
    if 0.92 <= t < 1.3:
        a = S((bx + 120, by - 190)); dr.rectangle([a[0], a[1], a[0] + 22, a[1] + 15], fill=(250, 250, 250), outline=OUT)
        dr.polygon([(a[0] + 3, a[1] + 15), (a[0] + 9, a[1] + 15), (a[0] + 2, a[1] + 21)], fill=(250, 250, 250), outline=OUT); dr.line([(a[0] + 4, a[1] + 15), (a[0] + 8, a[1] + 15)], fill=(250, 250, 250))
        dr.fontmode = '1'; dr.text((a[0] + 5, a[1] + 2), '?!', font=FONT, fill=(220, 50, 50))

def render(t, cut, d, e, cam):
    cx, cy, lz = cam; z = math.exp(lz) * SC
    if z > 1.5: cx += 1.2 * math.sin(t * 0.9); cy += 0.9 * math.sin(t * 0.7 + 1)
    sh = 0.0
    for ts, amp in SHAKES:
        if ts <= t < ts + 0.25: sh += amp * SC * (1 - (t - ts) / 0.25) * math.sin((t - ts) * 90)
    def S(p): return (round((CXS + (p[0] - cx) * z + sh) * U) / U, round((CYS + (p[1] - cy) * z + sh * 0.6) * U) / U)
    th = math.asin(max(-1, min(1, d / 800))); c, s = math.cos(th), math.sin(th)
    def Dw(p):
        x, y = p[0] + 804, p[1] - 22
        return (-804 + x * c - y * s, 22 + x * s + y * c)
    def R(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    def P(pts, door=False): return [S(Dw(p) if door else p) for p in pts]
    v = (round(3 * z * U) / U, -round(7 * z * U) / U)
    so = (max(1, round(2.2 * z * U) / U), max(2, round(3.2 * z * U) / U))
    tip = -4 + e; bb = tip - 40
    body = R(-800, 0, -4, 44)
    jamb = [(0, J0), (60, J0), (60, 70), (0, 70), (0, 60), (-22, 60), (-22, 45), (0, 45)]
    wallR, wallL, jambL = R(60, J0, 1400, 70), R(-2400, J0, -860, 70), R(-860, J0, -808, 70)
    bolt = [(bb, 15), (tip, 15), (tip, 19), (tip - 12, 31), (bb, 31)]
    if cut: img = bg_dark(cx, cy, z)
    else: img = scene_ext(S, P, R, z, so, cx, cy)
    dr = SD(img)
    shc = (10, 7, 16) if cut else (66, 40, 26)
    for pts, door in ((jamb, 0), (wallR, 0), (wallL, 0), (jambL, 0), (body, 1)):
        sp = P(pts, door)
        if not offscreen(sp): dr.polygon([(x + so[0] + (v[0] if door else 0), y + so[1]) for x, y in sp], fill=shc)
    # extrusions (back faces first)
    for pts, cols in ((wallR, (WALL_TOP, WALL_A, WALL_B)), (wallL, (WALL_TOP, WALL_A, WALL_B)), (jambL, (JAMB_TOP, JAMB_TOP2, JAMB_SIDE)), (jamb, (JAMB_TOP, JAMB_TOP2, JAMB_SIDE))):
        extrude(img, P(pts), v, *cols)
    extrude(img, P(body, True), v, DOOR_TOP, DOOR_TOP2, DOOR_SIDE)
    for hp in HANDLES: extrude(img, P(hp, True), v, (240, 240, 248), MET_A, (110, 112, 130))
    paint(img, P(wallR), WALL_A, WALL_B, ('v', 0, 0.9)); paint(img, P(wallL), WALL_A, WALL_B, ('v', 0, 0.9)); paint(img, P(jambL), JAMBX_A, JAMBX_B)
    def hi(pts, col, door=False):
        a, b = P(pts, door); dr.line([(a[0] + 1, a[1] + 1), (b[0] - 1, b[1] + 1)], fill=col)
    if cut:
        paint(img, P(jamb), JAMB_A, JAMB_B, ('v', -0.1, 0.9), hatch=JAMB_H)
        hi([(0, J0), (60, J0)], JAMB_TOP)
        paint(img, P(R(0, 12, 16, 32)), CAV)
        paint(img, P([(0, 32), (16, 32), (16, 25), (3, 25)]), CAV_FA, CAV_FB, ('h', 0.0, 0.9), outline=None)
        paint(img, P(R(-1.5, 5, 1.5, 12)), MET_A, MET_B); paint(img, P(R(-1.5, 32, 1.5, 39)), MET_A, MET_B)
        paint(img, P(body, True), DOOR_A, DOOR_B, ('v', -0.1, 0.9), hatch=DOOR_H)
        hi([(-800, 0), (-4, 0)], DOOR_TOP, True)
        paint(img, P(R(-62, 11, -4, 33), True), CAV)
        paint(img, P([(-62, 33), (-4, 33), (-4, 26), (-59, 26)], True), CAV_FA, CAV_FB, ('h', 0.9, 0.0), outline=None)
        paint(img, P([(-62, 11), (-59, 11), (-59, 26), (-62, 33)], True), CAV_W, None, outline=None)
        dr.polygon(P(R(-62, 11, -4, 33), True), outline=OUT)
        n = 7; pts = []
        for i in range(n * 2 + 1):
            x = -62 + (bb + 62) * i / (n * 2); pts.append(S(Dw((x, 22 + (0 if i in (0, n * 2) else (6.5 if i % 2 else -6.5))))))
        lw = max(1, round(0.7 * z * U) / U)
        dr.line([(x + 1, y + lw + 1) for x, y in pts], fill=(8, 5, 14), width=lw)
        dr.line([(x, y + 1) for x, y in pts], fill=SPR_D, width=lw + 1); dr.line(pts, fill=SPR, width=lw)
        for x, y in pts[1:-1:2]: dr.point((x, y - lw / 2), fill=WHITE)
        sb = P(bolt, True); dr.polygon([(x + so[0] // 2 + 1, y + so[1] // 2 + 1) for x, y in sb], fill=(8, 5, 14))
        paint(img, sb, BOLT_A, BOLT_B, ('v', -0.2, 1.0), speck=BOLT_B)
        paint(img, P([(bb + 1, 27.5), (tip - 9.5, 27.5), (tip - 12, 30.4), (bb + 1, 30.4)], True), BOLT_S, BOLT_B, ('h', 0, 0.5), outline=None)
        paint(img, P([(tip - 2.2, 16), (tip - 0.6, 16), (tip - 0.6, 19.2), (tip - 11.4, 30), (tip - 12.6, 29)], True), (236, 224, 190), BOLT_S, ('v', 0, 1), outline=None)
        a, b = P([(bb + 1.5, 16), (tip - 3, 16)], True); dr.line([a, b], fill=BOLT_HI)
        dr.polygon(sb, outline=OUT)
        paint(img, P(R(-7.5, 7, -4, 11), True), MET_A, MET_B); paint(img, P(R(-7.5, 33, -4, 37), True), MET_A, MET_B)
    else:
        paint(img, P(jamb), JAMBX_A, JAMBX_B, ('v', 0, 0.9))
        paint(img, P(bolt, True), BOLT_A, BOLT_B)
        paint(img, P(body, True), DOORX_A, DOORX_B, ('v', 0, 0.9))
        for yy in (12, 30):
            a, b = P([(-780, yy), (-30, yy)], True); dr.line([a, b], fill=(170, 96, 40))
        paint(img, P(R(-7.5, 7, -4, 37), True), MET_A, MET_B)
    for hp in HANDLES: paint(img, P(hp, True), MET_A, MET_B, ('v', 0, 1))
    if not cut:
        person(img, S, Dw, z, so, t)
        img = vignette(img)
    A = {'door': Dw((-60, 6)), 'slope': Dw((tip - 6, 25)), 'corner': (0, J0), 'spring': Dw(((bb - 62) / 2, 22)),
         'tip': Dw((tip - 3, 17)), 'hit': (5, 12), 'arrow': Dw((-30, -16)), 'snap': Dw((-24, 5))}
    return img, {n_: S(p) for n_, p in A.items()}

def cam_at(t):
    if t < 1.8: return kf(CK2, t)
    lo, hi = (18.5, DUR) if t >= 18.5 else (1.8, 18.4999)
    w = max(0.0, min(0.45, t - lo, hi - t))
    acc = [kf(CK2, t + dt) for dt in np.linspace(-w, w, 9)]
    return tuple(sum(c[i] for c in acc) / len(acc) for i in range(3))

def d_at(t):
    if not 3.0 < t < 12.8: return kf(DK, t)
    w = min(0.4, t - 3.0, 12.8 - t)
    return sum(kf(DK, t + dt) for dt in np.linspace(-w, w, 9)) / 9

def e_at(t, d): return e_of(5.0, d) if 10.4 <= t < 12.8 else e_of(t, d)

def frame(i):
    t = i / FPS
    d = d_at(t); e = e_at(t, d); cam = cam_at(t)
    k = 1.0 if t >= 1.8 else ease((t - 1.15) / 0.55)             # crossfade: lived-in room -> cutaway
    if k <= 0: img, A = render(t, False, d, e, cam)
    elif k >= 1: img, A = render(t, True, d, e, cam)
    else:
        a, A = render(t, False, d, e, cam); b, _ = render(t, True, d, e, cam); img = Image.blend(a, b, k)
    dr = SD(img)
    bob = round(3 * math.sin(t * 7) * U) / U; ax, ay = A['arrow']
    if 3.0 <= t < 12.8: arrow(dr, ax, ay + bob, 'D', BLUE)                     # blue: allowed motion
    if 13.1 <= t < 14.6: arrow(dr, A['snap'][0] + bob, A['snap'][1], 'R', YEL)  # yellow: the event
    if 15.7 <= t < 18.5: arrow(dr, ax, ay - abs(bob), 'U', RED)                 # red: the blocked direction
    for ts, col, where in RINGS:
        if ts <= t < ts + 0.6 and not (ts < 18.5 <= t): ring(dr, A[where][0], A[where][1], (t - ts) / 0.6, YEL if col == 'Y' else RED)
    for t0, t1, l1, l2, pos, tgt in CAPS:
        if t0 <= t < t1: caption(dr, t, t0, pos, l1, l2, A[tgt])
    if 1.8 <= t < 2.95: rewind_icon(dr, t)
    elif 3.0 <= t < 18.5: label(dr, 18, 96, [('>SLOW ', WHITE), ('50X', YEL)])
    elif t >= 18.5: label(dr, 18, 96, [('>REAL SPEED', WHITE)])
    return img

def audio(path):
    s = Synth(DUR)
    s.chiptune([(57, 60, 64, 69), (53, 57, 60, 65), (48, 52, 55, 60), (55, 59, 62, 67)], gain=lambda tb: 0.045 if tb < 2.9 else 0.075)
    s.add(0.5, s.thud(), 0.9); s.add(0.5, s.click(), 0.6)                       # slam
    for ts in (0.72, 0.90): s.add(ts, s.block(), 0.35)                          # the two pushes
    s.add(1.8, s.whoosh(1.1), 0.10)                                             # rewind
    for c in CAPS: s.add(c[0], s.blip(), 0.10)                                  # a blip per caption
    s.add(8.3, s.scrape(1.8), 0.03)                                             # bolt sliding in
    s.add(13.1, s.click(), 0.7); s.add(13.1, s.boing(), 0.30)                   # snap
    for ts in (16.0, 16.66, 17.26, 17.86): s.add(ts, s.block(), 0.40)           # blocked pulls
    s.add(19.08, s.thud(), 0.8); s.add(19.1, s.click(), 0.7); s.add(19.52, s.block(), 0.45)   # real-speed replay
    s.write(path)

if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    cli(frame, FPS, DUR, 'door_latch', audio)
