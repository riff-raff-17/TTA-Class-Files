"""
Run this before class:   python3 check_setup.py

It checks Python, the two packages, Stockfish and the chess-piece font,
then opens the board window for a few seconds. Every line should say OK.
"""

import sys

problems = []


def ok(message):
    print(f"  OK    {message}")


def fail(message, fix):
    print(f"  FAIL  {message}\n        fix: {fix}")
    problems.append(message)


print("Checking your setup...\n")

# 1. Python version
version = ".".join(str(n) for n in sys.version_info[:3])
if sys.version_info >= (3, 9):
    ok(f"Python {version}")
else:
    fail(f"Python {version} is too old (need 3.9+)", "brew install python")

# 2. Packages
try:
    import chess
    import chess.engine
    ok(f"python-chess {chess.__version__}")
except ImportError:
    chess = None
    fail("python-chess is not installed", "pip install chess")

try:
    import pygame
    ok(f"pygame {pygame.version.ver}")
except ImportError:
    pygame = None
    fail("pygame is not installed",
         "pip install pygame   (if that fails on a very new Python, try: pip install pygame-ce)")

# 3. Stockfish (needs python-chess to talk to it)
if chess is not None and pygame is not None:
    import chess_helpers

    try:
        path = chess_helpers.find_stockfish()
        engine = chess_helpers.load_engine()
        name = engine.id.get("name", "Stockfish")
        info = engine.analyse(chess.Board(), chess.engine.Limit(depth=10))
        best = info["pv"][0]
        engine.quit()
        ok(f"{name} at {path} (suggests {best.uci()} from the start)")
    except FileNotFoundError:
        fail("Stockfish not found", "brew install stockfish")
    except Exception as error:
        fail(f"Stockfish found but didn't run properly: {error}",
             "brew reinstall stockfish")

    # 4. Font with chess symbols
    pygame.font.init()
    font, font_path = chess_helpers.find_piece_font(48)
    if font is not None:
        ok(f"chess symbols found in {font_path}")
    else:
        print("  NOTE  no font with chess symbols, so pieces will be lettered circles (still works)")

# 5. The window itself
if not problems:
    print("\nOpening the board window for 4 seconds...")
    display = chess_helpers.ChessDisplay(title="Setup check")
    board = chess.Board()
    display.draw(board, eval_fill=0.5, eval_text="+0.0",
                 arrow=chess.Move.from_uci("e2e4"), message="Setup OK! See you in class.")
    display.pause(4)
    display.close()
    print("\nAll good! You're ready.")
else:
    print(f"\n{len(problems)} thing(s) to fix before class (see the 'fix:' lines above).")
    sys.exit(1)
