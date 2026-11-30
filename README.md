# RogueInjector (Windows)

RogueInjector is a GUI helper for importing plugin repositories/ZIP files into `Equicord/src/userplugins` and running Equicord's own build/inject commands.

## Setup
1. Install Git and Node.js LTS.
2. Install pnpm: `npm i -g pnpm` (then reopen your terminal).
3. Clone Equicord from its official GitHub repository and install its dependencies using its official instructions.
4. Run `run.bat` in this project.
5. Choose the Equicord source directory (the folder containing `package.json`); choose a Vencord source folder when uninstalling Vencord.
6. Import a plugin ZIP or enter a GitHub HTTPS URL.
7. Use **Check tools**, **pnpm install**, **Build**, **Inject**, **Uninstall**, or **Build web**.

## Uninstalling
Choose the Equicord or Vencord source folder and use **Uninstall**. After confirmation, the app opens that project's official `pnpm uninject` command in a terminal. This removes the client mod from Discord without deleting the local source folder or its plugins.

## Python dependencies
Install the packages listed in `requirements.txt` with `pip install -r requirements.txt`. Pillow is used to display the app logo; `tkinterdnd2` enables ZIP drag-and-drop.

## Building the Windows installer
Install PyInstaller and Inno Setup 6 or newer, then run `.\build_setup.ps1`. The per-user installer is written to `artifacts\RogueInjector-Setup.exe`; it installs the app, creates a Start Menu shortcut, and can optionally create a desktop shortcut.

## Drag-and-drop
The ZIP file-picker is available even when `tkinterdnd2` drag-and-drop is unavailable.

## Safety
Plugins are executable code. Only import repositories you trust, review them before building, and use Equicord in accordance with Discord/Equicord terms. The GUI does not automatically run plugin code when importing. `pnpm inject` is an explicit button.

## Layout
ZIPs are extracted into `Equicord/src/userplugins/<zip-name>/`.
GitHub repositories are cloned into `Equicord/src/userplugins/<repo-name>/`.
Plugin authors may require a different folder layout or additional dependencies; this tool does not rewrite plugin source or guarantee compatibility.

## Source structure
- `app.py` contains the application, interface, theme, animated background, custom widgets, and main entry point.
