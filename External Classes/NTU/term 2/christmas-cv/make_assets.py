"""
make_assets.py - draws the festive overlays as transparent PNGs (no internet images needed).

Run it with:   uv run make_assets.py
It writes into assets/:
    santa_hat.png   antlers.png   beard.png   red_nose.png

Every image is BGRA: 4 channels, Blue-Green-Red-Alpha. Alpha 0 = fully see-through,
alpha 255 = fully solid. Load them with cv2.imread(path, cv2.IMREAD_UNCHANGED),
otherwise OpenCV silently throws the alpha channel away!

How the drawing works (you don't need this for the projects, but it's neat):
  * we draw at 4x size and shrink at the end, which gives smooth anti-aliased edges;
  * fully transparent pixels get the colour of the nearest solid pixel ("alpha
    bleeding"), so resizing or rotating later never drags dark fringes into the edges.
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

ASSET_DIR = Path(__file__).resolve().parent / "assets"
SS = 4  # supersampling factor

# BGR colours
RED = (40, 30, 200)
WHITE = (250, 250, 250)
FUR_SHADE = (215, 220, 228)
BROWN = (30, 75, 125)
DARK_BROWN = (20, 50, 90)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _canvas(w, h):
    """A transparent supersampled BGRA canvas and a function mapping normalised (u, v) to pixels."""
    img = np.zeros((h * SS, w * SS, 4), np.uint8)

    def P(u, v):
        return (int(round(u * w * SS)), int(round(v * h * SS)))

    return img, P


def _col(bgr, a=255):
    return (int(bgr[0]), int(bgr[1]), int(bgr[2]), int(a))


def _chaikin(points, iterations=3, closed=True):
    """Smooth a polygon by corner cutting, which turns a few points into a nice curve."""
    pts = np.asarray(points, np.float32)
    for _ in range(iterations):
        nxt = np.roll(pts, -1, axis=0) if closed else pts[1:]
        cur = pts if closed else pts[:-1]
        q = 0.75 * cur + 0.25 * nxt
        r = 0.25 * cur + 0.75 * nxt
        new = np.empty((len(q) * 2, 2), np.float32)
        new[0::2], new[1::2] = q, r
        if not closed:  # keep the original end points so lines don't get shorter
            new = np.vstack([pts[:1], new, pts[-1:]])
        pts = new
    return pts.astype(np.int32)


def _finish(img, w, h):
    """Shrink the supersampled canvas to (w, h) with correct (premultiplied) alpha, then bleed colours."""
    f = img.astype(np.float32)
    a = f[:, :, 3:4] / 255.0
    premul = np.dstack([f[:, :, :3] * a, f[:, :, 3:4]])
    small = cv2.resize(premul, (w, h), interpolation=cv2.INTER_AREA)
    alpha = small[:, :, 3:4]
    bgr = np.where(alpha > 0, small[:, :, :3] * 255.0 / np.maximum(alpha, 1e-6), 0)
    out = np.dstack([np.clip(bgr, 0, 255), np.clip(alpha, 0, 255)]).astype(np.uint8)
    return _bleed(out)


def _bleed(img):
    """Give fully transparent pixels the colour of their nearest visible neighbour."""
    transparent = (img[:, :, 3] == 0).astype(np.uint8)
    if transparent.all() or not transparent.any():
        return img
    _, labels = cv2.distanceTransformWithLabels(transparent, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(transparent == 0)  # visible pixels, in the same order as the labels
    lut_y = np.zeros(labels.max() + 1, np.int32)
    lut_x = np.zeros(labels.max() + 1, np.int32)
    lut_y[1:] = ys[: labels.max()]
    lut_x[1:] = xs[: labels.max()]
    out = img.copy()
    m = transparent.astype(bool)
    out[m, :3] = img[lut_y[labels[m]], lut_x[labels[m]], :3]
    return out


def _fluffy_band(img, P, u0, u1, v0, v1, rng, puffs=26):
    """White fur: a rounded band made of overlapping circles with a little shading."""
    H, W = img.shape[:2]
    r = int((v1 - v0) * H / 2)
    c0, c1 = P(u0, (v0 + v1) / 2), P(u1, (v0 + v1) / 2)
    cv2.rectangle(img, (c0[0], c0[1] - r), (c1[0], c1[1] + r), _col(WHITE), -1)
    for i in range(puffs + 1):
        x = int(c0[0] + (c1[0] - c0[0]) * i / puffs)
        for dy in (-r * 0.55, r * 0.55):
            rr = int(r * rng.uniform(0.5, 0.7))
            cv2.circle(img, (x, int(c0[1] + dy)), rr, _col(WHITE), -1, cv2.LINE_AA)
    cv2.circle(img, c0, r, _col(WHITE), -1, cv2.LINE_AA)
    cv2.circle(img, c1, r, _col(WHITE), -1, cv2.LINE_AA)
    for _ in range(puffs * 2):  # soft grey dabs = fur texture
        x = int(rng.uniform(c0[0], c1[0]))
        y = int(c0[1] + rng.uniform(-0.6, 0.6) * r)
        cv2.circle(img, (x, y), int(r * 0.18), _col(FUR_SHADE), -1, cv2.LINE_AA)


def _pompom(img, center, radius, rng):
    cv2.circle(img, center, radius, _col(WHITE), -1, cv2.LINE_AA)
    for k in range(14):
        ang = 2 * np.pi * k / 14
        p = (int(center[0] + 0.8 * radius * np.cos(ang)), int(center[1] + 0.8 * radius * np.sin(ang)))
        cv2.circle(img, p, int(radius * 0.35), _col(WHITE), -1, cv2.LINE_AA)
    for _ in range(10):
        p = (int(center[0] + rng.uniform(-0.6, 0.6) * radius), int(center[1] + rng.uniform(-0.6, 0.6) * radius))
        cv2.circle(img, p, int(radius * 0.15), _col(FUR_SHADE), -1, cv2.LINE_AA)


# --------------------------------------------------------------------------- #
# The overlays
# --------------------------------------------------------------------------- #
def make_santa_hat(w=400, h=360, seed=1):
    """Floppy red Santa hat. The brim's centre sits at (0.5, 0.82) of the image."""
    rng = np.random.default_rng(seed)
    img, P = _canvas(w, h)
    # The red cone, leaning to the right with a droopy tip.
    outline = [(0.10, 0.84), (0.20, 0.50), (0.34, 0.22), (0.52, 0.07), (0.70, 0.07),
               (0.84, 0.17), (0.90, 0.30), (0.80, 0.26), (0.68, 0.24), (0.66, 0.40),
               (0.78, 0.62), (0.90, 0.84)]
    pts = _chaikin([P(u, v) for u, v in outline])
    mask = np.zeros(img.shape[:2], np.uint8)
    cv2.fillPoly(mask, [pts], 255, cv2.LINE_AA)
    # Shading: brighter on the left, darker on the right, for a bit of 3D.
    xs = np.linspace(0, 1, img.shape[1], dtype=np.float32)[None, :, None]
    red = np.array(RED, np.float32) * (1.15 - 0.45 * xs)
    m = mask > 0
    img[m, :3] = np.clip(np.broadcast_to(red, img.shape[:2] + (3,))[m], 0, 255).astype(np.uint8)
    img[m, 3] = mask[m]
    _fluffy_band(img, P, 0.09, 0.91, 0.73, 0.91, rng)
    _pompom(img, P(0.88, 0.31), int(0.085 * w * SS), rng)
    return _finish(img, w, h)


