"""
Stage 4: write your own chess bot!

A bot is just a function: it gets a chess.Board and returns a chess.Move.
Test your bots with arena.py.
"""

import random

import chess

PIECE_VALUES = {
    chess.PAWN: 1,
    chess.KNIGHT: 3,
    chess.BISHOP: 3,
    chess.ROOK: 5,
    chess.QUEEN: 9,
    chess.KING: 0,
}


def random_bot(board):
    """Plays any legal move. The weakest possible bot (here as an example)."""
    return random.choice(list(board.legal_moves))


def captured_value(board, move):
    """How much is the piece this move captures worth? (0 if it captures nothing)"""
    if board.is_en_passant(move):
        return PIECE_VALUES[chess.PAWN]  # the captured pawn isn't on to_square!
    victim = board.piece_at(move.to_square)
    if victim is None:
        return 0
    return PIECE_VALUES[victim.piece_type]


def greedy_bot(board):
    """Checkmates if it can; otherwise captures the most valuable piece it can."""
    moves = list(board.legal_moves)
    random.shuffle(moves)  # so ties are broken randomly

    for move in moves:
        board.push(move)
        mate = board.is_checkmate()
        board.pop()
        if mate:
            return move

    return max(moves, key=lambda move: captured_value(board, move))


def material(board, color):
    """My pieces' total value minus my opponent's, for `color`."""
    total = 0
    for piece_type, value in PIECE_VALUES.items():
        total += value * len(board.pieces(piece_type, color))
        total -= value * len(board.pieces(piece_type, not color))
    return total


def lookahead_bot(board):
    """For each of my moves, assume the opponent replies as well as they can.
    Pick the move where that 'worst case' is best for me."""
    me = board.turn
    best_moves = []
    best_worst_case = None

    for move in list(board.legal_moves):
        board.push(move)

        if board.is_checkmate():
            board.pop()
            return move  # can't do better than that

        if board.is_game_over():
            worst_case = 0  # stalemate or another draw
        else:
            worst_case = None
            for reply in list(board.legal_moves):
                board.push(reply)
                if board.is_checkmate():
                    score = -1000  # we got mated
                else:
                    score = material(board, me)
                board.pop()
                if worst_case is None or score < worst_case:
                    worst_case = score

        board.pop()

        if best_worst_case is None or worst_case > best_worst_case:
            best_worst_case = worst_case
            best_moves = [move]
        elif worst_case == best_worst_case:
            best_moves.append(move)

    return random.choice(best_moves)