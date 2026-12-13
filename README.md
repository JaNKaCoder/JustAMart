 <div align="center">
  <img src="Assets/Textures/MartDancing.gif" alt="Mart dancing" width="180">
  <h1>JustAMart</h1>
  <p><strong>A little desktop companion that stays close to your cursor.</strong></p>
  <p>
    <img src="https://img.shields.io/badge/Platform-Windows-0078D4?logo=windows&logoColor=white" alt="Windows">
    <img src="https://img.shields.io/badge/Languages-EN%20%2F%20RU-8A63D2" alt="English and Russian">
  </p>
</div>

**JustAMart** is a small desktop companion featuring Mart from *Nullscape (Roblox)*. Mart floats near your cursor, reacts to user actions, and can jump and dance to music. You can customize both its appearance and behavior.

The application is distributed as a ready-to-run Windows executable. **You do not need to install Python or any additional packages.**

## Table of Contents

- [Features](#features)
- [Settings](#settings)
- [Installation and Launch](#installation-and-launch)
- [Where Settings Are Stored](#where-settings-are-stored)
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
- **Multiple Marts.** Add up to 10 Marts, each with its own skin, name and position.
- **Petting.** Move the pointer back and forth over Mart without clicking. He sways and little hearts float up.
- **Speech.** Mart says random lines in a bubble on a timer and reacts to clicks, petting, dragging and dancing. You can add your own lines in the settings.
- **Look customization.** Change the accent colour, name colour, font and interface size.

## Settings

Settings are organized into seven sections:

| Section | Options |
|---|---|
| **Skins** | Classic, Plushie, Red, and Dancing appearances; each Mart's name; add or remove Marts (up to 10) |
| **Behavior** | Cursor following, movement speed (40–600 px/s), cursor distance (0–200 px), hover control panel, and always-on-top mode |
| **Speech** | Timed lines on or off, interval (10–600 s), reactions on or off, and your own lines |
| **Appearance** | Companion size (96–320 px), opacity (30–100%), and name labels |
| **Look** | Accent and name colours, name size, font, and interface size |
| **Sound** | Movement sounds, dancing near the cursor, and volume (0–50%) |
| **System** | Interface language, launch on Windows startup, and position reset |

The default volume is set to **1%** because the audio files are relatively loud. This keeps the application quiet on its first launch.

## Installation and Launch

### Requirements

- Windows.

No Python installation, development environment, or manual dependency installation is required.

### Installation

1. Open the project's **Releases** page on GitHub.
2. Download the latest release archive.
3. Extract the archive to a folder on your computer.
4. Open the extracted folder.

### Launch

Double-click **`JustAMart.exe`** to start the application.

Mart will appear on your desktop and begin following your cursor.

**Note:** Keep the extracted application files together. Do not move the executable out of its release folder if the release includes additional files.

To close the application, use the system tray icon and select the exit option.

## Where Settings Are Stored

User settings are saved automatically to a JSON file:

```text
%APPDATA%\JustAMart\settings.json
```

The directory is created automatically when settings are first saved. Mart's position and the other preferences are restored on the next launch.

Uninstalling the application does not necessarily remove this settings directory. You can delete it manually if you want to reset all saved preferences.

## Limitations

- The companion window has a rectangular interaction area. As a result, transparent areas around the image may still intercept clicks intended for windows behind Mart.
- Automatic startup is configured through the current user's Windows Registry and is not supported on other operating systems.
- The project is designed for Windows. Support for other platforms is not claimed and would need to be tested.
- Mart's lines are available only in English and Russian.
- The project currently has no automated tests.

## License and Assets

No `LICENSE` file is included in the repository, so the license for the source code has not been explicitly specified. Images and audio files may have separate copyright holders. Their presence in this repository does not, by itself, grant permission to redistribute or reuse them. Please verify the applicable rights before doing so.
