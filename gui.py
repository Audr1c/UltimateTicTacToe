import pygame
import math
import time
import os
import re
import io
from translations import TRANSLATIONS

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
    def __init__(self, x, y, width, height, text, action_callback, bg_color=COLOR_PANEL_BG, hover_color=(56, 38, 84), text_color=COLOR_TEXT_LIGHT, tooltip_text="", icon_name=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.action_callback = action_callback
        self.bg_color = bg_color
        self.hover_color = hover_color
        self.text_color = text_color
        self.is_hovered = False
        self.tooltip_text = tooltip_text
        self.icon_name = icon_name

    def draw(self, screen, font, gui=None):
        # Determine current background color based on hover state
        color = self.hover_color if self.is_hovered else self.bg_color
        
        # Draw rounded button
        pygame.draw.rect(screen, color, self.rect, border_radius=8)
        
        # Draw a subtle border
        pygame.draw.rect(screen, COLOR_GRID_MAJOR, self.rect, width=1, border_radius=8)
        
        # If we have an icon and gui is provided
        if gui is not None and getattr(self, 'icon_name', None) is not None:
            if not self.text:
                # Icon only centered
                icon_size = min(self.rect.width, self.rect.height) - int(14 * gui.font_scale)
                icon_size = max(8, icon_size)
                icon_rect = pygame.Rect(0, 0, icon_size, icon_size)
                icon_rect.center = self.rect.center
                gui.draw_vector_icon(screen, self.icon_name, icon_rect, self.text_color)
            else:
                # Icon on the left + text
                icon_size = min(self.rect.width, self.rect.height) - int(16 * gui.font_scale)
                icon_size = max(8, icon_size)
                icon_rect = pygame.Rect(self.rect.x + int(8 * gui.font_scale), self.rect.y + (self.rect.height - icon_size) // 2, icon_size, icon_size)
                gui.draw_vector_icon(screen, self.icon_name, icon_rect, self.text_color)
                
                # Text centered in the remaining space on the right
                text_surf = font.render(self.text, True, self.text_color)
                text_rect = text_surf.get_rect()
                text_rect.center = (self.rect.x + int(8 * gui.font_scale) + icon_size + (self.rect.width - int(8 * gui.font_scale) - icon_size - int(8 * gui.font_scale)) // 2, self.rect.centery)
                screen.blit(text_surf, text_rect)
        else:
            # Text only centered
            if self.text:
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
        pygame.display.set_caption("Ultimate Morpion")
        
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

        # UI Refactoring states
        self.current_screen = "welcome"  # "welcome" or "game"
        self.panel_open = False
        self.language = "en"
        self.settings_open = False
        
        # Setup translation lookup method
        self.t = lambda key: TRANSLATIONS[self.language].get(key, key)

        # Asset loading and cache setup
        self.assets = {}
        self.svgs = {}
        self.scaled_assets = {}
        self.load_assets()


        # Slider and Buttons setup
        self.setup_controls()


    def load_assets(self):
        """Loads neon image assets and SVG icons from the assets/ folder."""
        assets_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
        
        # Load logo image (still supports high-res PNG logo)
        logo_path = os.path.join(assets_dir, "logo.png")
        if os.path.exists(logo_path):
            try:
                self.assets["logo"] = pygame.image.load(logo_path).convert_alpha()
            except Exception as e:
                print(f"Error loading logo: {e}")
                
        # Load SVG vector files
        svg_dir = os.path.join(assets_dir, "svg")
        svg_keys = ["x", "o", "gear", "undo", "restart", "save", "load", "simulate", "fullscreen", "ai", "eye", "chevron_left", "chevron_right", "close"]
        for key in svg_keys:
            path = os.path.join(svg_dir, f"{key}.svg")
            if os.path.exists(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        self.svgs[key] = f.read()
                except Exception as e:
                    print(f"Error reading SVG {key}: {e}")
            else:
                print(f"Warning: SVG asset file not found: {path}")

    def render_svg(self, name, size, stroke_color, stroke_width=2):
        """Dynamically colors and scales an SVG vector asset, returning a Pygame surface."""
        if name not in self.svgs:
            return None
            
        xml = self.svgs[name]
        
        # 1. Modify width and height attributes in the svg element
        xml = re.sub(r'width="\d+"', f'width="{size}"', xml)
        xml = re.sub(r'height="\d+"', f'height="{size}"', xml)
        
        # 2. Modify stroke-width
        xml = re.sub(r'stroke-width="[^"]+"', f'stroke-width="{stroke_width}"', xml)
        
        # 3. Replace stroke color
        if isinstance(stroke_color, tuple) or isinstance(stroke_color, list):
            # Convert RGB tuple to Hex
            hex_color = f"#{stroke_color[0]:02x}{stroke_color[1]:02x}{stroke_color[2]:02x}"
        else:
            hex_color = str(stroke_color)
        xml = xml.replace('stroke="currentColor"', f'stroke="{hex_color}"')
        
        # 4. Load from BytesIO
        try:
            svg_bytes = io.BytesIO(xml.encode("utf-8"))
            return pygame.image.load(svg_bytes, "temp.svg")
        except Exception as e:
            print(f"Error rendering SVG {name} at size {size}: {e}")
            return None

    def get_scaled_icon(self, name, size, stroke_color=COLOR_TEXT_LIGHT, stroke_width=2):
        """Retrieves a scaled version of an asset or SVG icon from cache, or renders it and caches it."""
        # Special case for PNG logo
        if name == "logo":
            cache_key = ("logo", size)
            if cache_key not in self.scaled_assets:
                if "logo" in self.assets:
                    try:
                        self.scaled_assets[cache_key] = pygame.transform.smoothscale(self.assets["logo"], (size, size))
                    except Exception as e:
                        print(f"Error scaling logo: {e}")
                        self.scaled_assets[cache_key] = None
                else:
                    self.scaled_assets[cache_key] = None
            return self.scaled_assets[cache_key]

        # Normal SVG icons and pieces
        if isinstance(stroke_color, tuple) or isinstance(stroke_color, list):
            color_key = tuple(stroke_color[:3])
        else:
            color_key = stroke_color
            
        cache_key = (name, size, color_key, stroke_width)
        if cache_key not in self.scaled_assets:
            scaled_img = self.render_svg(name, size, stroke_color, stroke_width)
            self.scaled_assets[cache_key] = scaled_img
            
        return self.scaled_assets[cache_key]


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

    @property
    def buttons(self):
        return self.get_active_buttons()

    def get_active_buttons(self):
        if self.settings_open:
            return [self.btn_settings_en, self.btn_settings_fr, self.btn_settings_close]
        elif self.current_screen == "welcome":
            return [self.btn_welcome_play, self.btn_welcome_settings]
        else:
            if self.panel_open:
                return [
                    self.btn_ai_opponent, self.btn_ai_visualize,
                    self.btn_undo, self.btn_restart,
                    self.btn_save, self.btn_load,
                    self.btn_random_start, self.btn_fullscreen,
                    self.btn_panel_toggle
                ]
            else:
                return [self.btn_small_undo, self.btn_small_settings, self.btn_panel_toggle]

    def setup_controls(self):
        # We will use placeholder coordinates because recalculate_layout will position them
        self.depth_slider = Slider(0, 0, 100, min_val=1, max_val=10, initial_val=4, label="Profondeur de l'IA")
        
        # Panel buttons
        self.btn_ai_opponent = Button(0, 0, 1, 1, "", self.toggle_ai_opponent, tooltip_text="", icon_name="ai")
        self.btn_ai_visualize = Button(0, 0, 1, 1, "", self.toggle_ai_visualize, tooltip_text="", icon_name="eye")
        self.btn_undo = Button(0, 0, 1, 1, "", self.on_undo, tooltip_text="", icon_name="undo")
        self.btn_restart = Button(0, 0, 1, 1, "", self.on_restart, tooltip_text="", icon_name="restart")
        self.btn_save = Button(0, 0, 1, 1, "", self.on_save, tooltip_text="", icon_name="save")
        self.btn_load = Button(0, 0, 1, 1, "", self.on_load, tooltip_text="", icon_name="load")
        self.btn_random_start = Button(0, 0, 1, 1, "", self.on_random_start, tooltip_text="", icon_name="simulate")
        self.btn_fullscreen = Button(0, 0, 1, 1, "", self.toggle_fullscreen, tooltip_text="", icon_name="fullscreen")
        
        # Floating / game UI buttons (rounded squares)
        self.btn_small_undo = Button(0, 0, 1, 1, "", self.on_undo, tooltip_text="", icon_name="undo")
        self.btn_small_settings = Button(0, 0, 1, 1, "", self.open_settings, tooltip_text="", icon_name="gear")
        self.btn_panel_toggle = Button(0, 0, 1, 1, "", self.toggle_panel, tooltip_text="", icon_name="chevron_left")
        
        # Welcome screen buttons
        self.btn_welcome_play = Button(0, 0, 1, 1, "", self.start_game, tooltip_text="")
        self.btn_welcome_settings = Button(0, 0, 1, 1, "", self.open_settings, tooltip_text="", icon_name="gear")
        
        # Settings screen buttons
        self.btn_settings_en = Button(0, 0, 1, 1, "English", lambda: self.change_language("en"))
        self.btn_settings_fr = Button(0, 0, 1, 1, "Français", lambda: self.change_language("fr"))
        self.btn_settings_close = Button(0, 0, 1, 1, "", self.close_settings, icon_name="close")
        
        self.update_button_texts()
        self.recalculate_layout()

    def update_button_texts(self):
        # Update texts on all buttons depending on current language
        ai_opp_yes = self.t("btn_ai_opponent_yes")
        ai_opp_no = self.t("btn_ai_opponent_no")
        self.btn_ai_opponent.text = ai_opp_yes if self.ai_enabled else ai_opp_no
        self.btn_ai_opponent.tooltip_text = self.t("tooltip_ai_opponent")
        
        ai_vis_yes = self.t("btn_ai_visualize_yes")
        ai_vis_no = self.t("btn_ai_visualize_no")
        self.btn_ai_visualize.text = ai_vis_yes if self.ai_visualize else ai_vis_no
        self.btn_ai_visualize.tooltip_text = self.t("tooltip_ai_visualize")
        
        self.btn_undo.text = self.t("btn_undo")
        self.btn_undo.tooltip_text = self.t("tooltip_undo")
        
        self.btn_restart.text = self.t("btn_restart")
        self.btn_restart.tooltip_text = self.t("tooltip_restart")
        
        self.btn_save.text = self.t("btn_save")
        self.btn_save.tooltip_text = self.t("tooltip_save")
        
        self.btn_load.text = self.t("btn_load")
        self.btn_load.tooltip_text = self.t("tooltip_load")
        
        self.btn_random_start.text = self.t("btn_random_start")
        self.btn_random_start.tooltip_text = self.t("tooltip_random_start")
        
        self.btn_fullscreen.text = self.t("btn_fullscreen")
        self.btn_fullscreen.tooltip_text = self.t("tooltip_fullscreen")
        
        # Welcome screen buttons
        self.btn_welcome_play.text = self.t("btn_play")
        self.btn_welcome_settings.text = self.t("btn_settings")
        
        # Floating buttons tooltips
        self.btn_small_undo.tooltip_text = self.t("tooltip_undo")
        self.btn_small_settings.tooltip_text = self.t("tooltip_settings")
        self.btn_panel_toggle.tooltip_text = self.t("tooltip_close_panel") if self.panel_open else self.t("tooltip_open_panel")
        
        # Slider Label
        if hasattr(self, 'depth_slider') and self.depth_slider is not None:
            self.depth_slider.label = "AI Depth" if self.language == "en" else "Profondeur de l'IA"

    def toggle_ai_opponent(self):
        self.ai_enabled = not self.ai_enabled
        self.update_button_texts()

    def toggle_ai_visualize(self):
        self.ai_visualize = not self.ai_visualize
        self.update_button_texts()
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

    def handle_resize(self, w, h):
        if not self.is_fullscreen:
            self.normal_width = w
            self.normal_height = h
            self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE | pygame.DOUBLEBUF)
        self.width = w
        self.height = h
        self.recalculate_layout()

    def toggle_panel(self):
        self.panel_open = not self.panel_open
        self.update_button_texts()
        self.recalculate_layout()

    def start_game(self):
        self.current_screen = "game"
        self.update_button_texts()
        self.recalculate_layout()

    def open_settings(self):
        self.settings_open = True
        self.update_button_texts()
        self.recalculate_layout()

    def close_settings(self):
        self.settings_open = False
        self.update_button_texts()
        self.recalculate_layout()

    def change_language(self, lang):
        self.language = lang
        self.update_button_texts()
        self.recalculate_layout()

    def recalculate_layout(self):
        # Clear scaled assets cache to force re-scaling at the new dimensions
        self.scaled_assets.clear()
        
        self.width, self.height = self.screen.get_size()
        
        # Calculate dynamic scaling factor
        self.font_scale = min(self.width / 900.0, self.height / 700.0)
        self.font_scale = max(0.8, min(2.5, self.font_scale))
        self.init_fonts()
        
        scale = self.font_scale
        
        # 1. Main Grid Layout (Centered in window)
        header_y_bottom = int(85 * scale)
        remaining_h = self.height - header_y_bottom
        
        margin_x = int(40 * scale)
        margin_y = int(20 * scale)
        
        max_board_w = self.width - margin_x * 2
        max_board_h = remaining_h - margin_y * 2
        
        board_size = min(max_board_w, max_board_h)
        board_size = max(270, (board_size // 9) * 9)
        
        self.board_size = board_size
        self.cell_size = self.board_size // 3
        self.sub_padding = max(4, self.cell_size // 22)
        self.sub_size = self.cell_size - (2 * self.sub_padding)
        self.sub_cell_size = self.sub_size / 3.0
        
        self.board_x = (self.width - self.board_size) // 2
        self.board_y = header_y_bottom + (remaining_h - self.board_size) // 2
        
        # 2. Side Panel Layout (Overlay on the right side)
        panel_w = int(260 * scale)
        self.panel_width = max(200, min(350, panel_w))
        self.panel_x = self.width - self.panel_width - int(20 * scale)
        self.panel_y = header_y_bottom
        self.panel_height = self.height - header_y_bottom - int(20 * scale)
        
        # Depth Slider position
        slider_y = self.panel_y + int(185 * scale)
        self.depth_slider.x = self.panel_x + int(15 * scale)
        self.depth_slider.y = slider_y
        self.depth_slider.width = self.panel_width - int(30 * scale)
        self.depth_slider.update_layout(scale)
        
        # Panel buttons geometry
        btn_h = int(34 * scale)
        btn_spacing = int(8 * scale)
        half_w = (self.panel_width - int(30 * scale) - btn_spacing) // 2
        
        btn_y = slider_y + int(45 * scale)
        self.btn_ai_opponent.rect = pygame.Rect(self.panel_x + int(15 * scale), btn_y, half_w, btn_h)
        self.btn_ai_visualize.rect = pygame.Rect(self.panel_x + int(15 * scale) + half_w + btn_spacing, btn_y, half_w, btn_h)
        
        btn_y += btn_h + btn_spacing
        self.btn_undo.rect = pygame.Rect(self.panel_x + int(15 * scale), btn_y, half_w, btn_h)
        self.btn_restart.rect = pygame.Rect(self.panel_x + int(15 * scale) + half_w + btn_spacing, btn_y, half_w, btn_h)
        
        btn_y += btn_h + btn_spacing
        self.btn_save.rect = pygame.Rect(self.panel_x + int(15 * scale), btn_y, half_w, btn_h)
        self.btn_load.rect = pygame.Rect(self.panel_x + int(15 * scale) + half_w + btn_spacing, btn_y, half_w, btn_h)
        
        btn_y += btn_h + btn_spacing
        self.btn_random_start.rect = pygame.Rect(self.panel_x + int(15 * scale), btn_y, half_w, btn_h)
        self.btn_fullscreen.rect = pygame.Rect(self.panel_x + int(15 * scale) + half_w + btn_spacing, btn_y, half_w, btn_h)
        
        # 3. Floating Game Buttons
        float_size = int(45 * scale)
        self.btn_small_settings.rect = pygame.Rect(self.width - float_size - int(20 * scale), int(20 * scale), float_size, float_size)
        self.btn_small_undo.rect = pygame.Rect(self.width - float_size - int(20 * scale), self.height - float_size - int(20 * scale), float_size, float_size)
        
        # Panel Toggle Tab (Chevron tab on the border)
        tab_w = int(25 * scale)
        tab_h = int(60 * scale)
        if self.panel_open:
            self.btn_panel_toggle.rect = pygame.Rect(self.panel_x - tab_w, self.panel_y + (self.panel_height - tab_h) // 2, tab_w, tab_h)
            self.btn_panel_toggle.icon_name = "chevron_right"
        else:
            self.btn_panel_toggle.rect = pygame.Rect(self.width - tab_w, (self.height - tab_h) // 2, tab_w, tab_h)
            self.btn_panel_toggle.icon_name = "chevron_left"
            
        # 4. Welcome Screen Buttons
        play_w = int(200 * scale)
        play_h = int(50 * scale)
        self.btn_welcome_play.rect = pygame.Rect((self.width - play_w) // 2, self.height // 2 - int(20 * scale), play_w, play_h)
        self.btn_welcome_settings.rect = pygame.Rect((self.width - play_w) // 2, self.btn_welcome_play.rect.bottom + int(15 * scale), play_w, play_h)
        
        # 5. Settings Modal Layout
        modal_w = int(350 * scale)
        modal_h = int(220 * scale)
        modal_x = (self.width - modal_w) // 2
        modal_y = (self.height - modal_h) // 2
        
        lang_btn_w = int(100 * scale)
        lang_btn_h = int(35 * scale)
        self.btn_settings_en.rect = pygame.Rect(modal_x + int(50 * scale), modal_y + int(85 * scale), lang_btn_w, lang_btn_h)
        self.btn_settings_fr.rect = pygame.Rect(modal_x + modal_w - lang_btn_w - int(50 * scale), modal_y + int(85 * scale), lang_btn_w, lang_btn_h)
        
        close_btn_w = int(140 * scale)
        close_btn_h = int(35 * scale)
        self.btn_settings_close.rect = pygame.Rect(modal_x + (modal_w - close_btn_w) // 2, modal_y + int(150 * scale), close_btn_w, close_btn_h)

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
        
        if self.current_screen == "welcome":
            self.draw_welcome_screen()
        else: # game screen
            # Draw Header/Title
            title_surf = self.font_title.render("ULTIMATE MORPION", True, COLOR_TEXT_LIGHT)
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
            
            # Draw small floating buttons if panel is closed
            if not self.panel_open:
                self.btn_small_undo.draw(self.screen, self.font_button, self)
                self.btn_small_settings.draw(self.screen, self.font_button, self)
                
            # If panel is open, draw dim overlay on the board first, then draw the panel
            if self.panel_open:
                dim_surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
                dim_surf.fill((12, 6, 20, 160)) # translucent dark mauve dimming
                self.screen.blit(dim_surf, (0, 0))
                
                # Draw control panel and buttons
                self.draw_control_panel()
                
            # Draw panel toggle tab (always shown so we can toggle it)
            self.btn_panel_toggle.draw(self.screen, self.font_button, self)
            
            # Draw game over overlay if game is won/drawn
            if self.game.winner is not None:
                self.draw_game_over_overlay()
                
        # Draw Settings modal overlay on top of everything if open
        if self.settings_open:
            self.draw_settings_overlay()

        pygame.display.flip()

    def draw_welcome_screen(self):
        scale = self.font_scale
        
        # Premium background circles
        bg_circle_color = (36, 24, 58)
        pygame.draw.circle(self.screen, bg_circle_color, (0, 0), int(300 * scale))
        pygame.draw.circle(self.screen, bg_circle_color, (self.width, self.height), int(400 * scale))
        
        logo_drawn = False
        if "logo" in self.assets:
            logo_size = int(220 * scale)
            img_logo = self.get_scaled_icon("logo", logo_size)
            if img_logo is not None:
                logo_rect = img_logo.get_rect(center=(self.width // 2, self.height // 3 - int(10 * scale)))
                self.screen.blit(img_logo, logo_rect)
                logo_drawn = True
                
        if not logo_drawn:
            # Fallback to text title
            title_text = self.t("title")
            title_surf = self.font_title.render(title_text, True, COLOR_TEXT_LIGHT)
            title_rect = title_surf.get_rect(center=(self.width // 2, self.height // 3))
            self.screen.blit(title_surf, title_rect)
        
        # Center subtitle
        sub_text = self.t("welcome_sub")
        sub_surf = self.font_body.render(sub_text, True, COLOR_TEXT_MUTED)
        # Shift subtitle down slightly if logo is drawn, because the logo is vertical
        sub_y = self.height // 3 + int(115 * scale) if logo_drawn else self.height // 3 + int(45 * scale)
        sub_rect = sub_surf.get_rect(center=(self.width // 2, sub_y))
        self.screen.blit(sub_surf, sub_rect)
        
        # Draw buttons
        # Shift play button down slightly if logo is drawn to avoid overlapping
        play_y = self.height // 2 + int(40 * scale) if logo_drawn else self.height // 2 - int(20 * scale)
        play_w = self.btn_welcome_play.rect.width
        play_h = self.btn_welcome_play.rect.height
        self.btn_welcome_play.rect = pygame.Rect((self.width - play_w) // 2, play_y, play_w, play_h)
        self.btn_welcome_settings.rect = pygame.Rect((self.width - play_w) // 2, self.btn_welcome_play.rect.bottom + int(15 * scale), play_w, play_h)
        
        self.btn_welcome_play.draw(self.screen, self.font_button, self)
        self.btn_welcome_settings.draw(self.screen, self.font_button, self)

    def draw_settings_overlay(self):
        scale = self.font_scale
        
        # Darken the background
        overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        overlay.fill((12, 6, 20, 190))
        self.screen.blit(overlay, (0, 0))
        
        # Draw modal card
        modal_w = int(350 * scale)
        modal_h = int(220 * scale)
        modal_x = (self.width - modal_w) // 2
        modal_y = (self.height - modal_h) // 2
        
        pygame.draw.rect(self.screen, COLOR_PANEL_BG, (modal_x, modal_y, modal_w, modal_h), border_radius=int(12 * scale))
        pygame.draw.rect(self.screen, COLOR_GRID_MAJOR, (modal_x, modal_y, modal_w, modal_h), width=2, border_radius=int(12 * scale))
        
        # Draw Title
        title_surf = self.font_header.render(self.t("settings_title"), True, COLOR_TEXT_LIGHT)
        title_rect = title_surf.get_rect(center=(modal_x + modal_w // 2, modal_y + int(30 * scale)))
        self.screen.blit(title_surf, title_rect)
        
        # Divider line
        pygame.draw.line(self.screen, COLOR_GRID_MINOR, (modal_x + int(20 * scale), modal_y + int(50 * scale)), (modal_x + modal_w - int(20 * scale), modal_y + int(50 * scale)), width=max(1, int(1.5 * scale)))
        
        # Draw Language Label
        lang_lbl = self.font_body.render(self.t("lang_lbl"), True, COLOR_TEXT_LIGHT)
        self.screen.blit(lang_lbl, (modal_x + int(35 * scale), modal_y + int(65 * scale)))
        
        # Draw modal buttons
        self.btn_settings_en.draw(self.screen, self.font_button, self)
        self.btn_settings_fr.draw(self.screen, self.font_button, self)
        self.btn_settings_close.draw(self.screen, self.font_button, self)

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
        piece_size = int(self.sub_cell_size * 0.65)
        
        img_x = self.get_scaled_icon("x", piece_size, COLOR_RED, stroke_width=2.5) if "x" in self.svgs else None
        img_o = self.get_scaled_icon("o", piece_size, COLOR_BLUE, stroke_width=2.5) if "o" in self.svgs else None
        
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
                           if img_x is not None:
                               self.screen.blit(img_x, (int(cx - piece_size / 2.0), int(cy - piece_size / 2.0)))
                           else:
                               size = self.sub_cell_size * 0.3
                               pygame.draw.line(self.screen, COLOR_RED, (cx - size, cy - size), (cx + size, cy + size), width=piece_w)
                               pygame.draw.line(self.screen, COLOR_RED, (cx + size, cy - size), (cx - size, cy + size), width=piece_w)
                       elif cell == 'O':
                           if img_o is not None:
                               self.screen.blit(img_o, (int(cx - piece_size / 2.0), int(cy - piece_size / 2.0)))
                           else:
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
        big_piece_size = int((self.cell_size - 4) * 0.65)
        
        img_x = self.get_scaled_icon("x", big_piece_size, COLOR_RED, stroke_width=3) if "x" in self.svgs else None
        img_o = self.get_scaled_icon("o", big_piece_size, COLOR_BLUE, stroke_width=3) if "o" in self.svgs else None
        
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
                    if img_x is not None:
                        px = (size - big_piece_size) // 2
                        py = (size - big_piece_size) // 2
                        overlay.blit(img_x, (px, py))
                    else:
                        margin = int(size * 0.2)
                        pygame.draw.line(overlay, (*COLOR_RED, 180), (margin, margin), (size - margin, size - margin), width=overlay_w)
                        pygame.draw.line(overlay, (*COLOR_RED, 180), (size - margin, margin), (margin, size - margin), width=overlay_w)
                elif winner == 'O':
                    pygame.draw.rect(overlay, (*COLOR_BLUE, 25), (0, 0, size, size), border_radius=10)
                    if img_o is not None:
                        px = (size - big_piece_size) // 2
                        py = (size - big_piece_size) // 2
                        overlay.blit(img_o, (px, py))
                    else:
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
        title_surf = self.font_header.render(self.t("panel_title"), True, COLOR_TEXT_LIGHT)
        self.screen.blit(title_surf, (px + int(15 * scale), py + int(10 * scale)))

        # Divider line
        pygame.draw.line(self.screen, COLOR_GRID_MINOR, (px + int(15 * scale), py + int(32 * scale)), (px + pw - int(15 * scale), py + int(32 * scale)), width=max(1, int(2 * scale)))

        # Player Turn / Result Indicator
        if self.simulation_status is not None:
            turn_text = self.t("status")
            player_name = self.t("sim_in_progress")
            player_color = COLOR_EVAL_HIGHLIGHT
        elif self.game.winner is not None:
            turn_text = self.t("result")
            if self.game.winner == 'Draw':
                player_name = self.t("draw")
                player_color = COLOR_TEXT_LIGHT
            else:
                player_name = self.t("victory_red") if self.game.winner == 'X' else self.t("victory_blue")
                player_color = COLOR_RED if self.game.winner == 'X' else COLOR_BLUE
        else:
            turn_text = self.t("turn")
            if self.active_ai_thread is not None:
                player_name = self.t("ai_thinking")
                player_color = COLOR_EVAL_HIGHLIGHT
            else:
                player_name = self.t("red_turn") if self.game.current_player == 'X' else self.t("blue_turn")
                player_color = COLOR_RED if self.game.current_player == 'X' else COLOR_BLUE
        
        turn_lbl = self.font_body.render(turn_text, True, COLOR_TEXT_MUTED)
        self.screen.blit(turn_lbl, (px + int(15 * scale), py + int(44 * scale)))

        badge_rect = pygame.Rect(px + int(75 * scale), py + int(41 * scale), int(145 * scale), int(24 * scale))
        pygame.draw.rect(self.screen, (27, 18, 44), badge_rect, border_radius=int(5 * scale))
        
        badge_text = self.font_button.render(player_name, True, player_color)
        badge_text_rect = badge_text.get_rect(center=badge_rect.center)
        self.screen.blit(badge_text, badge_text_rect)

        # Target Board help text
        target_lbl_text = self.t("progression") if self.simulation_status is not None else self.t("next_move")
        target_lbl = self.font_body.render(target_lbl_text, True, COLOR_TEXT_MUTED)
        self.screen.blit(target_lbl, (px + int(15 * scale), py + int(75 * scale)))

        if self.simulation_status is not None:
            target_str = self.t("move_num").format(self.simulation_status[0], self.simulation_status[1])
            target_color = COLOR_TEXT_LIGHT
        elif self.game.winner is not None:
            target_str = self.t("game_over")
            target_color = COLOR_TEXT_MUTED
        elif self.active_ai_thread is not None:
            target_str = self.t("ai_thinking")
            target_color = COLOR_EVAL_HIGHLIGHT
        elif self.game.active_subboard is None:
            target_str = self.t("any_board")
            target_color = COLOR_ACTIVE_GLOW
        else:
            r, c = self.game.active_subboard
            board_names = self.t("board_names")
            row_name = board_names["rows"][r]
            col_name = board_names["cols"][c]
            grid_prefix = "Grid" if self.language == "en" else "Grille"
            target_str = f"{grid_prefix} {row_name} - {col_name}"
            target_color = COLOR_TEXT_LIGHT

        target_val = self.font_button.render(target_str, True, target_color)
        self.screen.blit(target_val, (px + int(15 * scale), py + int(95 * scale)))

        # Move Count
        move_lbl = self.font_body.render(self.t("moves_played"), True, COLOR_TEXT_MUTED)
        self.screen.blit(move_lbl, (px + int(15 * scale), py + int(128 * scale)))
        
        move_val = self.font_header.render(str(len(self.game.history)), True, COLOR_TEXT_LIGHT)
        self.screen.blit(move_val, (px + int(15 * scale), py + int(148 * scale)))

        # Draw Slider
        self.depth_slider.draw(self.screen, self.font_body, self.font_button, self.font_scale)

        # Draw Buttons
        for btn in self.buttons:
            # Skip drawing toggle tab in control panel since we handle it externally
            if btn == self.btn_panel_toggle:
                continue
            btn.draw(self.screen, self.font_button, self)

        # Determine tooltip text
        active_tooltip = self.t("tooltip_hover")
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
            
            board_names = self.t("board_names")
            br_name = board_names["rows"][br]
            bc_name = board_names["cols"][bc]
            sr_name = board_names["rows"][sr]
            sc_name = board_names["cols"][sc]
            
            score_str = "WIN" if score >= 90000 else ("LOSS" if score <= -90000 else f"{score:+d}")
            alt_str = self.t("choice_alt").format(num_alt) if num_alt > 1 else self.t("choice_unique")
            
            active_tooltip = self.t("last_ai_move").format(br_name, bc_name, sr_name, sc_name, score_str, alt_str)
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

    def draw_vector_icon(self, screen, name, rect, color):
        """Draws a premium icon centered in the given rect. Falls back to vector drawing if asset missing."""
        x, y, w, h = rect
        size = min(w, h)
        
        # Try to use SVG asset first
        scaled_img = self.get_scaled_icon(name, size, color, stroke_width=2) if name in self.svgs else None
        if scaled_img is not None:
            icon_x = x + (w - size) // 2
            icon_y = y + (h - size) // 2
            screen.blit(scaled_img, (icon_x, icon_y))
            return
            
        # --- Fallback to vector drawing ---
        cx, cy = x + w // 2, y + h // 2
        scale = self.font_scale

        
        if name == "gear":
            # Outer gear circle
            r_out = min(w, h) // 2
            r_in = max(2, r_out // 3)
            pygame.draw.circle(screen, color, (cx, cy), r_out, width=max(1, int(1.5 * scale)))
            pygame.draw.circle(screen, color, (cx, cy), r_in, width=max(1, int(1.2 * scale)))
            # Teeth
            num_teeth = 8
            for i in range(num_teeth):
                angle = i * (2 * math.pi / num_teeth)
                tx1 = cx + int((r_out - 2) * math.cos(angle))
                ty1 = cy + int((r_out - 2) * math.sin(angle))
                tx2 = cx + int((r_out + 3) * math.cos(angle))
                ty2 = cy + int((r_out + 3) * math.sin(angle))
                pygame.draw.line(screen, color, (tx1, ty1), (tx2, ty2), width=max(2, int(2.5 * scale)))
                
        elif name == "undo":
            # Back arrow
            ax = x + 2
            ay = cy
            pygame.draw.line(screen, color, (ax, ay), (x + w - 2, ay), width=max(2, int(2.5 * scale)))
            pygame.draw.line(screen, color, (ax, ay), (ax + w // 3, ay - h // 3), width=max(2, int(2.5 * scale)))
            pygame.draw.line(screen, color, (ax, ay), (ax + w // 3, ay + h // 3), width=max(2, int(2.5 * scale)))
            
        elif name == "restart":
            # Circular restart arrow
            r = min(w, h) // 2 - 2
            num_points = 18
            points = []
            for i in range(num_points):
                angle = -math.pi / 2 + i * (1.55 * math.pi / num_points)
                px = cx + int(r * math.cos(angle))
                py = cy + int(r * math.sin(angle))
                points.append((px, py))
            if len(points) > 1:
                pygame.draw.lines(screen, color, False, points, width=max(2, int(2 * scale)))
            # Arrow head at the end
            ax, ay = points[-1]
            pygame.draw.line(screen, color, (ax, ay), (ax - int(4 * scale), ay - int(4 * scale)), width=max(2, int(2 * scale)))
            pygame.draw.line(screen, color, (ax, ay), (ax - int(4 * scale), ay + int(4 * scale)), width=max(2, int(2 * scale)))
            
        elif name == "save":
            # Floppy disk icon
            pygame.draw.rect(screen, color, (x, y, w, h), width=max(2, int(2 * scale)), border_radius=2)
            pygame.draw.rect(screen, color, (x + w // 4, y + h // 2, w // 2, h // 2 - 1), width=max(1, int(1.5 * scale)))
            pygame.draw.rect(screen, color, (x + w // 3, y + 2, w // 3, h // 4), width=max(1, int(1.5 * scale)))
            
        elif name == "load":
            # Open folder icon
            pygame.draw.rect(screen, color, (x, y + h // 4, w - 2, 3 * h // 4 - 1), width=max(2, int(2 * scale)), border_radius=2)
            pygame.draw.polygon(screen, color, [(x + 2, y + h // 4), (x + 6, y + 2), (x + w // 3 + 2, y + 2), (x + w // 3 + 6, y + h // 4)], width=max(1, int(1.5 * scale)))
            
        elif name == "simulate":
            # Lightning bolt icon
            points = [
                (cx + w // 6, y),
                (cx - w // 3, cy + h // 12),
                (cx - w // 12, cy + h // 12),
                (cx - w // 6, y + h - 1),
                (cx + w // 3, cy - h // 12),
                (cx + w // 12, cy - h // 12)
            ]
            pygame.draw.polygon(screen, color, points, width=max(2, int(2 * scale)))
            
        elif name == "fullscreen":
            # Corners
            sz = max(3, w // 4)
            pygame.draw.line(screen, color, (x, y), (x + sz, y), width=max(2, int(2.2 * scale)))
            pygame.draw.line(screen, color, (x, y), (x, y + sz), width=max(2, int(2.2 * scale)))
            pygame.draw.line(screen, color, (x + w, y), (x + w - sz, y), width=max(2, int(2.2 * scale)))
            pygame.draw.line(screen, color, (x + w, y), (x + w, y + sz), width=max(2, int(2.2 * scale)))
            pygame.draw.line(screen, color, (x, y + h), (x + sz, y + h), width=max(2, int(2.2 * scale)))
            pygame.draw.line(screen, color, (x, y + h), (x, y + h - sz), width=max(2, int(2.2 * scale)))
            pygame.draw.line(screen, color, (x + w, y + h), (x + w - sz, y + h), width=max(2, int(2.2 * scale)))
            pygame.draw.line(screen, color, (x + w, y + h), (x + w, y + h - sz), width=max(2, int(2.2 * scale)))
            
        elif name == "ai":
            # Robot Head
            r_head = pygame.Rect(x + 2, y + h // 4, w - 4, 3 * h // 4 - 2)
            pygame.draw.rect(screen, color, r_head, width=max(2, int(2 * scale)), border_radius=3)
            pygame.draw.circle(screen, color, (cx - w // 5, cy + h // 8), max(2, int(2.5 * scale)))
            pygame.draw.circle(screen, color, (cx + w // 5, cy + h // 8), max(2, int(2.5 * scale)))
            pygame.draw.line(screen, color, (cx, y + h // 4), (cx, y + 2), width=max(1, int(1.5 * scale)))
            pygame.draw.circle(screen, color, (cx, y + 2), max(2, int(2.5 * scale)))
            
        elif name == "eye":
            # Eye shape
            pygame.draw.ellipse(screen, color, (x, y + h // 6, w, 2 * h // 3), width=max(2, int(2 * scale)))
            pygame.draw.circle(screen, color, (cx, cy), max(2, int(4 * scale)))
            
        elif name == "chevron_left":
            # Left chevron <
            pygame.draw.line(screen, color, (x + w - 4, y + 4), (x + 4, cy), width=max(2, int(3 * scale)))
            pygame.draw.line(screen, color, (x + 4, cy), (x + w - 4, y + h - 4), width=max(2, int(3 * scale)))
            
        elif name == "chevron_right":
            # Right chevron >
            pygame.draw.line(screen, color, (x + 4, y + 4), (x + w - 4, cy), width=max(2, int(3 * scale)))
            pygame.draw.line(screen, color, (x + w - 4, cy), (x + 4, y + h - 4), width=max(2, int(3 * scale)))
            
        elif name == "close":
            # Cross X
            pygame.draw.line(screen, color, (x + 4, y + 4), (x + w - 4, y + h - 4), width=max(2, int(2.5 * scale)))
            pygame.draw.line(screen, color, (x + w - 4, y + 4), (x + 4, y + h - 4), width=max(2, int(2.5 * scale)))


    def draw_game_over_overlay(self):
        """Draws a sleek banner next to the title instead of blocking the screen."""
        scale = self.font_scale
        title_surf = self.font_title.render("ULTIMATE MORPION", True, COLOR_TEXT_LIGHT)
        title_w = title_surf.get_width()

        bx = self.board_x + title_w + int(20 * scale)
        by = int(25 * scale)
        bw = int(320 * scale)
        bh = int(38 * scale)
        
        if self.game.winner == 'Draw':
            text = self.t("draw")
            color = COLOR_TEXT_LIGHT
            bg_color = (*COLOR_DRAW_LOCK, 40)
        elif self.game.winner == 'X':
            text = self.t("victory_red")
            color = COLOR_RED
            bg_color = (*COLOR_RED, 40)
        else:
            text = self.t("victory_blue")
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
