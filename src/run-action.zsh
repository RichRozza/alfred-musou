#!/bin/zsh
set -euo pipefail

RAW_ARG="${1:-}"
if [[ -z "$RAW_ARG" ]]; then
  exit 0
fi

find_musou_app() {
  if [[ "${MUSOU_TEST_NOT_INSTALLED:-0}" == "1" ]]; then
    return 1
  fi
  if [[ -d "/Applications/Musou.app" ]]; then
    print -r -- "/Applications/Musou.app"
    return 0
  fi
  if [[ -d "${HOME}/Applications/Musou.app" ]]; then
    print -r -- "${HOME}/Applications/Musou.app"
    return 0
  fi
  local found
  found="$(/usr/bin/mdfind "kMDItemCFBundleIdentifier == 'local.oledsaver' || kMDItemCFBundleIdentifier == 'com.ilveri.oledsaver'" 2>/dev/null | /usr/bin/head -n 1 || true)"
  if [[ -n "$found" && -d "$found" ]]; then
    print -r -- "$found"
    return 0
  fi
  return 1
}

is_url_automation_enabled() {
  local val
  val="$(/usr/bin/defaults read local.oledsaver allowURLAutomation 2>/dev/null || true)"
  val="${val:l}"
  [[ "$val" == "1" || "$val" == "true" ]]
}

action_label() {
  case "$1" in
    work-focus) print -r -- "Toggled Work Focus" ;;
    pin) print -r -- "Toggled Pin Active Window" ;;
    only-video) print -r -- "Enabled Only the Video Mode" ;;
    follow-mouse) print -r -- "Enabled Follow the Mouse" ;;
    away) print -r -- "Enabled Away Mode" ;;
    blackout) print -r -- "Blacked out Screens" ;;
    dismiss) print -r -- "Woke Screens" ;;
    settings) print -r -- "Opened Musou Settings" ;;
    panel) print -r -- "Opened Musou Control Panel" ;;
    *) print -r -- "Ran Musou action" ;;
  esac
}

case "$RAW_ARG" in
  open-url:*)
    TARGET_URL="${RAW_ARG#open-url:}"
    case "$TARGET_URL" in
      "https://musouapp.com/?ref=alfred"|"https://musouapp.com/install?ref=alfred")
        /usr/bin/open "$TARGET_URL"
        print -r -- "Opened musouapp.com"
        ;;
      *)
        print -r -- "Blocked unexpected URL"
        exit 1
        ;;
    esac
    ;;

  url:*|url-fg:*)
    MODE="${RAW_ARG%%:*}"
    ACTION="${RAW_ARG#*:}"

    case "$ACTION" in
      work-focus|pin|only-video|follow-mouse|away|blackout|dismiss|settings|panel)
        ;;
      *)
        print -r -- "Unknown Musou action: $ACTION"
        exit 1
        ;;
    esac

    if ! APP_PATH="$(find_musou_app)"; then
      /usr/bin/open "https://musouapp.com/?ref=alfred"
      print -r -- "Musou is not installed. Opened musouapp.com."
      exit 0
    fi

    if [[ "$ACTION" != "settings" && "$ACTION" != "panel" ]]; then
      if ! is_url_automation_enabled; then
        /usr/bin/open "musou://settings"
        print -r -- "Turn on Allow URL automation in Musou Settings > More > Automation, then retry."
        exit 0
      fi
    fi

    if [[ "$MODE" == "url-fg" ]]; then
      /usr/bin/open "musou://${ACTION}"
    else
      # Use `open -g` so background toggles never steal frontmost window focus.
      /usr/bin/open -g "musou://${ACTION}"
    fi
    action_label "$ACTION"
    ;;

  alert:*)
    MSG="${RAW_ARG#alert:}"
    MSG="${MSG#"${MSG%%[![:space:]]*}"}"
    MSG="${MSG%"${MSG##*[![:space:]]}"}"
    if [[ -z "$MSG" ]]; then
      print -r -- "Alert message cannot be empty."
      exit 1
    fi

    if ! APP_PATH="$(find_musou_app)"; then
      /usr/bin/open "https://musouapp.com/?ref=alfred"
      print -r -- "Musou is not installed. Opened musouapp.com."
      exit 0
    fi

    OLEDCTL="${APP_PATH}/Contents/MacOS/oledctl"
    if [[ ! -x "$OLEDCTL" ]]; then
      print -r -- "Musou CLI helper (oledctl) not found. Reinstall Musou from musouapp.com."
      exit 1
    fi

    "$OLEDCTL" news "$MSG"
    print -r -- "Sent Musou alert: ${MSG}"
    ;;

  *)
    print -r -- "Unsupported Musou command."
    exit 1
    ;;
esac
