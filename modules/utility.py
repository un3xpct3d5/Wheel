from PySide6.QtWidgets import QPushButton
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer
from pathlib import Path
import math
from notifypy import Notify
from modules import variables as v

X_POSITIONS = {
    "left": -50,
    "center": 0,
    "right": 50
}

Y_POSITIONS = {
    "top": -50,
    "middle": 0,
    "bottom": 50
}

BASE_DIR = Path(__file__).resolve().parent.parent
ICONS_DIR = BASE_DIR / "icons"

##################################
######## BUTTONS CREATION ########
##################################
def createBtn(
    name,
    parent,
    x="center",
    y="middle",
    onClick=None,
    iconPath="",
    buttonSize=v.buttonSize
):
    
    try:
        if x not in X_POSITIONS:
            raise ValueError(f"X position unknown : {x}")

        if y not in Y_POSITIONS:
            raise ValueError(f"Y position unknown : {y}")

        if iconPath:
            icon_path = ICONS_DIR / Path(iconPath).name

            renderer = QSvgRenderer(str(icon_path))

            if renderer.isValid():
                # Pixmap is for the icon 
                pixmap = QPixmap(v.iconSize, v.iconSize)
                pixmap.fill(Qt.GlobalColor.transparent)

                painter = QPainter(pixmap)
                renderer.render(painter)
                painter.end()

                button = QPushButton("", parent)
                button.setFixedSize(buttonSize,buttonSize)
                button.setIcon(QIcon(pixmap))
                button.setIconSize(QSize(v.iconSize // 2, v.iconSize // 2))
            else:
                print(f"SVG invalide : {icon_path}")
                button = QPushButton(name, parent)
                button.setFixedSize(buttonSize, buttonSize)
        else:
            button = QPushButton(name, parent)

        button.adjustSize()

        button.move(
            (parent.width() - button.width()) // 2,
            (parent.height() - button.height()) // 2
        )

        if callable(onClick):
            button.clicked.connect(onClick)

        # Button does not take keyboard and mouse focus (but is still clickable)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        button.setWindowFlag(Qt.WindowType.WindowDoesNotAcceptFocus)
        button.setObjectName(f"{name}-btn")

        return button

    except ValueError as e:
        print(f"Erreur de position : {e}")
        return None

    except Exception as e:
        print(f"Erreur lors de la création du bouton : {e}")
        return None


##################################
######### RADIAL BUTTONS #########
##################################
def createRadialBtns(parent, buttons, radius=100, start_angle=-90):
    """
    Crée une série de boutons répartis autour du centre du parent.

    parent      : QWidget parent
    buttons     : Liste de dictionnaires contenant les informations des boutons
    radius      : Distance entre le centre et les boutons
    start_angle : Angle de départ en degrés
    """

    count = len(buttons)

    if count == 0:
        return []

    cx = parent.width() // 2
    cy = parent.height() // 2

    created_buttons = []

    for i, btn_data in enumerate(buttons):

        angle = math.radians(start_angle + (360 / count) * i)

        x = cx + radius * math.cos(angle)
        y = cy + radius * math.sin(angle)

        btn = createBtn(
            name=btn_data["name"],
            parent=parent,
            onClick=btn_data.get("onClick"),
            iconPath=btn_data.get("iconPath", "")
        )

        if btn:
            btn.move(
                int(x - btn.width() / 2),
                int(y - btn.height() / 2)
            )

            created_buttons.append(btn)

    return created_buttons


##################################
###### NOTIFICATION SENDER #######
##################################
def send_notification(app_name = "Wheel", title="Notification", message="Subtitle", icon=str(v.ICONS_DIR / "icon.png")):
    notification = Notify()
    notification._notification_application_name = app_name
    notification.title = title
    notification.message = message
    notification.icon = icon
    notification.send()


##################################
##### DIVIDE LIST IN CHUNKS ######
##################################
def divide_list_in_chunks(li: list, chunk: int = 6):
    chunked_list = [li[i:i + chunk] for i in range(0, len(li), chunk)]
    return chunked_list

##################################
########### HEX TO RGB ###########
##################################
def hex_to_rgb(hex):
    hex = hex.lstrip('#')
    lv = len(hex)
    return tuple(int(hex[i:i + lv // 3], 16) for i in range(0, lv, lv // 3))