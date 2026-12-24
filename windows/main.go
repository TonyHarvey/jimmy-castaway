// Jimmy Castaway screensaver host for Windows.
// Usage (standard .scr arguments): /s run, /c settings, /p preview (not supported).
package main

import (
	"embed"
	"encoding/json"
	"errors"
	"fmt"
	"io/fs"
	"os"
	"os/exec"
	"path/filepath"
	"strings"

	webview2 "github.com/jchv/go-webview2"
)

//go:embed index.html
var page []byte

//go:embed settings.html
var settingsPage []byte

// Optional drawn art: anything in windows/assets is embedded and written next to the page.
// Users can also drop an assets folder into %LOCALAPPDATA%\JimmyCastaway\app themselves.
//
//go:embed all:assets
var assets embed.FS

func main() {
	// Web pages may not make a sound before a click unless told so. Jimmy only does when the settings say so.
	// Every window shares one data folder, so all of them must ask for the same thing.
	os.Setenv("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS", "--autoplay-policy=no-user-gesture-required")
	mode := "/c"
	if len(os.Args) > 1 {
		mode = strings.ToLower(os.Args[1])
	}
	switch {
	case strings.HasPrefix(mode, "/p"):
		return // no preview in the little Settings window
	case strings.HasPrefix(mode, "/s"):
		run()
	default:
		configure()
	}
}

func baseDir() string      { return filepath.Join(os.Getenv("LOCALAPPDATA"), "JimmyCastaway") }
func settingsFile() string { return filepath.Join(baseDir(), "settings.json") }

// The settings this program needs itself. The page reads all the others.
type hostSettings struct {
	Screens string `json:"screens"`
	Battery bool   `json:"battery"`
}

// loadSettings returns the saved settings as JSON for the page ("null" if there are none) and the ones needed here.
func loadSettings() (string, hostSettings) {
	h := hostSettings{Screens: "main", Battery: true}
	b, err := os.ReadFile(settingsFile())
	if err != nil || !json.Valid(b) {
		return "null", h
	}
	json.Unmarshal(b, &h)
	return string(b), h
}

func saveSettings(j string) error {
	var m map[string]any
	if len(j) > 1<<20 || json.Unmarshal([]byte(j), &m) != nil || m == nil {
		return errors.New("the settings were not readable")
	}
	if err := os.MkdirAll(baseDir(), 0o755); err != nil {
		return err
	}
	tmp := settingsFile() + ".tmp"
	if err := os.WriteFile(tmp, []byte(j), 0o644); err != nil {
		return err
	}
	return os.Rename(tmp, settingsFile())
}

// extract writes the pages and art next to each other, once for each version of this program,
// so that a full-screen preview never rewrites files the settings window is reading.
func extract() string {
	app := filepath.Join(baseDir(), "app")
	stampFile := filepath.Join(app, "version.txt")
	stamp := ""
	if exe, err := os.Executable(); err == nil {
		if i, err := os.Stat(exe); err == nil {
			stamp = fmt.Sprintf("%d %d", i.Size(), i.ModTime().UnixNano())
		}
	}
	if old, err := os.ReadFile(stampFile); err == nil && stamp != "" && string(old) == stamp {
		return app
	}
	os.MkdirAll(app, 0o755)
	ok := true
	write := func(p string, b []byte) {
		if os.WriteFile(p, b, 0o644) != nil {
			ok = false
		}
	}
	write(filepath.Join(app, "index.html"), page)
	write(filepath.Join(app, "settings.html"), settingsPage)
	fs.WalkDir(assets, "assets", func(p string, d fs.DirEntry, err error) error {
		if err != nil {
			return nil
		}
		dst := filepath.Join(app, filepath.FromSlash(p))
		if d.IsDir() {
			os.MkdirAll(dst, 0o755)
		} else if b, e := assets.ReadFile(p); e == nil {
			write(dst, b)
		}
		return nil
	})
	if ok {
		os.WriteFile(stampFile, []byte(stamp), 0o644)
	}
	return app
}

