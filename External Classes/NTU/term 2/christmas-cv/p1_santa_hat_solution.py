"""
PROJECT 1 - Santa Hat Photo Booth  (reference solution)

Run:
    uv run p1_santa_hat_solution.py                    # webcam 0
    uv run p1_santa_hat_solution.py --source 1         # another webcam
    uv run p1_santa_hat_solution.py --source synthetic # no webcam needed
    uv run p1_santa_hat_solution.py --check            # test overlay_rgba() and exit

Keys:
    SPACE / c   save a Christmas card into cards/
    1 2 3 4     toggle hat / antlers / beard / red nose
    r           toggle tilting accessories with your head (eye angle)
    s           toggle smoothing (less jitter)
    d           toggle debug boxes
    q / ESC     quit
"""

from __future__ import annotations

import argparse
import math
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

import camera
from make_assets import load_asset

WINDOW = "Santa Hat Photo Booth"

# --------------------------------------------------------------------------- #
# Accessories: where each one goes on a face.
#
#   width_scale  accessory width = width_scale * face width
#   img_anchor   a point on the accessory image, as fractions of its width/height
#   face_anchor  the point on the face box where img_anchor should land,
#                as fractions of the face box (0,0 = top-left, 1,1 = bottom-right)
#
#        face box                         santa_hat.png
#     (0,0)+-----------+                +-----------------+
#          |     x <---|-- face_anchor  |       /\    o   |
#          |   o   o   |   (0.5, 0.05)  |      /  \_/     |
#          |     ^     |                | ~~~~~x~~~~~~~~~ |<- img_anchor (0.5, 0.82)
#          |   \___/   |                +-----------------+
#          +-----------+(1,1)
# --------------------------------------------------------------------------- #
ACCESSORIES = {
    "santa_hat": {"file": "santa_hat.png", "width_scale": 1.35, "img_anchor": (0.5, 0.82), "face_anchor": (0.5, 0.05), "key": "1", "on": True},
    "antlers":   {"file": "antlers.png",   "width_scale": 1.80, "img_anchor": (0.5, 0.92), "face_anchor": (0.5, -0.02), "key": "2", "on": False},
    "beard":     {"file": "beard.png",     "width_scale": 1.10, "img_anchor": (0.5, 0.10), "face_anchor": (0.5, 0.66), "key": "3", "on": False},
    "red_nose":  {"file": "red_nose.png",  "width_scale": 0.30, "img_anchor": (0.5, 0.5),  "face_anchor": (0.5, 0.60), "key": "4", "on": False},
}
# Draw order: things lower in the list are drawn on top.
DRAW_ORDER = ["beard", "red_nose", "antlers", "santa_hat"]


# =========================================================================== #
# Milestone 1 - find faces
# =========================================================================== #
def load_face_detector():
    """Load OpenCV's built-in Haar cascade for frontal faces."""
    path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    detector = cv2.CascadeClassifier(str(path))
    if detector.empty():
        raise SystemExit(
            f"Could not load {path}.\n"
            "The Haar cascade files ship with opencv-python 4.x. Run `uv sync` in the project "
            "folder (pyproject.toml pins opencv-python<5) and start the script with `uv run`."
        )
    return detector


def detect_faces(detector, gray):
    """Return a list of face boxes (x, y, w, h) found in a grayscale image."""
    gray = cv2.equalizeHist(gray)  # evens out lighting: helps a lot in dim rooms
    faces = detector.detectMultiScale(
        gray,
        scaleFactor=1.1,   # how much the search window grows each step (smaller = slower, finds more)
        minNeighbors=6,    # how many overlapping hits a face needs (higher = fewer false faces)
        minSize=(70, 70),  # ignore tiny "faces" in the background
    )
    return [tuple(int(v) for v in f) for f in faces]


