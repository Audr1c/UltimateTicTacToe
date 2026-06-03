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
    def __init__(self, x, y, width, height, text, action_callback, bg_color=COLOR_PANEL_BG, hover_color=(56, 38, 84), text_color=COLOR_TEXT_LIGHT, tooltip_text=""):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.action_callback = action_callback
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.is_hovered = False
        self.tooltip_text = tooltip_text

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
        self.handle_radius = 8
        self.track_y_offset = 22
        self.track_rect = pygame.Rect(x, y + self.track_y_offset, width, 6)
        self.update_handle_x()

    def update_layout(self, scale):
        self.handle_radius = int(8 * scale)
        track_h = max(4, int(6 * scale))
        label_h = int(20 * scale)
        self.track_y_offset = label_h + int(5 * scale)
        self.track_rect = pygame.Rect(self.x, self.y + self.track_y_offset, self.width, track_h)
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

    def draw(self, screen, label_font, val_font, scale=1.0):
        # Draw Label + Value
        text_str = f"{self.label} : {self.current_val}"
        lbl_surf = label_font.render(text_str, True, COLOR_TEXT_LIGHT)
        screen.blit(lbl_surf, (self.x, self.y))

        # Draw Track
        pygame.draw.rect(screen, COLOR_GRID_MINOR, self.track_rect, border_radius=max(1, int(3 * scale)))
        
        # Draw active track highlight
        active_w = self.handle_x - self.x
        if active_w > 0:
            active_rect = pygame.Rect(self.x, self.y + self.track_y_offset, active_w, self.track_rect.height)
            pygame.draw.rect(screen, COLOR_ACTIVE_GLOW, active_rect, border_radius=max(1, int(3 * scale)))

        # Draw Handle
        handle_color = COLOR_ACTIVE_GLOW if self.is_dragging else COLOR_TEXT_LIGHT
        center_y = self.y + self.track_y_offset + self.track_rect.height // 2
        pygame.draw.circle(screen, handle_color, (self.handle_x, center_y), self.handle_radius)
        # Handle border
        pygame.draw.circle(screen, COLOR_BG, (self.handle_x, center_y), max(1, self.handle_radius - int(2 * scale)))
        pygame.draw.circle(screen, handle_color, (self.handle_x, center_y), max(1, self.handle_radius - int(4 * scale)))

    def handle_event(self, event, scale=1.0):
        center_y = self.y + self.track_y_offset + self.track_rect.height // 2
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            # Check if clicked on handle or track (with generous margin)
            handle_dist = math.hypot(mx - self.handle_x, my - center_y)
            if handle_dist <= self.handle_radius + int(5 * scale) or self.track_rect.inflate(0, int(15 * scale)).collidepoint((mx, my)):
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
        self.normal_width = 900
        self.normal_height = 700
        self.is_fullscreen = False
        self.font_scale = 1.0
        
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
        self.screen = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE | pygame.DOUBLEBUF)
        pygame.display.set_caption("Mega Morpion (Ultimate Tic-Tac-Toe)")
        
        # Setup fonts
        self.init_fonts()
        
        # Control configurations
        self.ai_enabled = True
        self.ai_visualize = True
        
        # AI thread handle to read live data for visualization
        self.active_ai_thread = None
        self.last_ai_scores = {}  # Cache of last computed root scores
        
        # State for simulation progression and last AI move metadata
        self.simulation_status = None
        self.last_ai_move_info = None

        # Slider and Buttons setup
        self.setup_controls()

    def init_fonts(self):
        scale = getattr(self, 'font_scale', 1.0)
        try:
            self.font_title = pygame.font.SysFont("Segoe UI", int(36 * scale), bold=True)
            self.font_header = pygame.font.SysFont("Segoe UI", int(20 * scale), bold=True)
            self.font_body = pygame.font.SysFont("Segoe UI", int(14 * scale))
            self.font_button = pygame.font.SysFont("Segoe UI", int(13 * scale), bold=True)
            self.font_overlay = pygame.font.SysFont("Segoe UI", int(48 * scale), bold=True)
            self.font_tiny = pygame.font.SysFont("Consolas", int(10 * scale), bold=True)
        except Exception:
            self.font_title = pygame.font.Font(None, int(44 * scale))
            self.font_header = pygame.font.Font(None, int(26 * scale))
            self.font_body = pygame.font.Font(None, int(18 * scale))
            self.font_button = pygame.font.Font(None, int(16 * scale))
            self.font_overlay = pygame.font.Font(None, int(64 * scale))
            self.font_tiny = pygame.font.Font(None, int(12 * scale))

    def setup_controls(self):
        panel_x = 620
        btn_w = 240
        btn_h = 34
        spacing = 10
        
        # We will use placeholder coordinates because recalculate_layout will position them
        self.depth_slider = Slider(panel_x, 385, btn_w, min_val=1, max_val=10, initial_val=4, label="Profondeur de l'IA")
        
        half_w = (btn_w - spacing) // 2
        self.btn_ai_opponent = Button(panel_x, 430, half_w, btn_h, "IA : OUI", self.toggle_ai_opponent, tooltip_text="Activer/Désactiver l'adversaire IA (Bleu)")
        self.btn_ai_visualize = Button(panel_x + half_w + spacing, 430, half_w, btn_h, "Aperçu : OUI", self.toggle_ai_visualize, tooltip_text="Afficher/Masquer l'évaluation des cases par l'IA")
        self.btn_undo = Button(panel_x, 535, half_w, btn_h, "Annuler", self.on_undo, tooltip_text="Annuler le dernier coup joué")
        self.btn_restart = Button(panel_x + half_w + spacing, 535, half_w, btn_h, "Recommencer", self.on_restart, tooltip_text="Réinitialiser la partie")
        self.btn_save = Button(panel_x, 585, half_w, btn_h, "Sauver", self.on_save, tooltip_text="Sauvegarder l'état actuel de la partie")
        self.btn_load = Button(panel_x + half_w + spacing, 585, half_w, btn_h, "Charger", self.on_load, tooltip_text="Charger une partie depuis un fichier")
        self.btn_random_start = Button(panel_x, 635, half_w, btn_h, "Simuler", self.on_random_start, tooltip_text="Initialise la partie avec des coups simulés (aléatoires ou IA)")
        self.btn_fullscreen = Button(panel_x + half_w + spacing, 635, half_w, btn_h, "Plein Écran", self.toggle_fullscreen, tooltip_text="Activer/Désactiver le mode plein écran")

        # Group all buttons for easy event mapping
        self.buttons = [
            self.btn_ai_opponent, 
            self.btn_ai_visualize, 
            self.btn_undo, 
            self.btn_restart, 
            self.btn_save, 
            self.btn_load,
            self.btn_random_start,
            self.btn_fullscreen
        ]

        self.recalculate_layout()

    def toggle_ai_opponent(self):
        self.ai_enabled = not self.ai_enabled
        self.btn_ai_opponent.text = f"IA : {'OUI' if self.ai_enabled else 'NON'}"

    def toggle_ai_visualize(self):
        self.ai_visualize = not self.ai_visualize
        self.btn_ai_visualize.text = f"Aperçu : {'OUI' if self.ai_visualize else 'NON'}"
        if not self.ai_visualize:
            self.last_ai_scores = {}

    def toggle_fullscreen(self):
        self.is_fullscreen = not self.is_fullscreen
        if self.is_fullscreen:
            info = pygame.display.Info()
            self.screen = pygame.display.set_mode((info.current_w, info.current_h), pygame.FULLSCREEN | pygame.DOUBLEBUF)
        else:
            self.screen = pygame.display.set_mode((self.normal_width, self.normal_height), pygame.RESIZABLE | pygame.DOUBLEBUF)
        
        self.width, self.height = self.screen.get_size()
        self.recalculate_layout()
        self.btn_fullscreen.text = "Plein Écran"

    def handle_resize(self, w, h):
        if not self.is_fullscreen:
            self.normal_width = w
            self.normal_height = h
            self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE | pygame.DOUBLEBUF)
        self.width = w
        self.height = h
        self.recalculate_layout()

    def recalculate_layout(self):
        # Update width and height from screen surface in case window resized
        self.width, self.height = self.screen.get_size()
        
        # Calculate dynamic scaling factor relative to baseline 900x700
        self.font_scale = min(self.width / 900.0, self.height / 700.0)
        self.font_scale = max(0.8, min(2.5, self.font_scale)) # Clamp scale
        
        # Re-initialize fonts with the new scale factor
        self.init_fonts()
        
        # Calculate layout geometry
        panel_w = int(240 * self.font_scale)
        panel_w = max(200, min(400, panel_w)) # Clamp panel width
        
        margin_x = int(40 * self.font_scale)
        spacing = int(40 * self.font_scale)
        
        max_board_w = self.width - panel_w - margin_x * 2 - spacing
        max_board_h = self.height - int(130 * self.font_scale)
        
        board_size = min(max_board_w, max_board_h)
        board_size = max(270, (board_size // 9) * 9)
        
        self.board_size = board_size
        self.cell_size = self.board_size // 3
        self.sub_padding = max(4, self.cell_size // 22)
        self.sub_size = self.cell_size - (2 * self.sub_padding)
        self.sub_cell_size = self.sub_size / 3.0
        
        # Center board and panel horizontally together
        total_w = self.board_size + spacing + panel_w
        start_x = (self.width - total_w) // 2
        self.board_x = start_x
        
        # Center board vertically in the remaining space below header
        header_y_bottom = int(85 * self.font_scale)
        remaining_h = self.height - header_y_bottom
        self.board_y = header_y_bottom + (remaining_h - self.board_size) // 2
        self.board_y = max(int(85 * self.font_scale), self.board_y)
        
        # Position panel next to the board
        self.panel_x = self.board_x + self.board_size + spacing
        self.panel_y = self.board_y
        self.panel_width = panel_w
        self.panel_height = int(210 * self.font_scale)
        
        # Now update positions of sliders and buttons
        if hasattr(self, 'depth_slider') and self.depth_slider is not None:
            slider_y = self.panel_y + self.panel_height + int(15 * self.font_scale)
            self.depth_slider.x = self.panel_x
            self.depth_slider.y = slider_y
            self.depth_slider.width = self.panel_width
            self.depth_slider.update_layout(self.font_scale)
            
            btn_h = int(34 * self.font_scale)
            btn_spacing = int(8 * self.font_scale)
            half_w = (self.panel_width - btn_spacing) // 2
            
            # Position buttons vertically in 4 rows of 2 columns
            btn_y = slider_y + int(38 * self.font_scale)
            
            # Row 1: AI Opponent / AI Visualize
            self.btn_ai_opponent.rect = pygame.Rect(self.panel_x, btn_y, half_w, btn_h)
            self.btn_ai_visualize.rect = pygame.Rect(self.panel_x + half_w + btn_spacing, btn_y, half_w, btn_h)
            
            # Row 2: Undo / Restart
            btn_y += btn_h + btn_spacing
            self.btn_undo.rect = pygame.Rect(self.panel_x, btn_y, half_w, btn_h)
            self.btn_restart.rect = pygame.Rect(self.panel_x + half_w + btn_spacing, btn_y, half_w, btn_h)
            
            # Row 3: Save / Load
            btn_y += btn_h + btn_spacing
            self.btn_save.rect = pygame.Rect(self.panel_x, btn_y, half_w, btn_h)
            self.btn_load.rect = pygame.Rect(self.panel_x + half_w + btn_spacing, btn_y, half_w, btn_h)
            
            # Row 4: Random Start / Fullscreen
            btn_y += btn_h + btn_spacing
            self.btn_random_start.rect = pygame.Rect(self.panel_x, btn_y, half_w, btn_h)
            self.btn_fullscreen.rect = pygame.Rect(self.panel_x + half_w + btn_spacing, btn_y, half_w, btn_h)

    # Callbacks to be bound by main.py
    def on_undo(self): pass
    def on_save(self): pass
    def on_load(self): pass
    def on_restart(self): pass
    def on_random_start(self): pass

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
        self.screen.blit(title_surf, (self.board_x, int(25 * self.font_scale)))
        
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
        major_w = max(3, int(6 * self.font_scale))
        border_r = max(2, int(4 * self.font_scale))
        
        for i in range(1, 3):
            x = self.board_x + i * self.cell_size
            pygame.draw.line(self.screen, COLOR_GRID_MAJOR, (x, self.board_y + major_w), (x, self.board_y + self.board_size - major_w), width=major_w)
            y = self.board_y + i * self.cell_size
            pygame.draw.line(self.screen, COLOR_GRID_MAJOR, (self.board_x + major_w, y), (self.board_x + self.board_size - major_w, y), width=major_w)
            
        pygame.draw.rect(self.screen, COLOR_GRID_MAJOR, (self.board_x, self.board_y, self.board_size, self.board_size), width=major_w, border_radius=border_r)

    def draw_subboard_grids(self):
        """Draws the 9 small 3x3 grids inside the subboards."""
        minor_w = max(1, int(2 * self.font_scale))
        for r in range(3):
            for c in range(3):
                ox = self.board_x + c * self.cell_size + self.sub_padding
                oy = self.board_y + r * self.cell_size + self.sub_padding
                
                for i in range(1, 3):
                    lx = ox + i * self.sub_cell_size
                    pygame.draw.line(self.screen, COLOR_GRID_MINOR, (lx, oy), (lx, oy + self.sub_size), width=minor_w)
                    ly = oy + i * self.sub_cell_size
                    pygame.draw.line(self.screen, COLOR_GRID_MINOR, (ox, ly), (ox + self.sub_size, ly), width=minor_w)

    def draw_subboard_pieces(self):
        """Draws the small X's and O's inside all the subboards."""
        piece_w = max(2, int(4 * self.font_scale))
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
                           pygame.draw.line(self.screen, COLOR_RED, (cx - size, cy - size), (cx + size, cy + size), width=piece_w)
                           pygame.draw.line(self.screen, COLOR_RED, (cx + size, cy - size), (cx - size, cy + size), width=piece_w)
                       elif cell == 'O':
                           radius = self.sub_cell_size * 0.3
                           pygame.draw.circle(self.screen, COLOR_BLUE, (int(cx), int(cy)), int(radius), width=piece_w)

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
            bg_rect = score_rect.inflate(int(4 * self.font_scale), int(2 * self.font_scale))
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
        alpha = int(30 + 15)
        glow_color = (*COLOR_ACTIVE_GLOW, alpha)

        glow_surf = pygame.Surface((self.cell_size - 4, self.cell_size - 4), pygame.SRCALPHA)
        pygame.draw.rect(glow_surf, glow_color, (0, 0, self.cell_size - 4, self.cell_size - 4), border_radius=0)
        
        for r, c in active_boards:
            bx = self.board_x + c * self.cell_size + 2
            by = self.board_y + r * self.cell_size + 2
            self.screen.blit(glow_surf, (bx, by))

    def draw_subboard_won_overlays(self):
        """Draws large translucent shapes and fills over completed subboards."""
        overlay_w = max(3, int(10 * self.font_scale))
        draw_w = max(2, int(6 * self.font_scale))
        cross_w = max(1, int(4 * self.font_scale))
        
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
                    margin = int(size * 0.2)
                    pygame.draw.line(overlay, (*COLOR_RED, 180), (margin, margin), (size - margin, size - margin), width=overlay_w)
                    pygame.draw.line(overlay, (*COLOR_RED, 180), (size - margin, margin), (margin, size - margin), width=overlay_w)
                elif winner == 'O':
                    pygame.draw.rect(overlay, (*COLOR_BLUE, 25), (0, 0, size, size), border_radius=10)
                    radius = (size - int(size * 0.4)) // 2
                    pygame.draw.circle(overlay, (*COLOR_BLUE, 180), (size // 2, size // 2), radius, width=overlay_w)
                elif winner == 'Draw':
                    pygame.draw.rect(overlay, (*COLOR_DRAW_LOCK, 50), (0, 0, size, size), border_radius=10)
                    margin = int(size * 0.22)
                    pygame.draw.line(overlay, (*COLOR_DRAW_LOCK, 150), (margin, size // 2), (size - margin, size // 2), width=draw_w)
                    pygame.draw.line(overlay, (*COLOR_DRAW_LOCK, 150), (size // 2 - int(20 * self.font_scale), size // 2 - int(20 * self.font_scale)), (size // 2 + int(20 * self.font_scale), size // 2 + int(20 * self.font_scale)), width=cross_w)

                self.screen.blit(overlay, (bx, by))

    def draw_control_panel(self):
        """Renders status info, turn indicators, slider controls, and buttons on the right side."""
        px = self.panel_x
        py = self.panel_y
        pw = self.panel_width
        ph = self.panel_height
        scale = self.font_scale

        # Draw panel background card
        pygame.draw.rect(self.screen, COLOR_PANEL_BG, (px, py, pw, ph), border_radius=int(12 * scale))
        pygame.draw.rect(self.screen, COLOR_GRID_MAJOR, (px, py, pw, ph), width=1, border_radius=int(12 * scale))

        # Title/Header in panel
        title_surf = self.font_header.render("ÉTAT DU JEU", True, COLOR_TEXT_LIGHT)
        self.screen.blit(title_surf, (px + int(15 * scale), py + int(10 * scale)))

        # Divider line
        pygame.draw.line(self.screen, COLOR_GRID_MINOR, (px + int(15 * scale), py + int(32 * scale)), (px + pw - int(15 * scale), py + int(32 * scale)), width=max(1, int(2 * scale)))

        # Player Turn / Result Indicator
        if self.simulation_status is not None:
            turn_text = "Statut :"
            player_name = "SIMULATION..."
            player_color = COLOR_EVAL_HIGHLIGHT
        elif self.game.winner is not None:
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
        self.screen.blit(turn_lbl, (px + int(15 * scale), py + int(44 * scale)))

        badge_rect = pygame.Rect(px + int(75 * scale), py + int(41 * scale), int(145 * scale), int(24 * scale))
        pygame.draw.rect(self.screen, (27, 18, 44), badge_rect, border_radius=int(5 * scale))
        
        badge_text = self.font_button.render(player_name, True, player_color)
        badge_text_rect = badge_text.get_rect(center=badge_rect.center)
        self.screen.blit(badge_text, badge_text_rect)

        # Target Board help text
        target_lbl_text = "Progression :" if self.simulation_status is not None else "Prochain coup :"
        target_lbl = self.font_body.render(target_lbl_text, True, COLOR_TEXT_MUTED)
        self.screen.blit(target_lbl, (px + int(15 * scale), py + int(75 * scale)))

        if self.simulation_status is not None:
            target_str = f"Coup {self.simulation_status[0]} sur {self.simulation_status[1]}"
            target_color = COLOR_TEXT_LIGHT
        elif self.game.winner is not None:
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
        self.screen.blit(target_val, (px + int(15 * scale), py + int(95 * scale)))

        # Move Count
        move_lbl = self.font_body.render("Mouvements joués :", True, COLOR_TEXT_MUTED)
        self.screen.blit(move_lbl, (px + int(15 * scale), py + int(128 * scale)))
        
        move_val = self.font_header.render(str(len(self.game.history)), True, COLOR_TEXT_LIGHT)
        self.screen.blit(move_val, (px + int(15 * scale), py + int(148 * scale)))

        # Draw Slider
        self.depth_slider.draw(self.screen, self.font_body, self.font_button, self.font_scale)

        # Draw Buttons
        for btn in self.buttons:
            btn.draw(self.screen, self.font_button)

        # Determine tooltip text
        active_tooltip = "Survolez un bouton pour voir son utilité."
        is_default = True
        for btn in self.buttons:
            if btn.is_hovered and btn.tooltip_text:
                active_tooltip = btn.tooltip_text
                is_default = False
                break
                
        # Show last AI move info if not hovering any button and visibility is active
        if is_default and self.ai_visualize and getattr(self, 'last_ai_move_info', None) is not None:
            info = self.last_ai_move_info
            br, bc, sr, sc = info["move"]
            score = info["score"]
            num_alt = info["num_alternatives"]
            
            row_names = ["Haut", "Centre", "Bas"]
            col_names = ["Gauche", "Centre", "Droite"]
            
            score_str = "WIN" if score >= 90000 else ("LOSS" if score <= -90000 else f"{score:+d}")
            alt_str = f" (choix parmi {num_alt} coups égaux)" if num_alt > 1 else " (coup unique)"
            
            active_tooltip = f"Dernier coup IA : Grille {row_names[br]}-{col_names[bc]} à ({row_names[sr]}-{col_names[sc]}). Score: {score_str}{alt_str}."
            is_default = False
                
        # Draw Tooltip Card below the buttons
        tooltip_y = self.btn_fullscreen.rect.bottom + int(15 * scale)
        tooltip_h = int(55 * scale)
        self.draw_tooltip(active_tooltip, px, tooltip_y, pw, tooltip_h, scale, is_default)

    def draw_tooltip(self, text, x, y, width, height, scale, is_default=False):
        """Draws a beautiful tooltip card with wrapped text at the bottom of the controls."""
        rect = pygame.Rect(x, y, width, height)
        # Draw card background
        pygame.draw.rect(self.screen, (27, 18, 44), rect, border_radius=int(8 * scale))
        pygame.draw.rect(self.screen, COLOR_GRID_MAJOR, rect, width=1, border_radius=int(8 * scale))
        
        # Inner padding for text
        pad_x = int(12 * scale)
        pad_y = int(8 * scale)
        text_rect = pygame.Rect(x + pad_x, y + pad_y, width - 2 * pad_x, height - 2 * pad_y)
        
        # Word wrap logic
        words = text.split(' ')
        lines = []
        current_line = []
        for word in words:
            test_line = ' '.join(current_line + [word]) if current_line else word
            w, h = self.font_body.size(test_line)
            if w <= text_rect.width:
                current_line.append(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
        if current_line:
            lines.append(' '.join(current_line))
            
        # Draw lines
        line_y = text_rect.y
        text_color = COLOR_TEXT_MUTED if is_default else COLOR_TEXT_LIGHT
        for line in lines:
            line_surf = self.font_body.render(line, True, text_color)
            self.screen.blit(line_surf, (text_rect.x, line_y))
            line_y += self.font_body.get_linesize()


    def draw_game_over_overlay(self):
        """Draws a sleek banner next to the title instead of blocking the screen."""
        scale = self.font_scale
        title_surf = self.font_title.render("MEGA MORPION", True, COLOR_TEXT_LIGHT)
        title_w = title_surf.get_width()

        bx = self.board_x + title_w + int(20 * scale)
        by = int(25 * scale)
        bw = int(260 * scale)
        bh = int(38 * scale)
        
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
        pygame.draw.rect(banner_surf, bg_color, (0, 0, bw, bh), border_radius=int(8 * scale))
        pygame.draw.rect(banner_surf, color, (0, 0, bw, bh), width=2, border_radius=int(8 * scale))
        
        # Center the text
        text_surf = self.font_header.render(text, True, color)
        text_rect = text_surf.get_rect(center=(bw // 2, bh // 2))
        banner_surf.blit(text_surf, text_rect)
        
        self.screen.blit(banner_surf, (bx, by))
