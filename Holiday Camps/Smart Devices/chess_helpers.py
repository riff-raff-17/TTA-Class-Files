"""
chess_helpers.py: the "given" code for the Stockfish Coach project.

Students don't need to edit (or even read) this file. It provides:

    load_engine(skill_level=None)  start Stockfish (skill 0 = weakest, 20 = full strength)
    ChessDisplay                   a pygame window: board, eval bar, arrows, message line
    MATE_SCORE                     the number we use to mean "checkmate is coming"
    format_eval(cp)                turn a centipawn score into text like "+1.3" or "M2"
    label_color(label)             colour for "Best", "Good", ..., "Blunder"
    describe_result(board, ...)    "You win by checkmate!" and friends
    engine_player, play_match      the Stage 4 bot arena
"""

import atexit
import os
import shutil
import time

import chess
import chess.engine
import pygame

# A forced mate is worth more than any normal position. When we turn a score
# into a single number, "mate in 3" becomes MATE_SCORE - 3 (i.e. 9997).
MATE_SCORE = 10_000


# --------------------------------------------------------------------------
# Stockfish
# --------------------------------------------------------------------------

STOCKFISH_LOCATIONS = [
    "/opt/homebrew/bin/stockfish",  # Homebrew on Apple Silicon Macs
    "/usr/local/bin/stockfish",     # Homebrew on Intel Macs
    "/usr/games/stockfish",         # Linux (apt)
    "/usr/bin/stockfish",
]


def find_stockfish():
    """Return the path to the Stockfish program, or raise a helpful error."""
    from_env = os.environ.get("STOCKFISH_PATH")
    if from_env and os.path.isfile(from_env):
        return from_env

    on_path = shutil.which("stockfish")
    if on_path:
        return on_path

    for path in STOCKFISH_LOCATIONS:
        if os.path.isfile(path):
            return path

    raise FileNotFoundError(
        "Couldn't find Stockfish.\n"
        "  On a Mac, install it with:   brew install stockfish\n"
        "  Or point to it yourself:     export STOCKFISH_PATH=/path/to/stockfish"
    )


def load_engine(skill_level=None):
    """Start Stockfish and return the engine.

    skill_level: None for full strength, or 0 (weakest) to 20 (strongest).
    """
    engine = chess.engine.SimpleEngine.popen_uci(find_stockfish())
    atexit.register(_quit_quietly, engine)  # safety net if engine.quit() is forgotten
    if skill_level is not None:
        engine.configure({"Skill Level": int(skill_level)})
    return engine


def _quit_quietly(engine):
    try:
        engine.quit()
    except Exception:
        pass  # already closed


# --------------------------------------------------------------------------
# Small text helpers
# --------------------------------------------------------------------------

def format_eval(cp):
    """Centipawns (White's view) -> short text: "+1.3", "-0.4", "M3", "-M2"."""
    if abs(cp) > MATE_SCORE - 1000:
        moves_to_mate = MATE_SCORE - abs(cp)
        return f"M{moves_to_mate}" if cp > 0 else f"-M{moves_to_mate}"
    return f"{cp / 100:+.1f}"


LABEL_COLORS = {
    "Best": (110, 190, 255),
    "Good": (130, 210, 110),
    "Inaccuracy": (240, 200, 80),
    "Mistake": (240, 140, 50),
    "Blunder": (240, 75, 75),
}


def label_color(label):
    """Colour to show a move label in (falls back to plain white text)."""
    return LABEL_COLORS.get(label, (235, 235, 235))


def describe_result(board, player_color=None):
    """A sentence about how the game ended, or "" if it hasn't."""
    outcome = board.outcome()
    if outcome is None:
        return ""
    reason = outcome.termination.name.replace("_", " ").lower()
    if outcome.winner is None:
        return f"Draw by {reason}."
    if player_color is None:
        winner = "White" if outcome.winner == chess.WHITE else "Black"
        return f"{winner} wins by {reason}."
    if outcome.winner == player_color:
        return f"You win by {reason}!"
    return f"Stockfish wins by {reason}."


