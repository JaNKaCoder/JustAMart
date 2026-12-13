# CLAUDE.md — JustAMart

Instructions for working with this repository. Read before making any changes.

## What This Is

Mart is a desktop pet built with PySide6. It uses a transparent, frameless window that stays above other windows, follows the cursor, and responds to clicks with a sound and a jump. The interface is available in Russian and English.

## Tech Stack

- Python 3.11+, PySide6 (Qt 6). Do not add new dependencies without asking.
- Use Qt tools only: `QtMultimedia` for audio, `QSystemTrayIcon` for the system tray, and `winreg` for startup configuration (when `sys.platform == "win32"`).

## Project Structure

- `main.py` — entry point only; contains no application logic.
- `justamart/app.py` — controller. Connects signals from `PetWindow`, `SettingsWindow`, and the system tray. Settings are saved using a `QTimer` with a 400 ms delay.
- `justamart/pet.py` — `PetWindow`. A 16 ms timer (`_tick`) moves the window and triggers repainting. All animation is handled in a single `paintEvent`.
- `justamart/settings_window.py` — settings panel. Widgets are bound to `Settings` fields by name (`_controls`, `_value_formats`). The `_syncing` flag prevents feedback loops during `refresh()`.
- `justamart/config.py` — `Settings` (dataclass) and asset paths. All numeric fields must pass through `sanitized()`.
- `justamart/i18n.py` — `ru` and `en` translation dictionaries.
- `justamart/theme.py` — colors and QSS. Do not hardcode colors in other modules.

## Rules

1. **Adding a setting** — add a field to `Settings`, add a line to `sanitized()` if it is numeric, add a widget in `SettingsWindow._build`, and add translation keys to **both** `i18n` dictionaries.
2. **All visible text** — must go through `i18n.tr(key)`. Do not put UI strings directly in widgets, except for the panel icon symbols (⚙ ♪ ✕).
3. **Do not recreate the window unnecessarily.** `setWindowFlags` hides the window. Call it only when `always_on_top` changes (see `apply_settings`).
4. **Animation** — use `_tick` and `paintEvent` only. Do not add separate `QPropertyAnimation` instances without a good reason: the tick already controls everything.
5. **Assets** — access them only through the paths defined in `config.py`. Do not copy or rename files in `Assets/`.
6. **Window position** — save it only when dragging ends, not on every mouse movement.
7. **Multiple Marts** — each Mart's skin, name and position live in its `PetConfig` inside `Settings.pets` (up to `MAX_PETS` = 10). Shared settings (size, opacity, sound) stay as fields on `Settings`. Create and remove Marts only through `JustAMartApp.add_pet` and `remove_pet`.

## Design

The palette is based on Mart: a dark navy background, a light-blue accent (the body), pink (the tongue), and warm off-white text. Use a single font (Segoe UI). Separate sections with thin lines; do not use cards or uppercase labels. The only distinctive motion is the jump triggered by a click. New visual design decisions should follow this logic rather than rely on generic SaaS patterns.

## Verification

Run with: `python main.py`. There are no automated tests yet. Before committing, manually check that:

- Mart follows the cursor without covering it.
- The dragged position is preserved after restarting the application.
- Changing the language updates all strings, including those in the system tray and tooltips.
- Clicking plays or stops the track.
- When **Show panel on hover** is disabled, the buttons do not appear.
- Toggling `always_on_top` does not cause the window to freeze.
