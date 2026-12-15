#!/usr/bin/env python3
"""Builds info.plist and packages both:
- Musou.alfredworkflow (Flagship Alfred 6 Native UI Deck + Script Filter + Alert + Hotkeys)
- Musou-Alfred5.alfredworkflow (Classic Alfred 5/6 Script Filter + Alert + Hotkeys)
"""

from __future__ import annotations

import json
import os
import plistlib
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
SRC = BASE / "src"
ALFREDUI_DIR = SRC / "musou.alfredui"
OUT_ALFRED6 = BASE / "Musou.alfredworkflow"
OUT_ALFRED5 = BASE / "Musou-Alfred5.alfredworkflow"
ICON_SRC = Path("/Users/hpaurichllc/oled-saver-app/working/submissions/raycast-musou/assets/extension-icon.png")

README_ALFRED6 = """## Usage

Control [Musou for Mac](https://musouapp.com) (`1.4.1+`, built for **Alfred 6 Native UI**) directly inside Alfred to switch modes, black out idle displays to pure `#000000` black, toggle shades and 120 Hz Metal shaders, manage individual monitors, and send local `oledctl` alerts.

- Type `musou` (configurable) and press <kbd>↩</kbd> to open the embedded **Musou Control Deck** (`musou.alfredui`) directly inside Alfred:
  - Press <kbd>1</kbd>–<kbd>4</kbd> to switch modes (`Work Focus`, `Follow the Mouse`, `Away`, `Custom`).
  - Press <kbd>Space</kbd> to toggle Black out / Wake, <kbd>V</kbd> for Only the Video, <kbd>P</kbd> to Pin the active window, <kbd>⌘</kbd><kbd>,</kbd> for Settings, or <kbd>⎋</kbd> to close.
  - View live status, OLED rested time today & all-time, pinned windows, and click any connected display to toggle coverage (`1.4.1+`; gracefully falls back on `1.4.0`).
- Type `musoucmd` to search and run any action from the classic instant Script Filter and press <kbd>↩</kbd>.
- Type `musoualert <message>` and press <kbd>↩</kbd> to send a local `oledctl news` alert that gently wakes Musou when a build or script finishes.
- Optionally assign global Hotkeys in the workflow canvas for one-key Work Focus, Black out, Pin Window, Only the Video, or Wake.

## Setup

1. Install [Musou for Mac](https://musouapp.com) (`macOS 14.2+`, Apple silicon, `2.6 MB` native Swift & Metal, 7-day full trial with no account or card, then `$0` free forever on 1 screen).
2. Open **Musou > Settings > More > Automation** and enable **Allow URL automation** (opt-in, disabled by default for safety).

## Notes

- Zero compiled binaries or third-party dependencies: runs strictly on built-in macOS JXA (`/usr/bin/osascript -l JavaScript`) and `/bin/zsh`.
- Background actions use `open -g` so Alfred never steals focus from your active window when pinning or focusing.
- Using Alfred 5? Install `Musou-Alfred5.alfredworkflow` from the same release.
- Built by Ilveri LLC. Support & docs: https://musouapp.com
"""

README_ALFRED5 = """## Usage

Control [Musou for Mac](https://musouapp.com) (`1.4.0+`, Alfred 5 or Alfred 6) directly from Alfred to isolate your active window, pin a side-by-side reference, black out browser clutter around playing videos, drop idle monitors to pure `#000000` black, and send local `oledctl` alerts.

- Type `musou` (configurable) to browse commands and press <kbd>↩</kbd> to run any action (`Work Focus`, `Black out Screens`, `Pin Active Window`, `Only the Video`, `Follow the Mouse`, `Away`, `Custom`, `Wake Screens`, `Shade`, `Shaders`, `Pause`, `Control Panel`, and `Settings`).
- Type `musou alert <message>` or `musoualert <message>` and press <kbd>↩</kbd> to send a local `oledctl news` alert that gently wakes Musou when a build or script finishes.
- Optionally assign global Hotkeys in the workflow canvas for instant one-key blackout, Work Focus, Pin Active Window, Video Mode, or Wake.

## Setup

1. Install [Musou for Mac](https://musouapp.com) (`macOS 14.2+`, Apple silicon, `2.6 MB` native Swift & Metal, 7-day full trial with no account or card, then `$0` free forever on 1 screen).
2. Open **Musou > Settings > More > Automation** and enable **Allow URL automation** (opt-in, disabled by default for safety).

## Notes

- Zero third-party dependencies: runs strictly on built-in macOS JXA (`/usr/bin/osascript -l JavaScript`) and `/bin/zsh`.
- Background commands use `open -g` so Alfred never steals focus from your active window when pinning or focusing.
- Built by Ilveri LLC. Support & docs: https://musouapp.com
"""

