import configparser
import platform
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ICONS_DIR = BASE_DIR / "icons"

# Get config
config = configparser.ConfigParser()
config.read(BASE_DIR / "config" / "wheel.conf")

# Shortcut
shortcut = config.get("SHORTCUT", "shortcut").strip('"')

# Button background
backgroundButtonsGradient_start = config.get(
    "COLORS", "background-buttons_start"
).strip('"')
backgroundButtonsGradient_stop = config.get("COLORS", "background-buttons_stop").strip(
    '"'
)
backgroundButtonsGradient_hov_start = config.get(
    "COLORS", "background-buttons_hov_start"
).strip('"')
backgroundButtonsGradient_hov_stop = config.get(
    "COLORS", "background-buttons_hov_stop"
).strip('"')
backgroundButtonsGradient_pressed_start = config.get(
    "COLORS", "background-buttons_pressed_start"
).strip('"')
backgroundButtonsGradient_pressed_stop = config.get(
    "COLORS", "background-buttons_pressed_stop"
).strip('"')

# Button muted (less highlighted)
backgroundButtonsMutedGradient_start = config.get(
    "COLORS", "background-buttons_muted_start"
).strip('"')
backgroundButtonsMutedGradient_stop = config.get(
    "COLORS", "background-buttons_muted_stop"
).strip('"')
backgroundButtonsMutedGradient_hov_start = config.get(
    "COLORS", "background-buttons_muted_hov_start"
).strip('"')
backgroundButtonsMutedGradient_hov_stop = config.get(
    "COLORS", "background-buttons_muted_hov_stop"
).strip('"')
backgroundButtonsMutedGradient_pressed_start = config.get(
    "COLORS", "background-buttons_muted_pressed_start"
).strip('"')
backgroundButtonsMutedGradient_pressed_stop = config.get(
    "COLORS", "background-buttons_muted_pressed_stop"
).strip('"')

# Button border color
borderButtons = config.get("COLORS", "border-buttons").strip('"')
borderButtons_hov = config.get("COLORS", "border-buttons_hov").strip('"')
borderButtons_pressed = config.get("COLORS", "border-buttons_pressed").strip('"')

# Button size
buttonSize = round(int(config.get("SIZE", "button-size").strip('"')))

# Icon size
tmp = int(
    config.get("SIZE", "icon-size", fallback=str(round(0.90 * buttonSize))).strip('"')
)
if tmp <= buttonSize:
    iconSize = tmp
else:
    iconSize = round(0.90 * buttonSize)
    print("\033[31mIcon size too large. Setting it to 90% of button size\033[0m")
iconSizePx = str(iconSize) + "px"

WINDOW_H = 300
WINDOW_W = 300

os_name = platform.system()
