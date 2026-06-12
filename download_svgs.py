import os
import urllib.request

WORKSPACE_DIR = r"c:\Users\audri\OneDrive\Bureau\Docs\Programation_Elec\Antigravity\MegaMorpion"
SVG_DIR = os.path.join(WORKSPACE_DIR, "assets", "svg")
os.makedirs(SVG_DIR, exist_ok=True)

# Map our game icon names to Feather Icon filenames
icon_mapping = {
    "gear": "settings.svg",
    "undo": "rotate-ccw.svg",
    "restart": "refresh-cw.svg",
    "save": "save.svg",
    "load": "folder.svg",
    "simulate": "zap.svg",
    "fullscreen": "maximize.svg",
    "ai": "cpu.svg",
    "eye": "eye.svg",
    "chevron_left": "chevron-left.svg",
    "chevron_right": "chevron-right.svg",
    "close": "x.svg",
    "x": "x.svg",
    "o": "circle.svg"
}

base_url = "https://raw.githubusercontent.com/feathericons/feather/master/icons/"

print("Downloading Feather Icon SVGs...")
for key, filename in icon_mapping.items():
    # To prevent overwriting close/x since they both map to x.svg, we save them under our key names
    target_path = os.path.join(SVG_DIR, f"{key}.svg")
    url = base_url + filename
    try:
        print(f"Downloading {filename} -> {key}.svg ...")
        urllib.request.urlretrieve(url, target_path)
    except Exception as e:
        print(f"Failed to download {filename}: {e}")

print("SVG downloads complete!")
