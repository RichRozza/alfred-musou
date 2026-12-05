#!/usr/bin/env python3
"""Builds info.plist and packages Musou.alfredworkflow deterministically."""

import os
import plistlib
import shutil
import subprocess
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
SRC = BASE / "src"
OUT_ZIP = BASE / "Musou.alfredworkflow"
ICON_SRC = Path("/Users/hpaurichllc/oled-saver-app/working/submissions/raycast-musou/assets/extension-icon.png")

README_TEXT = """## Usage

Control the installed [Musou for Mac](https://musouapp.com/?ref=alfred) app (`1.1.6.7+`) from Alfred to focus windows, isolate playing videos, black out idle displays, and send local `oledctl` agent alerts.

- Type `musou` (configurable) to browse and run all Musou modes (`Work Focus`, `Black out Screens`, `Pin Active Window`, `Only the Video`, `Follow the Mouse`, `Away`, `Wake Screens`, `Control Panel`, and `Settings`).
- Type `musou alert <message>` or `musoualert <message>` to send a local `oledctl news` alert that gently wakes Musou when a build or coding agent finishes.
- Optionally assign global Hotkeys in the workflow canvas for instant one-key blackout, Work Focus, Pin Active Window, Video Mode, or Wake.

## Setup

1. Install [Musou for Mac](https://musouapp.com/?ref=alfred) (`macOS 14.2+`, Apple silicon, `3.9 MB` native Swift & Metal, 14-day full trial, then `$0` free forever on 1 screen).
2. Open **Musou > Settings > More > Automation** and enable **Allow URL automation** (opt-in, disabled by default for safety).

## Notes

- Zero third-party dependencies: runs strictly on built-in macOS JXA (`/usr/bin/osascript -l JavaScript`) and `/bin/zsh`.
- Background commands use `open -g` so Alfred never steals focus from your active window when pinning or focusing.
- Built by Ilveri LLC. Source & support: https://musouapp.com/?ref=alfred
"""

UID_SCRIPT_FILTER = "7B8D2C10-1001-4A10-9F01-100000000001"
UID_ALERT_KEYWORD = "7B8D2C10-1002-4A10-9F01-100000000002"
UID_ALERT_ARGVAR = "7B8D2C10-1003-4A10-9F01-100000000003"
UID_RUN_SCRIPT = "7B8D2C10-1004-4A10-9F01-100000000004"
UID_CONDITIONAL = "7B8D2C10-1005-4A10-9F01-100000000005"
UID_NOTIFY = "7B8D2C10-1006-4A10-9F01-100000000006"
UID_COND_OUT_TRUE = "7B8D2C10-1007-4A10-9F01-100000000007"

HOTKEYS = [
    ("7B8D2C10-2001-4A10-9F01-200000000001", "7B8D2C10-3001-4A10-9F01-300000000001", "url:work-focus", "Hotkey: Toggle Work Focus", 300),
    ("7B8D2C10-2002-4A10-9F01-200000000002", "7B8D2C10-3002-4A10-9F01-300000000002", "url:blackout", "Hotkey: Black out Screens", 410),
    ("7B8D2C10-2003-4A10-9F01-200000000003", "7B8D2C10-3003-4A10-9F01-300000000003", "url:pin", "Hotkey: Toggle Pin Active Window", 520),
    ("7B8D2C10-2004-4A10-9F01-200000000004", "7B8D2C10-3004-4A10-9F01-300000000004", "url:only-video", "Hotkey: Enable Video Mode", 630),
    ("7B8D2C10-2005-4A10-9F01-200000000005", "7B8D2C10-3005-4A10-9F01-300000000005", "url:dismiss", "Hotkey: Wake Screens", 740),
]


