import os
import pygame
import math

# Initialize Pygame for image operations (headless mode)
os.environ['SDL_VIDEODRIVER'] = 'dummy'
pygame.init()

# Define paths
WORKSPACE_DIR = r"c:\Users\audri\OneDrive\Bureau\Docs\Programation_Elec\Antigravity\MegaMorpion"
ASSETS_DIR = os.path.join(WORKSPACE_DIR, "assets")
os.makedirs(ASSETS_DIR, exist_ok=True)

# Generated files paths
GEN_X_PATH = r"C:\Users\audri\.gemini\antigravity\brain\af1b7b18-f81f-44aa-9500-c95e507f5148\neon_cross_x_1781116708738.png"
GEN_O_PATH = r"C:\Users\audri\.gemini\antigravity\brain\af1b7b18-f81f-44aa-9500-c95e507f5148\neon_circle_o_1781116720122.png"
GEN_LOGO_PATH = r"C:\Users\audri\.gemini\antigravity\brain\af1b7b18-f81f-44aa-9500-c95e507f5148\game_logo_1781116731025.png"

# Target file paths
TARGET_X_PATH = os.path.join(ASSETS_DIR, "x.png")
TARGET_O_PATH = os.path.join(ASSETS_DIR, "o.png")
TARGET_LOGO_PATH = os.path.join(ASSETS_DIR, "logo.png")

def make_transparent(src_path, dest_path, target_size=None):
    """Loads a PNG image with a black background, converts the black to alpha, and saves it."""
    if not os.path.exists(src_path):
        print(f"Source file not found: {src_path}")
        return False
    
    print(f"Processing: {src_path} -> {dest_path}")
    img = pygame.image.load(src_path)
    
    # Scale if requested
    if target_size:
        img = pygame.transform.smoothscale(img, target_size)
    
    width, height = img.get_size()
    
    # Create a new surface with alpha channel
    trans_surf = pygame.Surface((width, height), pygame.SRCALPHA)
    
    # Process pixels
    for x in range(width):
        for y in range(height):
            r, g, b, a = img.get_at((x, y))
            # Calculate alpha based on pixel brightness
            # Since the background is black, the brightness of the pixel
            # corresponds directly to its intended opacity.
            brightness = max(r, g, b)
            
            # Boost the brightness/alpha slightly to make the neon core more solid
            alpha = int(min(255, brightness * 1.2))
            
            # If it's a very dark pixel, make it completely transparent
            if brightness < 15:
                alpha = 0
                
            # Set pixel on transparent surface
            trans_surf.set_at((x, y), (r, g, b, alpha))
            
    pygame.image.save(trans_surf, dest_path)
    print(f"Saved transparent image to {dest_path}")
    return True

# Process X, O and Logo
make_transparent(GEN_X_PATH, TARGET_X_PATH, (256, 256))
make_transparent(GEN_O_PATH, TARGET_O_PATH, (256, 256))
# For the logo, we keep it wide and high resolution
make_transparent(GEN_LOGO_PATH, TARGET_LOGO_PATH, (512, 512))

# --- PROCEDURAL NEON ICONS GENERATION ---
ICON_SIZE = 128
COLOR_TEXT_LIGHT = (226, 217, 243)

def create_icon_surface():
    return pygame.Surface((ICON_SIZE, ICON_SIZE), pygame.SRCALPHA)

def draw_glow_line(surf, p1, p2, color, thickness):
    # Layer 1: Wide very faint glow
    pygame.draw.line(surf, (*color, 35), p1, p2, int(thickness * 3.5))
    # Layer 2: Medium glow
    pygame.draw.line(surf, (*color, 85), p1, p2, int(thickness * 2))
    # Layer 3: Solid core
    pygame.draw.line(surf, (*color, 255), p1, p2, int(thickness))

