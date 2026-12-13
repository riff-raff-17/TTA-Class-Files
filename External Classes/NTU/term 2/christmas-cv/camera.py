"""
camera.py - shared helpers for the Christmas CV projects.

You don't need to edit this file. It gives you:

    open_source(spec)      -> a frame source: webcam, video file or a synthetic test scene
    add_source_argument()  -> adds the --source option to a script
    window_closed(name)    -> True when the user clicked the window's close button
    put_text(...)          -> readable text with a dark outline
    FpsCounter             -> a smoothed frames-per-second counter

Usage:
    source = open_source("0")          # webcam 0  (also "1", "2", ... for other cameras)
    source = open_source("clip.mp4")   # a video file, looped forever
    source = open_source("synthetic")  # animated test scene, no camera needed

    frame = source.read()              # BGR image (numpy array) or None
    source.release()

Frames are mirrored by default (like a selfie camera), so moving your right hand
moves the hand on the right of the screen.

The synthetic scene is for testing without a webcam. It has a cartoon person who
walks around, stands still, tilts their head, goes partly off-screen and is
joined by a second person. It also knows where the faces are: `source.truth` is a
list of {"box": (x, y, w, h), "eyes": ((x, y), (x, y))} for the current frame, so
you can test hat placement even where a real face detector would not fire. Real
sources have `source.truth = None`.
"""

from __future__ import annotations

import math
import sys
import time
from pathlib import Path

import cv2
import numpy as np

FRAME_W, FRAME_H = 640, 480


# --------------------------------------------------------------------------- #
# Frame sources
# --------------------------------------------------------------------------- #
class FrameSource:
    """Base class: every source has read(), release() and a `truth` attribute."""

    truth = None  # only the synthetic scene knows where the faces are
    name = "source"

    def read(self):
        raise NotImplementedError

    def release(self):
        pass


class CameraSource(FrameSource):
    def __init__(self, index: int, mirror: bool = True):
        self.mirror = mirror
        self.name = f"webcam {index}"
        self.cap = None
        # On Windows the DirectShow backend opens cameras much faster than the default.
        backends = [cv2.CAP_DSHOW, cv2.CAP_ANY] if sys.platform.startswith("win") else [cv2.CAP_ANY]
        for api in backends:
            cap = cv2.VideoCapture(index, api)
            if cap.isOpened():
                self.cap = cap
                break
            cap.release()
        if self.cap is None:
            raise RuntimeError(f"Could not open webcam {index}")
        # Ask for 640x480: plenty for these projects and much faster than HD.
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_W)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_H)
        # Some cameras (especially on macOS) need a moment and return a few
        # black or failed frames first. Wait for a real one.
        deadline = time.time() + 5.0
        while time.time() < deadline:
            ok, frame = self.cap.read()
            if ok and frame is not None and frame.mean() > 2:
                break
            time.sleep(0.05)
        else:
            raise RuntimeError(
                f"Webcam {index} opened but sent no picture. "
                "On macOS, check System Settings > Privacy & Security > Camera "
                "and allow your terminal / editor."
            )

    def read(self):
        ok, frame = self.cap.read()
        if not ok or frame is None:
            return None
        if frame.shape[1] > 960:  # some cameras ignore the size request
            frame = cv2.resize(frame, (FRAME_W, int(frame.shape[0] * FRAME_W / frame.shape[1])))
        return cv2.flip(frame, 1) if self.mirror else frame

    def release(self):
        self.cap.release()


class VideoFileSource(FrameSource):
    """Plays a video file in a loop, at the file's own speed when realtime=True."""

    def __init__(self, path: str, mirror: bool = False, realtime: bool = True):
        self.path = path
        self.name = f"video {Path(path).name}"
        self.mirror = mirror
        self.realtime = realtime
        self.cap = cv2.VideoCapture(path)
        if not self.cap.isOpened():
            raise RuntimeError(f"Could not open video file: {path}")
        fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.frame_time = 1.0 / fps if fps and fps > 1 else 1.0 / 30
        self._last = 0.0

    def read(self):
        ok, frame = self.cap.read()
        if not ok:  # end of file: rewind and loop
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self.cap.read()
            if not ok:
                return None
        if frame.shape[1] > 960:
            frame = cv2.resize(frame, (FRAME_W, int(frame.shape[0] * FRAME_W / frame.shape[1])))
        if self.realtime:
            _pace(self)
        return cv2.flip(frame, 1) if self.mirror else frame

    def release(self):
        self.cap.release()


