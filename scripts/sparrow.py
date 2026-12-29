# Renders sparrow.webp (dark theme) and sparrow-light.webp: a flying house sparrow as a rotating
# point cloud on a transparent background. Pre-rendered, so the browser only decodes frames.
# Needs numpy and Pillow.
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

os.chdir(Path(__file__).resolve().parents[1])  # outputs live at the repository root

W, H, SS = 560, 368, 3               # output size, supersampling
FRAMES, MS, FLAPS = 72, 80, 6        # one turn in ~5.8 s, 6 wing beats per turn
TILT, SCALE = 0.32, 108
rng = np.random.default_rng(1)

# Body and head are one lofted surface, so there is no seam between two balls.
# Side profile and half width at these stations, from tail base (-) to beak base (+).
X = [-1.15, -.85, -.45, 0, .4, .68, .95, 1.2, 1.38, 1.47]
TOP = [.20, .36, .53, .62, .68, .83, .96, .93, .76, .56]
BOTTOM = [.04, -.24, -.55, -.68, -.56, -.27, -.01, .15, .28, .40]
WIDTH = [.07, .28, .52, .62, .54, .43, .43, .38, .24, .07]


def rgb(s):
    return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], float)


def smooth(values):
    """Catmull-Rom through the stations, sampled finely."""
    out = []
    for x in FINE:
        i = min(max(np.searchsorted(X, x) - 1, 0), len(X) - 2)
        a, b = max(i - 1, 0), min(i + 2, len(X) - 1)
        h = X[i + 1] - X[i]
        t = (x - X[i]) / h
        m0 = (values[i + 1] - values[a]) / (X[i + 1] - X[a]) * h
        m1 = (values[b] - values[i]) / (X[b] - X[i]) * h
        out.append((2 * t**3 - 3 * t**2 + 1) * values[i] + (t**3 - 2 * t**2 + t) * m0
                   + (-2 * t**3 + 3 * t**2) * values[i + 1] + (t**3 - t**2) * m1)
    return np.array(out)


FINE = np.linspace(X[0], X[-1], 600)
top, bottom, width = smooth(TOP), smooth(BOTTOM), smooth(WIDTH)


def surface(x, a):
    hi, lo, w = (np.interp(x, FINE, v) for v in (top, bottom, width))
    return np.c_[x, (hi + lo) / 2 + (hi - lo) / 2 * np.sin(a), w * np.cos(a)]


def body(spacing=.062):
    """Rings of evenly spaced points along the loft, with normals."""
    length = np.r_[0, np.cumsum(np.hypot(np.diff(FINE), (np.diff(top) - np.diff(bottom)) / 2 + .0))]
    xs, angles = [], []
    for ring, s in enumerate(np.arange(spacing / 2, length[-1], spacing * .9)):
        x = np.interp(s, length, FINE)
        ry = (np.interp(x, FINE, top) - np.interp(x, FINE, bottom)) / 2
        n = max(int(2 * np.pi * np.sqrt((ry**2 + np.interp(x, FINE, width) ** 2) / 2) / spacing), 6)
        angles.extend((np.arange(n) + (ring % 2) / 2) * 2 * np.pi / n)
        xs.extend([x] * n)
    x, a, e = np.array(xs), np.array(angles), 1e-3
    p = surface(x, a)
    normal = np.cross(surface(x, a + e) - p, surface(x + e, a) - p)
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    normal *= np.sign((normal * np.c_[np.zeros_like(x), np.sin(a), np.cos(a)]).sum(1))[:, None]

    v = np.sin(a)  # 1 on top of the cross section, -1 underneath
    c = np.tile(rgb("cdbfa8"), (len(x), 1))                        # belly
    back = (x <= .68) & (v > .1)
    c[back] = rgb("a5673a")
    c[back & (np.sin(np.cos(a) * 19 + np.sin(x * 7)) > .45)] = rgb("54372a")
    head = x > .68
    c[head & (v > -.45)] = rgb("ece6d8")                           # cheek
    c[head & (v > .15) & (x < 1.12)] = rgb("9b4f2b")               # chestnut nape
    c[head & (v > .62)] = rgb("8b8782")                            # grey crown
    c[(x > 1.1) & (v > -.05) & (v < .42)] = rgb("352c28")          # eye mask
    c[(x > 1.18) & (v <= -.05)] = rgb("3b322e")                    # throat
    c[(x > .7) & (x <= 1.18) & (v < -.62)] = rgb("3b322e")         # bib
    return p, normal, c


def patch(n, center, radius, color):
    """Small sphere (eyes)."""
    k = np.arange(n) + .5
    y = 1 - 2 * k / n
    a = k * np.pi * (3 - 5**.5)
    u = np.c_[np.sqrt(1 - y * y) * np.cos(a), y, np.sqrt(1 - y * y) * np.sin(a)]
    return center + u * radius, u, np.tile(rgb(color), (n, 1))


