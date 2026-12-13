# 🎄 Christmas Computer Vision Workshop

Two festive webcam projects in two hours:

| | Project | You'll build | Time |
|---|---|---|---|
| 🎅 | [**Santa Hat Photo Booth**](PROJECT1_SANTA_HAT.md) | Face detection that puts a Santa hat on everyone in view, plus a key that saves a Christmas card | ~50 min |
| ❄️ | [**Webcam Snowfall That Piles Up**](PROJECT2_SNOWFALL.md) | Snow falling over your webcam feed that lands on your head and shoulders, and falls off when you move | ~50 min |

Each project has a **brief** (the `.md` file: read this first) and a **starter file**
that already runs. You fill in the `TODO`s one milestone at a time.

---

## 1. Setup (please do this *before* the session)

You need **uv** (you already have it) and a laptop with a webcam. Open a terminal in this folder, then:

```bash
uv sync                    # creates .venv/ and installs Python 3.12, OpenCV 4.x and NumPy
uv run check_setup.py      # checks everything and opens a webcam window (press q to close)
```

If `check_setup.py` ends with **"All set"**, you're ready. 🎉

What gets installed (from `pyproject.toml`):

| Package | Version | Why |
|---|---|---|
| Python | 3.12 (from `.python-version`) | uv downloads it if you don't have it |
| `opencv-python` | `>=4.10,<5` | webcam, image processing, face detector |
| `numpy` | `>=1.26` | fast maths on whole images and arrays |

> **Why OpenCV 4 and not 5?** OpenCV 5 moved the classic Haar face detector (and the
> model files we use) out of the main package. Every OpenCV 4 package includes them,
> so face detection works with no extra downloads.

**Always start scripts with `uv run ...` from this folder.** It uses the project's own
environment, so you get the right OpenCV even if your computer has others installed.

## 2. Running things

```bash
uv run p1_santa_hat.py                     # Project 1 with webcam 0
uv run p2_snowfall.py                      # Project 2 with webcam 0
uv run p1_santa_hat.py --source 1          # another camera (try 1, 2, ... if 0 is wrong)
uv run p1_santa_hat.py --source synthetic  # a cartoon test scene, no webcam needed
uv run p1_santa_hat.py --source clip.mp4   # a video file
uv run check_setup.py --record clip.mp4    # record 10 s of yourself to test with later
uv run make_assets.py                      # (re)draw the hat, antlers, beard and nose PNGs
```

Quit any window with **q** or **Esc**.

## 3. What's in the folder

| File | What it is |
|---|---|
| `PROJECT1_SANTA_HAT.md`, `PROJECT2_SNOWFALL.md` | The project briefs: goals, milestones, hints |
| `p1_santa_hat.py`, `p2_snowfall.py` | Starter code: **this is where you work** |
| `camera.py` | Helper that opens the webcam / video / test scene (no need to edit) |
| `make_assets.py` | Draws the overlays with code, so no images from the internet |
| `assets/` | The generated transparent PNGs |
| `check_setup.py` | Setup checker |

## 4. Troubleshooting

| Problem | Fix |
|---|---|
| **macOS:** black window or "sent no picture" | System Settings → Privacy & Security → **Camera** → allow your terminal app (Terminal, iTerm, VS Code...). Then **restart that app**. |
| **Windows:** camera takes ages to open, or fails | Close Teams/Zoom/the Camera app: only one program can use the webcam at a time. |
| Wrong camera (e.g. a virtual or external one) | `--source 1`, `--source 2`, ... |
| No webcam at all | `--source synthetic`: you can do both projects with the test scene. |
| `The function is not implemented` (about `imshow`) | You're running the wrong Python. Use `uv run ...` from this folder. |
| VS Code's ▶ button gives `ModuleNotFoundError: cv2` | Pick the interpreter in `.venv` (Ctrl/Cmd+Shift+P → *Python: Select Interpreter*), or just use `uv run` in the terminal. |
| Window freezes / doesn't update | Every loop needs `cv2.waitKey(1)`: that's when OpenCV actually draws. |
| `uv sync` starts *building* OpenCV (lots of compiler output) | Your OS has no ready-made package for the newest 4.x. Ask a helper; usually `uv add "opencv-python==4.10.0.84"` fixes it. |

Merry coding! 🦌