def _pace(src):
    """Sleep so that frames come out at roughly src.frame_time intervals."""
    now = time.perf_counter()
    wait = src._last + src.frame_time - now
    if wait > 0:
        time.sleep(wait)
    src._last = time.perf_counter()


class SyntheticScene(FrameSource):
    """
    A deterministic animated test scene (640x480, 30 fps), looping every LOOP frames.

    Timeline (frame numbers):
        0-44     empty room (lets a background subtractor learn the background)
        45-89    person walks in from the left
        90-239   person stands still in the middle, head tilts from frame 150
        240-289  person walks to the right       (snow should fall off!)
        290-339  person moves to the top-left corner (hat goes off-screen)
        340-409  a second, smaller person joins on the right (two faces)
        410-449  both walk out to the right, leaving the empty room
    """

    LOOP = 450

    def __init__(self, mirror: bool = True, realtime: bool = True, seed: int = 7):
        self.name = "synthetic test scene"
        self.mirror = mirror
        self.realtime = realtime
        self.frame_time = 1.0 / 30
        self._last = 0.0
        self.t = 0
        self.truth = []
        rng = np.random.default_rng(seed)
        self.background = self._draw_room(rng)
        # A few pre-made noise frames, cycled, to mimic camera sensor noise cheaply.
        self.noise = [rng.normal(0, 2.5, (FRAME_H, FRAME_W, 1)).astype(np.float32) for _ in range(6)]

    # ----- static room ----------------------------------------------------- #
    @staticmethod
    def _draw_room(rng):
        img = np.zeros((FRAME_H, FRAME_W, 3), np.uint8)
        # wall: warm vertical gradient
        g = np.linspace(0, 1, 400)[:, None]
        wall = (np.array([150, 185, 210]) * (1 - 0.25 * g)).astype(np.uint8)
        img[:400] = wall[:, None, :]
        # wooden floor
        img[400:] = (60, 95, 140)
        for y in range(405, FRAME_H, 18):
            cv2.line(img, (0, y), (FRAME_W, y), (50, 80, 120), 1)
        # night window with snow outside
        cv2.rectangle(img, (40, 60), (190, 210), (90, 45, 25), -1)
        for _ in range(40):
            p = (int(rng.integers(45, 185)), int(rng.integers(65, 205)))
            cv2.circle(img, p, 1, (240, 240, 240), -1)
        cv2.rectangle(img, (40, 60), (190, 210), (230, 235, 240), 6)
        cv2.line(img, (115, 60), (115, 210), (230, 235, 240), 4)
        cv2.line(img, (40, 135), (190, 135), (230, 235, 240), 4)
        # shelf with books (a flat surface for snow, and edges for edge mode)
        cv2.rectangle(img, (440, 175), (630, 186), (40, 70, 110), -1)
        x = 450
        for color, hgt in [((40, 40, 160), 55), ((60, 120, 40), 45), ((120, 60, 30), 60), ((30, 150, 200), 40)]:
            cv2.rectangle(img, (x, 175 - hgt), (x + 22, 175), color, -1)
            x += 26
        # picture frame
        cv2.rectangle(img, (270, 40), (360, 110), (40, 90, 140), 5)
        cv2.rectangle(img, (276, 46), (354, 104), (120, 160, 110), -1)
        return img

    # ----- animation script ------------------------------------------------ #
    @staticmethod
    def _lerp(a, b, u):
        u = min(max(u, 0.0), 1.0)
        u = u * u * (3 - 2 * u)  # smoothstep for natural starts/stops
        return a + (b - a) * u

    def _people(self, t):
        """Return a list of (cx, face_top, size, tilt_degrees) for this frame."""
        L = self._lerp
        people = []
        if 45 <= t < 90:
            people.append((L(-120, 320, (t - 45) / 45), 150, 130, 0.0))
        elif 90 <= t < 240:
            sway = 3 * math.sin(t * 0.15)
            tilt = 14 * math.sin((t - 150) * 0.07) if t >= 150 else 0.0
            people.append((320 + sway, 150, 130, tilt))
        elif 240 <= t < 290:
            people.append((L(320, 520, (t - 240) / 50), 150, 130, 0.0))
        elif 290 <= t < 340:
            u = (t - 290) / 50
            people.append((L(520, 95, u), L(150, 18, u), 130, 0.0))
        elif 340 <= t < 410:
            u = (t - 340) / 30
            people.append((L(95, 230, u), L(18, 160, u), 130, 0.0))
            people.append((L(760, 500, u), 205, 90, 0.0))
        elif 410 <= t < 450:
            u = (t - 410) / 40
            people.append((L(230, 820, u), 160, 130, 0.0))
            people.append((L(500, 900, u), 205, 90, 0.0))
        return people

    @staticmethod
    def _rot(px, py, cx, cy, deg):
        a = math.radians(deg)
        dx, dy = px - cx, py - cy
        return (cx + dx * math.cos(a) - dy * math.sin(a), cy + dx * math.sin(a) + dy * math.cos(a))

    def _draw_person(self, img, cx, top, s, tilt):
        """Draw a cartoon person whose 'face box' is (cx - s/2, top, s, s)."""
        bx = cx - s / 2
        hc = (cx, top + 0.45 * s)  # head centre
        R = lambda x, y: tuple(int(round(v)) for v in self._rot(x, y, hc[0], hc[1], tilt))  # noqa: E731
        # body: green Christmas jumper + neck
        body_top = int(top + 1.05 * s)
        cv2.ellipse(img, (int(cx), body_top + int(0.95 * s)), (int(1.05 * s), int(1.0 * s)), 0, 180, 360, (40, 110, 30), -1)
        cv2.rectangle(img, (int(cx - 1.05 * s), body_top + int(0.95 * s)), (int(cx + 1.05 * s), FRAME_H), (40, 110, 30), -1)
        cv2.rectangle(img, (int(cx - 0.17 * s), int(top + 0.9 * s)), (int(cx + 0.17 * s), body_top + 10), (120, 160, 205), -1)
        # head
        skin = (125, 170, 220)
        cv2.ellipse(img, R(*hc), (int(0.48 * s), int(0.62 * s)), tilt, 0, 360, skin, -1)
        cv2.ellipse(img, R(bx - 0.0 * s, top + 0.45 * s), (int(0.07 * s), int(0.13 * s)), tilt, 0, 360, skin, -1)
        cv2.ellipse(img, R(bx + 1.0 * s, top + 0.45 * s), (int(0.07 * s), int(0.13 * s)), tilt, 0, 360, skin, -1)
        # hair (top of the head)
        cv2.ellipse(img, R(*hc), (int(0.5 * s), int(0.64 * s)), tilt, 195, 345, (30, 40, 60), -1)
        cv2.ellipse(img, R(cx, top + 0.02 * s), (int(0.42 * s), int(0.16 * s)), tilt, 180, 360, (30, 40, 60), -1)
        # eyebrows, eyes, nose, mouth
        for ex in (bx + 0.3 * s, bx + 0.7 * s):
            cv2.ellipse(img, R(ex, top + 0.29 * s), (int(0.11 * s), int(0.03 * s)), tilt, 0, 360, (35, 45, 60), -1)
            cv2.ellipse(img, R(ex, top + 0.40 * s), (int(0.085 * s), int(0.05 * s)), tilt, 0, 360, (250, 250, 250), -1)
            cv2.circle(img, R(ex, top + 0.40 * s), int(0.04 * s), (50, 40, 30), -1)
        cv2.ellipse(img, R(cx, top + 0.6 * s), (int(0.06 * s), int(0.04 * s)), tilt, 0, 360, (100, 135, 185), -1)
        cv2.ellipse(img, R(cx, top + 0.76 * s), (int(0.16 * s), int(0.07 * s)), tilt, 0, 180, (60, 60, 150), -1)
        eyes = (R(bx + 0.3 * s, top + 0.40 * s), R(bx + 0.7 * s, top + 0.40 * s))
        return (int(bx), int(top), int(s), int(s)), eyes

    def read(self):
        t = self.t % self.LOOP
        self.t += 1
        img = self.background.copy()
        truth = []
        for cx, top, s, tilt in self._people(t):
            box, eyes = self._draw_person(img, cx, top, s, tilt)
            x, y, w, h = box
            # Like a real detector, only report faces that are fully in view.
            if x >= 0 and y >= 0 and x + w <= FRAME_W and y + h <= FRAME_H:
                truth.append({"box": box, "eyes": eyes})
        img = np.clip(img.astype(np.float32) + self.noise[t % len(self.noise)], 0, 255).astype(np.uint8)
        if self.mirror:
            img = cv2.flip(img, 1)
            for f in truth:
                x, y, w, h = f["box"]
                f["box"] = (FRAME_W - x - w, y, w, h)
                (lx, ly), (rx, ry) = f["eyes"]
                f["eyes"] = ((FRAME_W - 1 - rx, ry), (FRAME_W - 1 - lx, ly))
        self.truth = truth
        if self.realtime:
            _pace(self)
        return img