# --------------------------------------------------------------------------
# Piece pictures
# --------------------------------------------------------------------------

# Unicode has chess pieces built in. We draw the "solid" shape in the piece's
# colour, then the "outline" shape on top in black, so white pieces get a border.
SOLID_GLYPHS = {
    chess.KING: "\u265A", chess.QUEEN: "\u265B", chess.ROOK: "\u265C",
    chess.BISHOP: "\u265D", chess.KNIGHT: "\u265E", chess.PAWN: "\u265F",
}
OUTLINE_GLYPHS = {
    chess.KING: "\u2654", chess.QUEEN: "\u2655", chess.ROOK: "\u2656",
    chess.BISHOP: "\u2657", chess.KNIGHT: "\u2658", chess.PAWN: "\u2659",
}

PIECE_FONT_FILES = [
    "/System/Library/Fonts/Apple Symbols.ttf",               # macOS
    "/System/Library/Fonts/Supplemental/Arial Unicode.ttf",  # macOS
    "/Library/Fonts/Arial Unicode.ttf",                      # older macOS
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",       # Linux
    "C:/Windows/Fonts/seguisym.ttf",                         # Windows
]
PIECE_FONT_NAMES = ["applesymbols", "arialunicodems", "dejavusans", "segoeuisymbol"]


def find_piece_font(size):
    """Return (font, path) for a font that has all 12 chess symbols, or (None, None)."""
    if not pygame.font.get_init():
        pygame.font.init()
    wanted = "".join(SOLID_GLYPHS.values()) + "".join(OUTLINE_GLYPHS.values())

    def candidate_paths():
        for path in PIECE_FONT_FILES:
            if os.path.isfile(path):
                yield path
        for name in PIECE_FONT_NAMES:  # slower: asks the system font list
            path = pygame.font.match_font(name)
            if path:
                yield path

    for path in candidate_paths():
        try:
            font = pygame.font.Font(path, size)
            metrics = font.metrics(wanted)
        except Exception:
            continue
        # metrics() gives None for any character the font doesn't have
        if metrics and all(m is not None for m in metrics):
            return font, path
    return None, None


# --------------------------------------------------------------------------
# The window
# --------------------------------------------------------------------------

LIGHT_SQUARE = (240, 217, 181)
DARK_SQUARE = (181, 136, 99)
BACKGROUND = (38, 36, 33)
TEXT_COLOR = (235, 235, 235)
WHITE_PIECE = (250, 250, 250)
BLACK_PIECE = (25, 25, 25)

LAST_MOVE_TINT = (205, 210, 80, 110)
SELECTED_TINT = (90, 170, 70, 150)
CHECK_TINT = (230, 50, 50, 150)
MOVE_DOT = (40, 40, 40, 90)
ARROW_COLOR = (40, 130, 250, 175)


