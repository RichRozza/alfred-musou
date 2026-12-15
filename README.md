# Musou for Alfred

Control [Musou for Mac](https://musouapp.com) directly inside Alfred — now with a **native Alfred 6 Control Deck** (`musou.alfredui`) alongside the instant Script Filter (`musoucmd`) and local `oledctl` agent alerts (`musoualert`).

## Requirements

- macOS 14.2 or later on Apple silicon (`M1` or later)
- **Alfred 6** with Powerpack for `Musou.alfredworkflow` (embedded Native UI Deck), or **Alfred 5 / 6** with Powerpack for `Musou-Alfred5.alfredworkflow` (classic Script Filter)
- [Musou for Mac](https://musouapp.com) `1.4.1` or later (`2.6 MB` native Swift and 120 Hz Metal, 7-day full trial with no account or card, then `$0` free forever on 1 screen; gracefully falls back on `1.4.0`)

## Setup

1. Download `Musou.alfredworkflow` (Alfred 6) or `Musou-Alfred5.alfredworkflow` (Alfred 5/6) from the [latest GitHub Release](https://github.com/RichRozza/alfred-musou/releases/latest) and double-click to install it in Alfred.
2. Open **Musou > Settings > More > Automation** and enable **Allow URL automation** (disabled by default for safety).
3. *(Optional)* Open the workflow in Alfred Preferences to assign custom Hotkeys or change the default keywords (`musou`, `musoucmd`, and `musoualert`) in Workflow Configuration.

## Usage

### Native Alfred 6 Control Deck (`musou`)

Type `musou` and press <kbd>↩</kbd> to open the embedded dark-glass **Musou Control Deck** (`launchmode: 0`) directly inside Alfred:

- **Modes (<kbd>1</kbd>–<kbd>4</kbd>):** Switch instantly between `Work Focus`, `Follow the Mouse`, `Away`, and `Custom`.
- **Quick Actions:** `Black out Now`, `Wake Screens` (<kbd>Space</kbd> toggles blackout/wake), `Pin Window` (<kbd>P</kbd>), and `Only the Video` (<kbd>V</kbd>).
- **Shade & Browser Bars:** Switch between `Pure Black`, `Dim 75%`, `Dim 50%`, and toggle `Rest Bars`.
- **120 Hz Metal Wake Shaders:** Pick any of Musou's 9 effects (`Instant`, `Fade`, `Dissolve`, `Snap`, `Fluid`, `Aperture`, `Burn`, `Eclipse`, `Black Hole`).
- **Pause & Preferences:** `Pause 15m`, `Pause 1h`, `Tomorrow`, `Resume`, and `Settings…` (<kbd>⌘</kbd><kbd>,</kbd>).
- **Live Status Sidebar:** Polls `oledctl status --json` (`<15 ms`) to display active mode, blackout state, pinned windows, OLED rested time today & all-time, and clickable per-display toggles (`toggle-display-1`..`4`). Press <kbd>⎋</kbd> to close.

### Classic Quick Commands (`musoucmd`)

Type `musoucmd` followed by any search term (`work`, `pin`, `video`, `blackout`, `wake`, `follow`, `away`, `custom`, `dim`, `eclipse`, `pause`, `settings`) and press <kbd>↩</kbd> to run any action in under a second without opening the visual deck.

### Send Agent Alerts (`musoualert <message>`)

Type `musoualert <message>` and press <kbd>↩</kbd> to send a local alert through Musou's bundled `oledctl news` binary so long builds or AI agent tasks gently wake your screen when finished.

### Optional Hotkeys

Five unassigned Hotkey triggers are included in the workflow canvas (`Toggle Work Focus`, `Black out Screens`, `Toggle Pin Active Window`, `Enable Video Mode`, and `Wake Screens`) so you can bind your own shortcuts without conflicts.

## Technical Notes

- **Zero Compiled Binaries or External Dependencies:** Runs strictly on built-in macOS JXA (`/usr/bin/osascript -l JavaScript`) and `/bin/zsh` (no Python, Node, or Homebrew required).
- **Focus Safe:** Background triggers call `/usr/bin/open -g` so toggling modes or pinning a window never steals frontmost focus.
- **No Auto-Updater:** Updates follow the standard Alfred Gallery / GitHub release flow.