def draw_glow_circle(surf, center, radius, color, thickness, fill=False):
    if fill:
        # Faint outer fill glow
        pygame.draw.circle(surf, (*color, 25), center, int(radius + 4))
        pygame.draw.circle(surf, (*color, 255), center, radius)
    else:
        pygame.draw.circle(surf, (*color, 35), center, radius, int(thickness * 3.5))
        pygame.draw.circle(surf, (*color, 85), center, radius, int(thickness * 2))
        pygame.draw.circle(surf, (*color, 255), center, radius, int(thickness))

def draw_glow_rect(surf, rect, color, thickness, border_radius=0, fill=False):
    r = pygame.Rect(rect)
    if fill:
        pygame.draw.rect(surf, (*color, 25), r.inflate(6, 6), border_radius=border_radius)
        pygame.draw.rect(surf, (*color, 255), r, border_radius=border_radius)
    else:
        # Draw outlines
        pygame.draw.rect(surf, (*color, 35), r.inflate(int(thickness * 2.5), int(thickness * 2.5)), width=int(thickness * 3.5), border_radius=border_radius)
        pygame.draw.rect(surf, (*color, 85), r.inflate(int(thickness), int(thickness)), width=int(thickness * 2), border_radius=border_radius)
        pygame.draw.rect(surf, (*color, 255), r, width=int(thickness), border_radius=border_radius)

def draw_glow_polygon(surf, points, color, thickness, fill=False):
    if fill:
        pygame.draw.polygon(surf, (*color, 255), points)
    else:
        pygame.draw.polygon(surf, (*color, 35), points, int(thickness * 3.5))
        pygame.draw.polygon(surf, (*color, 85), points, int(thickness * 2))
        pygame.draw.polygon(surf, (*color, 255), points, int(thickness))

# 1. Gear (Settings)
surf = create_icon_surface()
cx, cy = ICON_SIZE // 2, ICON_SIZE // 2
r_out = 40
r_in = 15
draw_glow_circle(surf, (cx, cy), r_out, COLOR_TEXT_LIGHT, 4)
draw_glow_circle(surf, (cx, cy), r_in, COLOR_TEXT_LIGHT, 3)
# Teeth
num_teeth = 8
for i in range(num_teeth):
    angle = i * (2 * math.pi / num_teeth)
    tx1 = cx + int((r_out - 4) * math.cos(angle))
    ty1 = cy + int((r_out - 4) * math.sin(angle))
    tx2 = cx + int((r_out + 10) * math.cos(angle))
    ty2 = cy + int((r_out + 10) * math.sin(angle))
    draw_glow_line(surf, (tx1, ty1), (tx2, ty2), COLOR_TEXT_LIGHT, 6)
pygame.image.save(surf, os.path.join(ASSETS_DIR, "icon_gear.png"))

# 2. Undo
surf = create_icon_surface()
# Arc back arrow
r = 35
cx, cy = ICON_SIZE // 2 + 10, ICON_SIZE // 2
# Let's draw it using lines or a polygon to look very sharp
# Horizontal arrow stem
draw_glow_line(surf, (25, cy), (105, cy), COLOR_TEXT_LIGHT, 5)
# Arrow head
draw_glow_line(surf, (25, cy), (55, cy - 25), COLOR_TEXT_LIGHT, 5)
draw_glow_line(surf, (25, cy), (55, cy + 25), COLOR_TEXT_LIGHT, 5)
pygame.image.save(surf, os.path.join(ASSETS_DIR, "icon_undo.png"))

# 3. Restart
surf = create_icon_surface()
cx, cy = ICON_SIZE // 2, ICON_SIZE // 2
r = 38
# Draw a circular arc (lines connecting points)
points = []
num_points = 24
for i in range(num_points):
    # Leave a gap at the top right
    angle = -math.pi / 2.5 + i * (1.7 * math.pi / num_points)
    px = cx + int(r * math.cos(angle))
    py = cy + int(r * math.sin(angle))
    points.append((px, py))
for idx in range(len(points) - 1):
    draw_glow_line(surf, points[idx], points[idx+1], COLOR_TEXT_LIGHT, 5)
