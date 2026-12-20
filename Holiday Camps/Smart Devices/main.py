"""
Stockfish Coach: the file we write together.

Run with:   uv run main.py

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
    move = chess.Move(from_square, to_square)

    # A pawn reaching the last rank has to promote: always pick a queen
    piece = board.piece_at(from_square)
    if piece is not None and piece.piece_type == chess.PAWN:
        if chess.square_rank(to_square) in (0, 7):
            move = chess.Move(from_square, to_square, promotion=chess.QUEEN)

    if move in board.legal_moves:
        return move
    return None


# --------------------------------------------------------------------------
# Stage 2: the evaluation bar
# --------------------------------------------------------------------------

def evaluate(coach, board):
    """How good is this position for White? In centipawns (100 = one pawn)."""
    info = coach.analyse(board, chess.engine.Limit(depth=COACH_DEPTH))
    # info["score"] is from the point of view of whoever is to move.
    # .white() turns it to White's view; .score(mate_score=...) turns
    # "mate in 3" into a plain (very big) number so we can do maths with it.
    return info["score"].white().score(mate_score=MATE_SCORE)


def score_to_fill(cp):
    """Turn centipawns into a bar fill: 0.0 = Black winning, 1.0 = White winning."""
    cp = max(-1000, min(1000, cp))  # 10 pawns ahead is "totally winning"
    return 0.5 + cp / 2000


# --------------------------------------------------------------------------
# Stage 3: the coach
# --------------------------------------------------------------------------

def classify(cp_loss):
    """Name a move by how many centipawns it threw away."""
    if cp_loss == 0:
        return "Brilliant!"
    if cp_loss < 10:
        return "Excellent!"
    if cp_loss < 50:
        return "Good"
    if cp_loss < 100:
        return "Inaccuracy"
    if cp_loss < 300:
        return "Mistake"
    return "Blunder"


def grade_move(coach, board, move):
    """Grade a move BEFORE it is played. Returns (label, cp_loss, best_move)."""
    limit = chess.engine.Limit(depth=COACH_DEPTH)
    mover = board.turn

    before = coach.analyse(board, limit)
    best_move = before["pv"][0]
    if move == best_move:
        return "Best", 0, best_move
    score_before = before["score"].pov(mover).score(mate_score=MATE_SCORE)

    board.push(move)  # try the move...
    after = coach.analyse(board, limit)
    board.pop()  # ...and take it back again
    score_after = after["score"].pov(mover).score(mate_score=MATE_SCORE)

    cp_loss = max(0, score_before - score_after)
    return classify(cp_loss), cp_loss, best_move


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

            elif event.type == pygame.KEYDOWN and event.key == pygame.K_u:
                if board.turn == PLAYER_COLOR and len(board.move_stack) >= 2:
                    board.pop()  # Stockfish's reply
                    board.pop()  # your move
                    selected = None  # keep the arrow: it shows the better move from here
                    eval_cp = evaluate(coach, board)
                    message, message_color = "Try again!", None

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:  # left click only
                if board.turn != PLAYER_COLOR or board.is_game_over():
                    continue
                square = display.square_at(event.pos)
                if square is None:
                    continue

                if selected is None:
                    # First click: pick up one of our own pieces
                    piece = board.piece_at(square)
                    if piece is not None and piece.color == PLAYER_COLOR:
                        selected = square
                else:
                    # Second click: try to move there
                    move = try_move(board, selected, square)
                    if move is None:
                        # Not a legal move. Clicked another of our pieces? Switch to it.
                        piece = board.piece_at(square)
                        if piece is not None and piece.color == PLAYER_COLOR:
                            selected = square
                        else:
                            selected = None
                        continue

                    label, cp_loss, best_move = grade_move(coach, board, move)
                    board.push(move)
                    selected = None
                    eval_cp = evaluate(coach, board)

                    message_color = label_color(label)
                    if label in ("Best", "Good"):
                        message, arrow = f"{move.uci()}: {label}!", None
                    else:
                        message = (f"{move.uci()}: {label} (-{cp_loss / 100:.1f} pawns). "
                                   f"Better was {best_move.uci()}\nPress U to take it back.")
                        arrow = best_move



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
            result = opponent.play(board, chess.engine.Limit(time=OPPONENT_THINK_TIME))
            board.push(result.move)
            # TODO (Stage 2): update eval_cp

    opponent.quit()
    coach.quit()
    display.close()


if __name__ == "__main__":
    main()