# =========================================================================== #
# Milestone 2 - size and place an accessory on a face
# =========================================================================== #
def place_accessory(face, accessory, spec):
    """
    Scale `accessory` (BGRA) for this face and work out where to draw it.
    Returns (resized_accessory, x, y) where (x, y) is the top-left corner in the frame.
    x and y may be negative or beyond the frame: overlay_rgba() deals with that.
    """
    fx, fy, fw, fh = face
    h, w = accessory.shape[:2]
    new_w = max(1, round(fw * spec["width_scale"]))
    new_h = max(1, round(h * new_w / w))  # keep the aspect ratio
    resized = cv2.resize(accessory, (new_w, new_h), interpolation=cv2.INTER_AREA if new_w < w else cv2.INTER_LINEAR)
    ax, ay = spec["img_anchor"][0] * new_w, spec["img_anchor"][1] * new_h        # anchor inside the image
    px, py = fx + spec["face_anchor"][0] * fw, fy + spec["face_anchor"][1] * fh  # where it must land
    return resized, round(px - ax), round(py - ay)


# =========================================================================== #
# Milestone 3 - alpha blending with clipping  (the heart of the project)
# =========================================================================== #
def overlay_rgba(frame, overlay, x, y):
    """
    Alpha-blend a BGRA `overlay` onto a BGR `frame`, with the overlay's top-left
    corner at (x, y). Works when the overlay hangs off any edge, or is completely
    off-screen. Changes `frame` in place and also returns it.
    """
    H, W = frame.shape[:2]
    h, w = overlay.shape[:2]

    # 1. The part of the frame that the overlay covers, clipped to the frame.
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, W), min(y + h, H)
    if x0 >= x1 or y0 >= y1:
        return frame  # nothing visible

    # 2. The matching part of the overlay. Shift by (x, y) to go from frame to overlay coordinates.
    #    e.g. if x = -30 the first 30 columns of the overlay are off-screen, so start at column 30.
    ov = overlay[y0 - y : y1 - y, x0 - x : x1 - x]
    roi = frame[y0:y1, x0:x1]  # a *view* into frame: writing to roi writes to frame

    # 3. Blend: out = alpha * overlay + (1 - alpha) * background.
    #    Work in float (uint8 maths would overflow) and keep alpha as (h, w, 1) so it
    #    broadcasts across the 3 colour channels.
    alpha = ov[:, :, 3:4].astype(np.float32) / 255.0
    blended = alpha * ov[:, :, :3].astype(np.float32) + (1.0 - alpha) * roi.astype(np.float32)
    roi[:] = (blended + 0.5).astype(np.uint8)
    return frame


