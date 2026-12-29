#!/bin/bash
# Temporary per-user workaround for UniXNU-sheng #292 on macOS 26C5035r.
# After automatic login a successful unlock can leave stale widget placeholders.
# Refresh only this user's two UI agents, once per login. Never modify the keychain.
set -eu
umask 077
label=local.sheng.widget-recovery
dir="$HOME/Library/Application Support/$label"
agent="$HOME/Library/LaunchAgents/$label.plist"
uid=$(/usr/bin/id -u)
domain="gui/$uid"

evidence() {
    /usr/bin/awk '
      /KeybagUnlockSuccess/ { unlocked=1; stale=0 }
      /KeybagUnlockFailed/ { unlocked=0; stale=0 }
      /[Aa]uto[Ll]ogin/ { auto=1 }
      /NotificationCenter/ && /Keybag locked/ && /canAppearInSecureEnvironment/ { stale=1 }
      END { exit !(unlocked && auto && stale) }'
}

case "${1:-}" in
  match) evidence; exit ;;
  install)
    test "$uid" -ne 0
    test "$(/usr/bin/sw_vers -buildVersion)" = 26C5035r
    mkdir -p "$dir" "$HOME/Library/LaunchAgents"
    /usr/bin/install -m 700 "$0" "$dir/run.sh"
    cat > "$dir/agent.tmp" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict>
<key>Label</key><string>local.sheng.widget-recovery</string>
<key>RunAtLoad</key><true/>
<key>LimitLoadToSessionType</key><string>Aqua</string>
<key>ProgramArguments</key><array>
<string>/bin/bash</string><string>-c</string>
<string>exec /bin/bash "$HOME/Library/Application Support/local.sheng.widget-recovery/run.sh" refresh</string>
</array></dict></plist>
PLIST
    /usr/bin/plutil -lint "$dir/agent.tmp"
    mv "$dir/agent.tmp" "$agent"
    echo "Installed for the next login"
    ;;
  remove)
    launchctl bootout "$domain/$label" 2>/dev/null || true
    rm -f "$agent" "$dir/run.sh" "$dir/result"
    rmdir "$dir" 2>/dev/null || true
    ;;
  refresh|check)
    test "$uid" -ne 0
    test "$(/usr/bin/sw_vers -buildVersion)" = 26C5035r || exit 0
    # Limit diagnostics to the login window. Do not write raw events to disk.
    start=$(( $(date +%s) - 90 ))
    boot=$(/usr/sbin/sysctl -n kern.boottime | /usr/bin/awk '{print int($4)}')
    if [ "$boot" -gt "$start" ]; then start=$boot; fi
    if [ "$1" = refresh ]; then sleep 55; fi
    test "$(stat -f %u /dev/console)" = "$uid" || exit 0
    result=skipped
    if /usr/bin/log show --start "$(date -r "$start" '+%Y-%m-%d %H:%M:%S')" --info --style compact \
       --predicate '(process == "loginwindow" AND (eventMessage CONTAINS[c] "KeybagUnlock" OR eventMessage CONTAINS[c] "autologin")) OR (process == "NotificationCenter" AND eventMessage CONTAINS "Keybag locked")' 2>/dev/null | evidence; then
        result=matched
        if [ "$1" = refresh ]; then
            for name in chronod NotificationCenter; do
                /usr/bin/pkill -TERM -u "$uid" -x "$name" || true
            done
            result=refresh-requested
        fi
    fi
    echo "$result"
    if [ "$1" = refresh ]; then echo "$(date -u +%FT%TZ) $result" > "$dir/result"; fi
    ;;
  *) echo "Use install, remove or check" >&2; exit 2 ;;
esac
