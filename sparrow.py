# Renders sparrow.webp: a flying house sparrow as a rotating point cloud.
# Pre-rendered so the browser only decodes frames (no SMIL/CSS work per point).
# Needs numpy and Pillow.
import numpy as np
from PIL import Image, ImageDraw

W, H, SS = 560, 368, 3               # output size, supersampling
FRAMES, MS, FLAPS = 72, 80, 6        # one turn in ~5.8 s, 6 wing beats per turn
TILT, SCALE = 0.32, 106
rng = np.random.default_rng(1)


def rgb(s):
    return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], float)


def paint(n, color):
    return np.tile(rgb(color), (n, 1))


def ellipsoid(n, center, radii):
    """Evenly spread surface points (Fibonacci sphere) and their normals."""
    k = np.arange(n) + .5
    y = 1 - 2 * k / n
    a = k * np.pi * (3 - 5 ** .5)
    u = np.c_[np.sqrt(1 - y * y) * np.cos(a), y, np.sqrt(1 - y * y) * np.sin(a)]
    normal = u / radii
    return center + u * radii, normal / np.linalg.norm(normal, axis=1)[:, None]


def inside(p, center, radii):
    return (((p - center) / radii) ** 2).sum(1) < .97


BODY = np.array([0, 0, 0.]), np.array([1.12, .74, .66])
HEAD = np.array([.9, .42, 0]), np.array([.54, .48, .46])

# body
p, n = ellipsoid(1500, *BODY)
keep = ~inside(p, *HEAD)
p, n = p[keep], n[keep]
x, y, z = p.T
taper = 1 - .6 * np.clip(-x / BODY[1][0], 0, 1) ** 2   # teardrop toward the tail
p = np.c_[x, y * taper + .12 * (1 - taper), z * taper]
x, y, z = p.T
c = paint(len(p), "c4b8a4")                          # belly
c[y > .12] = rgb("a06a3e")                           # back
c[(y > .25) & (np.sin(z * 17) > .35)] = rgb("5a3b28")  # back streaks
c[(x > .55) & (y < .28) & (y > -.35)] = rgb("4a403b")  # bib
parts = [(p, n, c)]

# head
p, n = ellipsoid(720, *HEAD)
keep = ~inside(p, *BODY)
p, n = p[keep], n[keep]
x, y, z = (p - HEAD[0]).T
c = paint(len(p), "e8e2d4")                          # cheek
c[(y > .05) & (x < .2)] = rgb("96502c")              # chestnut nape
c[y > .25] = rgb("8f8a85")                           # grey crown
c[(x > .2) & (y < .14) & (y > -.04)] = rgb("332b28")  # eye mask
c[(x > .12) & (y < -.2)] = rgb("3d3430")             # throat
parts.append((p, n, c))

# eyes, with a glint
for side in (-1, 1):
    p, n = ellipsoid(55, np.array([1.2, .53, side * .39]), np.array([.085, .085, .06]))
    c = paint(len(p), "17120f")
    c[(n[:, 0] > .3) & (n[:, 1] > .5)] = rgb("ffffff")
    parts.append((p, n, c))

# beak: a short cone
t, a = 1 - np.sqrt(rng.random(230)), rng.random(230) * 2 * np.pi
r = .17 * (1 - t)
p = np.c_[1.36 + .42 * t, .39 + r * np.sin(a) - .05 * t, r * np.cos(a)]
n = np.c_[np.full(230, .4), np.sin(a), np.cos(a)]
c = paint(230, "d99a3d")
c[np.sin(a) > .2] = rgb("6e5138")
parts.append((p, n / np.linalg.norm(n, axis=1)[:, None], c))

# tail: flat fan with a notch
t, v = rng.random(480), rng.random(480) * 2 - 1
p = np.c_[-.9 - t * (1.05 + .18 * np.abs(v)), .1 + .22 * t, v * (.2 + .28 * t)]
c = paint(480, "6b503e")
c[np.sin(v * 14) > .5] = rgb("453225")
parts.append((p, np.tile([0, 1., 0], (480, 1)), c))

still = [np.concatenate(a) for a in zip(*parts)]

# wings, in (span s, chord u) coordinates; posed per frame
NW = 850
s, u = rng.random(NW), rng.random(NW)
chord = 1.08 * (1 - .6 * s ** 2) * (1 + .22 * s * np.abs(np.sin(s * 24)))
lead = .55 - .7 * s ** 2
wc = paint(NW, "8a5a38")                              # coverts
wc[u > .5] = rgb("725542")                           # flight feathers
wc[(u > .5) & (np.sin(s * 34) > .3)] = rgb("43322a")
wc[(u > .3) & (u < .44) & (s < .7)] = rgb("f0eadc")  # wing bar
wc[s > .82] = rgb("4a382d")


def wings(phase):
    out = []
    for side in (-1, 1):
        angle = .18 + .62 * np.sin(phase - 1.1 * s)   # the tip lags the root
        span = 1.95 * s
        p = np.c_[lead - u * chord, .2 + span * np.sin(angle), side * (.52 + span * np.cos(angle))]
        n = np.c_[np.zeros(NW), np.cos(angle), -side * np.sin(angle)]
        out.append((p, n, wc))
    return out


light = np.array([.3, .6, .74])
light /= np.linalg.norm(light)
frames = []
for f in range(FRAMES):
    turn = 2 * np.pi * f / FRAMES + .7
    phase = 2 * np.pi * FLAPS * f / FRAMES
    p, n, c = (np.concatenate(a) for a in zip(still, *wings(phase)))
    p = p + [.1, -.1 - .07 * np.sin(phase), 0]        # body bobs against the beat
    ct, st, cv, sv = np.cos(turn), np.sin(turn), np.cos(TILT), np.sin(TILT)
    view = np.array([[1, 0, 0], [0, cv, -sv], [0, sv, cv]]) @ np.array([[ct, 0, st], [0, 1, 0], [-st, 0, ct]])
    p, n = p @ view.T, n @ view.T
    facing = n[:, 2] > -.2                            # hide the far side of the body
    facing[len(still[0]) - 480:] = True               # tail and wings are thin: two-sided
    n = n * np.where(n[:, 2] < 0, -1, 1)[:, None]
    shade = .55 + .6 * np.clip(n @ light, 0, 1)
    depth = np.clip((p[:, 2] + 2.2) / 4.4, 0, 1)      # 0 back, 1 front
    col = np.clip(c * (shade * (.75 + .3 * depth))[:, None], 0, 255).astype(int)
    xy = (np.c_[p[:, 0], -p[:, 1]] * SCALE + [W / 2, H / 2]) * SS
    rad = (1.3 + .9 * depth) * SS
    img = Image.new("RGBA", (W * SS, H * SS))
    draw = ImageDraw.Draw(img)
    for i in np.argsort(p[:, 2]):
        if not facing[i]:
            continue
        (px, py), r = xy[i], rad[i]
        draw.ellipse((px - r, py - r, px + r, py + r), fill=(*col[i].tolist(), 255))
    # opaque GitHub-dark panel: less than half the size of a transparent animation
    panel = Image.new("RGBA", img.size, "#0d1117")
    frames.append(Image.alpha_composite(panel, img).resize((W, H), Image.LANCZOS).convert("RGB"))

frames[0].save("sparrow.webp", save_all=True, append_images=frames[1:], duration=MS, loop=0,
               quality=55, method=6)
