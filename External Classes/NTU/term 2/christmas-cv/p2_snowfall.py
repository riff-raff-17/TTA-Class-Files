"""
PROJECT 2 - Webcam Snowfall That Piles Up  (starter code)

Run:
    uv run p2_snowfall.py                     # webcam 0
    uv run p2_snowfall.py --source synthetic  # test scene, no webcam needed
    uv run p2_snowfall.py --flakes 2500       # more snow!

Keys:  m = show the mask,  b = re-learn the background,  s = shake (stretch goal),  q or ESC = quit

This file already runs (no snow yet!). Work through the TODOs in order; each one
matches a milestone in PROJECT2_SNOWFALL.md.

The big rule for this project: NO Python loop over flakes. Every flake property
is a NumPy array with one entry per flake, and you update them all at once:
    self.y += self.speed          # moves every flake in one line
    gone = self.y > self.h        # boolean array: True for flakes below the picture
"""

from __future__ import annotations

import argparse

import cv2
import numpy as np

import camera

WINDOW = "Let it snow!"


# =========================================================================== #
# Drawing snow (done for you - but have a look, it uses no loop over flakes!)
# =========================================================================== #
def render_flakes(shape, x, y, radius, brightness=None):
    """
    Draw round flakes into a single-channel uint8 image of `shape` (h, w).
    x, y, radius are arrays (one entry per flake). We light up one pixel per flake,
    then "grow" each pixel into a disc with cv2.dilate, once per flake size.
    """
    h, w = shape[:2]
    layer = np.zeros((h, w), np.uint8)
    xi = x.astype(np.int32)
    yi = y.astype(np.int32)
    visible = (xi >= 0) & (xi < w) & (yi >= 0) & (yi < h)
    if brightness is None:
        brightness = np.full(len(x), 255, np.uint8)
    for r in np.unique(radius[visible]):
        sel = visible & (radius == r)
        dots = np.zeros((h, w), np.uint8)
        dots[yi[sel], xi[sel]] = brightness[sel]
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(r) + 1, 2 * int(r) + 1))
        np.maximum(layer, cv2.dilate(dots, kernel), out=layer)
    return layer


def composite_snow(frame, layer):
    """Blend a snow layer (0..255) onto the frame as soft white snow."""
    alpha = cv2.GaussianBlur(layer, (3, 3), 0).astype(np.float32)[:, :, None] / 255.0
    snow_colour = np.array((255, 250, 245), np.float32)
    return (frame.astype(np.float32) * (1 - alpha) + snow_colour * alpha).astype(np.uint8)


# =========================================================================== #
# Milestone 2 - what is "solid"?
# =========================================================================== #
class SolidFinder:
    """Finds the pixels snow can land on, using background subtraction."""

    def __init__(self):
        self.reset()

    def reset(self):
        # TODO (M2): create the background subtractor:
        #   self.bg = cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=32, detectShadows=True)
        self.bg = None
        self.frames_seen = 0

    def find(self, frame):
        """Return a boolean mask (h, w): True where snow can land."""
        h, w = frame.shape[:2]
        # TODO (M2):
        #  1. fg = self.bg.apply(frame, learningRate=rate)
        #       use rate = -1 (automatic) for the first ~60 frames so it learns the empty room,
        #       then a tiny rate like 0.0005 so you don't fade into the background when you stand still
        #  2. fg is uint8: 255 = foreground, 127 = SHADOW, 0 = background. Keep only fg > 200.
        #  3. Clean it up: cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel) removes speckles,
        #     cv2.MORPH_CLOSE with a bigger kernel fills holes. Look at the result with the m key!
        #  4. Return a boolean array.
        return np.zeros((h, w), bool)


