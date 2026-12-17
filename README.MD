# Wheel

A contextual radial menu for launching applications, opening links and sending keyboard shortcuts in a single gesture. The menu appears under the cursor via a global shortcut, and its content changes depending on the application that has focus.

Written in Python with [PySide6](https://doc.qt.io/qtforpython-6/). Works on **Windows** and **Linux** (Wayland with Hyprland, X11 in experimental mode).

![Wheel](docs/wheel.png)
![](docs/wheel_demo.gif)
## Table of contents

- [Features](#features)
- [Compatibility](#compatibility)
- [Installation](#installation)
    - [Windows](#windows)
    - [Linux](#linux)
- [Usage](#usage)
- [Configuration](#configuration)
    - [`config/wheel.conf`](#configwheelconf)
    - [`config/profiles.json`](#configprofilesjson)
- [Linux integration (Hyprland)](#linux-integration-hyprland)
- [Waybar module](#waybar-module)
- [IPC commands](#ipc-commands)
- [Troubleshooting](#troubleshooting)
- [Known limitations and ideas](#known-limitations-and-ideas)
- [License](#license)

## Features

- Radial menu displayed under the cursor, with fade-in and fade-out.
- **Contextual profiles**: the menu adapts to the active window (one profile per application, plus a default `apps` profile).
- Profile switching with the **mouse wheel** while the cursor is over the menu.
- Four action types: launch an application, open a URL, send a keyboard shortcut, type a text.
- Hot configuration: `profiles.json` is reloaded every time the menu opens, and a syntax error does not break the app.
- **Single instance** controlled by a command (`wheelctl`), so the shortcut can be bound in the compositor.
- Tray icon, and on Linux a [Waybar](https://github.com/Alexays/Waybar) module with a context menu.

## Compatibility

| Environment                                  | Status               | Details                                                                                                          |
| -------------------------------------------- | -------------------- | ---------------------------------------------------------------------------------------------------------------- |
| Windows 10 / 11                              | Original environment | Global shortcut via `pynput`, active window via `pygetwindow`. Needs to be revalidated after the Linux port.     |
| Linux, Hyprland (Wayland)                    | Main target          | Shortcut handled by the compositor and `wheelctl`, active window via `hyprctl`, placement through a window rule. |
| Linux, X11                                   | Experimental         | `xdotool` and `pynput` backend written, lightly tested.                                                          |
| Other Wayland compositors (Sway, KDE, GNOME) | Partial              | The menu is displayed, but there is no active window detection (default profile) and no shortcut sending.        |

`ColorPicker.py` is Windows-only. On Linux, the "color picker" action of the default profile uses [`hyprpicker`](https://github.com/hyprwm/hyprpicker).

## Installation

Requirements: **Python 3.10 or newer**.

```bash
git clone https://github.com/un3xpct3d5/Wheel.git
cd Wheel
```

### Windows

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Linux

System dependencies (Arch Linux):

```bash
sudo pacman -S qt6-wayland socat xdg-utils wtype hyprpicker
# X11 sessions only:
sudo pacman -S xdotool
```

| Package       | Purpose                                              |
| ------------- | ---------------------------------------------------- |
| `qt6-wayland` | Qt Wayland plugin (required on Wayland)              |
| `socat`       | Talking to the running instance (`wheelctl`, Waybar) |
| `xdg-utils`   | Opening URLs (`xdg-open`)                            |
| `wtype`       | Sending shortcuts and text on Wayland                |
| `hyprpicker`  | Color picker used by the default action              |
| `xdotool`     | X11 equivalent of `wtype`                            |

Python dependencies:

```bash
python -m venv .venv --system-site-packages
source .venv/bin/activate
pip install -r requirements.txt
```

Windows-only libraries (`keyboard`, `pygetwindow`) are marked `sys_platform == "win32"` in `requirements.txt` and are not installed on Linux.

Run the app from a terminal to see its messages:

```bash
python main.py --show
```

If you use a virtual environment, replace `python3` with the venv's `python` in `wheel.desktop` and in `scripts/wheel-waybar` (see below).

## Usage

```bash
python main.py            # starts the app, menu hidden
python main.py --show     # starts the app and shows the menu
python main.py            # app already running: sends "toggle" to the running instance
```

- **Show / hide**: the global shortcut, `wheelctl toggle`, or the tray icon.
- **Switch profile**: mouse wheel, with the cursor over the menu.
- **Trigger an action**: click a button; the menu closes afterwards.
- **Quit**: tray menu ("Close"), or `wheelctl quit`.

The default shortcut is `Ctrl+Alt+&` on Windows and X11. On Wayland it is declared in the compositor (see [Linux integration](#linux-integration-hyprland)).

## Configuration

### `config/wheel.conf`

```ini
[SHORTCUT]
shortcut = "ctrl+alt+&"

[COLORS]
# HEX format preferred
background-buttons_start = "#EFF1ED"
background-buttons_stop = "#CFCCD6"
border-buttons = "#182825"
# ... (hover, pressed, "muted" button: see the provided file)

[SIZE]
# In pixels, without the unit
button-size = 70
# Optional: icon size
icon-size = 64
```

The `shortcut` value is only read on Windows and X11 (through `pynput`). On Hyprland it is ignored: the shortcut lives in the compositor configuration.

### `config/profiles.json`

A profile is a list of buttons. The `apps` profile is the default one, used when no known application has focus.

```json
{
    "apps": [
        {
            "name": "firefox",
            "icon": "firefox.svg",
            "action": { "type": "launch", "target": "firefox" }
        }
    ],
    "firefox": {
        "match": "^firefox$",
        "buttons": [
            {
                "name": "claude",
                "icon": "claude.svg",
                "action": { "type": "url", "target": "https://claude.ai" }
            }
        ]
    }
}
```

**Profile detection.** Without a `match` field, the profile name is used as the pattern (case-insensitive substring). With `match`, it is a Python regular expression applied to the **window class** on Linux and to the **window title** on Windows. The first matching profile wins, in file order. To find a window's class on Hyprland:

```bash
hyprctl clients -j | jq -r '.[].class'
```

**Actions.**

| `type`     | Fields   | Effect                                        |
| ---------- | -------- | --------------------------------------------- |
| `launch`   | `target` | Launches a program, detached from Wheel       |
| `url`      | `target` | Opens the URL (`xdg-open` on Linux)           |
| `shortcut` | `keys`   | Sends a shortcut to the window that had focus |
| `type`     | `text`   | Types a text into the window that had focus   |

**Launch target.** `target` can be a string, an argument list, or an object per system:

```json
{
    "type": "launch",
    "target": {
        "windows": ["pythonw", "{base}/ColorPicker.py"],
        "linux": ["hyprpicker", "-a"]
    }
}
```

Available placeholders: `{python}` (the current interpreter) and `{base}` (the project folder).

**Shortcuts.** Neutral lowercase format: `ctrl+shift+e`, `alt+left`, `f5`, `ctrl+plus`. Recognized modifiers: `ctrl`, `shift`, `alt`, `super` (aliases `win`, `meta`, `logo`, `cmd`). Named keys: `enter`, `esc`, `backspace`, `delete`, `tab`, `space`, the arrow keys, `home`, `end`, `pageup`, `pagedown`, `plus`, `minus`. On an AZERTY keyboard, digits require Shift: use the keysym name (`ampersand`, `eacute`...) to target the physical key.

## Linux integration (Hyprland)

The elements below are needed for the full experience.

### 1. The `wheelctl` command

```bash
sudo pacman -S socat
chmod +x scripts/wheelctl scripts/wheel-waybar
mkdir -p ~/.local/bin
ln -sf "$PWD/scripts/wheelctl" ~/.local/bin/wheelctl
```

If `wheelctl` is not found, add `~/.local/bin` to your `PATH`:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
```

### 2. The global shortcut

The shortcut is written in the Hyprland config. Example in `hyprlang` syntax for `Ctrl+Alt+&` (the `1` key of an AZERTY keyboard):

```ini
bind = CTRL ALT, code:10, exec, $HOME/.local/bin/wheelctl toggle
```

`code:10` targets the physical key regardless of the keyboard layout. With a Lua configuration (Hyprland 0.55 and later), write the same bind with `hl.bind` (see the [Hyprland wiki](https://wiki.hypr.land)). Always use an **absolute path** for `wheelctl`.

### 3. The window rule

On Wayland, an application can neither position itself nor choose to stay on top: the compositor places the menu under the cursor. The window class is `wheel`. Since Hyprland 0.53 the rule syntax has changed: follow the one matching your version.

`hyprland.conf` (hyprlang):

```ini
windowrule {
    name = wheel
    match:class = ^(wheel)$
    float = on
    size = 300 300
    move = (cursor_x-(window_w*0.5)) (cursor_y-(window_h*0.5))
    border_size = 0
    no_shadow = on
    no_focus = on
    animation = popin 80%
    pin = true
    no_blur = true # to remove blurred background
}
```

`hyprland.lua`:

```lua
hl.window_rule({
    name = "wheel",
    match = { class = "^(wheel)$" },
    float = true,
    size = "300 300",
    move = { "cursor_x - (window_w * 0.5)", "cursor_y - (window_h * 0.5)" },
    border_size = 0,
    no_shadow = true,
    no_initial_focus = on,
    no_follow_mouse = true,
    animation = "popin 95%",
    pin = true,
    no_blur = true, -- to remove blurred background
})
```

The size must match `WINDOW_W` / `WINDOW_H` in `modules/variables.py`. `no_focus` prevents the menu from stealing focus, so shortcuts and texts are sent to the right window.

### 4. `.desktop` file (optional)

It is used by application launchers and portals. Place it in `~/.local/share/applications/wheel.desktop`:
(and don't forget to update the path to Wheel folder !)

```ini
[Desktop Entry]
Type=Application
Name=Wheel
Comment=Radial menu
Exec=/usr/bin/python /home/user/.../Wheel/main.py
Path=/home/user/.../Wheel
Icon=/home/user/.../Wheel/icons/icon.svg
Terminal=false
Categories=Utility;
StartupWMClass=wheel
```

The application identifier (`wheel`, set by `setDesktopFileName` in `main.py`) must match the file name without `.desktop`.

## Waybar module

A `custom` module displays Wheel's state (running, stopped, stuck). Left click shows or hides the menu, or starts the app if it is not running. Right click opens a dropdown menu (Show, Hide, Start, Restart, Quit).

Add `"custom/wheel"` to your `modules-right` list, then declare the module (replace `/path/to/Wheel`):

```jsonc
"custom/wheel": {
    "exec": "/path/to/Wheel/scripts/wheel-waybar status",
    "return-type": "json",
    "format": "{}",
    "tooltip": true,
    "interval": 5,
    "signal": 8,
    "on-click": "/path/to/Wheel/scripts/wheel-waybar click",
    "menu": "on-click-right",
    "menu-file": "/path/to/Wheel/scripts/waybar/wheel_menu.xml",
    "menu-actions": {
        "show": "/path/to/Wheel/scripts/wheel-waybar show",
        "hide": "/path/to/Wheel/scripts/wheel-waybar hide",
        "start": "/path/to/Wheel/scripts/wheel-waybar start",
        "restart": "/path/to/Wheel/scripts/wheel-waybar restart",
        "quit": "/path/to/Wheel/scripts/wheel-waybar quit"
    }
}
```

Style (`style.css`):

```css
#custom-wheel.running {
    color: #42ff9f;
}
#custom-wheel.stopped {
    color: #71717a;
}
#custom-wheel.stuck {
    color: #e35149;
}
```

Notes:

- Paths must be **absolute**: Waybar does not expand `~` or `$HOME` in `menu-file`, and may not have `~/.local/bin` in its `PATH`.
- `signal: 8` matches the `pkill -RTMIN+8 waybar` sent by the app at startup and shutdown, for an immediate update. `interval: 5` is a safety net in case of a crash.
- Reload Waybar with `pkill -SIGUSR2 waybar`. If something goes wrong, run `waybar -l debug`.
- Output of the app started from Waybar is written to `$XDG_RUNTIME_DIR/wheel.log`.

## IPC commands

The app listens on the `$XDG_RUNTIME_DIR/wheel.sock` socket (a named pipe on Windows). With `wheelctl <command>`:

| Command  | Effect                                        |
| -------- | --------------------------------------------- |
| `toggle` | Shows the menu, or hides it (default command) |
| `show`   | Shows the menu                                |
| `hide`   | Hides the menu                                |
| `quit`   | Quits the app                                 |
| `ping`   | Replies `ok` if the instance is healthy       |

Running `python main.py` while an instance is already running sends `toggle` (or `show` with `--show`) to that instance, then exits.

## Troubleshooting

**`wheelctl: command not found`**
`~/.local/bin` is not in your `PATH` (see [Linux integration](#1-the-wheelctl-command)). The Hyprland shortcut still works since it uses the absolute path.

**"Wheel is already running" but nothing is displayed**
The existing instance is probably suspended or stuck (for example after a `Ctrl+Z` in its terminal). It accepts connections without processing them.

```bash
ps -o pid,stat,cmd -C python,python3     # a STAT starting with T = suspended
pkill -9 -f main.py
rm -f "$XDG_RUNTIME_DIR/wheel.sock"
```

Then restart in the foreground with `python main.py --show`. After changing the code, restart the instance: running `python main.py` again does not reload the code of an instance that is already running.

**The menu does not appear under the cursor**
Check that `hyprctl configerrors` is empty, that the window rule is active, and that the window class is really `wheel`:

```bash
hyprctl clients -j | jq '.[] | select(.class|test("wheel";"i")) | {class, floating, at, size}'
```

**Shortcuts sent by buttons do not go through**
On Hyprland with a Lua configuration, the app tries the `send_shortcut` dispatcher, then falls back to `wtype`. Make sure `wtype` is installed. The message `[hyprland] sendshortcut a échoué…` in the terminal indicates the fallback and shows `hyprctl`'s reply.

**The Waybar module does not show up**
Check, in order:

1. `"custom/wheel"` is in `modules-right`.
2. `waybar -l debug` reports no configuration error.
3. `scripts/wheel-waybar status | jq .` returns valid JSON.

**No tray icon**
`QSystemTrayIcon` uses the StatusNotifierItem protocol on Wayland. Enable Waybar's `tray` module, or use the `custom/wheel` module described above.

## Known limitations and ideas

- Full support is limited to Windows and Hyprland. Ideas: Sway (`swaymsg`), KDE (`kdotool`) and GNOME backends.
- Wayland global shortcut through the `org.freedesktop.portal.GlobalShortcuts` portal, to stop depending on the compositor configuration.
- Placement and always-on-top through `layer-shell`, to work above a fullscreen application (no official Python binding at the moment).
- Native Wayland color picker, to replace `ColorPicker.py`.
- Automated tests (shortcut parsing, target resolution, profile detection).

## Contributors

If you want to contribute to this projet, you have to fork it to your own pc, make your change and make a pull request (PR) to base project.

## License

This project is released under the MIT License. See the [LICENCE](LICENCE) file for the full text.
