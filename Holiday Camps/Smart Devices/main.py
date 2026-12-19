"""
Stockfish Coach: the file we write together.

Run with:   python3 main.py

Work through the TODOs stage by stage. The program runs at every stage;
each stage just makes it do more.

    Stage 1  make moves and let Stockfish reply
    Stage 2  the evaluation bar
    Stage 3  the coach: grade every move you make
"""

import chess
import chess.engine
import pygame

from chess_helpers import (ChessDisplay, MATE_SCORE, describe_result,
                           format_eval, label_color, load_engine)

PLAYER_COLOR = chess.WHITE   # change to chess.BLACK to play the other side
OPPONENT_SKILL = 3           # 0 (weakest) to 20 (full strength)
OPPONENT_THINK_TIME = 0.2    # seconds per move
COACH_DEPTH = 12             # how many moves ahead the coach looks


# --------------------------------------------------------------------------
# Stage 1: making moves
# --------------------------------------------------------------------------

def try_move(board, from_square, to_square):
    """Return the legal move from from_square to to_square, or None if there isn't one."""
    # TODO (Stage 1)
    #   - build a chess.Move from the two squares
    #   - check it's in board.legal_moves
    #   - watch out: a pawn reaching the last rank needs promotion=chess.QUEEN
    return None


# --------------------------------------------------------------------------
# Stage 2: the evaluation bar
# --------------------------------------------------------------------------

def evaluate(coach, board):
    """How good is this position for White? In centipawns (100 = one pawn)."""
    # TODO (Stage 2)
    #   - ask the coach: coach.analyse(board, chess.engine.Limit(depth=COACH_DEPTH))
    #   - the result is a dict; look at info["score"]
    #   - get White's point of view, then a plain number (hint: mate_score=MATE_SCORE)
    return 0


def score_to_fill(cp):
    """Turn centipawns into a bar fill: 0.0 = Black winning, 1.0 = White winning."""
    # TODO (Stage 2)
    return 0.5


# --------------------------------------------------------------------------
# Stage 3: the coach
# --------------------------------------------------------------------------

def classify(cp_loss):
    """Name a move by how many centipawns it threw away.

    Under 50: "Good",  50+: "Inaccuracy",  100+: "Mistake",  300+: "Blunder"
    """
    # TODO (Stage 3)
    return "Good"


def grade_move(coach, board, move):
    """Grade a move BEFORE it is played. Returns (label, cp_loss, best_move)."""
    # TODO (Stage 3)
    #   - analyse the position now: what's the best move, and how good is it
    #     for the player about to move? (hint: .pov(board.turn))
    #   - if they're playing the best move, it's "Best"
    #   - otherwise push the move, analyse again (same point of view!), pop it
    #   - the loss is score_before - score_after
    return "Good", 0, None


# --------------------------------------------------------------------------
# The game loop
# --------------------------------------------------------------------------

def main():
    board = chess.Board()
    display = ChessDisplay(flipped=(PLAYER_COLOR == chess.BLACK))
    opponent = load_engine(skill_level=OPPONENT_SKILL)
    coach = load_engine()  # full strength: this one gives advice

    selected = None       # the square of the piece we picked up, if any
    eval_cp = 0           # current evaluation, White's point of view
    arrow = None          # the coach's suggestion, shown after a bad move
    message = "Your move!"
    message_color = None

    running = True
    while running:
        # ---- 1. handle clicks and keys
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN and event.key == pygame.K_n:
                board.reset()
                selected, arrow, eval_cp = None, None, 0
                message, message_color = "New game. Your move!", None

            # TODO (Stage 3 bonus): press U to take back your move and Stockfish's reply

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:  # left click only
                if board.turn != PLAYER_COLOR or board.is_game_over():
                    continue
                square = display.square_at(event.pos)
                if square is None:
                    continue

                # TODO (Stage 1)
                #   First click: if it's one of our pieces, remember it in `selected`.
                #   Second click: use try_move(). If it's legal, push it.
                #   (Stage 2: update eval_cp after the move)
                #   (Stage 3: grade the move BEFORE pushing it; set message, message_color, arrow)

        if not running:
            break

        # ---- 2. draw
        if board.is_game_over():
            message, message_color = describe_result(board, PLAYER_COLOR) + "  (N = new game)", None
        display.draw(board, selected=selected,
                     eval_fill=score_to_fill(eval_cp), eval_text=format_eval(eval_cp),
                     arrow=arrow, message=message, message_color=message_color)

        # ---- 3. Stockfish's turn
        if board.turn != PLAYER_COLOR and not board.is_game_over():
            pass
            # TODO (Stage 1): ask `opponent` for a move and push it
            #   opponent.play(board, chess.engine.Limit(time=OPPONENT_THINK_TIME))
            # TODO (Stage 2): update eval_cp

    opponent.quit()
    coach.quit()
    display.close()


if __name__ == "__main__":
    main()
