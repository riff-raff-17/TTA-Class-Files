import math
import random
import time

import cv2
import numpy as np

WIDTH = 800
HEIGHT = 600
WINDOW = "Lesson 4"
GAME_SECONDS = 30

WHITE = (255, 255, 255)
RED = (60, 60, 230)
GREEN = (80, 200, 80)
YELLOW = (40, 210, 240)
AMBER = (0, 130, 230)
BLUE = (230, 140, 40)
PURPLE = (200, 80, 180)
STEEL = (170, 150, 120)
GREY = (110, 110, 110)
FONT = cv2.FONT_HERSHEY_SIMPLEX
TOP = 60  # dots stay below the score line

# Every kind of dot starts from these settings...
DEFAULTS = {
    "color": RED,
    "shape": "circle",  # "circle", "square" or "diamond"
    "points": 1,  # added to the score when the dot is cleared
    "seconds": 0,  # added to the timer when the dot is cleared
    "size": 1.0,  # multiplier! 
    "life": 1.0,  # how long it lasts
    "hits": 1,  # clicks needed to clear it
    "move": None,  # None, "bounce" or "flee"
    "speed": 0,  # pixels moved each frame
    "flee_distance": 0,  # a "flee" dot runs when the mouse is this close
    "miss": True,  # does letting it vanish count as a miss?
    "label": "",  # text drawn in the middle
    "chance": 1,  # how often it appears
}

# ...and each kind only lists the settings it changes. To make your own
# kind of dot, add a line here.
TARGETS = {
    "normal": {"chance": 8},
    "gold": {"color": AMBER, "shape": "diamond", "points": 6, "size": 0.7, 
             "life": 0.6, "miss": False, "chance": 2},
    "armored": {"color": STEEL, "shape": "square", "points": 2, "size": 1.2,
                "life": 1.5, "hits": 3, "chance": 2},
    "mover": {"color": GREEN, "points": 2, "size": 0.8, "life": 1.5,
              "move": "bounce", "speed": 4, "chance": 2},
    "bomb": {"color": GREY, "points": -3, "label": "X", "miss": False,
             "chance": 1},
    # Runs away when the mouse gets close
    "shy": {"color": PURPLE, "points": 3, "size": 0.8, "life": 1.5,
            "move": "flee", "speed": 5, "flee_distance": 120, "chance": 2},
    # Gives you extra time instead of points
    "clock": {"color": BLUE, "points": 0, "seconds": 3, "label": "+3",
              "miss": False, "chance": 1},
}

# The mouse callback only writes down what happened; the main loop decides
# what it means. Keeping game rules in one place makes them easier to follow.
clicks = []
mouse = (0, 0)


def on_mouse(event, x, y, flags, param):
    # OpenCV calls this for every mouse event in the window
    global mouse
    mouse = (x, y)
    if event == cv2.EVENT_LBUTTONDOWN:
        clicks.append((x, y))


def is_hit(point, centre, radius, shape="circle"):
    """True if point is inside the circle (its distance from the centre is
    at most the radius)."""
    dx = abs(point[0] - centre[0])
    dy = abs(point[1] - centre[1])
    if shape == "square":
        return dx <= radius and dy <= radius
    if shape == "diamond":
        return dx + dy <= radius
    return math.dist(point, centre) <= radius


def draw_shape(canvas, shape, centre, radius, color, thickness):
    x, y = centre
    if shape == "square":
        cv2.rectangle(canvas, (x - radius, y - radius), (x + radius, y + radius),
                    color, thickness, cv2.LINE_AA)
    elif shape == "diamond":
        corners = np.array([(x, y - radius), (x + radius, y),
                            (x, y + radius), (x - radius, y)], np.int32)
        if thickness == cv2.FILLED:
            cv2.fillPoly(canvas, [corners], color, cv2.LINE_AA)
        else:
            cv2.polylines(canvas, [corners], True, color, thickness, cv2.LINE_AA)
    else:
        cv2.circle(canvas, centre, radius, color, thickness, cv2.LINE_AA)

