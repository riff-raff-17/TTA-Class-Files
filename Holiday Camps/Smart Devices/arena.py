"""
Stage 4: the arena. Watch your bot play!

Run with:   python3 arena.py

Change CHALLENGER and OPPONENT below to set up different matches.
"""

from chess_helpers import ChessDisplay, engine_player, load_engine, play_match

from bots import greedy_bot, lookahead_bot, random_bot
# To try the finished versions instead:
# from bots_solution import greedy_bot, lookahead_bot, random_bot

GAMES = 4               # colours swap every game
DELAY = 0.15            # seconds between moves (0 = as fast as possible)
STOCKFISH_SKILL = 0     # 0 = weakest Stockfish

CHALLENGER = greedy_bot
OPPONENT = random_bot   # or "stockfish" for the final boss


def main():
    display = ChessDisplay(title="Bot Arena")
    engine = None

    opponent = OPPONENT
    if opponent == "stockfish":
        engine = load_engine(skill_level=STOCKFISH_SKILL)
        opponent = engine_player(engine, name=f"Stockfish (skill {STOCKFISH_SKILL})")

    play_match(CHALLENGER, opponent, games=GAMES, display=display, delay=DELAY)

    if engine is not None:
        engine.quit()
    display.wait_for_close()


if __name__ == "__main__":
    main()
