import configparser
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ICONS_DIR = BASE_DIR / "icons"

config = configparser.ConfigParser()
config.read(BASE_DIR / "config" / "wheel.conf")

shortcut = config.get("SHORTCUT","shortcut").strip('"')

backgroundButtonsGradient_start = config.get("COLORS","background-buttons_start").strip('"')
backgroundButtonsGradient_stop = config.get("COLORS","background-buttons_stop")
backgroundButtonsGradient_hov_start = config.get("COLORS","background-buttons_hov_start").strip('"')
backgroundButtonsGradient_hov_stop = config.get("COLORS","background-buttons_hov_stop").strip('"')
backgroundButtonsGradient_pressed_start = config.get("COLORS","background-buttons_pressed_start").strip('"')
backgroundButtonsGradient_pressed_stop = config.get("COLORS","background-buttons_pressed_stop").strip('"')

borderButtons = config.get("COLORS","border-buttons").strip('"')
borderButtons_hov = config.get("COLORS","border-buttons_hov").strip('"')
borderButtons_pressed = config.get("COLORS","border-buttons_pressed").strip('"')

svgColor = config.get("COLORS","svg-color").strip('"')

buttonSize = config.get("SIZE","button-size")
buttonSizePx = str(buttonSize) + "px"

WINDOW_H = 300
WINDOW_W = 300