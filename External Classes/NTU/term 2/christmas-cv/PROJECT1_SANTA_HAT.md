# 🎅 Project 1: Santa Hat Photo Booth

Your webcam is about to get very festive. You'll build a live photo booth that finds
every face in view, pops a Santa hat on it, and saves a Christmas card when you press
**Space**. Lean, tilt, duck half out of the picture: the hat should follow without
glitching. Getting that last part right is the real skill.

**Time:** about 50 minutes for the core milestones. Stretch goals are for anyone who finishes early.

## What you'll learn

- **Face detection** with OpenCV's Haar cascade, a classic detector that is fast, built in and needs no downloads
- **Transparent images**: what the 4th (alpha) channel is and how to load it
- **Alpha blending**: combining two images pixel by pixel with NumPy, without loops
- **Clipping**: handling an image that hangs off the edge of the frame. *This is the main event.*
- Scaling and positioning things relative to a detected object

## Why a Haar cascade (and not a neural network)?

OpenCV has two face detectors you could use:

| | Haar cascade (what we use) | DNN detector (YuNet / SSD) |
|---|---|---|
| Setup | Built into `opencv-python` 4.x, **nothing to download** | Needs a separate model file |
| Speed | Fast on any laptop | Fine, a bit slower |
| Accuracy | Good for faces looking at the camera in decent light | Better with turned heads and bad light |
| Code | 2 lines | ~6 lines plus a model path |

For a workshop where 20 laptops all need to work in the first 10 minutes, *no downloads*
wins. Its weaknesses (jitter, the odd false face) are great excuses for the stretch goals.

## Get going

```bash
uv run p1_santa_hat.py                     # your webcam
uv run p1_santa_hat.py --source synthetic  # cartoon test scene (no webcam needed)
uv run p1_santa_hat.py --check             # tests your overlay_rgba() (Milestone 3)
```

In the synthetic scene, faces are supplied by the scene itself, so you can test hats
before your detector works. Your Milestone 1 code runs on real webcam/video.

---

## Milestone 0: Look around (3 min)

Run the starter. You should see yourself, mirrored, with an FPS counter. Press **q** to quit.

Open `p1_santa_hat.py` and skim the `main()` loop at the bottom: read a frame → find faces →
put a hat on each → show → check keys. Your job is to fill in the functions it calls.

## Milestone 1: Find the faces (10 min)

**Goal:** green boxes around every face.

Fill in `load_face_detector()`, `detect_faces()` and the rectangle-drawing TODO in `main()`.

- The model file lives inside OpenCV: `Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"`
- Detectors work on **grayscale** images (the loop already makes `gray` for you)
- `detectMultiScale` returns boxes as `(x, y, w, h)`: top-left corner, then width and height

✅ **Done when:** a box follows your face, and a second person gets a second box.

> 💡 Try changing `minNeighbors` (3 vs 10) and `scaleFactor` (1.05 vs 1.3). What happens to
> speed and to false "faces" in the background?

## Milestone 2: Size and place the hat (10 min)

**Goal:** a hat-sized hat, in the right place. It's allowed to look wrong at this point!

The hat is a 4-channel image: `hat.shape` is `(height, width, 4)`. The 4th channel is
**alpha** (0 = see-through, 255 = solid). Fill in `place_accessory()`:

1. Scale the hat to `width_scale × face width`, keeping its aspect ratio.
2. Line up two **anchor** points: the middle of the hat's white brim should land just
   below the top edge of the face box.

```
       face box  (fx, fy, fw, fh)               santa_hat.png
  (0,0) +-------------+                     +-------------------+
        |      X <----|---- face_anchor     |        /\    o    |
        |    o   o    |     (0.5, 0.05)     |       /  \__/     |
        |      >      |                     | ~~~~~~~X~~~~~~~~~ | <- img_anchor
        |    \___/    |                     +-------------------+    (0.5, 0.82)
        +-------------+ (1,1)

  top-left of hat = (point on face) - (point on hat)
                  = (fx + 0.5*fw, fy + 0.05*fh) - (0.5*hat_w, 0.82*hat_h)
```

To *see* your placement before Milestone 3, temporarily draw a rectangle where the hat
would go: `cv2.rectangle(display, (x, y), (x + hat_w, y + hat_h), (0, 0, 255), 2)`.

✅ **Done when:** the red rectangle sits above your face and grows/shrinks as you move closer/further.

## Milestone 3: Alpha blending with clipping (15 min) ⭐

**Goal:** a real hat, drawn correctly **even when it hangs off the edge of the picture**.

This is the heart of the project. Fill in `overlay_rgba(frame, overlay, x, y)`.

**Step A: blending.** For every pixel:
`result = alpha × hat_colour + (1 − alpha) × background`, with alpha between 0 and 1.
With NumPy you do this for the whole region in one line, with no loops.

**Step B: clipping.** Lean to the side or stand up tall and the hat goes partly off-screen.
`x` or `y` becomes negative, or `x + w` becomes larger than the frame. You need to blend
only the part that overlaps the frame:

```
                 overlay (hat)  w × h, top-left at (x, y) = (-40, -25)
              +----------------------+
              |  off-screen part     |
              |      +---------------+---------------------------+
              |      | ############# |                           |
              |      | # visible   # |                           |
              +------+-#-part------#-+         frame  W × H      |
                     | ############# |                           |
                     +---------------------------------------------+
                     ^ (0,0)

   In FRAME coordinates the visible part is   x0 = max(x, 0)      x1 = min(x + w, W)
                                              y0 = max(y, 0)      y1 = min(y + h, H)
   In OVERLAY coordinates it is the same box shifted:   [y0 - y : y1 - y,  x0 - x : x1 - x]
```