UID_DECK_KEYWORD = "7B8D2C10-1000-4A10-9F01-100000000000"
UID_ALFRED_UI = "7B8D2C10-1000-4A10-9F01-100000000099"
UID_SCRIPT_FILTER = "7B8D2C10-1001-4A10-9F01-100000000001"
UID_ALERT_KEYWORD = "7B8D2C10-1002-4A10-9F01-100000000002"
UID_ALERT_ARGVAR = "7B8D2C10-1003-4A10-9F01-100000000003"
UID_RUN_SCRIPT = "7B8D2C10-1004-4A10-9F01-100000000004"
UID_CONDITIONAL = "7B8D2C10-1005-4A10-9F01-100000000005"
UID_NOTIFY = "7B8D2C10-1006-4A10-9F01-100000000006"
UID_COND_OUT_TRUE = "7B8D2C10-1007-4A10-9F01-100000000007"

HOTKEYS = [
    ("7B8D2C10-2001-4A10-9F01-200000000001", "7B8D2C10-3001-4A10-9F01-300000000001", "url:work-focus", "Hotkey: Toggle Work Focus", 420),
    ("7B8D2C10-2002-4A10-9F01-200000000002", "7B8D2C10-3002-4A10-9F01-300000000002", "url:blackout", "Hotkey: Black out Screens", 530),
    ("7B8D2C10-2003-4A10-9F01-200000000003", "7B8D2C10-3003-4A10-9F01-300000000003", "url:pin", "Hotkey: Toggle Pin Active Window", 640),
    ("7B8D2C10-2004-4A10-9F01-200000000004", "7B8D2C10-3004-4A10-9F01-300000000004", "url:only-video", "Hotkey: Enable Video Mode", 750),
    ("7B8D2C10-2005-4A10-9F01-200000000005", "7B8D2C10-3005-4A10-9F01-300000000005", "url:dismiss", "Hotkey: Wake Screens", 860),
]


