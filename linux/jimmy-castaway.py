#!/usr/bin/env python3
"""Jimmy Castaway for Linux: starts the screensaver when the PC is idle.

  python3 jimmy-castaway.py             # watch for idle (5 minutes unless the settings say otherwise)
  python3 jimmy-castaway.py --settings  # open the settings window
  python3 jimmy-castaway.py --idle 10   # minutes before Jimmy appears, whatever the settings say
  python3 jimmy-castaway.py --now      # start immediately (test)
  python3 jimmy-castaway.py --notify   # let Jimmy announce new notifications (app name only)

Idle time comes from xprintidle (X11) or GNOME's idle monitor (Wayland).
Any key or mouse movement closes it. Needs Chromium, Chrome, Brave, Edge or Firefox.
"""
import argparse, http.server, json, os, shutil, signal, subprocess, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "jimmy-castaway.html")
SETTINGS_PAGE = os.path.join(HERE, "settings.html")
DATA = os.path.join(os.path.expanduser("~"), ".local", "share", "jimmy-castaway")
SETTINGS = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config"), "jimmy-castaway", "settings.json")
notes, lock = [], threading.Lock()

def load_settings():
    try:
        with open(SETTINGS, encoding="utf-8") as f: j = json.load(f)
        return j if isinstance(j, dict) else {}
    except (OSError, ValueError): return {}

def save_settings(j):
    os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
    tmp = SETTINGS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(j, f, indent=1)
    os.replace(tmp, SETTINGS)

def minutes(j):
    try: return min(600.0, max(0.1, float(j.get("startAfter", 5))))
    except (TypeError, ValueError): return 5.0

def on_battery():
    base, mains = "/sys/class/power_supply", []
    try:
        for d in os.listdir(base):
            with open(os.path.join(base, d, "type")) as f: kind = f.read().strip()
            if kind == "Mains":
                with open(os.path.join(base, d, "online")) as f: mains.append(f.read().strip() == "1")
    except OSError: pass
    return bool(mains) and not any(mains)

def with_settings(path, host):
    """The page with the saved settings written into it, before its own script."""
    with open(path, encoding="utf-8") as f: page = f.read()
    j = load_settings()
    js = "window.JIMMY_SETTINGS=%s;" % json.dumps(j or None)
    if host: js += "window.JIMMY_HOST=%s;" % json.dumps({"os": "linux", "page": "/"})
    elif j.get("battery") is False and on_battery(): js += "window.JIMMY_BLACK=true;"
    i = page.index("<script")
    return (page[:i] + "<script>" + js.replace("<", "\\u003c") + "</script>\n" + page[i:]).encode()

def idle_ms():
    if shutil.which("xprintidle") and os.environ.get("DISPLAY"):
        try: return int(subprocess.check_output(["xprintidle"], text=True).strip())
        except Exception: pass
    if shutil.which("gdbus"):
        try:
            out = subprocess.check_output(["gdbus", "call", "--session", "--dest", "org.gnome.Mutter.IdleMonitor",
                "--object-path", "/org/gnome/Mutter/IdleMonitor/Core", "--method",
                "org.gnome.Mutter.IdleMonitor.GetIdletime"], text=True, stderr=subprocess.DEVNULL)
            return int(out.strip("()\n ,").split()[-1].rstrip(","))
        except Exception: pass
    return None

class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def refused(self):
        # the port is predictable, so refuse other websites and other host names
        if self.headers.get("Host") != "127.0.0.1:%d" % self.server.server_address[1] or self.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site"):
            self.send_error(403); return True
    def do_POST(self):
        if self.refused(): return
        # changing things needs our own page: browsers always say where a POST comes from
        if self.headers.get("Origin") != "http://127.0.0.1:%d" % self.server.server_address[1]:
            self.send_error(403); return
        if self.path == "/settings":
            try:
                n = int(self.headers.get("Content-Length") or 0)
                j = json.loads(self.rfile.read(n)) if n <= 1 << 20 else None
                if not isinstance(j, dict): raise ValueError
            except ValueError: self.send_error(400); return
            try: save_settings(j)
            except OSError: self.send_error(500); return
        elif self.path == "/sleep":
            if shutil.which("systemctl"): subprocess.Popen(["systemctl", "suspend"])
        else: self.send_error(404); return
        self.send_response(204); self.end_headers()
    def do_GET(self):
        if self.refused(): return
        if self.path.startswith("/notify"):
            with lock: data, notes[:] = list(notes), []
            body = json.dumps(data).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(body); return
        if self.path in ("/", "/index.html") or self.path.startswith("/?"):
            body = with_settings(PAGE, False)
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(body); return
        if self.path == "/settings.html":
            body = with_settings(SETTINGS_PAGE, True)
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(body); return
        if self.path.startswith("/assets/"):
            root = os.path.realpath(os.path.join(HERE, "assets"))
            f = os.path.realpath(os.path.join(HERE, self.path.split("?")[0].lstrip("/")))
            if f.startswith(root + os.sep) and os.path.isfile(f):
                ct = {"png": "image/png", "js": "text/javascript", "json": "application/json", "webp": "image/webp"}.get(f.rsplit(".", 1)[-1].lower(), "application/octet-stream")
                body = open(f, "rb").read()
                self.send_response(200); self.send_header("Content-Type", ct); self.end_headers(); self.wfile.write(body); return
        self.send_error(404)