def build_info_plist() -> dict:
    objects = [
        {
            "config": {
                "alfredfiltersresults": False,
                "alfredfiltersresultsmatchmode": 0,
                "argumenttreatemptyqueryasnil": True,
                "argumenttrimmode": 0,
                "argumenttype": 1,
                "escaping": 102,
                "keyword": "{var:musou_keyword}",
                "queuedelaycustom": 3,
                "queuedelayimmediatelyinitially": True,
                "queuedelaymode": 0,
                "queuemode": 2,
                "runningsubtext": "Checking Musou...",
                "script": './filter.js "$1"',
                "scriptargtype": 1,
                "scriptfile": "",
                "subtext": "Focus windows, isolate videos, black out screens, or send alerts",
                "title": "Control Musou",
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

    connections = {
        UID_SCRIPT_FILTER: [
            {"destinationuid": UID_RUN_SCRIPT, "modifiers": 0, "modifiersubtext": "", "vitoclose": False}
        ],
        UID_ALERT_KEYWORD: [
            {"destinationuid": UID_ALERT_ARGVAR, "modifiers": 0, "modifiersubtext": "", "vitoclose": False}
        ],
        UID_ALERT_ARGVAR: [
            {"destinationuid": UID_RUN_SCRIPT, "modifiers": 0, "modifiersubtext": "", "vitoclose": False}
        ],
        UID_RUN_SCRIPT: [
            {"destinationuid": UID_CONDITIONAL, "modifiers": 0, "modifiersubtext": "", "vitoclose": False}
        ],
        UID_CONDITIONAL: [
            {
                "destinationuid": UID_NOTIFY,
                "modifiers": 0,
                "modifiersubtext": "",
                "sourceoutputuid": UID_COND_OUT_TRUE,
                "vitoclose": False,
            }
        ],
    }

    uidata = {
        UID_SCRIPT_FILTER: {"xpos": 70.0, "ypos": 60.0, "note": "Main Musou command palette"},
        UID_ALERT_KEYWORD: {"xpos": 70.0, "ypos": 185.0, "note": "Quick oledctl alert trigger"},
        UID_ALERT_ARGVAR: {"xpos": 290.0, "ypos": 215.0},
        UID_RUN_SCRIPT: {"xpos": 450.0, "ypos": 120.0, "note": "Executes musou:// or oledctl safely"},
        UID_CONDITIONAL: {"xpos": 660.0, "ypos": 150.0},
        UID_NOTIFY: {"xpos": 830.0, "ypos": 120.0},
    }

    for hk_uid, arg_uid, payload, note, ypos in HOTKEYS:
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
        uidata[hk_uid] = {"xpos": 70.0, "ypos": float(ypos), "note": note}
        uidata[arg_uid] = {"xpos": 290.0, "ypos": float(ypos + 30)}

    return {
        "bundleid": "com.ilveri.musou.alfred",
        "category": "Productivity",
        "connections": connections,
        "createdby": "Ilveri LLC",
        "description": "Control Musou for Mac to focus windows, isolate videos, black out screens, and send local alerts.",
        "disabled": False,
        "name": "Musou",
        "objects": objects,
        "readme": README_TEXT,
        "uidata": uidata,
        "userconfigurationconfig": [
            {
                "config": {
                    "default": "musou",
                    "placeholder": "musou",
                    "required": True,
                    "trim": True,
                },
                "description": "Primary keyword to search and run Musou actions (at least 3 characters).",
                "label": "Main Keyword",
                "type": "textfield",
                "variable": "musou_keyword",
            },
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
                    "text": "Show macOS notification after running an action",
                },
                "description": "Disable for completely silent toggles.",
                "label": "Notifications",
                "type": "checkbox",
                "variable": "show_notifications",
            },
        ],
        "variablesdontexport": [],
        "version": "1.0.0",
        "webaddress": "https://musouapp.com/?ref=alfred",
    }


def main() -> None:
    SRC.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ICON_SRC, SRC / "icon.png")

    plist_path = SRC / "info.plist"
    with open(plist_path, "wb") as f:
        plistlib.dump(build_info_plist(), f, fmt=plistlib.FMT_XML, sort_keys=True)

    os.chmod(SRC / "filter.js", 0o755)
    os.chmod(SRC / "run-action.zsh", 0o755)

    subprocess.run(["/usr/bin/plutil", "-lint", str(plist_path)], check=True)
    subprocess.run(["/bin/zsh", "-n", str(SRC / "run-action.zsh")], check=True)

    files_to_pack = ["info.plist", "icon.png", "filter.js", "run-action.zsh"]
    with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fname in files_to_pack:
            zf.write(SRC / fname, arcname=fname)

    print(f"Built {OUT_ZIP} ({OUT_ZIP.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