# Arrow head
ax, ay = points[0]
draw_glow_line(surf, (ax, ay), (ax - 15, ay - 3), COLOR_TEXT_LIGHT, 5)
draw_glow_line(surf, (ax, ay), (ax + 2, ay + 15), COLOR_TEXT_LIGHT, 5)
pygame.image.save(surf, os.path.join(ASSETS_DIR, "icon_restart.png"))

# 4. Save (Floppy Disk)
surf = create_icon_surface()
pad = 24
w, h = ICON_SIZE - 2 * pad, ICON_SIZE - 2 * pad
draw_glow_rect(surf, (pad, pad, w, h), COLOR_TEXT_LIGHT, 5, border_radius=6)
# Inner metal slider
draw_glow_rect(surf, (pad + w // 4, pad, w // 2, h // 3), COLOR_TEXT_LIGHT, 3, border_radius=2)
# Label area
draw_glow_rect(surf, (pad + w // 6, pad + h // 2, 2 * w // 3, h // 2), COLOR_TEXT_LIGHT, 3, border_radius=2)
pygame.image.save(surf, os.path.join(ASSETS_DIR, "icon_save.png"))

# 5. Load (Open Folder)
surf = create_icon_surface()
pad = 22
w, h = ICON_SIZE - 2 * pad, ICON_SIZE - 2 * pad
# Folder base back
draw_glow_rect(surf, (pad, pad + h // 4, w, 3 * h // 4), COLOR_TEXT_LIGHT, 5, border_radius=4)
# Folder tab
pts_tab = [
    (pad + 6, pad + h // 4),
    (pad + 14, pad + 4),
    (pad + w // 3 + 6, pad + 4),
    (pad + w // 3 + 14, pad + h // 4)
]
for idx in range(len(pts_tab) - 1):
    draw_glow_line(surf, pts_tab[idx], pts_tab[idx+1], COLOR_TEXT_LIGHT, 4)
pygame.image.save(surf, os.path.join(ASSETS_DIR, "icon_load.png"))

# 6. Simulate (Lightning Bolt)
surf = create_icon_surface()
cx, cy = ICON_SIZE // 2, ICON_SIZE // 2
pts = [
    (cx + 15, 15),
    (cx - 30, cy + 5),
    (cx - 5, cy + 5),
    (cx - 15, ICON_SIZE - 15),
    (cx + 30, cy - 5),
    (cx + 5, cy - 5)
]
draw_glow_polygon(surf, pts, COLOR_TEXT_LIGHT, 5)
pygame.image.save(surf, os.path.join(ASSETS_DIR, "icon_simulate.png"))

# 7. Fullscreen (Expand corners)
surf = create_icon_surface()
pad = 24
sz = 22
# Top-Left L
draw_glow_line(surf, (pad, pad), (pad + sz, pad), COLOR_TEXT_LIGHT, 5)
draw_glow_line(surf, (pad, pad), (pad, pad + sz), COLOR_TEXT_LIGHT, 5)
# Top-Right L
draw_glow_line(surf, (ICON_SIZE - pad, pad), (ICON_SIZE - pad - sz, pad), COLOR_TEXT_LIGHT, 5)
draw_glow_line(surf, (ICON_SIZE - pad, pad), (ICON_SIZE - pad, pad + sz), COLOR_TEXT_LIGHT, 5)
# Bottom-Left L
draw_glow_line(surf, (pad, ICON_SIZE - pad), (pad + sz, ICON_SIZE - pad), COLOR_TEXT_LIGHT, 5)
draw_glow_line(surf, (pad, ICON_SIZE - pad), (pad, ICON_SIZE - pad - sz), COLOR_TEXT_LIGHT, 5)
# Bottom-Right L
draw_glow_line(surf, (ICON_SIZE - pad, ICON_SIZE - pad), (ICON_SIZE - pad - sz, ICON_SIZE - pad), COLOR_TEXT_LIGHT, 5)
draw_glow_line(surf, (ICON_SIZE - pad, ICON_SIZE - pad), (ICON_SIZE - pad, ICON_SIZE - pad - sz), COLOR_TEXT_LIGHT, 5)
pygame.image.save(surf, os.path.join(ASSETS_DIR, "icon_fullscreen.png"))

# 8. AI (Robot Face)
surf = create_icon_surface()
pad = 26
w, h = ICON_SIZE - 2 * pad, ICON_SIZE - 2 * pad
# Face body
draw_glow_rect(surf, (pad, pad + 10, w, h - 10), COLOR_TEXT_LIGHT, 5, border_radius=8)
# Eyes
draw_glow_circle(surf, (pad + w // 4 + 2, pad + 10 + h // 3 + 2), 6, COLOR_TEXT_LIGHT, 3, fill=True)
draw_glow_circle(surf, (pad + 3 * w // 4 - 2, pad + 10 + h // 3 + 2), 6, COLOR_TEXT_LIGHT, 3, fill=True)
# Antenna
cx = ICON_SIZE // 2
draw_glow_line(surf, (cx, pad + 10), (cx, pad - 8), COLOR_TEXT_LIGHT, 4)
draw_glow_circle(surf, (cx, pad - 12), 5, COLOR_TEXT_LIGHT, 3, fill=True)
# Mouth line
draw_glow_line(surf, (pad + w // 3, pad + 10 + 2 * h // 3), (pad + 2 * w // 3, pad + 10 + 2 * h // 3), COLOR_TEXT_LIGHT, 3)
pygame.image.save(surf, os.path.join(ASSETS_DIR, "icon_ai.png"))

# 9. Eye (AI visualization)
surf = create_icon_surface()
cx, cy = ICON_SIZE // 2, ICON_SIZE // 2
# Eye shape is an ellipse. We can draw it using points
pts_eye = []
for i in range(31):
    t = -math.pi + i * (2 * math.pi / 30)
    # Parametric equations for lens shape
    ex = cx + int(48 * math.cos(t))
    ey = cy + int(24 * math.sin(t) * (1.0 if math.sin(t) > 0 else 1.0))
    pts_eye.append((ex, ey))
for idx in range(len(pts_eye) - 1):
    draw_glow_line(surf, pts_eye[idx], pts_eye[idx+1], COLOR_TEXT_LIGHT, 4)
# Pupil
draw_glow_circle(surf, (cx, cy), 12, COLOR_TEXT_LIGHT, 3, fill=True)
pygame.image.save(surf, os.path.join(ASSETS_DIR, "icon_eye.png"))

# 10. Chevron Left
surf = create_icon_surface()
cx, cy = ICON_SIZE // 2, ICON_SIZE // 2
draw_glow_line(surf, (cx + 15, cy - 35), (cx - 15, cy), COLOR_TEXT_LIGHT, 6)
draw_glow_line(surf, (cx - 15, cy), (cx + 15, cy + 35), COLOR_TEXT_LIGHT, 6)
pygame.image.save(surf, os.path.join(ASSETS_DIR, "icon_chevron_left.png"))

# 11. Chevron Right
surf = create_icon_surface()
cx, cy = ICON_SIZE // 2, ICON_SIZE // 2
draw_glow_line(surf, (cx - 15, cy - 35), (cx + 15, cy), COLOR_TEXT_LIGHT, 6)
draw_glow_line(surf, (cx + 15, cy), (cx - 15, cy + 35), COLOR_TEXT_LIGHT, 6)
pygame.image.save(surf, os.path.join(ASSETS_DIR, "icon_chevron_right.png"))

# 12. Close
surf = create_icon_surface()
pad = 32
draw_glow_line(surf, (pad, pad), (ICON_SIZE - pad, ICON_SIZE - pad), COLOR_TEXT_LIGHT, 6)
draw_glow_line(surf, (ICON_SIZE - pad, pad), (pad, ICON_SIZE - pad), COLOR_TEXT_LIGHT, 6)
pygame.image.save(surf, os.path.join(ASSETS_DIR, "icon_close.png"))

print("All procedural icons generated successfully!")
