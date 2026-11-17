""""
import keyboard

keyboard.add_abbreviation("@email", "name@example.com")
keyboard.add_abbreviation("@addr", "221B Baker Street, London")

print("Type @email or @addr followed by Space. Press Esc to quit.")
keyboard.wait("esc")
keyboard.unhook_all()
"""
################################################################################################################
"""
################################
######### NOTIFICATION ######### 
################################
from notifypy import Notify
from modules import variables as v

notification = Notify()
notification._notification_application_name = "Wheel"
notification.title = "TITLE BLBLBL"
notification.message = "SUBTITLE BLBLBL"
notification.icon = v.ICONS_DIR / "icon.png"
notification.send()
"""
################################################################################################################

################################
######### COLOR PICKER ######### 
################################
import fast_pixel
from pynput import mouse

colors = ()

def on_click(x, y, button, pressed, injected):
    colors = fast_pixel.get_color(fast_pixel.get_position())
    print(colors)
    if not pressed:
        # Stop listener
        return False


try:
    while True:
        
        with mouse.Listener(on_click=on_click) as listener:
            listener.join()

except KeyboardInterrupt:
    print('\nExiting...')