def make_antlers(w=440, h=260):
    """Reindeer antlers on a headband. The band's centre sits at (0.5, 0.88)."""
    img, P = _canvas(w, h)
    t = int(0.035 * w * SS)

    def branch(points, thick):
        sp = _chaikin([P(u, v) for u, v in points], iterations=3, closed=False)
        cv2.polylines(img, [sp], False, _col(BROWN), thick, cv2.LINE_AA)
        cv2.circle(img, tuple(int(v) for v in sp[-1]), thick // 2, _col(BROWN), -1, cv2.LINE_AA)

    for side in (-1, 1):
        def S(u, v, side=side):
            return (0.5 + side * u, v)
        branch([S(0.20, 0.93), S(0.24, 0.70), S(0.27, 0.52), S(0.32, 0.30), S(0.38, 0.06)], t)
        branch([S(0.20, 0.97), S(0.20, 0.90)], t)
        branch([S(0.275, 0.48), S(0.40, 0.42), S(0.47, 0.25)], int(t * 0.8))
        branch([S(0.315, 0.30), S(0.23, 0.15), S(0.21, 0.04)], int(t * 0.75))
        branch([S(0.235, 0.70), S(0.15, 0.55), S(0.12, 0.38)], int(t * 0.7))
    # headband (a shallow arc) with a little holly
    cv2.ellipse(img, P(0.5, 1.45), (int(0.36 * w * SS), int(0.58 * h * SS)), 0, 195, 345, _col(DARK_BROWN), int(t * 0.9), cv2.LINE_AA)
    for dx in (-0.035, 0.035):
        cv2.ellipse(img, P(0.5 + dx, 0.86), (int(0.035 * w * SS), int(0.022 * w * SS)), 30 if dx < 0 else -30, 0, 360, _col((40, 120, 30)), -1, cv2.LINE_AA)
    for dx in (-0.012, 0.012, 0.0):
        cv2.circle(img, P(0.5 + dx, 0.84 - (0.02 if dx == 0 else 0)), int(0.013 * w * SS), _col((30, 30, 210)), -1, cv2.LINE_AA)
    return _finish(img, w, h)


def make_beard(w=360, h=360, seed=3):
    """Fluffy white Santa beard + moustache. The top of the moustache sits at (0.5, 0.08)."""
    rng = np.random.default_rng(seed)
    img, P = _canvas(w, h)
    W, H = w * SS, h * SS
    # main beard: lots of overlapping fluffy circles inside a "U" shape
    cv2.ellipse(img, P(0.5, 0.30), (int(0.44 * W), int(0.62 * H)), 0, 0, 180, _col(WHITE), -1, cv2.LINE_AA)
    cv2.rectangle(img, P(0.06, 0.18), P(0.94, 0.31), _col(WHITE), -1)
    for _ in range(140):
        ang = rng.uniform(0, np.pi)
        rad = rng.uniform(0.75, 1.0)
        p = P(0.5 + 0.42 * rad * np.cos(ang), 0.30 + 0.60 * rad * np.sin(ang))
        cv2.circle(img, p, int(rng.uniform(0.04, 0.07) * W), _col(WHITE), -1, cv2.LINE_AA)
    for _ in range(90):  # curly texture
        p = P(rng.uniform(0.15, 0.85), rng.uniform(0.30, 0.85))
        cv2.ellipse(img, p, (int(0.03 * W), int(0.02 * W)), rng.uniform(0, 180), 0, 250, _col(FUR_SHADE), max(2, SS), cv2.LINE_AA)
    # mouth hole: make it transparent so the real mouth shows through
    cv2.ellipse(img, P(0.5, 0.27), (int(0.13 * W), int(0.075 * H)), 0, 0, 360, (0, 0, 0, 0), -1, cv2.LINE_AA)
    # moustache: two curly lobes on top
    for side in (-1, 1):
        cv2.ellipse(img, P(0.5 + side * 0.17, 0.16), (int(0.2 * W), int(0.08 * H)), side * 12, 0, 360, _col(WHITE), -1, cv2.LINE_AA)
        cv2.circle(img, P(0.5 + side * 0.35, 0.19), int(0.055 * W), _col(WHITE), -1, cv2.LINE_AA)
        cv2.ellipse(img, P(0.5 + side * 0.17, 0.16), (int(0.2 * W), int(0.08 * H)), side * 12, 0, 180, _col(FUR_SHADE), 2 * SS, cv2.LINE_AA)
    return _finish(img, w, h)


def make_red_nose(w=120, h=120):
    """Rudolph's shiny nose with a soft glow. Centre at (0.5, 0.5)."""
    img, P = _canvas(w, h)
    W = w * SS
    glow = np.zeros(img.shape[:2], np.float32)
    cv2.circle(glow, P(0.5, 0.5), int(0.30 * W), 1.0, -1, cv2.LINE_AA)
    glow = cv2.GaussianBlur(glow, (0, 0), 0.08 * W)
    img[:, :, :3] = (40, 40, 255)
    img[:, :, 3] = np.clip(glow * 160, 0, 255).astype(np.uint8)
    cv2.circle(img, P(0.5, 0.5), int(0.30 * W), _col((30, 20, 210)), -1, cv2.LINE_AA)
    cv2.circle(img, P(0.53, 0.53), int(0.24 * W), _col((40, 40, 235)), -1, cv2.LINE_AA)
    cv2.ellipse(img, P(0.40, 0.38), (int(0.08 * W), int(0.05 * W)), -35, 0, 360, _col((230, 230, 255)), -1, cv2.LINE_AA)
    return _finish(img, w, h)


ASSETS = {
    "santa_hat.png": make_santa_hat,
    "antlers.png": make_antlers,
    "beard.png": make_beard,
    "red_nose.png": make_red_nose,
}


def load_asset(name: str) -> np.ndarray:
    """Load assets/<name> as BGRA. If it is missing, draw and save it first."""
    path = ASSET_DIR / name
    img = cv2.imread(str(path), cv2.IMREAD_UNCHANGED) if path.exists() else None
    if img is None or img.ndim != 3 or img.shape[2] != 4:
        img = ASSETS[name]()
        ASSET_DIR.mkdir(exist_ok=True)
        cv2.imwrite(str(path), img)
    return img


def main():
    ASSET_DIR.mkdir(exist_ok=True)
    for name, fn in ASSETS.items():
        img = fn()
        cv2.imwrite(str(ASSET_DIR / name), img)
        print(f"wrote assets/{name}  {img.shape[1]}x{img.shape[0]}  (BGRA)")


if __name__ == "__main__":
    main()
