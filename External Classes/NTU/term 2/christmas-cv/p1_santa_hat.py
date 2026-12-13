"""
PROJECT 1 - Santa Hat Photo Booth  (starter code)

Run:
    uv run p1_santa_hat.py                     # webcam 0
    uv run p1_santa_hat.py --source 1          # try this if 0 is the wrong camera
    uv run p1_santa_hat.py --source synthetic  # test scene, no webcam needed
    uv run p1_santa_hat.py --check             # test your overlay_rgba() (Milestone 3)

Keys:  SPACE or c = save a Christmas card,  d = debug boxes,  q or ESC = quit

This file already runs: you'll see yourself, mirrored. Work through the TODOs
in order; each one matches a milestone in PROJECT1_SANTA_HAT.md.
"""

from __future__ import annotations

import argparse
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

import camera
from make_assets import load_asset

WINDOW = "Santa Hat Photo Booth"

# Where the hat goes on a face (see the picture in PROJECT1_SANTA_HAT.md):
#   width_scale  hat width = width_scale * face width
#   img_anchor   the centre of the hat's white brim, as fractions of the hat image (x, y)
#   face_anchor  where that point should land on the face box, as fractions of the box (x, y)
ACCESSORIES = {
    "santa_hat": {"file": "santa_hat.png", "width_scale": 1.35, "img_anchor": (0.5, 0.82), "face_anchor": (0.5, 0.05)},
}


# =========================================================================== #
# Milestone 1 - find faces
# =========================================================================== #
def load_face_detector():
    """Load OpenCV's built-in Haar cascade for frontal faces."""
    path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    detector = cv2.CascadeClassifier(str(path))
    if detector.empty():
        raise SystemExit(
            f"Could not load {path}."
        )
    return detector


def detect_faces(detector, gray):
    """Return a list of face boxes (x, y, w, h) found in a grayscale image."""
    gray = cv2.equalizeHist(gray)  # evens out lighting: helps a lot in dim rooms
    faces = detector.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=6, 
        minSize=(70, 70),
    )
    return [tuple(int(v) for v in f) for f in faces]


# =========================================================================== #
# Milestone 2 - size and place the hat
# =========================================================================== #
def place_accessory(face, accessory, spec):
    """
    Scale `accessory` (a BGRA image) for this face and work out where to draw it.
    Returns (resized_accessory, x, y), where (x, y) is the top-left corner in the frame.
    """
    fx, fy, fw, fh = face
    h, w = accessory.shape[:2]
    new_w = max(1, round(fw * spec["width_scale"]))
    new_h = max(1, round(h * new_w / w))  # keep the aspect ratio
    resized = cv2.resize(accessory, (new_w, new_h), 
                         interpolation=cv2.INTER_AREA if new_w < w else cv2.INTER_LINEAR)
    ax, ay = spec["img_anchor"][0] * new_w, spec["img_anchor"][1] * new_h
    px, py = fx + spec["face_anchor"][0] * fw, fy + spec["face_anchor"][1] * fh
    return resized, round(px - ax), round(py - ay)


# =========================================================================== #
# Milestone 3 - alpha blending with clipping  (the main event!)
# =========================================================================== #
def overlay_rgba(frame, overlay, x, y):
    """
    Alpha-blend a BGRA `overlay` onto the BGR `frame` with the overlay's top-left
    corner at (x, y). Must work when the overlay hangs off ANY edge of the frame,
    or is completely off-screen. Change `frame` in place and return it.
    """
    H, W = frame.shape[:2]
    h, w = overlay.shape[:2]

    # 1. The part of the frame that the overlay covers, clipped to the frame.
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, W), min(y + h, H)
    if x0 >= x1 or y0 >= y1:
        return frame  # nothing visible

    # 2. The matching part of the overlay. Shift by (x, y) to go from frame to overlay coordinates
    #    e.g. if x = -30 the first 30 columns of the overlay are off-screen
    ov = overlay[y0 - y : y1 - y, x0 - x : x1 - x]
    roi = frame[y0:y1, x0:x1]  # a *view* into frame: writing to roi writes to frame

    # 3. Blend: out = alpha * overlay + (1 - alpha) * background.
    alpha = ov[:, :, 3:4].astype(np.float32) / 255.0
    blended = alpha * ov[:, :, :3].astype(np.float32) + (1.0 - alpha) * roi.astype(np.float32)
    roi[:] = (blended + 0.5).astype(np.uint8)
    return frame


# =========================================================================== #
# Milestone 4 - the Christmas card
# =========================================================================== #
def make_christmas_card(photo, message="Merry Christmas!"):
    """Return a new image: the photo with a festive border and a greeting."""
    # TODO (M4):
    #  - add a border with cv2.copyMakeBorder(photo, top, bottom, left, right,
    #    cv2.BORDER_CONSTANT, value=(B, G, R)) - make the bottom one tall for text
    #  - write your message with cv2.putText (try cv2.FONT_HERSHEY_SCRIPT_COMPLEX)
    #  - centre it using cv2.getTextSize(...)
    #  - extra sparkle: today's date, a second inner border, little snowflakes...
    return photo.copy()


