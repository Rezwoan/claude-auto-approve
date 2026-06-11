<div align="center">

# Claude-Yes Auto-Clicker

<img src="assets/auto-approve-demo.gif" alt="Auto-approve in action" width="480" />

**A lightweight, region-scoped computer-vision agent that detects and dismisses
the Claude "Yes / Allow" confirmation prompt — automatically.**

</div>

---

## Overview

`claude-yes-clicker` is a background Windows utility that continuously monitors a
**bounded region** of the screen for a target UI element (`claude-yes.png`) using
template matching, and issues a synthetic click the moment a confident match is
found. It is purpose-built to auto-approve repetitive confirmation dialogs so you
don't have to babysit them.

The application is engineered for a minimal footprint: matching is constrained to
a single fixed rectangle rather than the full display, runs in grayscale, and
idles cheaply between polls. It exposes a system-tray control surface, a global
hotkey, and OS-native feedback (toast notifications + audio cues).

## Features

| Capability | Detail |
| --- | --- |
| **Region-scoped detection** | Searches only `(1187, 552, 721, 549)` — `(left, top, width, height)` — to minimize CPU usage. |
| **Robust template matching** | Grayscale matching with a configurable confidence threshold (default `0.8`) tolerates minor rendering/anti-aliasing differences. |
| **Debounced clicking** | Enforces a `1.5 s` cooldown after each successful click to prevent runaway double-actions. |
| **Global hotkey** | Toggle the clicker active/inactive from anywhere via `Ctrl + Alt + C`. |
| **System-tray control** | Tray icon (green = active, grey = inactive) with **Toggle State** and **Quit** menu items. |
| **Native feedback** | Windows toast notification on every state change; a distinct two-tone beep on each successful click. |
| **Fault-tolerant loop** | Image-not-found and transient screenshot/OpenCV errors are caught and logged — the agent never crashes on a miss. |

## Architecture

```
.
├── README.md
├── requirements.txt
├── .gitignore
├── assets/
│   ├── auto-approve-demo.gif      # demo / banner
│   └── claude-yes.png             # match template (replace with your own crop)
└── src/
    ├── claude_yes_clicker.py      # main daemon: detection loop, tray, hotkey, feedback
    └── region_finder.py           # helper: click two corners to compute a region tuple
```

### Runtime model

```
┌──────────────────────────┐        ┌────────────────────────────┐
│  Main thread             │        │  Worker thread (daemon)    │
│  • pystray event loop    │        │  • locateCenterOnScreen()  │
│  • global hotkey handler │  <───> │    in SEARCH_REGION        │
│  • toggle / quit         │ shared │  • click + beep on match   │
│                          │ Events │  • 1.5 s cooldown          │
└──────────────────────────┘        └────────────────────────────┘
        threading.Event() flags: `active` (search on/off) · `stop_event` (shutdown)
```

The tray UI owns the main thread (pystray blocks until quit), while a daemon
worker performs the detect-and-click loop. State is shared through two
`threading.Event` flags, so the hotkey and the tray menu mutate the same source
of truth.

## Requirements

- **OS:** Windows 10 / 11 (relies on `winsound` and `winotify`)
- **Python:** 3.8+

## Installation

```powershell
# (recommended) create an isolated environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# install dependencies
pip install -r requirements.txt
```

> `opencv-python` is **required** — PyAutoGUI's `confidence=` parameter silently
> degrades without it. `winsound` ships with the Python standard library on
> Windows, so it is not listed as a pip dependency.

## Usage

```powershell
python src\claude_yes_clicker.py
```

The app starts in the **Active** state and lives in the system tray.

| Action | How |
| --- | --- |
| Toggle active/inactive | `Ctrl + Alt + C`, or tray → **Toggle State** |
| Quit | Tray → **Quit** |

### Capturing your own template

The bundled `assets/claude-yes.png` is a sample. For reliable matching, capture a
**tight crop** of the actual button on *your* display, at *your* DPI/scaling, and
overwrite that file.

### Recalibrating the search region

Screen layout differs per machine. Use the helper to derive a fresh region tuple:

```powershell
python src\region_finder.py
```

Click the **top-left** then the **bottom-right** corner of the area to watch; the
script prints a ready-to-paste `(left, top, width, height)` tuple. Drop it into
`SEARCH_REGION` in `src/claude_yes_clicker.py`.

## Configuration

All tunables live at the top of `src/claude_yes_clicker.py`:

| Constant | Default | Purpose |
| --- | --- | --- |
| `SEARCH_REGION` | `(1187, 552, 721, 549)` | Region to scan, `(left, top, width, height)`. |
| `CONFIDENCE` | `0.8` | Match threshold; raise toward `0.9` to reduce false positives. |
| `USE_GRAYSCALE` | `True` | Grayscale matching for speed + color robustness. |
| `CLICK_COOLDOWN` | `1.5` | Seconds to wait after a successful click. |
| `POLL_INTERVAL` | `0.25` | Seconds between scans while idle. |
| `TOGGLE_HOTKEY` | `ctrl+alt+c` | Global enable/disable shortcut. |

## Troubleshooting

- **Hotkey does nothing** — the `keyboard` library often requires elevated
  privileges for global capture. Launch the terminal **as Administrator**. The
  tray **Toggle State** menu item works regardless.
- **Never matches** — confirm `assets/claude-yes.png` matches your current
  display scaling, lower `CONFIDENCE`, and verify `SEARCH_REGION` actually covers
  where the button appears.
- **False positives** — raise `CONFIDENCE` and/or tighten the template crop.

## Disclaimer

This is a personal automation utility intended to streamline repetitive,
self-approved confirmation prompts on your own machine. Use it responsibly and
only where automating those clicks is appropriate for your workflow.
