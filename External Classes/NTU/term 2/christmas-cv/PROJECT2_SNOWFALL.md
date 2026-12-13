# ❄️ Project 2: Webcam Snowfall That Piles Up

Let it snow, *on you*. You'll build a snowstorm over your webcam feed where the flakes
**land on your head and shoulders, pile up, and tumble off when you move**. Stand still
and you become a snowman. Dance and it all slides off.

**Time:** about 50 minutes for the core milestones. Stretch goals are for anyone who finishes early.

## What you'll learn

- **Vectorised NumPy**: a particle system of 1,500+ flakes with *no Python loop over flakes*
- **Boolean masks and fancy indexing**: selecting and updating thousands of items in one line
- **Background subtraction (MOG2)**: telling "you" apart from the room
- **Morphology**: cleaning up noisy masks with opening and closing
- Turning a simple rule ("land if the pixel below is solid") into convincing physics

## The one rule: no loop over flakes

A beginner's particle system has one Python object per flake and a `for` loop. That's
fine for 50 flakes and painful for 5,000. Instead, every property is **one NumPy array**,
with one entry per flake:

```python
x      = [ 12.0, 400.5, 233.1, ... ]   # n numbers
y      = [ -3.2,  51.0, 470.9, ... ]
speed  = [  1.5,   3.2,   2.0, ... ]
stuck  = [False,  True, False, ... ]   # has it landed?

y += speed                          # move EVERY flake at once
gone = y > height                   # boolean array: which ones fell out of the picture?
y[gone] = -10                       # put just those back at the top
```

Drawing is done for you by `render_flakes()`, which also uses no loop over flakes. Have a
look at how it works.

## Get going

```bash
uv run p2_snowfall.py                     # your webcam
uv run p2_snowfall.py --source synthetic  # test scene: a person walks in, stands still, walks off
```

**Tip for the webcam:** the background subtractor has to learn what the empty room looks
like. Start the program, **step out of view for 2-3 seconds**, then step back in. You can
re-learn any time: step away and press **b**.

---

## Milestone 0: Look around (2 min)

Run the starter: webcam, no snow yet. Find `Snowfall` in `p2_snowfall.py`: its `__init__`,
`update` and `draw` are called once per frame by `main()`.

## Milestone 1: Let it snow (12 min)

**Goal:** snow falling over the video, forever.

1. In `__init__`, replace the empty arrays with `n` random flakes (`self.rng.uniform`, `self.rng.integers`).
2. In `update`, move every flake down by its speed: one line.
3. Fill in `respawn(idx)`: give the selected flakes a new random `x` and a `y` just above the top.
4. At the end of `update`, respawn the flakes whose `y` is past the bottom.

✅ **Done when:** it snows forever, and `--flakes 5000` still runs smoothly.

> 💡 Make big flakes fall faster than small ones: it instantly looks 3D, because near
> things seem to move faster. (Generate `radius` first, then base `speed` on it.)

## Milestone 2: What is "solid"? (10 min)

**Goal:** a black-and-white mask: white where *you* are, black for the empty room.

Fill in `SolidFinder`. **MOG2** builds a statistical model of each background pixel and
marks pixels that don't fit as foreground.

- `cv2.createBackgroundSubtractorMOG2(history=500, varThreshold=32, detectShadows=True)`
- `fg = self.bg.apply(frame, learningRate=rate)`. Values: **255** = foreground, **127** = shadow, 0 = background
- Keep `fg > 200` (no shadows), then clean up with `cv2.morphologyEx`: `MORPH_OPEN` with a 3×3 kernel removes speckles, `MORPH_CLOSE` with something like 11×11 fills holes
- Press **m** to see your mask in the corner

✅ **Done when:** the mask shows a clean white "you" and stays mostly black when you step away.

> 🤔 Look at `main()`: the mask is computed **before** snow is drawn on the frame. What
> would happen the other way round? (Try it!)

## Milestone 3: Landing (15 min) ⭐

**Goal:** flakes stop when they hit you.

1. Add the `stuck` array (all `False` to start).
2. Fill in `solid_at(solid, x, y)`, which looks up the mask for whole arrays of positions.
   Watch out for **[row, column] = [y, x]**, and for flakes above the top of the picture:
   a negative index doesn't crash, it silently reads from the *bottom* of the image!
