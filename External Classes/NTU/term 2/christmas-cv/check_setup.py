"""
check_setup.py - run this BEFORE the session to make sure everything works.

    uv run check_setup.py                    # checks libraries, face model, window and webcam
    uv run check_setup.py --source 1         # try another camera
    uv run check_setup.py --record clip.mp4  # also record 10 s of webcam video (handy for testing later)

You should see a window with your (mirrored) webcam picture. Press q to close it.
"""

from __future__ import annotations

import argparse
import platform
import sys
import time
from pathlib import Path

import cv2
import numpy as np

import camera


def ok(msg):
    print(f"  [ OK ] {msg}")


def bad(msg):
    print(f"  [FAIL] {msg}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check your setup for the Christmas CV projects")
    camera.add_source_argument(parser)
    parser.add_argument("--record", metavar="FILE", help="record 10 seconds of video to FILE (e.g. clip.mp4)")
    parser.add_argument("--seconds", type=float, default=15, help="how long to show the preview")
    args = parser.parse_args(argv)
    problems = 0

    print("\nChecking your setup...\n")
    ok(f"Python {platform.python_version()} on {platform.system()} {platform.machine()}")
    ok(f"NumPy {np.__version__}")
    ok(f"OpenCV {cv2.__version__}")
    if int(cv2.__version__.split(".")[0]) >= 5:
        bad("OpenCV 5 found - the face detector isn't in it. Run `uv sync` and start scripts with `uv run`.")
        problems += 1

    face_xml = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    if hasattr(cv2, "CascadeClassifier") and face_xml.exists() and not cv2.CascadeClassifier(str(face_xml)).empty():
        ok("Face detector model found")
    else:
        bad(f"Face detector model missing ({face_xml})")
        problems += 1

    try:
        from make_assets import ASSETS, load_asset

        for name in ASSETS:
            img = load_asset(name)
            assert img.shape[2] == 4
        ok(f"Festive overlays ready in assets/ ({', '.join(ASSETS)})")
    except Exception as err:  # noqa: BLE001
        bad(f"Could not create the overlay images: {err}")
        problems += 1

    try:
        cv2.namedWindow("Setup check", cv2.WINDOW_AUTOSIZE)
        ok("OpenCV can open windows")
    except cv2.error:
        bad("OpenCV can't open windows. Is opencv-python-headless installed? Use `uv run` inside this folder.")
        return 1

    source = camera.open_source(args.source)
    if isinstance(source, camera.SyntheticScene) and args.source != "synthetic":
        bad("No webcam picture - see the message above. You can still work with --source synthetic.")
        problems += 1
    else:
        ok(f"Video from {source.name}")

    writer = None
    if args.record:
        writer = cv2.VideoWriter(args.record, cv2.VideoWriter_fourcc(*"mp4v"), 20.0, (camera.FRAME_W, camera.FRAME_H))
        print(f"\n  Recording 10 s to {args.record} - wave, move around, go near the edges!")

    fps = camera.FpsCounter()
    start = time.time()
    shown = 0
    while time.time() - start < args.seconds:
        frame = source.read()
        if frame is None:
            bad("The camera stopped sending pictures")
            problems += 1
            break
        if writer is not None:
            if time.time() - start < 10:
                writer.write(cv2.resize(frame, (camera.FRAME_W, camera.FRAME_H)))
            else:
                writer.release()
                writer = None
                print(f"  Saved {args.record}  (try: uv run p1_santa_hat.py --source {args.record})")
        display = frame.copy()
        rate = fps.tick()
        shown += 1
        camera.put_text(display, f"Setup OK - {rate:4.1f} fps - press q to close", (10, 25), 0.6, (120, 255, 120), 2)
        if writer is not None:
            cv2.circle(display, (display.shape[1] - 25, 25), 10, (0, 0, 255), -1)
        cv2.imshow("Setup check", display)
        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27) or camera.window_closed("Setup check"):
            break
    if writer is not None:
        writer.release()
        print(f"  Saved {args.record}")
    source.release()
    cv2.destroyAllWindows()

    if shown > 10:
        ok(f"Showed {shown} frames at about {fps.fps:.0f} fps")
    print()
    if problems:
        print(f"{problems} problem(s) found - ask a helper, or check the README's troubleshooting section.")
        return 1
    print("All set - see you at the session! Ho ho ho!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
