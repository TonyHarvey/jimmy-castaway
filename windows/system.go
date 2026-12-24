package main

// Everything that talks to Windows directly: screens, the screensaver options, power.

import (
	"errors"
	"os"
	"sync"
	"syscall"
	"time"
	"unsafe"

	"golang.org/x/sys/windows"
	"golang.org/x/sys/windows/registry"
)

var (
	user32         = syscall.NewLazyDLL("user32.dll")
	pGetMetrics    = user32.NewProc("GetSystemMetrics")
	pSetWindowLong = user32.NewProc("SetWindowLongPtrW")
	pSetWindowPos  = user32.NewProc("SetWindowPos")
	pShowCursor    = user32.NewProc("ShowCursor")
	pMessageBox    = user32.NewProc("MessageBoxW")
	pSetForeground = user32.NewProc("SetForegroundWindow")
	pSetDPI        = user32.NewProc("SetProcessDpiAwarenessContext") // Windows 10 1703 and later
	pGetSystemDPI  = user32.NewProc("GetDpiForSystem")               // Windows 10 1607 and later
	pEnumMonitors  = user32.NewProc("EnumDisplayMonitors")
	pParams        = user32.NewProc("SystemParametersInfoW")
	pRegisterClass = user32.NewProc("RegisterClassExW")
	pCreateWindow  = user32.NewProc("CreateWindowExW")
	pDefWindowProc = user32.NewProc("DefWindowProcW")
	pPostQuit      = user32.NewProc("PostQuitMessage")
	pGetCursorPos  = user32.NewProc("GetCursorPos")
	pStockObject   = syscall.NewLazyDLL("gdi32.dll").NewProc("GetStockObject")
	pPowerStatus   = syscall.NewLazyDLL("kernel32.dll").NewProc("GetSystemPowerStatus")
	pSuspend       = syscall.NewLazyDLL("powrprof.dll").NewProc("SetSuspendState")
)

func metric(i int) int { r, _, _ := pGetMetrics.Call(uintptr(i)); return int(int32(r)) }

func msg(text, title string) {
	t, _ := syscall.UTF16PtrFromString(text)
	c, _ := syscall.UTF16PtrFromString(title)
	pMessageBox.Call(0, uintptr(unsafe.Pointer(t)), uintptr(unsafe.Pointer(c)), 0x40)
}

// sharpPixels asks to draw at the monitor's real resolution.
// Without this, Windows draws a smaller picture and enlarges it on scaled displays.
func sharpPixels() {
	if pSetDPI.Find() == nil {
		perMonitorV2 := -4
		pSetDPI.Call(uintptr(perMonitorV2))
	}
}

func systemScale() int {
	if pGetSystemDPI.Find() == nil {
		if r, _, _ := pGetSystemDPI.Call(); r > 0 {
			return int(r)
		}
	}
	return 96
}

/* ---------- screens ---------- */

type rect struct{ left, top, right, bottom int32 }

func (r rect) width() int  { return int(r.right - r.left) }
func (r rect) height() int { return int(r.bottom - r.top) }

// monitors lists the connected screens, the main one first.
func monitors() []rect {
	list := []rect{}
	cb := syscall.NewCallback(func(_, _ uintptr, r *rect, _ uintptr) uintptr {
		if r.left == 0 && r.top == 0 { // the main screen always starts at 0,0
			list = append([]rect{*r}, list...)
		} else {
			list = append(list, *r)
		}
		return 1
	})
	pEnumMonitors.Call(0, 0, cb, 0)
	if len(list) == 0 {
		list = []rect{{0, 0, int32(metric(0)), int32(metric(1))}}
	}
	return list
}

// cover makes a window borderless, on top of everything, and exactly as big as one screen.
func cover(hwnd uintptr, r rect) {
	const wsPopup, wsVisible = 0x80000000, 0x10000000
	gwlStyle, hwndTopmost := -16, -1
	pSetWindowLong.Call(hwnd, uintptr(gwlStyle), wsPopup|wsVisible)
	pSetWindowPos.Call(hwnd, uintptr(hwndTopmost), uintptr(r.left), uintptr(r.top), uintptr(r.width()), uintptr(r.height()), 0x0020|0x0040)
}

type wndClass struct {
	size, style                        uint32
	proc                               uintptr
	clsExtra, wndExtra                 int32
	instance, icon, cursor, background uintptr
	menuName, className                *uint16
	iconSm                             uintptr
}

type point struct{ x, y int32 }

var (
	blackOnce  sync.Once
	blackName  *uint16
	blackStart *point // where the mouse was when it first moved over a black screen
	blackSince time.Time
)

