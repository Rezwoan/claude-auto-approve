"""
Claude-Yes Auto-Clicker
========================
Continuously watches a specific screen region for `claude-yes.png` and clicks it
when found. Runs in the background with a system-tray icon, a global hotkey to
toggle on/off, toast notifications for state changes, and a beep on each click.

Required pip packages (see bottom of file / README for details):
    pip install pyautogui opencv-python pillow keyboard pystray winotify

`winsound` is part of the Python standard library on Windows, so no install
is required for the beep.
"""

import os
import sys
import threading
import time
import winsound

import pyautogui
import keyboard
import pystray
from PIL import Image, ImageDraw
from winotify import Notification

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
# Project root is one level up from this file (src/ -> project root).
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGE_PATH = os.path.join(PROJECT_ROOT, "assets", "claude-yes.png")

# PyAutoGUI region tuple: (left, top, width, height)
SEARCH_REGION = (1187, 552, 721, 549)

# Image-matching tuning.
CONFIDENCE = 0.8          # 0.8–0.9 tolerates slight rendering differences
USE_GRAYSCALE = True      # faster + more robust to minor color shifts

# Behaviour timing.
CLICK_COOLDOWN = 1.5      # seconds to wait after a successful click
POLL_INTERVAL = 0.25      # seconds between searches while idle

# Global hotkey to toggle the clicker on/off.
TOGGLE_HOTKEY = "ctrl+alt+c"

APP_NAME = "Claude-Yes Clicker"

# Don't abort the whole program if the mouse is flung into a corner.
pyautogui.FAILSAFE = False


# --------------------------------------------------------------------------- #
# Shared state
# --------------------------------------------------------------------------- #
active = threading.Event()      # set => clicker is searching/clicking
stop_event = threading.Event()  # set => worker thread should exit
active.set()                    # start in the "Active" state


# --------------------------------------------------------------------------- #
# Feedback helpers
# --------------------------------------------------------------------------- #
def notify(state_text):
    """Show a Windows toast notification with the current state."""
    try:
        toast = Notification(
            app_id=APP_NAME,
            title=APP_NAME,
            msg=f"Auto-clicker is now {state_text}",
            duration="short",
        )
        toast.show()
    except Exception as exc:  # never let UI feedback crash the app
        print(f"[notify] failed: {exc}")


def beep():
    """Play a distinct system sound to confirm a successful click."""
    try:
        # Two short high beeps make the success easy to recognise by ear.
        winsound.Beep(1200, 120)
        winsound.Beep(1600, 120)
    except Exception as exc:
        print(f"[beep] failed: {exc}")


# --------------------------------------------------------------------------- #
# Core worker
# --------------------------------------------------------------------------- #
def find_and_click():
    """
    Search the configured region for the target image and click it.

    Returns True if a click was performed, False otherwise. All matching
    exceptions are handled so a missing image (or a transient screenshot
    failure) never crashes the loop.
    """
    try:
        location = pyautogui.locateCenterOnScreen(
            IMAGE_PATH,
            region=SEARCH_REGION,
            grayscale=USE_GRAYSCALE,
            confidence=CONFIDENCE,
        )
    except pyautogui.ImageNotFoundException:
        # Newer PyAutoGUI raises instead of returning None when nothing matches.
        return False
    except Exception as exc:
        # OpenCV/screenshot hiccups, locked screen, etc. — log and carry on.
        print(f"[search] error: {exc}")
        return False

    if location is None:
        return False

    try:
        pyautogui.click(location)
        beep()
        return True
    except Exception as exc:
        print(f"[click] error: {exc}")
        return False


def worker_loop():
    """Background loop: search while active, sleep while inactive."""
    if not os.path.exists(IMAGE_PATH):
        print(f"[worker] WARNING: image not found at {IMAGE_PATH}")

    while not stop_event.is_set():
        if not active.is_set():
            # Inactive: idle cheaply until re-activated or asked to quit.
            time.sleep(POLL_INTERVAL)
            continue

        clicked = find_and_click()

        if clicked:
            # Cooldown after a successful click, but stay responsive to quit.
            stop_event.wait(CLICK_COOLDOWN)
        else:
            stop_event.wait(POLL_INTERVAL)


# --------------------------------------------------------------------------- #
# State toggling
# --------------------------------------------------------------------------- #
def toggle_state(icon=None, item=None):
    """Flip active/inactive, show a toast, and refresh the tray icon."""
    if active.is_set():
        active.clear()
        state_text = "Inactive"
    else:
        active.set()
        state_text = "Active"

    print(f"[state] {state_text}")
    notify(state_text)

    if icon is not None:
        icon.icon = make_icon_image()
        icon.title = f"{APP_NAME} — {state_text}"
        icon.update_menu()


# --------------------------------------------------------------------------- #
# System-tray icon
# --------------------------------------------------------------------------- #
def make_icon_image():
    """Create a simple tray icon: green when active, grey when inactive."""
    size = 64
    image = Image.new("RGB", (size, size), (30, 30, 30))
    draw = ImageDraw.Draw(image)
    fill = (40, 200, 80) if active.is_set() else (120, 120, 120)
    draw.ellipse((10, 10, size - 10, size - 10), fill=fill)
    return image


def on_quit(icon, item):
    """Tear everything down cleanly."""
    print("[app] quitting")
    stop_event.set()
    try:
        keyboard.remove_hotkey(TOGGLE_HOTKEY)
    except Exception:
        pass
    icon.stop()


def build_tray_icon():
    menu = pystray.Menu(
        pystray.MenuItem(
            lambda item: "Active" if active.is_set() else "Inactive",
            toggle_state,
            checked=lambda item: active.is_set(),
        ),
        pystray.MenuItem("Toggle State", toggle_state),
        pystray.MenuItem("Quit", on_quit),
    )
    return pystray.Icon(
        APP_NAME,
        icon=make_icon_image(),
        title=f"{APP_NAME} — Active",
        menu=menu,
    )


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #
def main():
    # Background worker thread for searching/clicking.
    worker = threading.Thread(target=worker_loop, daemon=True)
    worker.start()

    icon = build_tray_icon()

    # Register the global hotkey. The lambda hands the icon to toggle_state so
    # the hotkey and the menu update the same tray state.
    try:
        keyboard.add_hotkey(TOGGLE_HOTKEY, lambda: toggle_state(icon))
        print(f"[app] hotkey registered: {TOGGLE_HOTKEY}")
    except Exception as exc:
        print(f"[app] could not register hotkey ({exc}). "
              f"Try running as Administrator.")

    print(f"[app] running. Toggle with {TOGGLE_HOTKEY} or the tray menu.")

    # pystray's run() blocks on the main thread until icon.stop() is called.
    icon.run()

    stop_event.set()
    worker.join(timeout=2)
    print("[app] stopped")


if __name__ == "__main__":
    main()
