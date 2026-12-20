import random
import time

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
    """Plays any legal move."""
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


# ---------------------------------------------------------------------------
# A funny bot
# ---------------------------------------------------------------------------

def copycat_bot(board):
    """Copies the opponent's last move, mirrored onto its own side of the board.
    If it can't copy (first move of the game, or the copy is illegal), it panics
    and plays a random move."""
    if board.move_stack:
        last = board.peek()
        copy = chess.Move(
            chess.square_mirror(last.from_square),  # e2 -> e7, g1 -> g8, ...
            chess.square_mirror(last.to_square),
            promotion=last.promotion,
        )
        if copy in board.legal_moves:
            return copy
    return random_bot(board)


# ---------------------------------------------------------------------------
# A good bot
# ---------------------------------------------------------------------------

CHECKMATE = 100_000
INFINITY = 1_000_000
MAX_PLY = 64

# Bonus (in centipawns, 1 pawn = 100) for a piece standing on each square.
# Written from White's side with rank 8 at the top, the way you'd see the board.
PIECE_SQUARE_TABLES = {
    chess.PAWN: [
          0,   0,   0,   0,   0,   0,   0,   0,
         50,  50,  50,  50,  50,  50,  50,  50,
         10,  10,  20,  30,  30,  20,  10,  10,
          5,   5,  10,  25,  25,  10,   5,   5,
          0,   0,   0,  20,  20,   0,   0,   0,
          5,  -5, -10,   0,   0, -10,  -5,   5,
          5,  10,  10, -20, -20,  10,  10,   5,
          0,   0,   0,   0,   0,   0,   0,   0,
    ],
    chess.KNIGHT: [
        -50, -40, -30, -30, -30, -30, -40, -50,
        -40, -20,   0,   0,   0,   0, -20, -40,
        -30,   0,  10,  15,  15,  10,   0, -30,
        -30,   5,  15,  20,  20,  15,   5, -30,
        -30,   0,  15,  20,  20,  15,   0, -30,
        -30,   5,  10,  15,  15,  10,   5, -30,
        -40, -20,   0,   5,   5,   0, -20, -40,
        -50, -40, -30, -30, -30, -30, -40, -50,
    ],
    chess.BISHOP: [
        -20, -10, -10, -10, -10, -10, -10, -20,
        -10,   0,   0,   0,   0,   0,   0, -10,
        -10,   0,   5,  10,  10,   5,   0, -10,
        -10,   5,   5,  10,  10,   5,   5, -10,
        -10,   0,  10,  10,  10,  10,   0, -10,
        -10,  10,  10,  10,  10,  10,  10, -10,
        -10,   5,   0,   0,   0,   0,   5, -10,
        -20, -10, -10, -10, -10, -10, -10, -20,
    ],
    chess.KING: [
        -30, -40, -40, -50, -50, -40, -40, -30,
        -30, -40, -40, -50, -50, -40, -40, -30,
        -30, -40, -40, -50, -50, -40, -40, -30,
        -30, -40, -40, -50, -50, -40, -40, -30,
        -20, -30, -30, -40, -40, -30, -30, -20,
        -10, -20, -20, -20, -20, -20, -20, -10,
         20,  20,   0,   0,   0,   0,  20,  20,
         20,  30,  10,   0,   0,  10,  30,  20,
    ],
}


class OutOfTime(Exception):
    pass


def evaluate(board):
    """Material plus position bonuses, in centipawns, for the side to move."""
    score = 0
    for square, piece in board.piece_map().items():
        value = 100 * PIECE_VALUES[piece.piece_type]
        table = PIECE_SQUARE_TABLES.get(piece.piece_type)
        if table:
            # The table is drawn from White's side, so flip it for White's
            # squares (a8 is index 0 in the table but square 56 on the board).
            if piece.color == chess.WHITE:
                value += table[chess.square_mirror(square)]
            else:
                value += table[square]
        score += value if piece.color == chess.WHITE else -value
    return score if board.turn == chess.WHITE else -score


def order_moves(board, moves):
    """Try the most promising moves first (big captures by small pieces,
    promotions). Alpha-beta prunes much more when good moves come first."""
    def guess(move):
        score = 0
        if board.is_capture(move):
            attacker = board.piece_at(move.from_square)
            score += 10 * captured_value(board, move) - PIECE_VALUES[attacker.piece_type]
        if move.promotion:
            score += PIECE_VALUES[move.promotion]
        return score
    return sorted(moves, key=guess, reverse=True)


def quiescence(board, alpha, beta, ply, deadline):
    """At the end of the main search, keep following captures until things
    calm down, so we don't stop in the middle of a trade."""
    if time.time() > deadline:
        raise OutOfTime
    if ply >= MAX_PLY:
        return evaluate(board)

    if board.is_check():
        moves = list(board.legal_moves)  # must deal with the check
        if not moves:
            return -(CHECKMATE - ply)
    else:
        stand_pat = evaluate(board)  # we can usually choose not to capture
        if stand_pat >= beta:
            return beta
        alpha = max(alpha, stand_pat)
        moves = [m for m in board.legal_moves if board.is_capture(m)]

    for move in order_moves(board, moves):
        board.push(move)
        score = -quiescence(board, -beta, -alpha, ply + 1, deadline)
        board.pop()
        if score >= beta:
            return beta
        alpha = max(alpha, score)
    return alpha


