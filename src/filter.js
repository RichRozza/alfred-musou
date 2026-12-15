#!/usr/bin/osascript -l JavaScript
"use strict";

ObjC.import("Foundation");
ObjC.import("stdlib");

const fm = $.NSFileManager.defaultManager;
const homeDir = ObjC.unwrap($.NSHomeDirectory());

const DOWNLOAD_URL = "https://musouapp.com";
const INSTALL_GUIDE_URL = "https://musouapp.com/install";

function envVar(key) {
  const val = $.NSProcessInfo.processInfo.environment.objectForKey(key);
  return val ? ObjC.unwrap(val) : "";
}

function fileExists(p) {
  return fm.fileExistsAtPath(p);
}

function isExecutable(p) {
  return fm.isExecutableFileAtPath(p);
}

function runCmd(bin, args) {
  try {
    const task = $.NSTask.alloc.init;
    task.launchPath = bin;
    task.arguments = args;
    const pipe = $.NSPipe.pipe;
    task.standardOutput = pipe;
    task.standardError = $.NSPipe.pipe;
    task.launch;
    task.waitUntilExit;
    const data = pipe.fileHandleForReading.readDataToEndOfFile;
    const str = $.NSString.alloc.initWithDataEncoding(data, $.NSUTF8StringEncoding);
    return {
      status: task.terminationStatus,
      stdout: str ? ObjC.unwrap(str).trim() : "",
    };
  } catch (e) {
    return { status: -1, stdout: "" };
  }
}

function findMusouApp() {
  if (envVar("MUSOU_TEST_NOT_INSTALLED") === "1") {
    return null;
  }

  const directCandidates = [
    "/Applications/Musou.app",
    homeDir + "/Applications/Musou.app",
  ];
  for (const candidate of directCandidates) {
    if (fileExists(candidate)) {
      return candidate;
    }
  }

  const res = runCmd("/usr/bin/mdfind", [
    "kMDItemCFBundleIdentifier == 'local.oledsaver' || kMDItemCFBundleIdentifier == 'com.ilveri.oledsaver'",
  ]);
  if (res.status === 0 && res.stdout) {
    const lines = res.stdout.split("\n").map((l) => l.trim()).filter(Boolean);
    for (const line of lines) {
      if (line.endsWith(".app") && fileExists(line)) {
        return line;
      }
    }
  }
  return null;
}

function isURLAutomationEnabled() {
  if (envVar("MUSOU_TEST_AUTOMATION_OFF") === "1") {
    return false;
  }
  const res = runCmd("/usr/bin/defaults", ["read", "local.oledsaver", "allowURLAutomation"]);
  if (res.status !== 0) {
    return false;
  }
  const normalized = res.stdout.toLowerCase();
  return normalized === "1" || normalized === "true";
}

function readLiveStatus() {
  const mockPath = envVar("MUSOU_TEST_MOCK_JSON");
  const statePath = mockPath || (homeDir + "/Library/Logs/Musou-state.json");
  if (!fileExists(statePath)) {
    return null;
  }
  try {
    const content = $.NSString.stringWithContentsOfFileEncodingError(
      statePath,
      $.NSUTF8StringEncoding,
      null
    );
    if (!content) {
      return null;
    }
    const data = JSON.parse(ObjC.unwrap(content));
    if (!data || !data.config || typeof data.config.mode !== "string") {
      return null;
    }
    return {
      version: typeof data.version === "string" ? data.version : "",
      mode: data.config.mode,
      overlayShown: Boolean(data.geometry && data.geometry.overlayShown),
      videoOnly: Boolean(data.config.videoOnly),
    };
  } catch (e) {
    return null;
  }
}

function formatModeLabel(status) {
  if (!status) {
    return "";
  }
  const low = status.mode.toLowerCase();
  const label = low.includes("work")
    ? "Work Focus"
    : low.includes("follow")
    ? "Follow the Mouse"
    : low.includes("custom")
    ? "Custom"
    : low.includes("away")
    ? "Away"
    : status.mode;
  const state = status.overlayShown ? "Blackout Active" : "Ready";
  return status.videoOnly ? `${label} + Only the Video (${state})` : `${label} (${state})`;
}