// blackProc ends the screensaver on any key, click or real mouse movement, like the page does on Jimmy's own screen.
func blackProc(hwnd, m, wp, lp uintptr) uintptr {
	const keyDown, sysKeyDown, mouseMove, leftDown, rightDown, middleDown, wheel, setCursor = 0x100, 0x104, 0x200, 0x201, 0x204, 0x207, 0x20A, 0x20
	switch m {
	case setCursor:
		return 1 // no pointer over the black screens
	case mouseMove:
		var p point
		pGetCursorPos.Call(uintptr(unsafe.Pointer(&p)))
		if blackStart == nil || time.Since(blackSince) < 1500*time.Millisecond { // a moment's grace after starting
			blackStart = &p
		} else if abs(p.x-blackStart.x)+abs(p.y-blackStart.y) > 12 {
			pPostQuit.Call(0)
		}
		return 0
	case keyDown, sysKeyDown, leftDown, rightDown, middleDown, wheel:
		pPostQuit.Call(0)
		return 0
	}
	r, _, _ := pDefWindowProc.Call(hwnd, m, wp, lp)
	return r
}

func abs(v int32) int32 { return max(v, -v) }

func blackWindow(r rect) {
	blackOnce.Do(func() {
		blackName, _ = syscall.UTF16PtrFromString("JimmyBlack")
		brush, _, _ := pStockObject.Call(4) // BLACK_BRUSH
		c := wndClass{proc: syscall.NewCallback(blackProc), background: brush, className: blackName}
		c.size = uint32(unsafe.Sizeof(c))
		blackSince = time.Now()
		pRegisterClass.Call(uintptr(unsafe.Pointer(&c)))
	})
	const topmost, toolWindow, wsPopup, wsVisible = 0x8, 0x80, 0x80000000, 0x10000000
	pCreateWindow.Call(topmost|toolWindow, uintptr(unsafe.Pointer(blackName)), 0, wsPopup|wsVisible,
		uintptr(r.left), uintptr(r.top), uintptr(r.width()), uintptr(r.height()), 0, 0, 0, 0)
}

/* ---------- the screensaver options in Windows ---------- */

const desktopKey = `Control Panel\Desktop`

func readParam(action uintptr) int {
	var v int32
	pParams.Call(action, 0, uintptr(unsafe.Pointer(&v)), 0)
	return int(v)
}

func writeParam(action, value uintptr) error {
	const updateFile, tellOthers = 1, 2
	if r, _, err := pParams.Call(action, value, 0, updateFile|tellOthers); r == 0 {
		return err
	}
	return nil
}

func waitMinutes() int   { return max(1, (readParam(0x000E)+30)/60) } // SPI_GETSCREENSAVETIMEOUT
func saverActive() bool  { return readParam(0x0010) != 0 }            // SPI_GETSCREENSAVEACTIVE
func lockOnResume() bool { return readParam(0x0076) != 0 }            // SPI_GETSCREENSAVESECURE

func setSaver(wait int, on, lock bool) error {
	b := map[bool]uintptr{true: 1}
	return errors.Join(
		writeParam(0x000F, uintptr(min(max(wait, 1), 600)*60)), // SPI_SETSCREENSAVETIMEOUT
		writeParam(0x0011, b[on]),                              // SPI_SETSCREENSAVEACTIVE
		writeParam(0x0077, b[lock]))                            // SPI_SETSCREENSAVESECURE
}

func isCurrentSaver() bool {
	k, err := registry.OpenKey(registry.CURRENT_USER, desktopKey, registry.QUERY_VALUE)
	if err != nil {
		return false
	}
	defer k.Close()
	path, _, err := k.GetStringValue("SCRNSAVE.EXE")
	if err != nil {
		return false
	}
	// Windows may store a short name (JIMMYC~1.SCR), so compare the files and not the text.
	exe, err := os.Executable()
	a, e1 := os.Stat(path)
	b, e2 := os.Stat(exe)
	return err == nil && e1 == nil && e2 == nil && os.SameFile(a, b)
}

func useAsSaver() error {
	exe, err := os.Executable()
	if err != nil {
		return err
	}
	k, err := registry.OpenKey(registry.CURRENT_USER, desktopKey, registry.SET_VALUE)
	if err != nil {
		return err
	}
	defer k.Close()
	if err := k.SetStringValue("SCRNSAVE.EXE", exe); err != nil {
		return err
	}
	return writeParam(0x0011, 1)
}

/* ---------- power ---------- */

func onBattery() bool {
	var s struct {
		ac, flag, percent, saver byte
		left, full               uint32
	}
	r, _, _ := pPowerStatus.Call(uintptr(unsafe.Pointer(&s)))
	return r != 0 && s.ac == 0
}

func sleepPC() {
	// Windows wants this right switched on before a program may put the PC to sleep.
	var t windows.Token
	if windows.OpenProcessToken(windows.CurrentProcess(), windows.TOKEN_ADJUST_PRIVILEGES|windows.TOKEN_QUERY, &t) == nil {
		defer t.Close()
		p := windows.Tokenprivileges{PrivilegeCount: 1}
		name, _ := windows.UTF16PtrFromString("SeShutdownPrivilege")
		if windows.LookupPrivilegeValue(nil, name, &p.Privileges[0].Luid) == nil {
			p.Privileges[0].Attributes = windows.SE_PRIVILEGE_ENABLED
			windows.AdjustTokenPrivileges(t, false, &p, 0, nil, nil)
		}
	}
	pSuspend.Call(0, 0, 0)
}
