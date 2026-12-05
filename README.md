# Musou for Alfred

Control [Musou for Mac](https://musouapp.com/?ref=alfred) directly from Alfred to isolate your active window, pin a side-by-side reference, black out browser clutter around playing videos, drop idle monitors to pure `#000000` black, and send local `oledctl` alerts from scripts or coding agents.

## Requirements

- macOS 14.2 or later on Apple silicon (`M1` or later)
- Alfred 5 with Powerpack
- [Musou for Mac](https://musouapp.com/?ref=alfred) `1.2.0` or later (`4.0 MB` native Swift and 120 Hz Metal, 7-day full trial with no account or card, then `$0` free forever on 1 screen, with one-time licenses and zero subscriptions)

## Setup

1. Download `Musou.alfredworkflow` from the [latest GitHub Release](https://github.com/RichRozza/alfred-musou/releases/latest) and double-click to install it in Alfred.
2. Open **Musou > Settings > More > Automation** and enable **Allow URL automation** (disabled by default for safety).
3. *(Optional)* Open the workflow in Alfred Preferences to assign custom Hotkeys or change the default keywords (`musou` and `musoualert`) in Workflow Configuration.

## Usage

### Main Command Palette (`musou`)

Type `musou` followed by any search term (`work`, `pin`, `video`, `blackout`, `wake`, `follow`, `away`, `panel`, `settings`):

- **Toggle Work Focus:** Drop everything outside your active window to pure `#000000` black inside your current Space.
- **Black out Screens:** Immediately drop all covered displays to pure `#000000` black.
- **Toggle Pin Active Window:** Keep your current window lit beside your active work during Work Focus.
- **Enable Video Mode (Only the Video):** Black out browser chrome, sidebars, and surrounding desktop clutter around your playing video.
- **Wake Screens:** Instantly lift any active blackout and restore your desktop.
- **Follow the Mouse:** Keep only the display under your cursor lit while idle displays go black.
- **Away Mode:** Black out displays when stepping away without disconnecting monitors or scrambling window layouts.
- **Open Musou Control Panel / Settings:** Jump directly to Musou's panel or preferences.

### Send Agent Alerts (`musou alert <message>` or `musoualert <message>`)

Send a local alert through Musou's bundled `oledctl news` binary so long builds or AI coding agents gently wake your screen when finished.

### Optional Hotkeys

Five unassigned Hotkey triggers are included in the workflow canvas (`Toggle Work Focus`, `Black out Screens`, `Toggle Pin Active Window`, `Enable Video Mode`, and `Wake Screens`) so you can bind your own shortcuts without conflicts.

## Technical Notes

- **Zero External Dependencies:** Runs strictly on built-in macOS JXA (`/usr/bin/osascript -l JavaScript`) and `/bin/zsh` (no Python, Node, or Homebrew required).
- **Focus Safe:** Background triggers call `/usr/bin/open -g` so toggling Work Focus or pinning a window never steals frontmost focus.
- **No Auto-Updater:** Updates follow the standard Alfred Gallery / GitHub release flow.
