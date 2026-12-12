<div align="center">
  <img src="Assets/Textures/MartDancing.gif" alt="Mart dancing" width="180">
  <h1>JustAMart</h1>
  <p><strong>A little desktop companion that stays close to your cursor.</strong></p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
    <img src="https://img.shields.io/badge/Qt-PySide6-41CD52?logo=qt&logoColor=white" alt="PySide6">
    <img src="https://img.shields.io/badge/Platform-Windows-0078D4?logo=windows&logoColor=white" alt="Windows">
    <img src="https://img.shields.io/badge/Languages-EN%20%2F%20RU-8A63D2" alt="English and Russian">
  </p>
</div>

**JustAMart** is a small desktop application built with Python and PySide6, featuring Mart from *Nullscape (Roblox)* as your desktop companion. Mart floats near your cursor, reacts to user actions, and can jump and dance to music. You can customize both its appearance and behavior.

## Table of Contents

- [Features](#features)
- [Settings](#settings)
- [Installation and Launch](#installation-and-launch)
- [Where Settings Are Stored](#where-settings-are-stored)
- [Project Structure](#project-structure)
- [Limitations](#limitations)
- [License and Assets](#license-and-assets)

## Features

- **Cursor following.** Mart smoothly moves toward the cursor. You can adjust the movement speed and distance from the cursor, or disable tracking entirely.
- **Dragging.** Drag Mart with the left mouse button. Its position is saved when you finish dragging.
- **Click to jump.** Clicking Mart makes it jump.
- **Dance animation.** When Mart gets close to the cursor, it can switch to its dancing animation. This behavior can be disabled in the settings.
- **Music.** One track plays while Mart is moving, and another accompanies the dance. Playback loops, and the volume fades smoothly when audio starts or stops.
- **Four skins.** Choose between the Classic, Plushie, Red, and Dancing appearances. The selected skin is applied immediately.
- **Floating control panel.** Hover over Mart for approximately 0.6 seconds to reveal buttons for settings, sound, and hiding the companion.
- **System tray.** Use the tray icon menu to show or hide Mart, open the settings, or exit the application.
- **Context menu.** Right-click Mart to access quick actions.
- **Two interface languages.** Switch between English and Russian in the settings.
- **Customizable display.** Change the companion's size and opacity, and keep it above other windows.

## Settings

Settings are organized into five sections:

| Section | Options |
|---|---|
| **Skins** | Classic, Plushie, Red, and Dancing appearances |
| **Behavior** | Cursor following, movement speed (40–600 px/s), cursor distance (0–200 px), hover control panel, and always-on-top mode |
| **Appearance** | Companion size (96–320 px) and opacity (30–100%) |
| **Sound** | Movement sounds, dancing near the cursor, and volume (0–50%) |
| **System** | Interface language, launch on Windows startup, and position reset |

The default volume is set to **1%** because the audio files are relatively loud. This keeps the application quiet on its first launch.

## Installation and Launch

### Requirements

- Windows;
- Python **3.11 or newer**;
- An internet connection to install Python packages with `pip`.

### Installation

Download or clone the repository, then open a terminal in the project root directory. Create a virtual environment for an isolated installation:

```bat
py -3.11 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Launch

Run the application with:

```bat
python main.py
```

Alternatively, run `run.bat` from the project root. It uses `pyw`, when available, to launch the application without opening a console window.

## Where Settings Are Stored

User settings are saved automatically to a JSON file:

```text
%APPDATA%\JustAMart\settings.json
```

The directory is created automatically when settings are first saved. Mart's position and the other preferences are restored on the next launch.

## Project Structure

```text
JustAMart/
├── Assets/
│   ├── Audio/
│   │   ├── POSTAL Redux OST - Osaka.mp3
│   │   └── Seahorsey.ogg
│   └── Textures/
│       ├── Mart.png
│       ├── MartDancing.gif
│       ├── MartPlushie.png
│       └── RedMart.webp
├── justamart/
│   ├── app.py                 # application startup, system tray, and component coordination
│   ├── autostart.py           # Windows Registry-based startup configuration
│   ├── config.py              # settings model and asset paths
│   ├── i18n.py                # interface translations (English/Russian)
│   ├── icon.py                # application icon creation
│   ├── pet.py                 # companion window, movement, animation, and audio
│   ├── settings_window.py     # settings window
│   ├── skins.py               # static and animated skin loading
│   ├── theme.py               # interface colors and styles
│   └── widgets.py             # switches and skin selection widgets
├── main.py                    # application entry point
├── requirements.txt           # project dependencies
└── run.bat                    # launch on Windows without a console window
```

## Limitations

- The companion window has a rectangular interaction area. As a result, transparent areas around the image may still intercept clicks intended for windows behind Mart.
- Automatic startup is configured through the current user's Windows Registry and is not supported on other operating systems.
- The project is designed for Windows. Support for other platforms is not claimed and would need to be tested.
- The project currently has no automated tests.

## License and Assets

No `LICENSE` file is included in the repository, so the license for the source code has not been explicitly specified. Images and audio files in `Assets/` may have separate copyright holders. Their presence in this repository does not, by itself, grant permission to redistribute or reuse them. Please verify the applicable rights before doing so.
