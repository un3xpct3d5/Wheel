import sys
import psutil
import math

from PySide6.QtWidgets import QApplication, QPushButton, QWidget
from PySide6.QtCore import QObject, Qt, QSize
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtSvg import QSvgRenderer

from xml.etree import ElementTree as ET
from pathlib import Path
from notifypy import Notify

if __name__ == "__main__":
    import variables as v
else:
    from modules import variables as v

def change_svg_fill(svg_path, fill_color):
    # Parse the SVG content
    tree = ET.parse(svg_path)
    root = tree.getroot()

    # Find all path elements
    for element in root.iter():
        if element.tag.endswith('path'):
            element.set('fill', f'#{fill_color}')

    # Serialize the modified SVG to bytes
    modified_svg_bytes = ET.tostring(
        root,
        encoding='utf-8'
    )

    return modified_svg_bytes

##################################
######## BUTTONS CREATION ########
##################################
def createBtn(
    name,
    parent,
    onClick=None,
    iconPath="",
    buttonSize=v.buttonSize,
    fillColor=v.borderButtons
):
    
    try:

        if iconPath:
            icon_path = v.ICONS_DIR / Path(iconPath).name

            renderer = QSvgRenderer()

            # Modify SVG fill color
            svg_bytes = change_svg_fill(icon_path, fillColor)

            # Load modified SVG
            renderer.load(svg_bytes)

            if renderer.isValid():
                # Pixmap is for the icon 
                pixmap = QPixmap(v.iconSize, v.iconSize)
                pixmap.fill(Qt.GlobalColor.transparent)

                painter = QPainter(pixmap)
                renderer.render(painter)
                painter.end()

                button = QPushButton("", parent)
                button.setFixedSize(buttonSize, buttonSize)
                button.setIcon(QIcon(pixmap))
                button.setIconSize(QSize(v.iconSize // 2, v.iconSize // 2))
            else:
                print(f"SVG invalide : {icon_path}")
                button = QPushButton(name, parent)
                button.setFixedSize(buttonSize, buttonSize)
        else:
            button = QPushButton(name, parent)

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
        """button.setAttribute(Qt.WA_TranslucentBackground)

        blur(button.winId())
        button.setStyleSheet("background-color: rgba(0, 0, 0, 0)")"""

        return button

    except ValueError as e:
        print(f"Error : {e}")
        return None

    except Exception as e:
        print(f"Error while creating button : {e}")
        return None


##################################
######### RADIAL BUTTONS #########
##################################
def createRadialBtns(parent: QObject, buttons, radius=100, start_angle=-90):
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
            iconPath=btn_data.get("icon", "")
        )

        if btn:
            btn.move(
                int(x - btn.width() / 2),
                int(y - btn.height() / 2)
            )

            created_buttons.append(btn)
            btn.show()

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
####### FIND PROCESS NAME ########
##################################
def is_process_running(targetted_process):
    for proc in psutil.process_iter():
        if targetted_process in proc.name():
            return True
    return False
        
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

if __name__ == "__main__":
    app = QApplication()
    widget = QWidget()
    widget.setAttribute(Qt.WA_TranslucentBackground)
    
    import platform

    if platform.system() == "Windows":
        from BlurWindow.blurWindow import blur
    else:
        blur = None
    if blur is not None:
        blur(window.winId())
    
    widget.setStyleSheet("background-color: rgba(0, 0, 0, 0)")
    button = createBtn("test", parent=widget, iconPath="vscode.svg")

    widget.show()
    sys.exit(app.exec())