Check your work:

```bash
uv run p1_santa_hat.py --check
```

It tries 9 placements (inside, each edge, corners, fully off-screen) and compares your
result with a slow, obviously-correct version. Then try it live: walk to every edge of the
picture.

✅ **Done when:** `--check` prints "All good" and nothing crashes at any edge.

## Milestone 4: Make it a Christmas card (10 min)

**Goal:** pressing **Space** saves a card into `cards/`.

Fill in `make_christmas_card(photo)`: return a new, bigger image with a festive border
and a greeting. Saving is already done for you (`save_card`).

- `cv2.copyMakeBorder(photo, top, bottom, left, right, cv2.BORDER_CONSTANT, value=(B, G, R))`
- `cv2.putText(img, "Merry Christmas!", (x, y), cv2.FONT_HERSHEY_SCRIPT_COMPLEX, 1.5, colour, 2, cv2.LINE_AA)`
- To centre text: `(tw, th), _ = cv2.getTextSize(text, font, scale, thickness)`, then `x = (card_width - tw) // 2`
- The card is made from `decorated` (hats, no debug boxes), so your green boxes won't spoil it

✅ **Done when:** a card file appears in `cards/` and you'd actually send it to someone.

---

## 🧯 Common pitfalls

| Symptom | Likely cause |
|---|---|
| Hat has a black box around it | Loaded without alpha. Use `cv2.imread(path, cv2.IMREAD_UNCHANGED)` (the starter's `load_asset` does this for you). |
| `operands could not be broadcast together with shapes (120,160,1) (120,95,3)` | Your overlay region and frame region are different sizes: the hat is hanging off an edge. That's Milestone 3! |
| Crash only when the hat goes off the **left** or **top** | Negative slice indices! `frame[-20:80]` doesn't mean "from −20": Python reads −20 as "20 from the end". Clip to 0 first. |
| Weird colours, speckles, wrap-around | `uint8` maths overflows: 200 + 100 = 44. Convert to `float32`, blend, then convert back. |
| `operands could not be broadcast ... (h,w) (h,w,3)` | Alpha is 2-D. Use `ov[:, :, 3:4]` (keeps a 3rd axis) instead of `ov[:, :, 3]`. |
| `cv2.resize` gives a squashed hat | `cv2.resize` wants `(width, height)`, but `.shape` gives `(height, width)`. |
| `TypeError` / `integer argument expected` | Pixel positions must be `int`s: use `int(round(...))`. |
| Hat is blue-ish / Santa is a Smurf | OpenCV colours are **BGR**, not RGB. Red is `(0, 0, 255)`. |
| Faces flicker on and off, or a lamp gets a hat | That's the Haar cascade being a Haar cascade: see the smoothing stretch goal, and try `minNeighbors`. |
| Card file never appears | `cv2.imwrite` returns `False` silently if the folder doesn't exist (`save_card` makes it for you). |

---

## 🌟 Stretch goals

Pick any, in any order.

**1. Several faces at once.** Your loop may already handle this. Grab a friend (or use
`--source synthetic`, where a second person joins at around 11 seconds) and check. Make
sure the hats are drawn *after* all faces are found.

**2. More accessories.** `make_assets.py` also drew antlers, a beard and a red nose. Add them
to `ACCESSORIES` and switch them on and off with keys 1-4:

```python
"antlers":  {"file": "antlers.png",  "width_scale": 1.80, "img_anchor": (0.5, 0.92), "face_anchor": (0.5, -0.02)},
"beard":    {"file": "beard.png",    "width_scale": 1.10, "img_anchor": (0.5, 0.10), "face_anchor": (0.5, 0.66)},
"red_nose": {"file": "red_nose.png", "width_scale": 0.30, "img_anchor": (0.5, 0.5),  "face_anchor": (0.5, 0.60)},
```

Draw order matters: should the beard go under or over the nose? Or design your own
accessory in `make_assets.py`. Elf ears? A Christmas pudding hat?

**3. Smooth out the jitter.** Haar boxes wobble a few pixels every frame. Keep a "smoothed
box" per face and move it only part of the way towards each new detection:
`smooth = smooth + 0.3 * (new - smooth)` (an *exponential moving average*). Extra credit:
keep drawing the hat for a few frames after the detector misses a face, so it doesn't blink.
With several faces you'll need to match each new box to the nearest smoothed one.

**4. Tilt the hat with your head.** Load `haarcascade_eye.xml` too and search for eyes in
the top half of each face box. The angle between the two eye centres is
`math.degrees(math.atan2(dy, dx))`. Rotate the hat with `cv2.getRotationMatrix2D` +
`cv2.warpAffine`. Two traps: make the output canvas bigger so the corners aren't cut off,
and keep track of where your anchor point moves to. (Hint: also transform the anchor with
the same matrix: `M @ [ax, ay, 1]`.)

**5. Fancier card.** Candy-cane stripes, using the whole image at once:
`yy, xx = np.mgrid[0:H, 0:W]; stripes = ((xx + yy) // 18) % 2 == 0`.

**6. (Adventurous) Swap in the DNN detector.** Look up `cv2.FaceDetectorYN`. It needs a
model file, but it also gives you eye positions for free, which makes stretch goal 4 easier.

🎄 *Ho ho ho, and on to the snow!*