func fileURL(app, name string) string {
	return "file:///" + strings.ReplaceAll(filepath.Join(app, name), "\\", "/")
}

func newWebView(o webview2.WindowOptions) webview2.WebView {
	w := webview2.NewWithOptions(webview2.WebViewOptions{DataPath: filepath.Join(baseDir(), "data"), AutoFocus: true, WindowOptions: o})
	if w == nil {
		msg("Jimmy Castaway needs the Microsoft Edge WebView2 Runtime.\nIt comes with Windows 10 and 11; you can download it free from Microsoft.", "Jimmy Castaway")
	}
	return w
}

// run is the screensaver itself.
func run() {
	app := extract()
	settings, h := loadSettings()
	sharpPixels()

	mons := monitors()
	jimmys, blacks := []rect{mons[0]}, []rect{}
	switch h.Screens {
	case "all":
		jimmys = mons
	case "one":
	default:
		blacks = mons[1:]
	}
	for _, m := range blacks {
		blackWindow(m)
	}

	script := "window.JIMMY_SETTINGS=" + settings + ";"
	if !h.Battery && onBattery() {
		script += "window.JIMMY_BLACK=true;"
	}
	views := []webview2.WebView{}
	for i, m := range jimmys {
		w := newWebView(webview2.WindowOptions{Title: "Jimmy Castaway", Width: 800, Height: 600})
		if w == nil {
			return
		}
		defer w.Destroy()
		if i > 0 {
			w.Init("window.JIMMY_MUTE=true;") // one island's worth of sound is enough
		}
		w.Init(script)
		w.Bind("jimmyExit", func() { w.Terminate() })
		w.Bind("jimmySleep", func() { go sleepPC() })
		cover(uintptr(w.Window()), m)
		w.SetSize(m.width(), m.height(), webview2.HintFixed)
		cover(uintptr(w.Window()), m)
		views = append(views, w)
	}
	pSetForeground.Call(uintptr(views[0].Window()))
	pShowCursor.Call(0)
	for _, w := range views {
		w.Navigate(fileURL(app, "index.html"))
	}
	views[0].Run() // one message loop serves every window
}

// configure is the settings window: what Windows opens from the Settings button.
func configure() {
	app := extract()
	settings, _ := loadSettings()
	sharpPixels()
	host, _ := json.Marshal(map[string]any{"os": "windows", "page": "index.html", "monitors": len(monitors()),
		"wait": waitMinutes(), "on": saverActive(), "lock": lockOnResume(), "current": isCurrentSaver()})

	k := systemScale()
	fit := func(want, screen int) uint { return uint(min(want*k/96, screen*9/10)) }
	w := newWebView(webview2.WindowOptions{Title: "Jimmy Castaway settings", Width: fit(1120, metric(0)), Height: fit(780, metric(1)), Center: true})
	if w == nil {
		return
	}
	defer w.Destroy()
	w.Init("window.JIMMY_SETTINGS=" + settings + ";window.JIMMY_HOST=" + string(host) + ";")
	// Each of these answers with an empty string, or with what went wrong.
	say := func(err error) string {
		if err != nil {
			return err.Error()
		}
		return ""
	}
	w.Bind("jimmySave", func(j string) string { return say(saveSettings(j)) })
	w.Bind("jimmySystem", func(wait int, on, lock bool) string { return say(setSaver(wait, on, lock)) })
	w.Bind("jimmyUse", func() string { return say(useAsSaver()) })
	w.Bind("jimmyPreview", func() string {
		exe, err := os.Executable()
		if err == nil {
			err = exec.Command(exe, "/s").Start()
		}
		return say(err)
	})
	pSetForeground.Call(uintptr(w.Window()))
	w.Navigate(fileURL(app, "settings.html"))
	w.Run()
}