# =========================================================================== #
# Milestone 4 - the Christmas card
# =========================================================================== #
def make_christmas_card(photo, message="Merry Christmas!"):
    """Put the photo in a candy-cane frame with a greeting underneath."""
    h, w = photo.shape[:2]
    side, top, bottom = 30, 30, 125
    H, W = h + top + bottom, w + 2 * side

    # Candy-cane stripes: a diagonal pattern computed for every pixel at once.
    yy, xx = np.mgrid[0:H, 0:W]
    stripes = ((xx + yy) // 18) % 2 == 0
    card = np.where(stripes[:, :, None], np.array((40, 30, 200), np.uint8), np.array((245, 245, 245), np.uint8))

    # Photo with a gold frame
    card[top : top + h, side : side + w] = photo
    cv2.rectangle(card, (side - 4, top - 4), (side + w + 3, top + h + 3), (40, 190, 230), 4)

    # Green banner with the message
    banner_top = top + h + 12
    cv2.rectangle(card, (side, banner_top), (W - side, H - 12), (40, 110, 30), -1)
    cv2.rectangle(card, (side, banner_top), (W - side, H - 12), (40, 190, 230), 2)
    font = cv2.FONT_HERSHEY_SCRIPT_COMPLEX
    scale, thick = 1.6, 2
    (tw, th), _ = cv2.getTextSize(message, font, scale, thick)
    org = ((W - tw) // 2, banner_top + 10 + th)
    for dx, dy in ((-2, -2), (2, -2), (-2, 2), (2, 2), (0, 3), (3, 0), (-3, 0), (0, -3)):  # dark outline
        cv2.putText(card, message, (org[0] + dx, org[1] + dy), font, scale, (20, 60, 15), thick, cv2.LINE_AA)
    cv2.putText(card, message, org, font, scale, (255, 255, 255), thick, cv2.LINE_AA)
    date = datetime.now().strftime("%d %B %Y")
    (dw, _), _ = cv2.getTextSize(date, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
    cv2.putText(card, date, ((W - dw) // 2, H - 24), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 235, 200), 1, cv2.LINE_AA)

    # A few snowflakes in the banner corners
    for cx in (side + 35, W - side - 35):
        draw_snowflake(card, (cx, (banner_top + H - 12) // 2), 20)
    return card


def draw_snowflake(img, center, r, color=(255, 255, 255)):
    cx, cy = center
    for k in range(6):
        a = k * math.pi / 3
        ex, ey = int(cx + r * math.cos(a)), int(cy + r * math.sin(a))
        cv2.line(img, (cx, cy), (ex, ey), color, 2, cv2.LINE_AA)
        for side in (-1, 1):  # little side branches
            bx, by = cx + 0.6 * r * math.cos(a), cy + 0.6 * r * math.sin(a)
            b = a + side * math.pi / 4
            cv2.line(img, (int(bx), int(by)), (int(bx + 0.3 * r * math.cos(b)), int(by + 0.3 * r * math.sin(b))), color, 2, cv2.LINE_AA)


def save_card(card, folder="cards"):
    Path(folder).mkdir(exist_ok=True)  # cv2.imwrite fails silently if the folder is missing!
    path = Path(folder) / f"card_{datetime.now():%Y%m%d_%H%M%S}.png"
    if not cv2.imwrite(str(path), card):
        raise RuntimeError(f"Could not write {path}")
    return path


# =========================================================================== #
# Stretch goals
# =========================================================================== #
def load_eye_detector():
    path = Path(cv2.data.haarcascades) / "haarcascade_eye.xml"
    det = cv2.CascadeClassifier(str(path))
    return None if det.empty() else det


def find_eye_angle(eye_detector, gray, face):
    """
    Head tilt in degrees from the two eyes (positive = tilted clockwise on screen),
    or None if two plausible eyes weren't found.
    """
    if eye_detector is None:
        return None
    fx, fy, fw, fh = face
    roi = gray[fy : fy + int(fh * 0.6), fx : fx + fw]  # eyes are in the top part of the face
    eyes = eye_detector.detectMultiScale(roi, 1.1, 8, minSize=(fw // 10, fw // 10))
    if len(eyes) < 2:
        return None
    eyes = sorted(eyes, key=lambda e: e[2] * e[3], reverse=True)[:2]  # two biggest
    centres = sorted([(fx + ex + ew / 2, fy + ey + eh / 2) for ex, ey, ew, eh in eyes])
    return angle_from_eyes(*centres, face_width=fw)


def angle_from_eyes(left, right, face_width):
    (lx, ly), (rx, ry) = sorted([left, right])  # left = smaller x
    if rx - lx < 0.2 * face_width:  # both "eyes" on the same side: probably a false hit
        return None
    angle = math.degrees(math.atan2(ry - ly, rx - lx))
    return angle if abs(angle) < 35 else None


def rotate_rgba(img, angle_deg, anchor):
    """
    Rotate a BGRA image clockwise (on screen) by angle_deg, growing the canvas so
    nothing is cut off. Returns (rotated, new_anchor): where `anchor` ended up.
    Colours are premultiplied by alpha while rotating so edges stay clean.
    """
    h, w = img.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), -angle_deg, 1.0)  # OpenCV: positive = anticlockwise
    cos, sin = abs(M[0, 0]), abs(M[0, 1])
    nw, nh = int(math.ceil(h * sin + w * cos)), int(math.ceil(h * cos + w * sin))
    M[0, 2] += nw / 2 - w / 2
    M[1, 2] += nh / 2 - h / 2
    f = img.astype(np.float32)
    a = f[:, :, 3:4] / 255.0
    premul = np.dstack([f[:, :, :3] * a, f[:, :, 3]])
    rot = cv2.warpAffine(premul, M, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    ra = rot[:, :, 3:4]
    bgr = np.where(ra > 0, rot[:, :, :3] * 255.0 / np.maximum(ra, 1e-6), 0)
    out = np.dstack([np.clip(bgr, 0, 255), np.clip(ra, 0, 255)]).astype(np.uint8)
    new_anchor = M @ np.array([anchor[0], anchor[1], 1.0])
    return out, (float(new_anchor[0]), float(new_anchor[1]))


def place_accessory_rotated(face, accessory, spec, angle_deg):
    """Like place_accessory, but the accessory turns with the head around the face centre."""
    fx, fy, fw, fh = face
    resized, x, y = place_accessory(face, accessory, spec)
    if not angle_deg:
        return resized, x, y
    nh, nw = resized.shape[:2]
    anchor = (spec["img_anchor"][0] * nw, spec["img_anchor"][1] * nh)
    rotated, (rax, ray) = rotate_rgba(resized, angle_deg, anchor)
    # Where the face anchor goes when the head turns around its centre:
    cx, cy = fx + fw / 2, fy + fh / 2
    px, py = fx + spec["face_anchor"][0] * fw, fy + spec["face_anchor"][1] * fh
    a = math.radians(angle_deg)
    qx = cx + (px - cx) * math.cos(a) - (py - cy) * math.sin(a)
    qy = cy + (px - cx) * math.sin(a) + (py - cy) * math.cos(a)
    return rotated, int(round(qx - rax)), int(round(qy - ray))


class FaceSmoother:
    """
    Calms down jittery detections:
      * matches each new box to the nearest face from the previous frames,
      * moves the smoothed box only part of the way towards the new one (exponential moving average),
      * keeps showing a face for a few frames after the detector misses it (no flicker).
    """

    def __init__(self, follow=0.35, keep_frames=8):
        self.follow = follow          # 1.0 = no smoothing, 0.1 = very smooth but laggy
        self.keep_frames = keep_frames
        self.tracks = []              # each: {"box": np.array(4), "angle": float, "missed": int}

    def update(self, detections):
        """detections: list of (box, angle_or_None). Returns list of (box, angle)."""
        unused = list(range(len(self.tracks)))
        for box, angle in detections:
            box = np.array(box, np.float32)
            centre = box[:2] + box[2:] / 2
            best, best_d = None, 0.6 * box[2]  # must be within ~half a face width
            for i in unused:
                t = self.tracks[i]["box"]
                d = np.linalg.norm(t[:2] + t[2:] / 2 - centre)
                if d < best_d:
                    best, best_d = i, d
            if best is None:
                self.tracks.append({"box": box, "angle": angle or 0.0, "missed": 0})
            else:
                unused.remove(best)
                t = self.tracks[best]
                t["box"] += self.follow * (box - t["box"])
                if angle is not None:
                    t["angle"] += self.follow * (angle - t["angle"])
                t["missed"] = 0
        for i in unused:
            self.tracks[i]["missed"] += 1
        self.tracks = [t for t in self.tracks if t["missed"] <= self.keep_frames]
        return [(tuple(int(round(v)) for v in t["box"]), t["angle"]) for t in self.tracks]


# =========================================================================== #
# Putting it together
# =========================================================================== #
def decorate(frame, faces, images, rotate=True):
    """Draw every switched-on accessory on every face. faces: list of (box, angle)."""
    for name in DRAW_ORDER:
        spec = ACCESSORIES[name]
        if not spec["on"]:
            continue
        for box, angle in faces:
            if rotate and angle:
                img, x, y = place_accessory_rotated(box, images[name], spec, angle)
            else:
                img, x, y = place_accessory(box, images[name], spec)
            overlay_rgba(frame, img, x, y)
    return frame


def check_overlay():
    """Quick self-test for overlay_rgba(), including the tricky off-screen cases."""
    frame = np.full((50, 60, 3), 100, np.uint8)
    ov = np.zeros((20, 30, 4), np.uint8)
    ov[:, :, 2] = 200          # red
    ov[:, :, 3] = 255          # solid...
    ov[:, :15, 3] = 128        # ...except the left half is about 50 % see-through
    cases = [(10, 10), (-10, 5), (45, 40), (-29, -19), (59, 49), (-30, 0), (60, 0), (0, -20), (0, 50)]
    for x, y in cases:
        f = frame.copy()
        overlay_rgba(f, ov, x, y)
        # Build the expected result the slow, obvious way: pixel by pixel.
        exp = frame.copy().astype(np.float32)
        for oy in range(20):
            for ox in range(30):
                fx_, fy_ = x + ox, y + oy
                if 0 <= fx_ < 60 and 0 <= fy_ < 50:
                    a = ov[oy, ox, 3] / 255.0
                    exp[fy_, fx_] = a * ov[oy, ox, :3] + (1 - a) * exp[fy_, fx_]
        if np.abs(f.astype(int) - np.round(exp).astype(int)).max() > 1:
            print(f"  FAIL at x={x}, y={y}")
            return False
    print(f"  overlay_rgba passed all {len(cases)} cases (inside, every edge, corners, fully off-screen)")
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description="Santa Hat Photo Booth")
    camera.add_source_argument(parser)
    parser.add_argument("--check", action="store_true", help="test overlay_rgba() and exit")
    args = parser.parse_args(argv)

    if args.check:
        return 0 if check_overlay() else 1

    source = camera.open_source(args.source)
    images = {name: load_asset(spec["file"]) for name, spec in ACCESSORIES.items()}
    # The synthetic scene tells us where its cartoon faces are, so we only need
    # a real detector for real video.
    detector = load_face_detector() if source.truth is None else None
    eye_detector = load_eye_detector() if source.truth is None else None
    smoother = FaceSmoother()
    fps = camera.FpsCounter()
    show_debug, rotate, smooth = False, True, True
    message, message_until = "", 0.0

    cv2.namedWindow(WINDOW, cv2.WINDOW_AUTOSIZE)
    while True:
        frame = source.read()
        if frame is None:
            print("No frame from the camera - stopping.")
            break

        # --- find faces (and how tilted they are) ---
        if source.truth is not None:  # synthetic test scene: use its known faces
            found = [(f["box"], angle_from_eyes(*f["eyes"], face_width=f["box"][2])) for f in source.truth]
        else:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            boxes = detect_faces(detector, gray)
            found = [(b, find_eye_angle(eye_detector, gray, b) if rotate else None) for b in boxes]
        faces = smoother.update(found) if smooth else found

        # --- draw accessories; this clean picture is what goes on the card ---
        decorated = decorate(frame.copy(), faces, images, rotate=rotate)

        # --- on-screen extras (not on the card) ---
        display = decorated.copy()
        if show_debug:
            for (x, y, w, h), angle in faces:
                cv2.rectangle(display, (x, y), (x + w, y + h), (0, 255, 0), 2)
                camera.put_text(display, f"{(angle or 0):+.0f} deg", (x, y + h + 18), 0.5, (0, 255, 0))
        on = " ".join(f"[{s['key']}]{n}" for n, s in ACCESSORIES.items() if s["on"]) or "none"
        camera.put_text(display, f"{fps.tick():4.1f} fps  faces:{len(faces)}  on: {on}", (10, 22), 0.5)
        camera.put_text(display, f"SPACE card  1-4 accessories  r tilt:{'on' if rotate else 'off'}  "
                        f"s smooth:{'on' if smooth else 'off'}  d debug  q quit", (10, display.shape[0] - 12), 0.42)
        if time.time() < message_until:
            camera.put_text(display, message, (10, 50), 0.7, (120, 255, 120), 2)
        cv2.imshow(WINDOW, display)

        # --- keys ---
        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27) or camera.window_closed(WINDOW):
            break
        if key in (ord(" "), ord("c")):
            card = make_christmas_card(decorated)
            path = save_card(card)
            cv2.imshow("Your Christmas card", card)
            message, message_until = f"Saved {path}", time.time() + 2.5
            print(f"Saved {path}")
        elif key == ord("d"):
            show_debug = not show_debug
        elif key == ord("r"):
            rotate = not rotate
        elif key == ord("s"):
            smooth = not smooth
            smoother = FaceSmoother()
        else:
            for spec in ACCESSORIES.values():
                if key == ord(spec["key"]):
                    spec["on"] = not spec["on"]

    source.release()
    cv2.destroyAllWindows()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