def build_info_plist(include_alfred6_ui: bool) -> dict:
    sf_keyword = "{var:cmd_keyword}" if include_alfred6_ui else "{var:musou_keyword}"
    sf_ypos = 185.0 if include_alfred6_ui else 60.0
    alert_ypos = 305.0 if include_alfred6_ui else 185.0

    objects: list[dict] = []
    connections: dict[str, list[dict]] = {}
    uidata: dict[str, dict] = {}

    if include_alfred6_ui:
        objects.extend(
            [
                {
                    "config": {
                        "argumenttype": 2,
                        "keyword": "{var:musou_keyword}",
                        "skipuniversalaction": True,
                        "subtext": "Open the live Musou Control Deck inside Alfred",
                        "text": "Musou Control Deck",
                        "withspace": False,
                    },
                    "type": "alfred.workflow.input.keyword",
                    "uid": UID_DECK_KEYWORD,
                    "version": 1,
                },
                {
                    "config": {
                        "launchmode": 0,
                        "path": "musou.alfredui",
                        "stackview": False,
                    },
                    "type": "alfred.workflow.userinterface.alfredui",
                    "uid": UID_ALFRED_UI,
                    "version": 1,
                },
            ]
        )
        connections[UID_DECK_KEYWORD] = [
            {
                "destinationuid": UID_ALFRED_UI,
                "modifiers": 0,
                "modifiersubtext": "",
                "vitoclose": True,
            }
        ]
        uidata[UID_DECK_KEYWORD] = {"xpos": 70.0, "ypos": 50.0, "note": "Alfred 6 Native UI Control Deck"}
        uidata[UID_ALFRED_UI] = {"xpos": 290.0, "ypos": 50.0, "note": "Embedded musou.alfredui (launchmode: 0)"}

    objects.extend(
        [
            {
                "config": {
                    "alfredfiltersresults": False,
                    "alfredfiltersresultsmatchmode": 0,
                    "argumenttreatemptyqueryasnil": True,
                    "argumenttrimmode": 0,
                    "argumenttype": 1,
                    "escaping": 102,
                    "keyword": sf_keyword,
                    "queuedelaycustom": 3,
                    "queuedelayimmediatelyinitially": True,
                    "queuedelaymode": 0,
                    "queuemode": 2,
                    "runningsubtext": "Checking Musou...",
                    "script": './filter.js "$1"',
                    "scriptargtype": 1,
                    "scriptfile": "",
                    "subtext": "Fast search & run any Musou command or shader",
                    "title": "Control Musou (Quick Commands)",
                    "type": 5,
                    "withspace": True,
                },
                "type": "alfred.workflow.input.scriptfilter",
                "uid": UID_SCRIPT_FILTER,
                "version": 3,
            },
            {
                "config": {
                    "argumenttype": 0,
                    "keyword": "{var:alert_keyword}",
                    "subtext": "Send a local oledctl alert to gently wake Musou",
                    "text": "Send Musou Agent Alert",
                    "withspace": True,
                },
                "type": "alfred.workflow.input.keyword",
                "uid": UID_ALERT_KEYWORD,
                "version": 1,
            },
            {
                "config": {
                    "argument": "alert:{query}",
                    "passthroughargument": False,
                    "variables": {},
                },
                "type": "alfred.workflow.utility.argument",
                "uid": UID_ALERT_ARGVAR,
                "version": 1,
            },
            {
                "config": {
                    "concurrently": False,
                    "escaping": 102,
                    "script": './run-action.zsh "$1"',
                    "scriptargtype": 1,
                    "scriptfile": "",
                    "type": 5,
                },
                "type": "alfred.workflow.action.script",
                "uid": UID_RUN_SCRIPT,
                "version": 2,
            },
            {
                "config": {
                    "conditions": [
                        {
                            "inputstring": "{var:show_notifications}",
                            "matchcasesensitive": False,
                            "matchmode": 0,
                            "matchstring": "1",
                            "outputlabel": "Notify",
                            "uid": UID_COND_OUT_TRUE,
                        }
                    ],
                    "elselabel": "Silent",
                    "hideelse": True,
                },
                "type": "alfred.workflow.utility.conditional",
                "uid": UID_CONDITIONAL,
                "version": 1,
            },
            {
                "config": {
                    "lastpathcomponent": False,
                    "onlyshowifquerypopulated": True,
                    "removeextension": False,
                    "text": "{query}",
                    "title": "Musou",
                },
                "type": "alfred.workflow.output.notification",
                "uid": UID_NOTIFY,
                "version": 1,
            },
        ]
    )

    connections[UID_SCRIPT_FILTER] = [
        {"destinationuid": UID_RUN_SCRIPT, "modifiers": 0, "modifiersubtext": "", "vitoclose": False}
    ]
    connections[UID_ALERT_KEYWORD] = [
        {"destinationuid": UID_ALERT_ARGVAR, "modifiers": 0, "modifiersubtext": "", "vitoclose": False}
    ]
    connections[UID_ALERT_ARGVAR] = [
        {"destinationuid": UID_RUN_SCRIPT, "modifiers": 0, "modifiersubtext": "", "vitoclose": False}
    ]
    connections[UID_RUN_SCRIPT] = [
        {"destinationuid": UID_CONDITIONAL, "modifiers": 0, "modifiersubtext": "", "vitoclose": False}
    ]
    connections[UID_CONDITIONAL] = [
        {
            "destinationuid": UID_NOTIFY,
            "modifiers": 0,
            "modifiersubtext": "",
            "sourceoutputuid": UID_COND_OUT_TRUE,
            "vitoclose": False,
        }
    ]

    uidata[UID_SCRIPT_FILTER] = {"xpos": 70.0, "ypos": sf_ypos, "note": "Classic fast Script Filter"}
    uidata[UID_ALERT_KEYWORD] = {"xpos": 70.0, "ypos": alert_ypos, "note": "Quick oledctl alert trigger"}
    uidata[UID_ALERT_ARGVAR] = {"xpos": 290.0, "ypos": alert_ypos + 30.0}
    uidata[UID_RUN_SCRIPT] = {"xpos": 470.0, "ypos": sf_ypos + 45.0, "note": "Executes musou:// or oledctl safely"}
    uidata[UID_CONDITIONAL] = {"xpos": 680.0, "ypos": sf_ypos + 75.0}
    uidata[UID_NOTIFY] = {"xpos": 850.0, "ypos": sf_ypos + 45.0}

    for hk_uid, arg_uid, payload, note, ypos in HOTKEYS:
        adj_y = float(ypos if include_alfred6_ui else ypos - 120)
        objects.append(
            {
                "config": {
                    "action": 0,
                    "argument": 0,
                    "focusedappvariable": False,
                    "focusedappvariablename": "",
                    "hotkey": 0,
                    "hotmod": 0,
                    "hotstring": "",
                    "leftcursor": False,
                    "modsmode": 0,
                    "relatedAppsMode": 0,
                },
                "type": "alfred.workflow.trigger.hotkey",
                "uid": hk_uid,
                "version": 2,
            }
        )
        objects.append(
            {
                "config": {
                    "argument": payload,
                    "passthroughargument": False,
                    "variables": {},
                },
                "type": "alfred.workflow.utility.argument",
                "uid": arg_uid,
                "version": 1,
            }
        )
        connections[hk_uid] = [
            {"destinationuid": arg_uid, "modifiers": 0, "modifiersubtext": "", "vitoclose": False}
        ]
        connections[arg_uid] = [
            {"destinationuid": UID_RUN_SCRIPT, "modifiers": 0, "modifiersubtext": "", "vitoclose": False}
        ]
        uidata[hk_uid] = {"xpos": 70.0, "ypos": adj_y, "note": note}
        uidata[arg_uid] = {"xpos": 290.0, "ypos": adj_y + 30.0}

    user_config = [
        {
            "config": {
                "default": "musou",
                "placeholder": "musou",
                "required": True,
                "trim": True,
            },
            "description": (
                "Primary keyword to open the Musou Control Deck inside Alfred (at least 3 characters)."
                if include_alfred6_ui
                else "Primary keyword to search and run Musou actions (at least 3 characters)."
            ),
            "label": "Main Keyword",
            "type": "textfield",
            "variable": "musou_keyword",
        }
    ]
    if include_alfred6_ui:
        user_config.append(
            {
                "config": {
                    "default": "musoucmd",
                    "placeholder": "musoucmd",
                    "required": True,
                    "trim": True,
                },
                "description": "Fast Script Filter keyword for typing commands without opening the visual Deck.",
                "label": "Quick Command Keyword",
                "type": "textfield",
                "variable": "cmd_keyword",
            }
        )
    user_config.extend(
        [
            {
                "config": {
                    "default": "musoualert",
                    "placeholder": "musoualert",
                    "required": True,
                    "trim": True,
                },
                "description": "Keyword to send a local oledctl agent alert directly.",
                "label": "Agent Alert Keyword",
                "type": "textfield",
                "variable": "alert_keyword",
            },
            {
                "config": {
                    "default": True,
                    "required": False,
                    "text": "Show macOS notification after running a command",
                },
                "description": "Disable for completely silent toggles.",
                "label": "Notifications",
                "type": "checkbox",
                "variable": "show_notifications",
            },
        ]
    )

    return {
        "bundleid": "com.ilveri.musou.alfred",
        "category": "Productivity",
        "connections": connections,
        "createdby": "Ilveri LLC",
        "description": (
            "Native Alfred 6 Control Deck & quick commands for Musou for Mac (OLED blackout, modes, shades, 120 Hz shaders, and alerts)."
            if include_alfred6_ui
            else "Control Musou for Mac to focus windows, isolate videos, black out screens, and send local alerts."
        ),
        "disabled": False,
        "name": "Musou",
        "objects": objects,
        "readme": README_ALFRED6 if include_alfred6_ui else README_ALFRED5,
        "uidata": uidata,
        "userconfigurationconfig": user_config,
        "variablesdontexport": [],
        "version": "1.5.0" if include_alfred6_ui else "1.4.1",
        "webaddress": "https://musouapp.com",
    }