def serve(ports=(47641, 47642, 47643, 0)):
    # Browsers keep saved data per port, so use the same one every time or the story starts again.
    for port in ports:
        try: srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler); break
        except OSError: pass
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1]

def watch_notifications(always):
    """Listen for desktop notifications; keep only the sending app's name."""
    if not shutil.which("dbus-monitor"): return
    p = subprocess.Popen(["dbus-monitor", "--session", "interface='org.freedesktop.Notifications',member='Notify'"],
                         stdout=subprocess.PIPE, text=True, stderr=subprocess.DEVNULL)
    want = False
    for line in p.stdout:
        if "member=Notify" in line: want = True; continue
        if want and line.strip().startswith("string "):
            app = line.strip()[7:].strip('"')[:24] or "someone"
            if not (always or load_settings().get("notify") is True): want = False; continue
            with lock:
                if len(notes) < 5: notes.append(app)
            want = False

def browser_cmd(url, profile, window=False):
    for b in ["chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "brave-browser", "microsoft-edge"]:
        if shutil.which(b):
            return [b, "--window-size=1120,780" if window else "--kiosk", "--app=" + url, "--user-data-dir=" + profile, "--no-first-run",
                    "--noerrdialogs", "--disable-infobars", "--disable-session-crashed-bubble", "--autoplay-policy=no-user-gesture-required"]
    if shutil.which("firefox"):
        # let the page play sound without a click; it only does if the settings say so
        try:
            with open(os.path.join(profile, "user.js"), "w") as f:
                f.write('user_pref("media.autoplay.default", 0);\nuser_pref("media.autoplay.blocking_policy", 0);\n')
        except OSError: pass
        return ["firefox"] + ([] if window else ["--kiosk"]) + ["--new-instance", "--profile", profile, url]
    sys.exit("Please install Chromium, Chrome, Brave, Edge or Firefox.")

def show(port, profile):
    proc = subprocess.Popen(browser_cmd(f"http://127.0.0.1:{port}/", profile), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    time.sleep(3)
    try:
        while proc.poll() is None:
            i = idle_ms()
            if i is not None and i < 1500: break   # user is back
            time.sleep(0.4)
    finally:
        try: os.killpg(proc.pid, signal.SIGTERM)
        except Exception: pass

def lock_screen():
    if shutil.which("loginctl"): subprocess.call(["loginctl", "lock-session"], stderr=subprocess.DEVNULL)

def settings_window():
    # its own ports and browser profile, so it never gets in the way of a running screensaver
    port = serve((47651, 47652, 47653, 0))
    profile = os.path.join(DATA, "settings-browser")
    os.makedirs(profile, exist_ok=True)
    subprocess.call(browser_cmd(f"http://127.0.0.1:{port}/settings.html", profile, True), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def main():
    ap = argparse.ArgumentParser(description="Jimmy Castaway screensaver for Linux")
    ap.add_argument("--idle", type=float, help="minutes of inactivity before Jimmy appears (overrides the settings)")
    ap.add_argument("--settings", action="store_true", help="open the settings window")
    ap.add_argument("--now", action="store_true", help="start straight away")
    ap.add_argument("--notify", action="store_true", help="Jimmy announces notifications (app name only)")
    a = ap.parse_args()
    if not os.path.exists(PAGE): sys.exit("jimmy-castaway.html must sit next to this script.")
    if a.settings:
        if not os.path.exists(SETTINGS_PAGE): sys.exit("settings.html must sit next to this script.")
        settings_window(); return
    port = serve()
    profile = os.path.join(DATA, "browser")
    os.makedirs(profile, exist_ok=True)
    listening = False
    def listen():
        # only ever listen to notifications once someone has asked for it
        nonlocal listening
        if not listening and (a.notify or load_settings().get("notify") is True):
            listening = True; threading.Thread(target=watch_notifications, args=(a.notify,), daemon=True).start()
    listen()
    if a.now: show(port, profile); return
    if idle_ms() is None:
        sys.exit("Can't read idle time. Install xprintidle (X11), or use GNOME on Wayland.")
    while True:
        i, j = idle_ms() or 0, load_settings() # read afresh, so changes work straight away
        listen()
        if j.get("startOn") is not False and i >= (a.idle or minutes(j)) * 60000:
            show(port, profile)
            if j.get("lock") is True: lock_screen()
        time.sleep(2)

if __name__ == "__main__":
    main()