# =========================================================================== #
# Milestones 1, 3, 4 - the snow
# =========================================================================== #
class Snowfall:
    """All flakes as parallel NumPy arrays. Index i in every array = flake number i."""

    def __init__(self, width, height, n=1500, seed=0):
        self.w, self.h, self.n = width, height, n
        self.rng = np.random.default_rng(seed)

        # TODO (M1): replace these empty arrays with n random flakes:
        #   x      : uniform between 0 and width               self.rng.uniform(0, width, n)
        #   y      : uniform between -height and height (so they don't all start at the top together)
        #   speed  : pixels per frame, e.g. between 1 and 5
        #   radius : whole numbers 1..4  (self.rng.integers(1, 5, n))
        # Bonus: make big flakes fall faster - they look closer!
        self.x = np.zeros(0, np.float32)
        self.y = np.zeros(0, np.float32)
        self.speed = np.zeros(0, np.float32)
        self.radius = np.zeros(0, np.int32)

        # TODO (M3): a boolean array: True for flakes that have landed on something
        self.stuck = np.zeros(0, bool)

    def respawn(self, idx):
        """Send the flakes selected by idx (a boolean array) back to just above the top."""
        # TODO (M1): k = np.count_nonzero(idx), then give those flakes a new random x
        # and a y between about -40 and -5. Use boolean indexing:  self.x[idx] = ...
        # (M3: also make sure respawned flakes are no longer stuck.)
        pass

    def solid_at(self, solid, x, y):
        """Look up solid[y, x] for whole arrays of positions. Off-screen counts as not solid."""
        # TODO (M3):
        #  - convert x and y to int arrays (.astype(np.int32))
        #  - remember: images are indexed [row, column] = [y, x]
        #  - flakes can be above the top or past the edges: an index of -5 wouldn't crash,
        #    it would silently read from the other side of the image!  So:
        #      inside = (xi >= 0) & (xi < self.w) & (yi >= 0) & (yi < self.h)
        #      hit = solid[np.clip(yi, 0, self.h - 1), np.clip(xi, 0, self.w - 1)]
        #      return hit & inside
        return np.zeros(len(x), bool)

    def update(self, solid):
        """Advance one frame. `solid` is a boolean (h, w) mask of things snow lands on."""
        # TODO (M4): resting snow should count as solid too, so new flakes land on it
        # and piles grow:  solid = solid | self.snow_mask()

        # TODO (M1): move every flake down by its speed, all at once.
        # TODO (M3): ...but only the flakes that are NOT stuck:   falling = ~self.stuck

        # TODO (M3): landing. For the falling flakes, check the pixel just under the
        # flake's bottom edge at its NEW position:  self.solid_at(solid, x, new_y + radius)
        # If it's solid, the flake becomes stuck and stays where it was.
        # Tip: flakes that START inside something (behind your head) should keep falling.

        # TODO (M4): falling off. A stuck flake needs something solid just below it:
        #   supported = self.solid_at(solid, self.x, self.y + self.radius + 1)
        # If it's not supported any more (you moved!), it isn't stuck any more.

        # TODO (M1): flakes whose y is below the bottom of the picture -> self.respawn(...)
        pass

    def snow_mask(self):
        """Boolean mask of the resting flakes (used in M4)."""
        s = self.stuck
        return render_flakes((self.h, self.w), self.x[s], self.y[s], self.radius[s]) > 0

    def shake(self):
        """Stretch goal: throw all resting snow off."""
        # TODO (stretch): un-stick everything. Hint: they'll land again straight away
        # unless you stop them landing for a few frames...
        pass

    def draw(self, frame):
        layer = render_flakes(frame.shape, self.x, self.y, self.radius)
        return composite_snow(frame, layer)


# =========================================================================== #
# Main loop (already works)
# =========================================================================== #
def main(argv=None):
    parser = argparse.ArgumentParser(description="Webcam snowfall that piles up")
    camera.add_source_argument(parser)
    parser.add_argument("--flakes", type=int, default=1500)
    args = parser.parse_args(argv)

    source = camera.open_source(args.source)
    frame = source.read()
    if frame is None:
        raise SystemExit("No frame from the camera.")
    h, w = frame.shape[:2]
    snow = Snowfall(w, h, n=args.flakes)
    solids = SolidFinder()
    fps = camera.FpsCounter()
    show_mask = False

    cv2.namedWindow(WINDOW, cv2.WINDOW_AUTOSIZE)
    while True:
        frame = source.read()
        if frame is None:
            print("No frame from the camera - stopping.")
            break

        # Find solids on the camera frame BEFORE drawing snow on it (why? see the brief!)
        solid = solids.find(frame)
        snow.update(solid)
        out = snow.draw(frame)

        if show_mask:  # picture-in-picture of the mask, top-right corner
            small = cv2.resize(solid.astype(np.uint8) * 255, (w // 3, h // 3), interpolation=cv2.INTER_NEAREST)
            out[8 : 8 + h // 3, w - w // 3 - 8 : w - 8] = cv2.cvtColor(small, cv2.COLOR_GRAY2BGR)

        n_stuck = int(snow.stuck.sum())
        camera.put_text(out, f"{fps.tick():4.1f} fps   flakes: {len(snow.x)}   resting: {n_stuck}", (10, 22), 0.5)
        camera.put_text(out, "m mask   b background   s shake   q quit", (10, h - 12), 0.45)
        cv2.imshow(WINDOW, out)

        key = cv2.waitKey(1) & 0xFF  # also lets OpenCV draw the window: never remove it!
        if key in (ord("q"), 27) or camera.window_closed(WINDOW):
            break
        elif key == ord("m"):
            show_mask = not show_mask
        elif key == ord("b"):
            solids.reset()
        elif key == ord("s"):
            snow.shake()

    source.release()
    cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