def validate_json_tree(root: Path) -> None:
    for jf in sorted(root.rglob("*.json")):
        with open(jf, "r", encoding="utf-8") as f:
            json.load(f)


def write_zip_file(zf: zipfile.ZipFile, src_path: Path, arcname: str) -> None:
    info = zipfile.ZipInfo(arcname)
    st = src_path.stat()
    info.external_attr = (st.st_mode & 0xFFFF) << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    zf.writestr(info, src_path.read_bytes())


def main() -> None:
    SRC.mkdir(parents=True, exist_ok=True)
    if ICON_SRC.exists():
        shutil.copy2(ICON_SRC, SRC / "icon.png")

    os.chmod(SRC / "filter.js", 0o755)
    os.chmod(SRC / "run-action.zsh", 0o755)
    for script in (ALFREDUI_DIR / "scripts").iterdir():
        if script.is_file() and script.name != "common":
            os.chmod(script, 0o755)

    validate_json_tree(ALFREDUI_DIR)
    subprocess.run(["/bin/zsh", "-n", str(SRC / "run-action.zsh")], check=True)

    # 1. Build flagship Alfred 6 package (Musou.alfredworkflow) and persist src/info.plist
    plist6_path = SRC / "info.plist"
    with open(plist6_path, "wb") as f:
        plistlib.dump(build_info_plist(include_alfred6_ui=True), f, fmt=plistlib.FMT_XML, sort_keys=True)
    subprocess.run(["/usr/bin/plutil", "-lint", str(plist6_path)], check=True)

    base_files = ["info.plist", "icon.png", "filter.js", "run-action.zsh"]
    with zipfile.ZipFile(OUT_ALFRED6, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fname in base_files:
            write_zip_file(zf, SRC / fname, fname)
        for p in sorted(ALFREDUI_DIR.rglob("*")):
            if p.is_file() and p.name != ".DS_Store":
                rel = p.relative_to(SRC).as_posix()
                write_zip_file(zf, p, rel)

    # 2. Build preserved Alfred 5/6 Script Filter release (Musou-Alfred5.alfredworkflow)
    with tempfile.TemporaryDirectory(prefix="musou-alfred5-") as td:
        plist5_path = Path(td) / "info.plist"
        with open(plist5_path, "wb") as f:
            plistlib.dump(build_info_plist(include_alfred6_ui=False), f, fmt=plistlib.FMT_XML, sort_keys=True)
        subprocess.run(["/usr/bin/plutil", "-lint", str(plist5_path)], check=True)
        with zipfile.ZipFile(OUT_ALFRED5, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            write_zip_file(zf, plist5_path, "info.plist")
            for fname in ["icon.png", "filter.js", "run-action.zsh"]:
                write_zip_file(zf, SRC / fname, fname)

    print(f"Built {OUT_ALFRED6.name} ({OUT_ALFRED6.stat().st_size} bytes) [Alfred 6 Native UI]")
    print(f"Built {OUT_ALFRED5.name} ({OUT_ALFRED5.stat().st_size} bytes) [Alfred 5/6 Script Filter]")


if __name__ == "__main__":
    main()