parts = [body()]
for side in (-1, 1):
    p, n, c = patch(60, np.array([1.22, .69, side * .36]), .08, "15100d")
    c[(n[:, 0] > .2) & (n[:, 1] > .45)] = rgb("ffffff")            # glint
    parts.append((p, n, c))

# beak: a short cone
t, a = 1 - np.sqrt(rng.random(260)), rng.random(260) * 2 * np.pi
r = .15 * (1 - t)
p = np.c_[1.44 + .4 * t, .48 + r * np.sin(a) - .05 * t, r * np.cos(a)]
n = np.c_[np.full(260, .4), np.sin(a), np.cos(a)]
c = np.tile(rgb("e0a03c"), (260, 1))
c[np.sin(a) > .25] = rgb("77563a")
parts.append((p, n / np.linalg.norm(n, axis=1)[:, None], c))


def grid(nu, nv):
    """Jittered grid in [0, 1]^2: even coverage without looking mechanical."""
    u, v = np.meshgrid(np.arange(nu), np.arange(nv))
    return ((u + rng.random(u.shape) * .6 + .2) / nu).ravel(), ((v + rng.random(v.shape) * .6 + .2) / nv).ravel()


# tail: flat notched fan, kept last among the still parts (it is two-sided)
t, v = grid(26, 17)
v = v * 2 - 1
TAIL = len(t)
p = np.c_[-1.0 - t * (.98 + .2 * np.abs(v)), .1 + .2 * t, v * (.12 + .34 * t)]
c = np.tile(rgb("735544"), (TAIL, 1))
c[np.sin(v * 14) > .5] = rgb("4b3427")
parts.append((p, np.tile([0, 1., 0], (TAIL, 1)), c))
still = [np.concatenate(group) for group in zip(*parts)]

# wings, in (span s, chord u) coordinates; posed per frame
s, u = grid(48, 20)
NW = len(s)
chord = 1.08 * (1 - .6 * s**2) * (1 + .2 * s * np.abs(np.sin(s * 24)))
lead = .5 - .7 * s**2
wc = np.tile(rgb("95603c"), (NW, 1))                              # coverts
wc[u > .5] = rgb("7a5a46")                                        # flight feathers
wc[(u > .5) & (np.sin(s * 34) > .3)] = rgb("4a372e")
wc[(u > .3) & (u < .45) & (s < .7)] = rgb("f2ede0")               # wing bar
wc[s > .82] = rgb("533f33")


def wings(phase):
    out = []
    for side in (-1, 1):
        angle = .18 + .62 * np.sin(phase - 1.1 * s)   # the tip lags the root
        span = 1.9 * s
        p = np.c_[lead - u * chord, .22 + span * np.sin(angle), side * (.46 + span * np.cos(angle))]
        n = np.c_[np.zeros(NW), np.cos(angle), -side * np.sin(angle)]
        out.append((p, n, wc))
    return out


light = np.array([.3, .6, .74])
light /= np.linalg.norm(light)
# same geometry, darker colours on the light theme so the pale feathers stay visible on white
themes = {"sparrow.webp": (1.0, []), "sparrow-light.webp": (.74, [])}
for f in range(FRAMES):
    turn = 2 * np.pi * f / FRAMES + .35
    phase = 2 * np.pi * FLAPS * f / FRAMES
    p, n, c = (np.concatenate(group) for group in zip(still, *wings(phase)))
    p = p + [.12, -.12 - .07 * np.sin(phase), 0]      # body bobs against the beat
    ct, st, cv, sv = np.cos(turn), np.sin(turn), np.cos(TILT), np.sin(TILT)
    view = np.array([[1, 0, 0], [0, cv, -sv], [0, sv, cv]]) @ np.array([[ct, 0, st], [0, 1, 0], [-st, 0, ct]])
    p, n = p @ view.T, n @ view.T
    facing = n[:, 2] > -.15                           # hide the far side of closed surfaces
    facing[len(still[0]) - TAIL:] = True              # tail and wings are thin: two-sided
    n = n * np.where(n[:, 2] < 0, -1, 1)[:, None]
    shade = .6 + .55 * np.clip(n @ light, 0, 1)
    depth = np.clip((p[:, 2] + 2.2) / 4.4, 0, 1)      # 0 back, 1 front
    col = c * (shade * (.78 + .28 * depth))[:, None]
    xy = (np.c_[p[:, 0], -p[:, 1]] * SCALE + [W / 2, H / 2]) * SS
    rad = (1.35 + .9 * depth) * SS
    order = [i for i in np.argsort(p[:, 2]) if facing[i]]
    for gain, frames in themes.values():
        tone = np.clip(col * gain, 0, 255).astype(int)
        img = Image.new("RGBA", (W * SS, H * SS))
        draw = ImageDraw.Draw(img)
        for i in order:
            (px, py), r = xy[i], rad[i]
            draw.ellipse((px - r, py - r, px + r, py + r), fill=(*tone[i].tolist(), 255))
        frames.append(img.resize((W, H), Image.LANCZOS))

for path, (_, frames) in themes.items():
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=MS, loop=0,
                   quality=55, alpha_quality=15, method=6)