def save_card(card, folder="cards"):
    """Save the card as cards/card_<date>_<time>.png and return the path. (Done for you.)"""
    Path(folder).mkdir(exist_ok=True)  # cv2.imwrite fails *silently* if the folder is missing!
    path = Path(folder) / f"card_{datetime.now():%Y%m%d_%H%M%S}.png"
    if not cv2.imwrite(str(path), card):
        raise RuntimeError(f"Could not write {path}")
    return path


# =========================================================================== #
# Self-test for Milestone 3 (done for you)
# =========================================================================== #
def check_overlay():
    """Compares overlay_rgba() with a slow-but-obvious pixel-by-pixel version, including off-screen cases."""
    frame = np.full((50, 60, 3), 100, np.uint8)
    ov = np.zeros((20, 30, 4), np.uint8)
    ov[:, :, 2] = 200          # red
    ov[:, :, 3] = 255          # solid...
    ov[:, :15, 3] = 128        # ...except the left half is about 50 % see-through
    cases = [(10, 10), (-10, 5), (45, 40), (-29, -19), (59, 49), (-30, 0), (60, 0), (0, -20), (0, 50)]
    names = ["inside", "off left", "off bottom-right", "off top-left corner", "one pixel visible",
             "fully off left", "fully off right", "fully off top", "fully off bottom"]
    all_ok = True
    for (x, y), name in zip(cases, names):
        f = frame.copy()
        try:
            out = overlay_rgba(f, ov, x, y)
        except Exception as err:  # noqa: BLE001 - we want to report any crash
            print(f"  CRASH  {name:22s} x={x:4d} y={y:4d}  ->  {type(err).__name__}: {err}")
            all_ok = False
            continue
        exp = frame.copy().astype(np.float32)
        for oy in range(20):
            for ox in range(30):
                fx_, fy_ = x + ox, y + oy
                if 0 <= fx_ < 60 and 0 <= fy_ < 50:
                    a = ov[oy, ox, 3] / 255.0
                    exp[fy_, fx_] = a * ov[oy, ox, :3] + (1 - a) * exp[fy_, fx_]
        wrong = np.abs(f.astype(int) - np.round(exp).astype(int)).max() > 1
        if out is None:
            print(f"  WRONG  {name:22s} x={x:4d} y={y:4d}  ->  returned None (return the frame!)")
            all_ok = False
        elif wrong:
            print(f"  WRONG  {name:22s} x={x:4d} y={y:4d}  ->  pixels don't match the expected blend")
            all_ok = False
        else:
            print(f"  ok     {name:22s} x={x:4d} y={y:4d}")
    print("All good - ho ho ho!" if all_ok else "Not there yet - keep going!")
    return all_ok


# =========================================================================== #
# Main loop (already works - read it, then fill in the TODOs above)
# =========================================================================== #
def main(argv=None):
    parser = argparse.ArgumentParser(description="Santa Hat Photo Booth")
    camera.add_source_argument(parser)
    parser.add_argument("--check", action="store_true", help="test overlay_rgba() and exit")
    args = parser.parse_args(argv)
    if args.check:
        return 0 if check_overlay() else 1

    source = camera.open_source(args.source)
    hat = load_asset(ACCESSORIES["santa_hat"]["file"])  # BGRA image, shape (h, w, 4)
    # The synthetic test scene knows where its faces are, so only real video needs the detector.
    detector = load_face_detector() if source.truth is None else None
    fps = camera.FpsCounter()
    show_debug = True
    message, message_until = "", 0.0

    cv2.namedWindow(WINDOW, cv2.WINDOW_AUTOSIZE)
    while True:
        frame = source.read()
        if frame is None:
            print("No frame from the camera - stopping.")
            break

        # --- Milestone 1: find faces ---
        if source.truth is not None:
            # The synthetic test scene tells us where its cartoon faces are.
            faces = [f["box"] for f in source.truth]
        else:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = detect_faces(detector, gray)

        # --- Milestones 2 + 3: put a hat on every face ---
        decorated = frame.copy()  # this clean picture is what goes on the card
        for face in faces:
            hat_img, x, y = place_accessory(face, hat, ACCESSORIES["santa_hat"])
            overlay_rgba(decorated, hat_img, x, y)

        # --- things only shown on screen (not on the card) ---
        display = decorated.copy()
        if show_debug:
            # TODO (M1): draw a green rectangle around every face on `display`
            #            with cv2.rectangle(display, (x, y), (x + w, y + h), (0, 255, 0), 2)
            pass
        camera.put_text(display, f"{fps.tick():4.1f} fps   faces: {len(faces)}", (10, 22), 0.5)
        camera.put_text(display, "SPACE card   d debug   q quit", (10, display.shape[0] - 12), 0.45)
        if time.time() < message_until:
            camera.put_text(display, message, (10, 50), 0.7, (120, 255, 120), 2)
        cv2.imshow(WINDOW, display)

        # --- keys ---
        key = cv2.waitKey(1) & 0xFF  # also lets OpenCV draw the window: never remove it!
        if key in (ord("q"), 27) or camera.window_closed(WINDOW):
            break
        if key in (ord(" "), ord("c")):
            # --- Milestone 4: Christmas card ---
            card = make_christmas_card(decorated)
            path = save_card(card)
            cv2.imshow("Your Christmas card", card)
            message, message_until = f"Saved {path}", time.time() + 2.5
            print(f"Saved {path}")
        elif key == ord("d"):
            show_debug = not show_debug

    source.release()
    cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