3. In `update`, only move flakes that aren't stuck: `falling = ~self.stuck`.
4. A falling flake lands if the pixel under its bottom edge (`y + radius`) at its **new**
   position is solid. A landed flake stays where it was, just above the surface.
5. Flakes that *start* inside you (they're "behind" you) should keep falling, otherwise
   snow appears stuck to your face.

✅ **Done when:** snow collects on your head and shoulders, and `resting:` goes up in the top bar.

## Milestone 4: Piling up and falling off (10 min)

**Goal:** real snow behaviour: it piles up, and it falls off when you move.

1. **Piling:** resting snow is solid too! At the start of `update`:
   `solid = solid | self.snow_mask()`. New flakes now land on old ones.
2. **Falling off:** each frame, check that every stuck flake still has something solid
   directly below it (`y + radius + 1`). If not (you moved), un-stick it and it falls again.

✅ **Done when:** you can grow a snowy hat by standing still, then shake your head and watch it tumble.

---

## 🧯 Common pitfalls

| Symptom | Likely cause |
|---|---|
| `IndexError` when flakes are near an edge | Clip indices before looking up the mask: `np.clip(yi, 0, h - 1)`. |
| Snow sticks in mid-air at the very top or bottom | Negative indices wrap around: `mask[-3, x]` reads the 3rd row from the *bottom*. Treat off-screen as "not solid". |
| Snow lands on everything immediately, in mid-air | You're feeding the snowy frame into MOG2, or it hasn't learned the background yet (step out of view, press **b**). |
| Snow lands on your shadow on the wall | You kept the shadow value (127). Use `fg > 200`. |
| You slowly "disappear" from the mask while standing still | MOG2 learns you into the background. Use a tiny `learningRate` (like 0.0005) after the first couple of seconds. |
| The whole picture flashes white in the mask | Auto-exposure changed the brightness. Ignore masks where most pixels are foreground (`mask.mean() > 0.6`). |
| Snow is speckled all over the walls | Noise in the mask: bigger `MORPH_OPEN` kernel, or a higher `varThreshold`. |
| Flakes fall straight through thin things | Fast flakes skip over thin surfaces in one step. Also check a point halfway along the move. |
| `TypeError: only integer scalar arrays...` | Index with integer arrays: `.astype(np.int32)`. |
| An assignment like `self.stuck[falling][hit] = True` silently does nothing | Chained boolean indexing writes into a temporary *copy*. Combine the masks first, then index once: `self.stuck[falling & hit] = True`. |
| It gets slow | Is there a `for` loop over flakes hiding somewhere? 😉 |

---

## 🌟 Stretch goals

**1. Wind.** Add sideways drift: `x += wind * (0.4 + depth)` plus a gentle wobble,
`0.6 * np.sin(phase)`, with a per-flake `phase` that slowly increases. Wrap flakes around
the sides with `% width`. Keys **a** and **d** change the wind.

**2. Depth.** Give each flake a `depth` from 0 (far) to 1 (near) and derive everything from
it: radius, speed, brightness (pass `brightness=` to `render_flakes`) and how much the wind
pushes it.

**3. Snow on the ground.** Treat the bottom row as solid so a snowdrift builds up along the
bottom. Then stop it eating all your snow: make floor snow melt after a few seconds and
respawn at the top. (Keep a `stuck_for` counter per flake.)

**4. Shake it off.** Make key **s** throw off all resting snow. The catch: un-stuck flakes
are touching a surface, so they'll land again straight away. Give each flake a `ghost`
counter: while it's above 0, the flake can't land.

**5. Edge mode.** Instead of MOG2, use `cv2.Canny` edges (dilated a little) as "solid".
Snow then settles on the tops of your monitor, shelves and picture frames, and it needs no
background learning. Toggle it with **e**.

**6. Nicer piles.** Real snow forms mounds, not towers. When a flake lands on *other snow*,
check whether the spot diagonally below-left or below-right is free and, if so, slide it
there instead (sand-pile style).

❄️ *Now go and build a snowman. Out of yourself.*
