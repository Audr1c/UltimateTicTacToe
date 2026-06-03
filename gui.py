import pygame
import math
import time
import os

# Define color palette (Dark Mauve theme)
COLOR_BG = (23, 14, 36)          # Soft very dark mauve
COLOR_PANEL_BG = (36, 24, 58)    # Medium dark mauve for panel
COLOR_TEXT_LIGHT = (226, 217, 243) # Soft lavender white
COLOR_TEXT_MUTED = (139, 124, 163) # Muted purple-grey
COLOR_RED = (255, 74, 104)       # Elegant soft crimson (X)
COLOR_BLUE = (0, 180, 216)       # Sky blue (O)
COLOR_GRID_MAJOR = (126, 98, 160) # Thick grid line color
COLOR_GRID_MINOR = (56, 38, 84)   # Thin grid line color
COLOR_ACTIVE_GLOW = (185, 131, 255) # Glowing active grid color
COLOR_DRAW_LOCK = (100, 90, 110)  # Draw/locked grid overlay color
COLOR_EVAL_HIGHLIGHT = (255, 215, 0) # Gold color for cell currently evaluated

class Button:
    def __init__(self, x, y, width, height, text, action_callback, bg_color=COLOR_PANEL_BG, hover_color=(56, 38, 84), text_color=COLOR_TEXT_LIGHT):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.action_callback = action_callback
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.is_hovered = False

    def draw(self, screen, font):
        # Determine current background color based on hover state
        color = self.hover_color if self.is_hovered else self.bg_color
        
        # Draw rounded button
        pygame.draw.rect(screen, color, self.rect, border_radius=8)
        
        # Draw a subtle border
        pygame.draw.rect(screen, COLOR_GRID_MAJOR, self.rect, width=1, border_radius=8)
        
        # Render text centered
        text_surf = font.render(self.text, True, self.text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.is_hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.rect.collidepoint(event.pos):
                self.action_callback()
                return True
        return False


class Slider:
    def __init__(self, x, y, width, min_val, max_val, initial_val, label="Profondeur"):
        self.x = x
        self.y = y
        self.width = width
        self.min_val = min_val
        self.max_val = max_val
        self.current_val = initial_val
        self.label = label
        self.is_dragging = False

        # Hitbox and components coordinates
        self.track_rect = pygame.Rect(x, y + 22, width, 6)
        self.handle_radius = 8
        self.update_handle_x()

    def update_handle_x(self):
        val_range = self.max_val - self.min_val
        percent = (self.current_val - self.min_val) / val_range if val_range != 0 else 0
        self.handle_x = int(self.x + percent * self.width)

    def get_value_from_pos(self, mx):
        percent = (mx - self.x) / float(self.width)
        percent = max(0.0, min(1.0, percent))
        val_range = self.max_val - self.min_val
        val = self.min_val + round(percent * val_range)
        return int(val)

    def draw(self, screen, label_font, val_font):
        # Draw Label + Value
        text_str = f"{self.label} : {self.current_val}"
        lbl_surf = label_font.render(text_str, True, COLOR_TEXT_LIGHT)
        screen.blit(lbl_surf, (self.x, self.y))

        # Draw Track
        pygame.draw.rect(screen, COLOR_GRID_MINOR, self.track_rect, border_radius=3)
        
        # Draw active track highlight
        active_w = self.handle_x - self.x
        if active_w > 0:
            active_rect = pygame.Rect(self.x, self.y + 22, active_w, 6)
            pygame.draw.rect(screen, COLOR_ACTIVE_GLOW, active_rect, border_radius=3)

        # Draw Handle
        handle_color = COLOR_ACTIVE_GLOW if self.is_dragging else COLOR_TEXT_LIGHT
        pygame.draw.circle(screen, handle_color, (self.handle_x, self.y + 25), self.handle_radius)
        # Handle border
        pygame.draw.circle(screen, COLOR_BG, (self.handle_x, self.y + 25), self.handle_radius - 2)
        pygame.draw.circle(screen, handle_color, (self.handle_x, self.y + 25), self.handle_radius - 4)

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            # Check if clicked on handle or track (with generous margin)
            handle_dist = math.hypot(mx - self.handle_x, my - (self.y + 25))
            if handle_dist <= self.handle_radius + 5 or self.track_rect.inflate(0, 15).collidepoint((mx, my)):
                self.is_dragging = True
                self.current_val = self.get_value_from_pos(mx)
                self.update_handle_x()
                return True
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1 and self.is_dragging:
                self.is_dragging = False
                return True
        elif event.type == pygame.MOUSEMOTION:
            if self.is_dragging:
                mx, my = event.pos
                self.current_val = self.get_value_from_pos(mx)
                self.update_handle_x()
                return True
        return False


class GameGUI:
    def __init__(self, game):
        self.game = game
        self.width = 900
        self.height = 700
        
        # Main grid coordinates
        self.board_x = 40
        self.board_y = 90
        self.board_size = 540
        self.cell_size = self.board_size // 3  # 180 pixels per subboard
        self.sub_padding = 8
        self.sub_size = self.cell_size - (2 * self.sub_padding) # 164 pixels
        self.sub_cell_size = self.sub_size / 3.0 # ~54.66 pixels

        # Initialize pygame window, fonts
        pygame.init()
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Mega Morpion (Ultimate Tic-Tac-Toe)")
        
        # Setup fonts
        self.init_fonts()
        
        # Control configurations
        self.ai_enabled = True
        self.ai_visualize = True
        
        # AI thread handle to read live data for visualization
        self.active_ai_thread = None
        self.last_ai_scores = {}  # Cache of last computed root scores

        # Slider and Buttons setup
        self.setup_controls()

    def init_fonts(self):
        try:
            self.font_title = pygame.font.SysFont("Segoe UI", 36, bold=True)
            self.font_header = pygame.font.SysFont("Segoe UI", 20, bold=True)
            self.font_body = pygame.font.SysFont("Segoe UI", 14)
            self.font_button = pygame.font.SysFont("Segoe UI", 13, bold=True)
            self.font_overlay = pygame.font.SysFont("Segoe UI", 48, bold=True)
            self.font_tiny = pygame.font.SysFont("Consolas", 10, bold=True)
        except Exception:
            self.font_title = pygame.font.Font(None, 44)
            self.font_header = pygame.font.Font(None, 26)
            self.font_body = pygame.font.Font(None, 18)
            self.font_button = pygame.font.Font(None, 16)
            self.font_overlay = pygame.font.Font(None, 64)
            self.font_tiny = pygame.font.Font(None, 12)

    def setup_controls(self):
        panel_x = 620
        btn_w = 240
        btn_h = 42
        spacing = 10
        
        # 1. Depth Slider (Y = 385 to 425)
        self.depth_slider = Slider(panel_x, 385, btn_w, min_val=1, max_val=10, initial_val=4, label="Profondeur de l'IA")
        
        # 2. AI Opponent Toggle Button (Y = 430)
        self.btn_ai_opponent = Button(panel_x, 430, btn_w, btn_h, "IA active (BLEU) : OUI", self.toggle_ai_opponent)
        
        # 3. AI Visualization Toggle Button (Y = 480)
        self.btn_ai_visualize = Button(panel_x, 480, btn_w, btn_h, "Aperçu / Grille IA : OUI", self.toggle_ai_visualize)
        
        # 4. Undo and Reset (Side-by-side, Y = 535)
        half_w = (btn_w - spacing) // 2
        self.btn_undo = Button(panel_x, 535, half_w, btn_h, "Annuler", self.on_undo)
        self.btn_restart = Button(panel_x + half_w + spacing, 535, half_w, btn_h, "Recommencer", self.on_restart)
        
        # 5. Save and Load (Side-by-side, Y = 585)
        self.btn_save = Button(panel_x, 585, half_w, btn_h, "Sauver", self.on_save)
        self.btn_load = Button(panel_x + half_w + spacing, 585, half_w, btn_h, "Charger", self.on_load)

        # Group all buttons for easy event mapping
        self.buttons = [self.btn_ai_opponent, self.btn_ai_visualize, self.btn_undo, self.btn_restart, self.btn_save, self.btn_load]

    # Button toggle actions
    def toggle_ai_opponent(self):
        self.ai_enabled = not self.ai_enabled
        self.btn_ai_opponent.text = f"IA active (BLEU) : {'OUI' if self.ai_enabled else 'NON'}"

    def toggle_ai_visualize(self):
        self.ai_visualize = not self.ai_visualize
        self.btn_ai_visualize.text = f"Aperçu / Grille IA : {'OUI' if self.ai_visualize else 'NON'}"
        if not self.ai_visualize:
            self.last_ai_scores = {}

    # Callbacks to be bound by main.py
    def on_undo(self): pass
    def on_save(self): pass
    def on_load(self): pass
    def on_restart(self): pass

    def get_cell_from_click(self, pos):
        """Converts pixel click position to (big_row, big_col, small_row, small_col) or None."""
        mx, my = pos
        if not (self.board_x <= mx < self.board_x + self.board_size and self.board_y <= my < self.board_y + self.board_size):
            return None

        big_col = (mx - self.board_x) // self.cell_size
        big_row = (my - self.board_y) // self.cell_size
        
        rx = (mx - self.board_x) % self.cell_size
        ry = (my - self.board_y) % self.cell_size
        
        if self.sub_padding <= rx < self.cell_size - self.sub_padding and self.sub_padding <= ry < self.cell_size - self.sub_padding:
            rx_grid = rx - self.sub_padding
            ry_grid = ry - self.sub_padding
            
            small_col = int(rx_grid // self.sub_cell_size)
            small_row = int(ry_grid // self.sub_cell_size)
            
            small_col = max(0, min(2, small_col))
            small_row = max(0, min(2, small_row))
            
            return (big_row, big_col, small_row, small_col)
        
        return None

    def draw(self):
        # Draw background
        self.screen.fill(COLOR_BG)
        
        # Draw Header/Title
        title_surf = self.font_title.render("MEGA MORPION", True, COLOR_TEXT_LIGHT)
        self.screen.blit(title_surf, (self.board_x, 25))
        
        # Draw game components
        self.draw_active_subboard_glow()
        self.draw_subboard_grids()
        self.draw_subboard_pieces()
        
        # Draw AI heatmap overlay (only when visualization is active)
        if self.ai_visualize:
            self.draw_ai_heatmap_visualization()

        self.draw_subboard_won_overlays()
        self.draw_major_grid()
        
        # Draw control panel and buttons
        self.draw_control_panel()
        
        # Draw game over overlay if game is won/drawn
        if self.game.winner is not None:
            self.draw_game_over_overlay()

        pygame.display.flip()

    def draw_major_grid(self):
        """Draws the thick outer grid borders dividing the 9 subboards."""
        for i in range(1, 3):
            x = self.board_x + i * self.cell_size
            pygame.draw.line(self.screen, COLOR_GRID_MAJOR, (x, self.board_y), (x, self.board_y + self.board_size-6), width=6)
            y = self.board_y + i * self.cell_size
            pygame.draw.line(self.screen, COLOR_GRID_MAJOR, (self.board_x, y), (self.board_x + self.board_size-6, y), width=6)
            
        pygame.draw.rect(self.screen, COLOR_GRID_MAJOR, (self.board_x, self.board_y, self.board_size, self.board_size), width=6, border_radius=4)

    def draw_subboard_grids(self):
        """Draws the 9 small 3x3 grids inside the subboards."""
        for r in range(3):
            for c in range(3):
                ox = self.board_x + c * self.cell_size + self.sub_padding
                oy = self.board_y + r * self.cell_size + self.sub_padding
                
                for i in range(1, 3):
                    lx = ox + i * self.sub_cell_size
                    pygame.draw.line(self.screen, COLOR_GRID_MINOR, (lx, oy), (lx, oy + self.sub_size), width=2)
                    ly = oy + i * self.sub_cell_size
                    pygame.draw.line(self.screen, COLOR_GRID_MINOR, (ox, ly), (ox + self.sub_size, ly), width=2)

    def draw_subboard_pieces(self):
        """Draws the small X's and O's inside all the subboards."""
        for r_big in range(3):
            for c_big in range(3):
                subboard = self.game.boards[r_big][c_big]
                ox = self.board_x + c_big * self.cell_size + self.sub_padding
                oy = self.board_y + r_big * self.cell_size + self.sub_padding
                
                for r_small in range(3):
                    for c_small in range(3):
                        cell = subboard.cells[r_small][c_small]
                        if cell is None:
                            continue
                        
                        cx = ox + c_small * self.sub_cell_size + (self.sub_cell_size / 2.0)
                        cy = oy + r_small * self.sub_cell_size + (self.sub_cell_size / 2.0)
                        
                        if cell == 'X':
                            size = self.sub_cell_size * 0.3
                            pygame.draw.line(self.screen, COLOR_RED, (cx - size, cy - size), (cx + size, cy + size), width=4)
                            pygame.draw.line(self.screen, COLOR_RED, (cx + size, cy - size), (cx - size, cy + size), width=4)
                        elif cell == 'O':
                            radius = self.sub_cell_size * 0.3
                            pygame.draw.circle(self.screen, COLOR_BLUE, (int(cx), int(cy)), int(radius), width=4)

    def draw_ai_heatmap_visualization(self):
        """Renders live thinking heatmap and cell scores from the active AI thread search."""
        current_cell = None
        scores_source = {}

        # Fetch live state from thread if running, otherwise use last cached scores
        if self.active_ai_thread is not None:
            current_cell = self.active_ai_thread.current_evaluating
            scores_source = dict(self.active_ai_thread.scores)
            self.last_ai_scores = scores_source
        else:
            scores_source = self.last_ai_scores

        # Draw Heatmap Circles & Score Values in evaluated cells
        for move, score in scores_source.items():
            br, bc, sr, sc = move
            # Skip drawing if cell is not empty (defensive check)
            if self.game.boards[br][bc].cells[sr][sc] is not None:
                continue

            # Normalized score range: -1500 to +1500 mapped to 0.0 - 1.0
            norm_val = (score - (-1500)) / 3000.0
            t = max(0.0, min(1.0, norm_val))

            # Red (X-good, O-bad) <-> Grey-purple (neutral) <-> Sky Blue (O-good, X-bad)
            if t < 0.5:
                factor = t / 0.5
                r = int(COLOR_RED[0] * (1.0 - factor) + 100 * factor)
                g = int(COLOR_RED[1] * (1.0 - factor) + 90 * factor)
                b = int(COLOR_RED[2] * (1.0 - factor) + 110 * factor)
            else:
                factor = (t - 0.5) / 0.5
                r = int(100 * (1.0 - factor) + COLOR_BLUE[0] * factor)
                g = int(90 * (1.0 - factor) + COLOR_BLUE[1] * factor)
                b = int(110 * (1.0 - factor) + COLOR_BLUE[2] * factor)

            # Draw transparent overlay color on cell
            ox = self.board_x + bc * self.cell_size + self.sub_padding
            oy = self.board_y + br * self.cell_size + self.sub_padding
            cx = ox + sc * self.sub_cell_size + (self.sub_cell_size / 2.0)
            cy = oy + sr * self.sub_cell_size + (self.sub_cell_size / 2.0)
            
            cell_w = int(self.sub_cell_size - 4)
            cell_x = int(ox + sc * self.sub_cell_size + 2)
            cell_y = int(oy + sr * self.sub_cell_size + 2)

            # Soft color circle background
            overlay = pygame.Surface((cell_w, cell_w), pygame.SRCALPHA)
            pygame.draw.circle(overlay, (r, g, b, 70), (cell_w // 2, cell_w // 2), int(self.sub_cell_size * 0.4))
            self.screen.blit(overlay, (cell_x, cell_y))

            # Render score string inside the cell
            # Map high magnitude scores to readable symbols
            if abs(score) >= 90000:
                score_str = "WIN" if score > 0 else "LOSS"
            else:
                score_str = f"{score:+d}"

            score_txt = self.font_tiny.render(score_str, True, COLOR_TEXT_LIGHT)
            score_rect = score_txt.get_rect(center=(cx, cy))
            
            # Subtle background container for score readability
            bg_rect = score_rect.inflate(4, 2)
            pygame.draw.rect(self.screen, (23, 14, 36, 180), bg_rect, border_radius=3)
            self.screen.blit(score_txt, score_rect)

        # Highlight cell currently under review (Gold pulsed outline)
        if current_cell is not None:
            br, bc, sr, sc = current_cell
            ox = self.board_x + bc * self.cell_size + self.sub_padding
            oy = self.board_y + br * self.cell_size + self.sub_padding
            
            cell_w = int(self.sub_cell_size - 4)
            cell_x = int(ox + sc * self.sub_cell_size + 2)
            cell_y = int(oy + sr * self.sub_cell_size + 2)

            glow_surf = pygame.Surface((cell_w, cell_w), pygame.SRCALPHA)
            pulse_val = math.sin(time.time() * 15) # fast pulse
            alpha = int(180 + 75 * pulse_val)
            pygame.draw.rect(glow_surf, (*COLOR_EVAL_HIGHLIGHT, alpha), (0, 0, cell_w, cell_w), width=3, border_radius=4)
            self.screen.blit(glow_surf, (cell_x, cell_y))

    def draw_active_subboard_glow(self):
        """Draws a soft pulsing neon background glow over the active playable subboard."""
        if self.game.winner is not None:
            return

        # Do not draw glowing helper if AI is currently running and calculating
        if self.active_ai_thread is not None:
            return

        active = self.game.active_subboard
        active_boards = [active] if active is not None else [(r, c) for r in range(3) for c in range(3) if self.game.boards[r][c].winner is None]

        pulse_val = math.sin(time.time() * 1)
        # alpha = int(30 + 15 * pulse_val)
        alpha = int(30 + 15)
    
        glow_color = (*COLOR_ACTIVE_GLOW, alpha)

        glow_surf = pygame.Surface((self.cell_size - 4, self.cell_size - 4), pygame.SRCALPHA)
        pygame.draw.rect(glow_surf, glow_color, (0, 0, self.cell_size - 4, self.cell_size - 4), border_radius=0)
        
        border_alpha = int(140 + 60 * pulse_val)
        # pygame.draw.rect(glow_surf, (*COLOR_ACTIVE_GLOW, border_alpha), (0, 0, self.cell_size - 4, self.cell_size - 4), width=3, border_radius=0)

        for r, c in active_boards:
            bx = self.board_x + c * self.cell_size + 2
            by = self.board_y + r * self.cell_size + 2
            self.screen.blit(glow_surf, (bx, by))

    def draw_subboard_won_overlays(self):
        """Draws large translucent shapes and fills over completed subboards."""
        for r in range(3):
            for c in range(3):
                winner = self.game.boards[r][c].winner
                if winner is None:
                    continue

                bx = self.board_x + c * self.cell_size + 2
                by = self.board_y + r * self.cell_size + 2
                size = self.cell_size - 4

                overlay = pygame.Surface((size, size), pygame.SRCALPHA)

                if winner == 'X':
                    pygame.draw.rect(overlay, (*COLOR_RED, 25), (0, 0, size, size), border_radius=10)
                    margin = 35
                    pygame.draw.line(overlay, (*COLOR_RED, 180), (margin, margin), (size - margin, size - margin), width=10)
                    pygame.draw.line(overlay, (*COLOR_RED, 180), (size - margin, margin), (margin, size - margin), width=10)
                elif winner == 'O':
                    pygame.draw.rect(overlay, (*COLOR_BLUE, 25), (0, 0, size, size), border_radius=10)
                    radius = (size - 70) // 2
                    pygame.draw.circle(overlay, (*COLOR_BLUE, 180), (size // 2, size // 2), radius, width=10)
                elif winner == 'Draw':
                    pygame.draw.rect(overlay, (*COLOR_DRAW_LOCK, 50), (0, 0, size, size), border_radius=10)
                    margin = 40
                    pygame.draw.line(overlay, (*COLOR_DRAW_LOCK, 150), (margin, size // 2), (size - margin, size // 2), width=6)
                    pygame.draw.line(overlay, (*COLOR_DRAW_LOCK, 150), (size // 2 - 20, size // 2 - 20), (size // 2 + 20, size // 2 + 20), width=4)

                self.screen.blit(overlay, (bx, by))

    def draw_control_panel(self):
        """Renders status info, turn indicators, slider controls, and buttons on the right side."""
        panel_x = 620
        panel_y = 90
        panel_w = 240
        panel_h = 280

        # Draw panel background card
        pygame.draw.rect(self.screen, COLOR_PANEL_BG, (panel_x, panel_y, panel_w, panel_h), border_radius=12)
        pygame.draw.rect(self.screen, COLOR_GRID_MAJOR, (panel_x, panel_y, panel_w, panel_h), width=1, border_radius=12)

        # Title/Header in panel
        title_surf = self.font_header.render("ÉTAT DU JEU", True, COLOR_TEXT_LIGHT)
        self.screen.blit(title_surf, (panel_x + 15, panel_y + 15))

        # Divider line
        pygame.draw.line(self.screen, COLOR_GRID_MINOR, (panel_x + 15, panel_y + 42), (panel_x + panel_w - 15, panel_y + 42), width=2)

        # Player Turn / Result Indicator
        if self.game.winner is not None:
            turn_text = "Résultat :"
            if self.game.winner == 'Draw':
                player_name = "MATCH NUL"
                player_color = COLOR_TEXT_LIGHT
            else:
                player_name = "VICTOIRE ROUGE" if self.game.winner == 'X' else "VICTOIRE BLEU"
                player_color = COLOR_RED if self.game.winner == 'X' else COLOR_BLUE
        else:
            turn_text = "Tour :"
            if self.active_ai_thread is not None:
                player_name = "L'IA RÉFLÉCHIT..."
                player_color = COLOR_EVAL_HIGHLIGHT
            else:
                player_name = "ROUGE (X)" if self.game.current_player == 'X' else "BLEU (O)"
                player_color = COLOR_RED if self.game.current_player == 'X' else COLOR_BLUE
        
        turn_lbl = self.font_body.render(turn_text, True, COLOR_TEXT_MUTED)
        self.screen.blit(turn_lbl, (panel_x + 15, panel_y + 53))

        badge_rect = pygame.Rect(panel_x + 75, panel_y + 50, 145, 26)
        pygame.draw.rect(self.screen, (27, 18, 44), badge_rect, border_radius=5)
        
        badge_text = self.font_button.render(player_name, True, player_color)
        badge_text_rect = badge_text.get_rect(center=badge_rect.center)
        self.screen.blit(badge_text, badge_text_rect)

        # Target Board help text
        target_lbl = self.font_body.render("Prochain coup :", True, COLOR_TEXT_MUTED)
        self.screen.blit(target_lbl, (panel_x + 15, panel_y + 90))

        if self.game.winner is not None:
            target_str = "PARTIE TERMINÉE"
            target_color = COLOR_TEXT_MUTED
        elif self.active_ai_thread is not None:
            target_str = "Recherche récursive..."
            target_color = COLOR_EVAL_HIGHLIGHT
        elif self.game.active_subboard is None:
            target_str = "CASE LIBRE"
            target_color = COLOR_ACTIVE_GLOW
        else:
            r, c = self.game.active_subboard
            row_names = ["Haut", "Centre", "Bas"]
            col_names = ["Gauche", "Centre", "Droite"]
            target_str = f"Grille {row_names[r]} - {col_names[c]}"
            target_color = COLOR_TEXT_LIGHT

        target_val = self.font_button.render(target_str, True, target_color)
        self.screen.blit(target_val, (panel_x + 15, panel_y + 110))

        # Move Count
        move_lbl = self.font_body.render("Mouvements joués :", True, COLOR_TEXT_MUTED)
        self.screen.blit(move_lbl, (panel_x + 15, panel_y + 145))
        
        move_val = self.font_header.render(str(len(self.game.history)), True, COLOR_TEXT_LIGHT)
        self.screen.blit(move_val, (panel_x + 15, panel_y + 165))

        # Help details
        if self.game.winner is not None:
            help_str = "Partie terminée !"
            help_color = COLOR_TEXT_MUTED
        elif self.ai_enabled and self.game.current_player == 'O':
            help_str = "L'IA calcule le meilleur coup..."
            help_color = COLOR_EVAL_HIGHLIGHT
        else:
            help_str = "Morpion géant actif."
            help_color = COLOR_TEXT_MUTED
            
        help_lbl = self.font_body.render(help_str, True, help_color)
        self.screen.blit(help_lbl, (panel_x + 15, panel_y + 215))

        # Draw Slider
        self.depth_slider.draw(self.screen, self.font_body, self.font_button)

        # Draw Buttons
        for btn in self.buttons:
            btn.draw(self.screen, self.font_button)

    def draw_game_over_overlay(self):
        """Draws a sleek banner next to the title instead of blocking the screen."""
        bx = 320
        by = 28
        bw = 260
        bh = 38
        
        if self.game.winner == 'Draw':
            text = "MATCH NUL !"
            color = COLOR_TEXT_LIGHT
            bg_color = (*COLOR_DRAW_LOCK, 40)
        elif self.game.winner == 'X':
            text = "VICTOIRE ROUGE (X) !"
            color = COLOR_RED
            bg_color = (*COLOR_RED, 40)
        else:
            text = "VICTOIRE BLEU (O) !"
            color = COLOR_BLUE
            bg_color = (*COLOR_BLUE, 40)
            
        # Draw rounded capsule banner next to the title
        banner_surf = pygame.Surface((bw, bh), pygame.SRCALPHA)
        pygame.draw.rect(banner_surf, bg_color, (0, 0, bw, bh), border_radius=8)
        pygame.draw.rect(banner_surf, color, (0, 0, bw, bh), width=2, border_radius=8)
        
        # Center the text
        text_surf = self.font_header.render(text, True, color)
        text_rect = text_surf.get_rect(center=(bw // 2, bh // 2))
        banner_surf.blit(text_surf, text_rect)
        
        self.screen.blit(banner_surf, (bx, by))
