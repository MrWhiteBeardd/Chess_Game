import pygame
import chess
import random
import sys
import os
import math

# Initialize pygame
pygame.init()

# --- CONFIGURATION ---
WIDTH, HEIGHT = 800, 900
BOARD_SIZE = 800
SQUARE_SIZE = BOARD_SIZE // 8
FPS = 60

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (128, 128, 128)
LIGHT_SQUARE = (240, 217, 181)
DARK_SQUARE = (181, 136, 99)
HIGHLIGHT = (186, 202, 68)
LAST_MOVE = (205, 210, 106)
VALID_MOVE = (130, 170, 80)
CHECK_HIGHLIGHT = (231, 76, 60)

# --- PIECE IMAGES CLASS ---
class PieceImages:
    def __init__(self):
        self.pieces = {}
        self.load_images()
    
    def load_images(self):
        """Load piece images from pieces folder"""
        script_dir = os.path.dirname(os.path.abspath(__file__))
        piece_dir = os.path.join(script_dir, "pieces")
        
        if not os.path.exists(piece_dir):
            print(f"Warning: Pieces folder not found at: {piece_dir}")
            for color in ['w', 'b']:
                for piece in ['P', 'N', 'B', 'R', 'Q', 'K']:
                    key = f"{color}{piece}"
                    self.pieces[key] = self.create_fallback_piece(color, piece)
            return
        
        print(f"Loading pieces from: {piece_dir}")
        pieces_found = 0
        
        for color in ['w', 'b']:
            for piece in ['P', 'N', 'B', 'R', 'Q', 'K']:
                key = f"{color}{piece}"
                img_path = None
                
                for ext in ['png', 'PNG', 'jpg', 'JPG', 'svg', 'SVG']:
                    full_path = os.path.join(piece_dir, f"{key}.{ext}")
                    if os.path.exists(full_path):
                        img_path = full_path
                        break
                
                if img_path:
                    try:
                        if img_path.endswith('.svg'):
                            import cairosvg
                            png_data = cairosvg.svg2png(url=img_path, output_width=SQUARE_SIZE, output_height=SQUARE_SIZE)
                            from io import BytesIO
                            self.pieces[key] = pygame.image.load(BytesIO(png_data))
                        else:
                            img = pygame.image.load(img_path)
                            self.pieces[key] = pygame.transform.scale(img, (SQUARE_SIZE, SQUARE_SIZE))
                        pieces_found += 1
                        print(f"Loaded: {key}")
                    except Exception as e:
                        print(f"Error loading {img_path}: {e}")
                        self.pieces[key] = self.create_fallback_piece(color, piece)
                else:
                    print(f"Not found: {key}")
                    self.pieces[key] = self.create_fallback_piece(color, piece)
        
        print(f"Loaded {pieces_found}/12 pieces")
    
    def create_fallback_piece(self, color, piece):
        """Create simple shapes as fallback"""
        surface = pygame.Surface((SQUARE_SIZE, SQUARE_SIZE), pygame.SRCALPHA)
        center = SQUARE_SIZE // 2
        radius = SQUARE_SIZE // 3
        fill_color = WHITE if color == 'w' else BLACK
        outline_color = BLACK if color == 'w' else WHITE
        
        if piece == 'P':
            pygame.draw.circle(surface, fill_color, (center, center), radius)
            pygame.draw.circle(surface, outline_color, (center, center), radius, 3)
        elif piece == 'N':
            points = [(center, center - radius), (center - radius, center + radius), (center + radius, center + radius)]
            pygame.draw.polygon(surface, fill_color, points)
            pygame.draw.polygon(surface, outline_color, points, 3)
        elif piece == 'B':
            points = [(center, center - radius), (center + radius, center), (center, center + radius), (center - radius, center)]
            pygame.draw.polygon(surface, fill_color, points)
            pygame.draw.polygon(surface, outline_color, points, 3)
        elif piece == 'R':
            rect = pygame.Rect(center - radius, center - radius, radius*2, radius*2)
            pygame.draw.rect(surface, fill_color, rect)
            pygame.draw.rect(surface, outline_color, rect, 3)
        elif piece == 'Q':
            pygame.draw.circle(surface, fill_color, (center, center), radius)
            pygame.draw.circle(surface, outline_color, (center, center), radius, 3)
        elif piece == 'K':
            pygame.draw.rect(surface, fill_color, (center - 10, center - radius, 20, radius*2))
            pygame.draw.rect(surface, fill_color, (center - radius, center - 10, radius*2, 20))
            pygame.draw.rect(surface, outline_color, (center - 10, center - radius, 20, radius*2), 2)
            pygame.draw.rect(surface, outline_color, (center - radius, center - 10, radius*2, 20), 2)
        
        return surface
    
    def get_piece(self, piece):
        """Get piece image by chess.Piece object"""
        if piece is None:
            return None
        color = 'w' if piece.color == chess.WHITE else 'b'
        symbol = piece.symbol().upper()
        key = f"{color}{symbol}"
        return self.pieces.get(key)

