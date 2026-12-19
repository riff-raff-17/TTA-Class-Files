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


def greedy_bot(board):
    """Checkmates if it can; otherwise captures the most valuable piece it can."""
    # TODO
    #   - loop over board.legal_moves
    #   - what's on move.to_square? (board.piece_at) How much is it worth?
    #   - bonus: push each move and check board.is_checkmate(), then pop it
    return random_bot(board)


def material(board, color):
    """My pieces' total value minus my opponent's, for `color`."""
    # TODO
    #   hint: len(board.pieces(chess.QUEEN, color)) counts that colour's queens
    return 0


def lookahead_bot(board):
    """For each of my moves, assume the opponent replies as well as they can.
    Pick the move where that 'worst case' is best for me."""
    # TODO
    #   for each move: push it
    #       for each reply: push it, score material(board, me), pop it
    #       the worst case is the lowest of those scores
    #   pop it, and remember the move with the best worst case
    #   hint: use list(board.legal_moves) when you push/pop inside the loop
    return random_bot(board)