def negamax(board, depth, alpha, beta, ply, deadline):
    """The best score the side to move can force, looking `depth` moves ahead.
    alpha = the score we're already sure of; beta = the most the opponent will
    allow. Once a move reaches beta, the opponent would never let us get here,
    so we stop searching this position (that's the 'pruning')."""
    if time.time() > deadline:
        raise OutOfTime
    if board.is_repetition(2) or board.halfmove_clock >= 100:
        return 0  # draw
    if depth == 0:
        return quiescence(board, alpha, beta, ply, deadline)

    moves = list(board.legal_moves)
    if not moves:
        # Checkmate (quicker mates score higher) or stalemate.
        return -(CHECKMATE - ply) if board.is_check() else 0

    for move in order_moves(board, moves):
        board.push(move)
        score = -negamax(board, depth - 1, -beta, -alpha, ply + 1, deadline)
        board.pop()
        if score >= beta:
            return beta
        alpha = max(alpha, score)
    return alpha


def good_bot(board, think_time=2.0):
    """Alpha-beta search with iterative deepening: search 1 move deep, then 2,
    then 3... until think_time seconds run out, then play the best move from
    the deepest search that finished."""
    board = board.copy()  # we may abandon a search half-way, so use a copy
    deadline = time.time() + think_time

    moves = list(board.legal_moves)
    random.shuffle(moves)  # so ties are broken randomly
    moves = order_moves(board, moves)
    if len(moves) == 1:
        return moves[0]
    best_move = moves[0]

    for depth in range(1, MAX_PLY):
        try:
            depth_best, alpha = None, -INFINITY
            for move in moves:
                board.push(move)
                score = -negamax(board, depth - 1, -INFINITY, -alpha, 1, deadline)
                board.pop()
                if score > alpha:
                    alpha, depth_best = score, move
        except OutOfTime:
            break  # keep the result from the last depth that finished

        best_move = depth_best
        moves.remove(best_move)
        moves.insert(0, best_move)  # search it first next time: more pruning
        if alpha >= CHECKMATE - MAX_PLY:
            break  # found a forced mate, no need to look further
    return best_move


# ---------------------------------------------------------------------------
# A dramatic bot
# ---------------------------------------------------------------------------

SAC_BONUS_PER_PAWN = 60   # style points (centipawns) per pawn of material offered
MAX_STYLE_POINTS = 150    # never give up more than 1.5 pawns of real value for style

SAC_LINES = [
    "Take my {piece}! I insist.",
    "Pieces are temporary. Glory is forever.",
    "Who needs a {piece} anyway?",
    "A {piece}? For you? It's nothing. Take it.",
    "Fortune favours the bold!",
    "I've calculated everything. (I have not calculated everything.)",
]


def offered_material(board, move):
    """How much material (in pawns) does this move leave up for grabs?
    0 if the piece lands somewhere safe."""
    piece_type = move.promotion or board.piece_type_at(move.from_square)
    value = PIECE_VALUES[piece_type]
    gained = captured_value(board, move)

    board.push(move)
    attackers = board.attackers(board.turn, move.to_square)  # board.turn = opponent now
    defended = board.is_attacked_by(not board.turn, move.to_square)
    board.pop()

    if not attackers:
        return 0
    if not defended:
        loss = value  # they just take it for free
    else:
        # They take it, we take back: we lose our piece but win their attacker.
        # (Their king can't take a defended piece, so leave it out.)
        attacker_values = [PIECE_VALUES[board.piece_type_at(sq)]
                           for sq in attackers
                           if board.piece_type_at(sq) != chess.KING]
        if not attacker_values:
            return 0
        loss = value - min(attacker_values)
    return max(0, loss - gained)


def sacrifice_bot(board, think_time=2.0, talk=True):
    """Searches like good_bot, but gets 'style points' for offering material.
    It'll happily play a slightly worse move if it gives something away."""
    board = board.copy()
    deadline = time.time() + think_time

    moves = list(board.legal_moves)
    random.shuffle(moves)
    moves = order_moves(board, moves)
    if len(moves) == 1:
        return moves[0]

    style = {move: min(MAX_STYLE_POINTS, SAC_BONUS_PER_PAWN * offered_material(board, move))
             for move in moves}

    # Unlike good_bot we need an exact score for EVERY move (not just the best),
    # so each root move gets a full -INFINITY..INFINITY window.
    scores = None
    for depth in range(1, MAX_PLY):
        try:
            new_scores = {}
            for move in moves:
                board.push(move)
                new_scores[move] = -negamax(board, depth - 1, -INFINITY, INFINITY, 1, deadline)
                board.pop()
        except OutOfTime:
            break
        scores = new_scores
        if max(scores.values()) >= CHECKMATE - MAX_PLY:
            break  # found a forced mate
        moves.sort(key=lambda m: scores[m], reverse=True)

    if scores is None:
        return moves[0]  # out of time before depth 1 even finished

    if max(scores.values()) >= CHECKMATE - MAX_PLY:
        return max(moves, key=lambda m: scores[m])

    choice = max(moves, key=lambda m: scores[m] + style[m])
    if talk and style[choice] > 0:
        piece = chess.piece_name(board.piece_type_at(choice.from_square))
        print(random.choice(SAC_LINES).format(piece=piece))
    return choice