# --- BUTTON CLASS ---
class Button:
    def __init__(self, x, y, width, height, text, color=(60, 60, 60), hover_color=(100, 100, 100)):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.font = pygame.font.Font(None, 36)
    
    def draw(self, screen):
        mouse_pos = pygame.mouse.get_pos()
        color = self.hover_color if self.rect.collidepoint(mouse_pos) else self.color
        pygame.draw.rect(screen, color, self.rect, border_radius=10)
        text_surf = self.font.render(self.text, True, WHITE)
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)
    
    def is_clicked(self, pos):
        return self.rect.collidepoint(pos)

# --- PROMOTION DIALOG ---
class PromotionDialog:
    def __init__(self, color):
        self.color = color
        self.width = 400
        self.height = 120
        self.x = (WIDTH - self.width) // 2
        self.y = (HEIGHT - self.height) // 2
        self.rect = pygame.Rect(self.x, self.y, self.width, self.height)
        self.pieces = ['Q', 'R', 'B', 'N']
        self.buttons = []
        for i, piece in enumerate(self.pieces):
            btn_x = self.x + 20 + i * 90
            btn = pygame.Rect(btn_x, self.y + 40, 80, 60)
            self.buttons.append((btn, piece))
    
    def draw(self, screen):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 128))
        screen.blit(overlay, (0, 0))
        
        pygame.draw.rect(screen, WHITE, self.rect, border_radius=15)
        pygame.draw.rect(screen, BLACK, self.rect, 3, border_radius=15)
        
        font = pygame.font.Font(None, 32)
        title = font.render("Choose promotion:", True, BLACK)
        screen.blit(title, (self.x + 100, self.y + 10))
        
        mouse_pos = pygame.mouse.get_pos()
        for btn, piece in self.buttons:
            color = (200, 200, 200) if btn.collidepoint(mouse_pos) else (240, 240, 240)
            pygame.draw.rect(screen, color, btn, border_radius=8)
            pygame.draw.rect(screen, BLACK, btn, 2, border_radius=8)
            
            piece_font = pygame.font.Font(None, 48)
            symbol = piece if self.color == chess.WHITE else piece.lower()
            text = piece_font.render(symbol, True, BLACK)
            text_rect = text.get_rect(center=btn.center)
            screen.blit(text, text_rect)
    
    def get_clicked_piece(self, pos):
        for btn, piece in self.buttons:
            if btn.collidepoint(pos):
                return piece
        return None

