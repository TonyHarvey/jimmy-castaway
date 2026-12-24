#!/bin/sh
# Installs Jimmy Castaway for the current user and starts it at login.
# Give a number to set the minutes to wait: sh install.sh 10. After that, use the settings window.
set -e
HERE="$(dirname "$0")"
DIR="$HOME/.local/share/jimmy-castaway"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}/jimmy-castaway"
mkdir -p "$DIR" "$CONF" "$HOME/.config/autostart" "$HOME/.local/share/applications"
cp "$HERE/jimmy-castaway.py" "$HERE/jimmy-castaway.html" "$HERE/settings.html" "$DIR/"
if [ -d "$HERE/assets" ]; then cp -r "$HERE/assets" "$DIR/"; fi
python3 - "$CONF/settings.json" "$1" <<'PY'
import json, os, sys
f, n = sys.argv[1:3]
try: j = json.load(open(f))
except (OSError, ValueError): j = {}
if n: j["startAfter"] = float(n)
if n or not os.path.exists(f): json.dump(j, open(f, "w"), indent=1)
print("Jimmy appears after %g minutes idle (from your next login)." % j.get("startAfter", 5))
PY
cat > "$HOME/.config/autostart/jimmy-castaway.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=Jimmy Castaway
Comment=Island screensaver
Exec=python3 "$DIR/jimmy-castaway.py"
X-GNOME-Autostart-enabled=true
DESK
cat > "$HOME/.local/share/applications/jimmy-castaway-settings.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=Jimmy Castaway settings
Comment=Choose how the island screensaver behaves
Exec=python3 "$DIR/jimmy-castaway.py" --settings
Icon=preferences-desktop-screensaver
Categories=Settings;
DESK
echo "Settings: look for \"Jimmy Castaway settings\" in your apps, or run  python3 $DIR/jimmy-castaway.py --settings"
echo "Start now in the background:  python3 $DIR/jimmy-castaway.py &"
echo "Tip: also turn off or lengthen your desktop's own screen blanking."
