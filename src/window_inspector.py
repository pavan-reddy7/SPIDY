# src/window_inspector.py
"""
SPIDY Desktop & Background Windows Inspector (Win32 API)

Enumerates all visible, active, and background windows across the Windows desktop.
Accurately identifies open applications (Chrome, VS Code, File Explorer, Terminal, etc.),
their open files/tabs/documents, and provides full situational awareness to SPIDY.
"""

import ctypes
import ctypes.wintypes
import os
from typing import Dict, List, Optional

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
psapi = ctypes.windll.psapi

# Process to human-friendly app name mapping
APP_DISPLAY_MAP = {
    "chrome.exe": "Google Chrome",
    "msedge.exe": "Microsoft Edge",
    "firefox.exe": "Firefox",
    "brave.exe": "Brave Browser",
    "code.exe": "Visual Studio Code",
    "antigravity ide.exe": "Antigravity IDE",
    "devenv.exe": "Visual Studio",
    "notepad.exe": "Notepad",
    "calc.exe": "Calculator",
    "calculatorapp.exe": "Calculator",
    "explorer.exe": "File Explorer",
    "powershell.exe": "PowerShell",
    "cmd.exe": "Command Prompt",
    "windowsterminal.exe": "Windows Terminal",
    "wt.exe": "Windows Terminal",
    "spotify.exe": "Spotify",
    "discord.exe": "Discord",
    "slack.exe": "Slack",
    "telegram.exe": "Telegram",
    "whatsapp.exe": "WhatsApp",
    "taskmgr.exe": "Task Manager",
    "systemsettings.exe": "Windows Settings",
    "applicationframehost.exe": "Windows App",
    "pythonw.exe": "SPIDY Command Center",
    "python.exe": "Python",
}

SYSTEM_IGNORE_TITLES = {
    "default ime", "msctfime ui", "program manager", "windows input experience",
    "desktopwindowxamlsource", "gdi+ window", "customnotification",
    "windows widgets", "nvidia geforce overlay", "com.microsoft.rewards"
}


def get_open_desktop_windows(include_spidy: bool = False) -> List[Dict[str, any]]:
    """
    Enumerate all user-facing desktop windows (active and background).
    Uses OpenInputDesktop for reliable enumeration across threads and sessions.
    """
    h_input = None
    try:
        h_input = user32.OpenInputDesktop(0, False, 0x01FF)
    except Exception:
        pass

    fg_hwnd = user32.GetForegroundWindow()
    windows: List[Dict[str, any]] = []

    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.wintypes.HWND, ctypes.wintypes.LPARAM)

    def _enum_cb(hwnd, lParam):
        if not user32.IsWindowVisible(hwnd):
            return True

        length = user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return True

        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value.strip()

        if not title:
            return True

        # Filter out system and framework background noise
        lower_title = title.lower()
        if any(ign in lower_title for ign in SYSTEM_IGNORE_TITLES) or title.startswith(".NET-Broadcast"):
            return True

        if not include_spidy and "SPIDY // Holographic Command Center" in title:
            return True

        # Get process name
        pid = ctypes.wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        proc_name = "unknown"
        h_proc = kernel32.OpenProcess(0x0410, False, pid.value)
        if h_proc:
            try:
                exe_buf = ctypes.create_unicode_buffer(260)
                psapi.GetModuleBaseNameW(h_proc, None, exe_buf, 260)
                if exe_buf.value:
                    proc_name = exe_buf.value
            finally:
                kernel32.CloseHandle(h_proc)

        app_name = APP_DISPLAY_MAP.get(proc_name.lower(), proc_name.replace(".exe", "").title())
        is_active = (hwnd == fg_hwnd)

        windows.append({
            "hwnd": hwnd,
            "app": app_name,
            "process": proc_name,
            "title": title,
            "pid": pid.value,
            "is_active": is_active,
        })
        return True

    cb = WNDENUMPROC(_enum_cb)
    try:
        if h_input:
            user32.EnumDesktopWindows(h_input, cb, 0)
        else:
            user32.EnumWindows(cb, 0)
    finally:
        if h_input:
            try:
                user32.CloseDesktop(h_input)
            except Exception:
                pass

    return windows


def get_desktop_summary(include_spidy: bool = False) -> str:
    """Format a clear overview of the active and background desktop windows."""
    windows = get_open_desktop_windows(include_spidy=include_spidy)
    if not windows:
        return "No open desktop applications detected."

    lines = ["Current Open Desktop Applications & Windows:"]
    for idx, w in enumerate(windows, 1):
        status = " [ACTIVE / FOREGROUND]" if w["is_active"] else " [BACKGROUND]"
        lines.append(f"{idx}. {w['app']}{status}: \"{w['title']}\"")

    return "\n".join(lines)


def get_chrome_tabs_summary() -> str:
    """Retrieve all open Chrome / Edge browser tabs visible on desktop."""
    windows = get_open_desktop_windows(include_spidy=True)
    browser_wins = [w for w in windows if any(b in w["process"].lower() for b in ("chrome", "msedge", "brave", "firefox"))]
    if not browser_wins:
        return "No browser windows detected running."

    lines = ["Browser Windows & Active Tabs:"]
    for idx, bw in enumerate(browser_wins, 1):
        lines.append(f"{idx}. {bw['app']}: \"{bw['title']}\"")
    return "\n".join(lines)