# --- GAME OVER SCREEN ---
class GameOverScreen:
    def __init__(self, result, reason=""):
        self.result = result
        self.reason = reason
        self.buttons = [
            Button(WIDTH//2 - 250, 500, 200, 60, "New Game"),
            Button(WIDTH//2 + 50, 500, 200, 60, "Main Menu"),
        ]
    
    def draw(self, screen):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))
        
        font_large = pygame.font.Font(None, 72)
        font_medium = pygame.font.Font(None, 36)
        
        if "wins" in self.result:
            color = (46, 204, 113) if "White" in self.result else (52, 152, 219)
        else:
            color = (241, 196, 15)
        
        result_text = font_large.render(self.result, True, color)
        screen.blit(result_text, (WIDTH//2 - result_text.get_width()//2, 250))
        
        if self.reason:
            reason_text = font_medium.render(self.reason, True, WHITE)
            screen.blit(reason_text, (WIDTH//2 - reason_text.get_width()//2, 330))
        
        for button in self.buttons:
            button.draw(screen)

# --- MAIN GAME CLASS ---
class ChessGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Professional Chess")
        self.clock = pygame.time.Clock()
        self.piece_images = PieceImages()
        self.board = chess.Board()
        self.font = pygame.font.Font(None, 48)
        self.small_font = pygame.font.Font(None, 32)
        
        self.selected_square = None
        self.valid_moves = []
        self.last_move = None
        self.game_mode = "MENU"
        self.ai_difficulty = 2
        self.ai_color = chess.BLACK
        self.game_over = False
        self.promotion_dialog = None
        self.pending_promotion_from = None
        self.pending_promotion_to = None
        
        self.menu_buttons = [
            Button(WIDTH//2 - 150, 200, 300, 60, "1 vs 1 (Local)"),
            Button(WIDTH//2 - 150, 280, 300, 60, "vs Computer - Easy"),
            Button(WIDTH//2 - 150, 360, 300, 60, "vs Computer - Normal"),
            Button(WIDTH//2 - 150, 440, 300, 60, "vs Computer - Hard"),
            Button(WIDTH//2 - 150, 520, 300, 60, "vs Computer - Expert"),
        ]
        
        print("Professional Chess initialized!")
    
    def draw_board(self):
        for r in range(8):
            for c in range(8):
                sq = chess.square(c, 7-r)
                color = LIGHT_SQUARE if (r + c) % 2 == 0 else DARK_SQUARE
                
                if self.selected_square == sq:
                    color = HIGHLIGHT
                
                if self.last_move:
                    if sq in [self.last_move.from_square, self.last_move.to_square]:
                        color = LAST_MOVE
                
                if self.board.is_check():
                    king_sq = self.board.king(self.board.turn)
                    if sq == king_sq:
                        color = CHECK_HIGHLIGHT
                
                pygame.draw.rect(self.screen, color, 
                               (c * SQUARE_SIZE, r * SQUARE_SIZE, SQUARE_SIZE, SQUARE_SIZE))
                
                if sq in self.valid_moves:
                    center = (c * SQUARE_SIZE + SQUARE_SIZE//2, 
                             r * SQUARE_SIZE + SQUARE_SIZE//2)
                    if self.board.piece_at(sq):
                        pygame.draw.circle(self.screen, VALID_MOVE, center, 
                                         SQUARE_SIZE//2 - 5, 5)
                    else:
                        pygame.draw.circle(self.screen, VALID_MOVE, center, 10)
    
    def draw_pieces(self):
        """Draw chess pieces using IMAGES from pieces folder"""
        for sq in chess.SQUARES:
            piece = self.board.piece_at(sq)
            if piece:
                col = chess.square_file(sq)
                row = 7 - chess.square_rank(sq)
                img = self.piece_images.get_piece(piece)
                if img:
                    # Draw the image directly on the square
                    x = col * SQUARE_SIZE
                    y = row * SQUARE_SIZE
                    self.screen.blit(img, (x, y))
                else:
                    # Fallback to letters if image not found
                    char = piece.symbol().upper() if piece.color == chess.WHITE else piece.symbol().lower()
                    color = WHITE if piece.color == chess.WHITE else BLACK
                    text = self.font.render(char, True, color)
                    rect = text.get_rect(center=(col * SQUARE_SIZE + SQUARE_SIZE//2, row * SQUARE_SIZE + SQUARE_SIZE//2))
                    self.screen.blit(text, rect)
    
    def draw_menu(self):
        self.screen.fill((30, 30, 30))
        
        title_font = pygame.font.Font(None, 72)
        title = title_font.render("CHESS", True, WHITE)
        self.screen.blit(title, (WIDTH//2 - title.get_width()//2, 80))
        
        sub_font = pygame.font.Font(None, 28)
        subtitle = sub_font.render("Professional Edition", True, GRAY)
        self.screen.blit(subtitle, (WIDTH//2 - subtitle.get_width()//2, 150))
        
        for button in self.menu_buttons:
            button.draw(self.screen)
    
    def draw_status(self):
        pygame.draw.rect(self.screen, (40, 40, 40), (0, BOARD_SIZE, WIDTH, 100))
        
        turn_text = f"Turn: {'White' if self.board.turn else 'Black'}"
        color = WHITE if self.board.turn else GRAY
        text = self.small_font.render(turn_text, True, color)
        self.screen.blit(text, (20, BOARD_SIZE + 30))
        
        move_num = (len(self.board.move_stack) // 2) + 1
        move_text = f"Move: {move_num}"
        text = self.small_font.render(move_text, True, WHITE)
        self.screen.blit(text, (WIDTH - 150, BOARD_SIZE + 30))
        
        if self.board.is_check() and not self.game_over:
            check_text = self.small_font.render("CHECK!", True, (231, 76, 60))
            self.screen.blit(check_text, (WIDTH//2 - 50, BOARD_SIZE + 30))
    
    def draw_promotion(self):
        if self.promotion_dialog:
            self.promotion_dialog.draw(self.screen)
    
    def draw_game_over(self, screen):
        if self.game_over:
            reason = ""
            if self.board.is_checkmate():
                reason = "Checkmate"
            elif self.board.is_stalemate():
                reason = "Stalemate"
            elif self.board.is_insufficient_material():
                reason = "Insufficient material"
            
            winner = ""
            if self.board.is_checkmate():
                winner = "White wins!" if not self.board.turn else "Black wins!"
            else:
                winner = "Draw"
            
            self.game_over_screen = GameOverScreen(winner, reason)
            self.game_over_screen.draw(screen)
    
    def get_square_from_pos(self, pos):
        x, y = pos
        if y >= BOARD_SIZE:
            return None
        col = x // SQUARE_SIZE
        row = 7 - (y // SQUARE_SIZE)
        if 0 <= col < 8 and 0 <= row < 8:
            return chess.square(col, row)
        return None
    
    def handle_click(self, pos):
        if self.game_over:
            if hasattr(self, 'game_over_screen'):
                for i, button in enumerate(self.game_over_screen.buttons):
                    if button.is_clicked(pos):
                        if i == 0:
                            self.reset_game()
                        elif i == 1:
                            self.game_mode = "MENU"
                            self.reset_game()
            return
        
        if self.promotion_dialog:
            piece = self.promotion_dialog.get_clicked_piece(pos)
            if piece:
                promotion_map = {'Q': chess.QUEEN, 'R': chess.ROOK, 
                               'B': chess.BISHOP, 'N': chess.KNIGHT}
                for move in self.board.legal_moves:
                    if move.from_square == self.pending_promotion_from:
                        if move.to_square == self.pending_promotion_to:
                            final_move = chess.Move(move.from_square, move.to_square, 
                                                   promotion=promotion_map[piece])
                            self.make_move(final_move)
                            break
                self.promotion_dialog = None
            return
        
        sq = self.get_square_from_pos(pos)
        if sq is None:
            return
        
        if self.selected_square == sq:
            self.selected_square = None
            self.valid_moves = []
            return
        
        if self.selected_square is not None:
            move = chess.Move(self.selected_square, sq)
            legal_moves = list(self.board.legal_moves)
            
            if move in legal_moves and move.promotion is not None:
                self.pending_promotion_from = self.selected_square
                self.pending_promotion_to = sq
                self.promotion_dialog = PromotionDialog(self.board.turn)
                return
            
            if move in legal_moves:
                self.make_move(move)
                return
            
            piece = self.board.piece_at(sq)
            if piece and piece.color == self.board.turn:
                self.select_piece(sq)
            else:
                self.selected_square = None
                self.valid_moves = []
            return
        
        piece = self.board.piece_at(sq)
        if piece and piece.color == self.board.turn:
            if self.game_mode == "PVE" and piece.color == self.ai_color:
                return
            self.select_piece(sq)
    
    def select_piece(self, sq):
        self.selected_square = sq
        self.valid_moves = []
        for move in self.board.legal_moves:
            if move.from_square == sq:
                self.valid_moves.append(move.to_square)
    
    def make_move(self, move):
        self.board.push(move)
        self.last_move = move
        self.selected_square = None
        self.valid_moves = []
        
        if self.board.is_game_over():
            self.game_over = True
    
    def reset_game(self):
        self.board.reset()
        self.selected_square = None
        self.valid_moves = []
        self.last_move = None
        self.game_over = False
        self.promotion_dialog = None
        self.pending_promotion_from = None
        self.pending_promotion_to = None
    
    def get_ai_move(self):
        legal_moves = list(self.board.legal_moves)
        if not legal_moves:
            return None
        
        if self.ai_difficulty == 1:
            return random.choice(legal_moves)
        
        depth_map = {2: 1, 3: 2, 4: 3}
        depth = depth_map.get(self.ai_difficulty, 2)
        
        best_move = None
        best_value = -float('inf')
        
        piece_values = {
            chess.PAWN: 10, chess.KNIGHT: 30, chess.BISHOP: 30,
            chess.ROOK: 50, chess.QUEEN: 90, chess.KING: 900
        }
        
        random.shuffle(legal_moves)
        
        for move in legal_moves:
            self.board.push(move)
            value = -self.evaluate_board(depth - 1, -float('inf'), float('inf'))
            self.board.pop()
            
            if value > best_value:
                best_value = value
                best_move = move
        
        return best_move
    
    def evaluate_board(self, depth, alpha, beta):
        if depth == 0 or self.board.is_game_over():
            return self.static_eval()
        
        max_eval = -float('inf')
        for move in self.board.legal_moves:
            self.board.push(move)
            eval_score = -self.evaluate_board(depth - 1, -beta, -alpha)
            self.board.pop()
            max_eval = max(max_eval, eval_score)
            alpha = max(alpha, eval_score)
            if alpha >= beta:
                break
        
        return max_eval
    
    def static_eval(self):
        if self.board.is_checkmate():
            return -9999 if self.board.turn else 9999
        if self.board.is_stalemate() or self.board.is_insufficient_material():
            return 0
        
        piece_values = {
            chess.PAWN: 10, chess.KNIGHT: 30, chess.BISHOP: 30,
            chess.ROOK: 50, chess.QUEEN: 90, chess.KING: 900
        }
        
        score = 0
        for piece_type in piece_values:
            white_pieces = len(self.board.pieces(piece_type, chess.WHITE))
            black_pieces = len(self.board.pieces(piece_type, chess.BLACK))
            score += (white_pieces - black_pieces) * piece_values[piece_type]
        
        return score if self.board.turn else -score
    
    def run(self):
        running = True
        ai_thinking = False
        
        while running:
            self.clock.tick(FPS)
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if self.game_mode == "MENU":
                        for i, button in enumerate(self.menu_buttons):
                            if button.is_clicked(event.pos):
                                if i == 0:
                                    self.game_mode = "PVP"
                                else:
                                    self.game_mode = "PVE"
                                    self.ai_difficulty = i
                                self.reset_game()
                                print(f"Mode: {self.game_mode}, Difficulty: {self.ai_difficulty}")
                    
                    elif self.game_mode != "MENU":
                        if self.board.turn == chess.WHITE or self.game_mode == "PVP":
                            self.handle_click(event.pos)
            
            if (self.game_mode == "PVE" and 
                self.board.turn == self.ai_color and 
                not self.game_over and 
                not ai_thinking and 
                not self.promotion_dialog):
                ai_thinking = True
                move = self.get_ai_move()
                if move:
                    self.make_move(move)
                ai_thinking = False
            
            self.screen.fill((30, 30, 30))
            
            if self.game_mode == "MENU":
                self.draw_menu()
            else:
                self.draw_board()
                self.draw_pieces()
                self.draw_status()
                self.draw_promotion()
                self.draw_game_over(self.screen)
            
            pygame.display.flip()
        
        pygame.quit()
        sys.exit()

# --- MAIN ---
if __name__ == "__main__":
    try:
        print("Starting Professional Chess...")
        game = ChessGame()
        game.run()
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        pygame.quit()
        sys.exit(1)