class ChessDisplay:
    """A pygame window that shows a chess board.

    Typical use:
        display = ChessDisplay()
        ...
        display.draw(board, selected=..., eval_fill=..., arrow=..., message=...)
        square = display.square_at(event.pos)   # which square was clicked?
    """

    def __init__(self, title="Stockfish Coach", flipped=False, square_size=80, fps=30):
        pygame.init()
        self.sq = square_size
        self.board_px = square_size * 8
        self.bar_w = max(40, square_size // 2)
        self.panel_h = max(56, int(square_size * 0.8))
        self.width = self.bar_w + self.board_px
        self.height = self.board_px + self.panel_h
        self.flipped = flipped  # True = Black at the bottom
        self.fps = fps

        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption(title)
        self.clock = pygame.time.Clock()

        self.coord_font = pygame.font.Font(None, max(14, square_size // 5))
        self.eval_font = pygame.font.Font(None, max(16, square_size // 4))
        self.message_font = pygame.font.Font(None, max(22, square_size * 3 // 8))

        self.piece_font, self.piece_font_path = find_piece_font(int(square_size * 0.8))
        self.piece_images = {
            (color, piece_type): self._make_piece_image(color, piece_type)
            for color in (chess.WHITE, chess.BLACK)
            for piece_type in SOLID_GLYPHS
        }

    # ---------------------------------------------------------------- squares

    def square_rect(self, square):
        """The pygame.Rect on screen for a chess square."""
        file, rank = chess.square_file(square), chess.square_rank(square)
        if self.flipped:
            col, row = 7 - file, rank
        else:
            col, row = file, 7 - rank
        return pygame.Rect(self.bar_w + col * self.sq, row * self.sq, self.sq, self.sq)

    def square_at(self, pos):
        """Which chess square is at this (x, y) pixel position? None if off the board."""
        x, y = pos
        x -= self.bar_w
        if not (0 <= x < self.board_px and 0 <= y < self.board_px):
            return None
        col, row = x // self.sq, y // self.sq
        if self.flipped:
            file, rank = 7 - col, row
        else:
            file, rank = col, 7 - row
        return chess.square(file, rank)

    # ---------------------------------------------------------------- drawing

    def draw(self, board, selected=None, eval_fill=None, eval_text="",
             arrow=None, message="", message_color=None):
        """Redraw everything and show it.

        board          the chess.Board to show
        selected       a square to highlight (and show that piece's legal moves)
        eval_fill      0.0 (Black winning) .. 0.5 (equal) .. 1.0 (White winning); None hides the bar
        eval_text      small text on the bar, e.g. "+1.3"
        arrow          a chess.Move to draw as an arrow (e.g. the move you should have played)
        message        text for the bottom panel ("\\n" for a second line)
        message_color  (r, g, b) colour for the message
        """
        self.screen.fill(BACKGROUND)
        self._draw_squares(board, selected)
        self._draw_pieces(board)
        if arrow is not None:
            self._draw_arrow(arrow)
        self._draw_eval_bar(eval_fill, eval_text)
        self._draw_message(message, message_color or TEXT_COLOR)
        pygame.display.flip()
        self.clock.tick(self.fps)

    def _tint(self, square, rgba):
        overlay = pygame.Surface((self.sq, self.sq), pygame.SRCALPHA)
        overlay.fill(rgba)
        self.screen.blit(overlay, self.square_rect(square))

    def _draw_squares(self, board, selected):
        for square in chess.SQUARES:
            file, rank = chess.square_file(square), chess.square_rank(square)
            color = DARK_SQUARE if (file + rank) % 2 == 0 else LIGHT_SQUARE
            pygame.draw.rect(self.screen, color, self.square_rect(square))

        if board.move_stack:
            last = board.peek()
            self._tint(last.from_square, LAST_MOVE_TINT)
            self._tint(last.to_square, LAST_MOVE_TINT)

        if board.is_check():
            king = board.king(board.turn)
            if king is not None:
                self._tint(king, CHECK_TINT)

        if selected is not None:
            self._tint(selected, SELECTED_TINT)

        self._draw_coordinates()

        if selected is not None:
            targets = {m.to_square for m in board.legal_moves if m.from_square == selected}
            for target in targets:
                overlay = pygame.Surface((self.sq, self.sq), pygame.SRCALPHA)
                center = (self.sq // 2, self.sq // 2)
                if board.piece_at(target) is None:
                    pygame.draw.circle(overlay, MOVE_DOT, center, self.sq // 7)
                else:  # a capture: draw a ring instead of a dot
                    pygame.draw.circle(overlay, MOVE_DOT, center, self.sq // 2 - 2, max(3, self.sq // 14))
                self.screen.blit(overlay, self.square_rect(target))

    def _draw_coordinates(self):
        bottom_rank = 7 if self.flipped else 0
        left_file = 7 if self.flipped else 0
        for i in range(8):
            file_square = chess.square(i, bottom_rank)
            rect = self.square_rect(file_square)
            color = LIGHT_SQUARE if (i + bottom_rank) % 2 == 0 else DARK_SQUARE
            text = self.coord_font.render(chess.FILE_NAMES[i], True, color)
            self.screen.blit(text, (rect.right - text.get_width() - 3, rect.bottom - text.get_height() - 2))

            rank_square = chess.square(left_file, i)
            rect = self.square_rect(rank_square)
            color = LIGHT_SQUARE if (left_file + i) % 2 == 0 else DARK_SQUARE
            text = self.coord_font.render(chess.RANK_NAMES[i], True, color)
            self.screen.blit(text, (rect.left + 3, rect.top + 2))

    def _make_piece_image(self, color, piece_type):
        image = pygame.Surface((self.sq, self.sq), pygame.SRCALPHA)
        center = (self.sq // 2, self.sq // 2)
        fill = WHITE_PIECE if color == chess.WHITE else BLACK_PIECE

        if self.piece_font is not None:
            solid = self.piece_font.render(SOLID_GLYPHS[piece_type], True, fill)
            outline = self.piece_font.render(OUTLINE_GLYPHS[piece_type], True, BLACK_PIECE)
            # Centre on the visible part of the glyph, not its whole text box
            bounds = solid.get_bounding_rect()
            offset = (center[0] - bounds.centerx, center[1] - bounds.centery)
            image.blit(solid, offset)
            image.blit(outline, offset)
        else:
            # No chess font on this computer: draw a lettered disc instead
            radius = int(self.sq * 0.36)
            pygame.draw.circle(image, fill, center, radius)
            pygame.draw.circle(image, (90, 90, 90), center, radius, 2)
            letter_color = BLACK_PIECE if color == chess.WHITE else WHITE_PIECE
            font = pygame.font.Font(None, int(self.sq * 0.55))
            letter = font.render(chess.piece_symbol(piece_type).upper(), True, letter_color)
            image.blit(letter, letter.get_rect(center=center))
        return image

    def _draw_pieces(self, board):
        for square, piece in board.piece_map().items():
            image = self.piece_images[(piece.color, piece.piece_type)]
            self.screen.blit(image, self.square_rect(square))

    def _draw_arrow(self, move):
        start = pygame.Vector2(self.square_rect(move.from_square).center)
        end = pygame.Vector2(self.square_rect(move.to_square).center)
        if start == end:
            return
        direction = (end - start).normalize()
        side = pygame.Vector2(-direction.y, direction.x)

        shaft_half = self.sq * 0.07
        head_len = self.sq * 0.38
        head_half = self.sq * 0.22
        neck = end - direction * head_len

        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        shaft = [start + side * shaft_half, neck + side * shaft_half,
                 neck - side * shaft_half, start - side * shaft_half]
        head = [end, neck + side * head_half, neck - side * head_half]
        pygame.draw.polygon(overlay, ARROW_COLOR, shaft)
        pygame.draw.polygon(overlay, ARROW_COLOR, head)
        self.screen.blit(overlay, (0, 0))

    def _draw_eval_bar(self, fill, text):
        bar = pygame.Rect(0, 0, self.bar_w, self.board_px)
        if fill is None:
            pygame.draw.rect(self.screen, (70, 68, 64), bar)
            return
        fill = min(1.0, max(0.0, fill))
        white_h = int(fill * self.board_px)

        pygame.draw.rect(self.screen, (45, 45, 45), bar)
        if self.flipped:  # White's part grows down from the top
            white_rect = pygame.Rect(0, 0, self.bar_w, white_h)
        else:             # White's part grows up from the bottom
            white_rect = pygame.Rect(0, self.board_px - white_h, self.bar_w, white_h)
        pygame.draw.rect(self.screen, (238, 238, 238), white_rect)
        mid = self.board_px // 2
        pygame.draw.line(self.screen, (200, 60, 60), (0, mid), (self.bar_w - 1, mid), 1)

        if text:
            white_ahead = fill >= 0.5
            label = self.eval_font.render(text, True, (30, 30, 30) if white_ahead else (230, 230, 230))
            white_at_bottom = not self.flipped
            at_bottom = white_ahead == white_at_bottom
            y = self.board_px - label.get_height() - 4 if at_bottom else 4
            self.screen.blit(label, ((self.bar_w - label.get_width()) // 2, y))

    def _draw_message(self, message, color):
        top = self.board_px
        lines = str(message).split("\n")[:2]
        line_h = self.message_font.get_linesize()
        y = top + (self.panel_h - line_h * len(lines)) // 2
        for line in lines:
            text = self.message_font.render(line, True, color)
            self.screen.blit(text, (self.bar_w + 12, y))
            y += line_h

    # ---------------------------------------------------------------- waiting

    def check_for_quit(self):
        """Handle window events; exits the program if the window was closed."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.close()
                raise SystemExit

    def pause(self, seconds):
        """Wait without freezing the window."""
        end = time.time() + seconds
        while time.time() < end:
            self.check_for_quit()
            self.clock.tick(self.fps)

    def wait_for_close(self):
        """Keep the window open (showing what was last drawn) until it's closed."""
        while True:
            self.check_for_quit()
            pygame.display.flip()
            self.clock.tick(self.fps)

    def close(self):
        pygame.quit()


# --------------------------------------------------------------------------
# Stage 4: the bot arena
# --------------------------------------------------------------------------
# A "player" is any function that takes a chess.Board and returns a chess.Move.

def engine_player(engine, think_time=0.05, name="Stockfish"):
    """Wrap a Stockfish engine as a player function."""
    def play(board):
        return engine.play(board, chess.engine.Limit(time=think_time)).move
    play.__name__ = name
    return play


def player_name(player):
    return getattr(player, "__name__", "player")


def play_game(white, black, display=None, delay=0.2, max_plies=300):
    """Play one game between two player functions.

    Returns (result, reason, board) where result is "1-0", "0-1" or "1/2-1/2".
    """
    board = chess.Board()
    players = {chess.WHITE: white, chess.BLACK: black}
    title = f"{player_name(white)} (White) vs {player_name(black)} (Black)"

    if display is not None:
        display.draw(board, message=title)
        display.pause(delay)

    while not board.is_game_over():
        if board.ply() >= max_plies:
            return "1/2-1/2", f"move limit ({max_plies // 2} moves)", board

        mover = players[board.turn]
        move = mover(board.copy())  # a copy, so a buggy bot can't mess up the real game
        if move is None or move not in board.legal_moves:
            result = "0-1" if board.turn == chess.WHITE else "1-0"
            return result, f"{player_name(mover)} tried an illegal move: {move}", board

        board.push(move)
        if display is not None:
            display.draw(board, message=f"{title}\nmove {board.fullmove_number}")
            display.pause(delay)

    reason = board.outcome().termination.name.replace("_", " ").lower()
    return board.result(), reason, board


def play_match(player_a, player_b, games=4, display=None, delay=0.2):
    """Play several games, swapping colours each game. Returns player_a's score."""
    score = {"wins": 0, "losses": 0, "draws": 0}
    name_a, name_b = player_name(player_a), player_name(player_b)

    for game in range(games):
        a_is_white = game % 2 == 0
        white, black = (player_a, player_b) if a_is_white else (player_b, player_a)
        result, reason, board = play_game(white, black, display, delay)

        if result == "1/2-1/2":
            score["draws"] += 1
        elif (result == "1-0") == a_is_white:
            score["wins"] += 1
        else:
            score["losses"] += 1

        tally = f"{name_a}: {score['wins']} W  {score['losses']} L  {score['draws']} D"
        print(f"Game {game + 1}: {player_name(white)} vs {player_name(black)}  {result}  ({reason})")
        if display is not None:
            display.draw(board, message=f"Game {game + 1}: {result} ({reason})\n{tally}")
            display.pause(2.0)

    print(f"\nFinal score for {name_a} vs {name_b}: "
          f"{score['wins']} wins, {score['losses']} losses, {score['draws']} draws")
    return score