# --------------------------------------------------------------------------- #
# Opening a source from the --source option
# --------------------------------------------------------------------------- #
def add_source_argument(parser):
    parser.add_argument(
        "--source",
        default="0",
        help='webcam number (default 0), a video file path, or "synthetic" for a test scene',
    )


def open_source(spec: str = "0", mirror: bool = True, realtime: bool = True) -> FrameSource:
    """Open a webcam, video file or the synthetic scene. Falls back to synthetic if the webcam fails."""
    spec = str(spec)
    if spec == "synthetic":
        return SyntheticScene(mirror=mirror, realtime=realtime)
    if spec.isdigit():
        try:
            return CameraSource(int(spec), mirror=mirror)
        except RuntimeError as err:
            print(f"[camera] {err}")
            print("[camera] Falling back to the synthetic test scene (use --source to choose another).")
            return SyntheticScene(mirror=mirror, realtime=realtime)
    if not Path(spec).exists():
        raise SystemExit(f'[camera] No such file: {spec!r}. Use a webcam number, a video path or "synthetic".')
    return VideoFileSource(spec, mirror=False, realtime=realtime)


# --------------------------------------------------------------------------- #
# Small GUI helpers
# --------------------------------------------------------------------------- #
def window_closed(name: str) -> bool:
    """True if the user closed the window with its X button (otherwise imshow would just reopen it)."""
    try:
        return cv2.getWindowProperty(name, cv2.WND_PROP_VISIBLE) < 1
    except cv2.error:
        return True


def put_text(img, text, org, scale=0.6, color=(255, 255, 255), thickness=1, font=cv2.FONT_HERSHEY_SIMPLEX):
    """Draw text with a dark outline so it is readable on any background."""
    x, y = org
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1), (0, 2), (2, 0), (-2, 0), (0, -2)):
        cv2.putText(img, text, (x + dx, y + dy), font, scale, (0, 0, 0), thickness, cv2.LINE_AA)
    cv2.putText(img, text, org, font, scale, color, thickness, cv2.LINE_AA)


class FpsCounter:
    def __init__(self):
        self.last = time.perf_counter()
        self.fps = 0.0

    def tick(self) -> float:
        now = time.perf_counter()
        dt, self.last = now - self.last, now
        if dt > 0:
            self.fps = 0.9 * self.fps + 0.1 * (1.0 / dt) if self.fps else 1.0 / dt
        return self.fps