def draw_label(canvas, text, center):
    (w, h), _ = cv2.getTextSize(text, FONT, 0.7, 2)
    cv2.putText(canvas, text, (center[0] - w // 2, center[1] + h // 2),
                FONT, 0.7, WHITE, 2, cv2.LINE_AA)

def pick_kind():
    if random.random() * 100 < cv2.getTrackbarPos("Bombs %", WINDOW):
        name = "bomb"
    else:
        chances = {n: TARGETS[n].get("chance", DEFAULTS["chance"]) for n in TARGETS}
        name = random.choices(list(chances), list(chances.values()))[0]
    kind = {**DEFAULTS, **TARGETS[name], "name": name}
    kind["hits_left"] = kind["hits"]
    angle = random.uniform(0, 2 * math.pi)
    kind["velocity"] = (round(math.cos(angle) * kind["speed"]),
                        round(math.sin(angle) * kind["speed"]))
    return kind

def kind_radius(kind, radius):
    return max(6, int(radius * kind["size"]))

def new_dot(radius):
    kind = pick_kind()
    radius = kind_radius(kind, radius)
    # Random, but kept fully inside the window
    x = random.randint(radius, WIDTH - radius)
    y = random.randint(radius + TOP, HEIGHT - radius)  # below the score
    return (x, y), time.perf_counter(), kind

def move_dot(dot, kind, radius):
    x, y = dot
    if kind["move"] == "bounce":
        vx, vy = kind["velocity"]
        if not radius <= x + vx <= WIDTH - radius:
            vx = -vx
        if not TOP + radius <= y + vy <= HEIGHT - radius:
            vy = -vy
        kind["velocity"] = (vx, vy)
        x, y = x + vx, y + vy
    elif kind["move"] == "flee":
        away = math.dist(mouse, dot)
        if 0 < away < kind["flee_distance"]:
            x += round((x - mouse[0]) / away * kind["speed"])
            y += round((y - mouse[1]) / away * kind["speed"])
    x = min(max(x, radius), WIDTH - radius)
    y = min(max(y, TOP + radius), HEIGHT - radius)
    return (x, y)


cv2.namedWindow(WINDOW)
cv2.setMouseCallback(WINDOW, on_mouse)
# A trackbar is a slider: name, window, starting value, highest value, and a
# function to call when it moves (we read it each frame instead)
cv2.createTrackbar("Size", WINDOW, 40, 100, lambda value: None)
cv2.createTrackbar("Seconds x10", WINDOW, 15, 50, lambda value: None)
cv2.createTrackbar("Bombs %", WINDOW, 10, 50, lambda value: None)

score = 0
misses = 0
best = 0  # kept when you press r, so it lasts the whole session
radius = 40
dot, dot_born, kind = new_dot(radius)
game_start = time.perf_counter()

while True:
    # Trackbars start at 0, which would make an invisible or instant dot
    radius = max(10, cv2.getTrackbarPos("Size", WINDOW))
    lifetime = max(3, cv2.getTrackbarPos("Seconds x10", WINDOW)) / 10
    now = time.perf_counter()
    time_left = GAME_SECONDS - (now - game_start)
    playing = time_left > 0

    if playing:
        for click in clicks:
            if is_hit(click, dot, kind_radius(kind, radius), kind["shape"]):
                kind["hits_left"] -= 1
                if kind["hits_left"] <= 0:
                    score += kind["points"]
                    game_start += kind["seconds"]
                    dot, dot_born, kind = new_dot(radius)
        if now - dot_born > lifetime * kind["life"]:
            if kind["miss"]:
                misses += 1
            dot, dot_born, kind = new_dot(radius)
        dot = move_dot(dot, kind, kind_radius(kind, radius))
    else:
        best = max(best, score)
    clicks.clear()

    canvas = np.zeros((HEIGHT, WIDTH, 3), np.uint8)
    if playing:
        size = kind_radius(kind, radius)
        shape = kind["shape"]
        # The dot shrinks as its time runs out
        left = 1 - (now - dot_born) / (lifetime * kind["life"])
        draw_shape(canvas, shape, dot, size, kind["color"], cv2.FILLED)
        draw_shape(canvas, shape, dot, int(size * left), YELLOW, 2)
        # Armored dots show how many clicks they still need
        if kind["hits"] > 1:
            draw_label(canvas, str(kind["hits_left"]), dot)
        elif kind["label"]:
            draw_label(canvas, kind["label"], dot)
        # Highlight the dot when the mouse is over it
        if is_hit(mouse, dot, size, shape):
            draw_shape(canvas, shape, dot, size + 6, WHITE, 2)
        status = f"Score {score}   Missed {misses}   Time {time_left:.0f}"
        cv2.putText(canvas, status, (20, 40), FONT, 1, WHITE, 2, cv2.LINE_AA)
    else:
        cv2.putText(canvas, "Time's up!", (250, 250), FONT, 2, YELLOW, 3, cv2.LINE_AA)
        result = f"Score {score}   Missed {misses}"
        cv2.putText(canvas, result, (250, 320), FONT, 1, WHITE, 2, cv2.LINE_AA)
        cv2.putText(canvas, f"Best {best}", (250, 365), FONT, 1, YELLOW, 2, cv2.LINE_AA)
        cv2.putText(canvas, "r: again", (250, 420), FONT, 0.8, GREEN, 2, cv2.LINE_AA)
    cv2.imshow(WINDOW, canvas)

    key = cv2.waitKey(16) & 0xFF  # about 60 frames a second
    if key in (ord("q"), 27):
        break
    if key == ord("r"):
        score = 0
        misses = 0
        dot, dot_born, kind = new_dot(radius)
        game_start = time.perf_counter()
    if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
        break

cv2.destroyAllWindows()