function run(argv) {
  const rawQuery = argv && argv.length > 0 ? String(argv[0]) : "";
  const trimmed = rawQuery.trim();
  const lower = trimmed.toLowerCase();

  const appPath = findMusouApp();
  if (!appPath) {
    return JSON.stringify({
      items: [
        {
          uid: "musou-download",
          title: "Musou for Mac Is Not Installed",
          subtitle: "Press Enter to download Musou (2.6 MB native Swift & Metal, 7-day full trial, $0 free on 1 screen)",
          arg: "open-url:" + DOWNLOAD_URL,
          valid: true,
        },
        {
          uid: "musou-install-guide",
          title: "View Musou Install Guide",
          subtitle: "Open musouapp.com/install for one-time macOS setup notes and SHA-256 verification",
          arg: "open-url:" + INSTALL_GUIDE_URL,
          valid: true,
        },
      ],
    });
  }

  const oledctlPath = appPath + "/Contents/MacOS/oledctl";
  const hasOledctl = isExecutable(oledctlPath);
  const urlAutomationOn = isURLAutomationEnabled();
  const liveStatus = readLiveStatus();
  const statusTag = formatModeLabel(liveStatus);
  const automationSuffix = urlAutomationOn
    ? (statusTag ? ` | Status: ${statusTag}` : "")
    : " | Note: Enable URL automation in Musou Settings > More > Automation";

  if (lower.startsWith("alert ")) {
    const msg = trimmed.slice(6).trim();
    if (msg.length > 0) {
      return JSON.stringify({
        items: [
          {
            uid: "musou-send-alert-now",
            title: `Send Agent Alert: "${msg}"`,
            subtitle: hasOledctl
              ? "Send a local oledctl news alert to gently wake Musou"
              : "oledctl helper not found inside Musou.app",
            arg: "alert:" + msg,
            valid: hasOledctl,
          },
        ],
      });
    }
  }

  const actions = [
    {
      uid: "musou-work-focus",
      title: "Toggle Work Focus",
      subtitle: "Turn everything outside your active window pure #000000 black" + automationSuffix,
      arg: "url:work-focus",
      autocomplete: "work focus",
      keywords: "work focus active window isolate distraction black blackout dim oled",
    },
    {
      uid: "musou-blackout",
      title: "Black out Screens",
      subtitle: "Immediately drop all covered Mac displays to pure #000000 black" + automationSuffix,
      arg: "url:blackout",
      autocomplete: "blackout",
      keywords: "black out blackout screen screens monitor oled dark off immediately",
    },
    {
      uid: "musou-pin",
      title: "Toggle Pin Active Window",
      subtitle: "Keep your current window lit beside your active work during Work Focus" + automationSuffix,
      arg: "url:pin",
      autocomplete: "pin",
      keywords: "pin active window pair reference side by side two windows",
    },
    {
      uid: "musou-only-video",
      title: "Enable Video Mode (Only the Video)",
      subtitle: "Black out browser clutter and sidebars around your playing video" + automationSuffix,
      arg: "url:only-video",
      autocomplete: "video",
      keywords: "only the video cinema movie youtube netflix browser letterbox watch",
    },
    {
      uid: "musou-dismiss",
      title: "Wake Screens",
      subtitle: "Instantly lift any active Musou blackout and restore your desktop" + automationSuffix,
      arg: "url:dismiss",
      autocomplete: "wake",
      keywords: "wake dismiss restore desktop lift unblackout show screens",
    },
    {
      uid: "musou-follow-mouse",
      title: "Follow the Mouse",
      subtitle: "Point or click a window to light it while the rest stays pure black" + automationSuffix,
      arg: "url:follow-mouse",
      autocomplete: "follow mouse",
      keywords: "follow mouse cursor hover click window multi monitor dual display",
    },
    {
      uid: "musou-away",
      title: "Away Mode",
      subtitle: "Black out displays when stepping away without disconnecting monitors" + automationSuffix,
      arg: "url:away",
      autocomplete: "away",
      keywords: "away idle break sleep keep awake prevent scramble",
    },
    {
      uid: "musou-custom",
      title: "Custom Mode",
      subtitle: "Keep and Vanish per-window choices (Supporter)" + automationSuffix,
      arg: "url:custom",
      autocomplete: "custom",
      keywords: "custom keep vanish windows mode",
    },
    {
      uid: "musou-shade-black",
      title: "Shade: Pure Black (#000000)",
      subtitle: "Full OLED pixel-off pure black backdrop" + automationSuffix,
      arg: "url:shade-black",
      autocomplete: "shade black",
      keywords: "shade pure black oled 100%",
    },
    {
      uid: "musou-shade-75",
      title: "Shade: Dim 75%",
      subtitle: "Dark 75% dim backdrop (Supporter)" + automationSuffix,
      arg: "url:shade-dim-75",
      autocomplete: "dim 75",
      keywords: "shade dim 75 backdrop",
    },
    {
      uid: "musou-shade-50",
      title: "Shade: Dim 50%",
      subtitle: "Soft 50% dim backdrop (Supporter)" + automationSuffix,
      arg: "url:shade-dim-50",
      autocomplete: "dim 50",
      keywords: "shade dim 50 backdrop",
    },
    {
      uid: "musou-effect-eclipse",
      title: "Shader: Eclipse",
      subtitle: "120 Hz Metal Eclipse blackout & wake transition (Supporter)" + automationSuffix,
      arg: "url:effect-eclipse",
      autocomplete: "eclipse",
      keywords: "shader effect animation eclipse metal",
    },
    {
      uid: "musou-effect-blackhole",
      title: "Shader: Black Hole",
      subtitle: "120 Hz Metal Black Hole blackout & wake transition (Supporter)" + automationSuffix,
      arg: "url:effect-blackhole",
      autocomplete: "blackhole",
      keywords: "shader effect animation black hole metal",
    },
    {
      uid: "musou-effect-fade",
      title: "Shader: Fade",
      subtitle: "Smooth fade blackout & wake transition" + automationSuffix,
      arg: "url:effect-fade",
      autocomplete: "fade",
      keywords: "shader effect animation fade",
    },
    {
      uid: "musou-pause-15m",
      title: "Pause for 15 Minutes",
      subtitle: "Temporarily pause Musou auto-blackout for 15 minutes" + automationSuffix,
      arg: "url:pause-15m",
      autocomplete: "pause 15",
      keywords: "pause snooze 15m 15 minutes",
    },
    {
      uid: "musou-pause-1h",
      title: "Pause for 1 Hour",
      subtitle: "Temporarily pause Musou auto-blackout for 1 hour" + automationSuffix,
      arg: "url:pause-1h",
      autocomplete: "pause 1h",
      keywords: "pause snooze 1h 60 minutes hour",
    },
    {
      uid: "musou-resume",
      title: "Resume Musou",
      subtitle: "End any active pause and resume OLED protection" + automationSuffix,
      arg: "url:resume",
      autocomplete: "resume",
      keywords: "resume unpause enable start",
    },
    {
      uid: "musou-rest-bars",
      title: "Toggle Rest Browser Bars",
      subtitle: "Black out static Chrome/Safari top bars while keeping page lit (Supporter)" + automationSuffix,
      arg: "url:toggle-rest-bars",
      autocomplete: "rest bars",
      keywords: "rest browser bars chrome safari tab bar burn-in",
    },
    {
      uid: "musou-alert-prompt",
      title: "Send Agent Alert",
      subtitle: hasOledctl
        ? "Type: alert <message> (or use keyword musoualert) to send a local oledctl alert"
        : "oledctl helper not found inside Musou.app",
      arg: "",
      autocomplete: "alert ",
      valid: false,
      keywords: "alert agent claude codex build notify oledctl news wake",
    },
    {
      uid: "musou-panel",
      title: "Open Musou Control Panel",
      subtitle: statusTag ? `Open the Musou menu panel (${statusTag})` : "Open the Musou control panel",
      arg: "url-fg:panel",
      autocomplete: "panel",
      keywords: "panel menu popover control status dashboard",
    },
    {
      uid: "musou-settings",
      title: "Open Musou Settings",
      subtitle: urlAutomationOn
        ? "Configure displays, transitions, shortcuts, and automation"
        : "Enable URL automation under Settings > More > Automation",
      arg: "url-fg:settings",
      autocomplete: "settings",
      keywords: "settings preferences automation url displays transitions shortcuts",
    },
  ];

  const items = [];
  if (!urlAutomationOn && lower.length === 0) {
    items.push({
      uid: "musou-enable-automation-banner",
      title: "Enable URL Automation in Musou Settings",
      subtitle: "One-time setup: open Settings > More > Automation and turn Allow URL automation ON",
      arg: "url-fg:settings",
      valid: true,
    });
  }

  const tokens = lower ? lower.split(/\s+/).filter(Boolean) : [];
  for (const act of actions) {
    const haystack = `${act.title} ${act.subtitle} ${act.keywords}`.toLowerCase();
    const matched = tokens.every((t) => haystack.includes(t));
    if (matched) {
      items.push({
        uid: act.uid,
        title: act.title,
        subtitle: act.subtitle,
        arg: act.arg,
        autocomplete: act.autocomplete,
        valid: act.valid !== false,
      });
    }
  }

  if (items.length === 0) {
    items.push({
      uid: "musou-no-match",
      title: `No Musou action matching "${trimmed}"`,
      subtitle: "Try work, pin, video, blackout, wake, follow, away, custom, shade, eclipse, pause, settings",
      valid: false,
    });
  }

  return JSON.stringify({ items });
}
