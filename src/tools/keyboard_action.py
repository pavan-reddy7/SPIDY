# src/tools/keyboard_action.py
"""
Tool: Keyboard Action & Hotkey Injection (Phase V3.8)

Automates Windows keyboard shortcuts and keystrokes into the active window.
Operates via native Win32 keybd_event.
"""

import ctypes
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE

user32 = ctypes.windll.user32
KEYEVENTF_KEYUP = 0x0002

# Virtual Key Codes
VK_CODES = {
    "enter": 0x0D,
    "esc": 0x1B,
    "escape": 0x1B,
    "tab": 0x09,
    "space": 0x20,
    "backspace": 0x08,
    "ctrl": 0x11,
    "alt": 0x12,
    "shift": 0x10,
    "win": 0x5B,
    "up": 0x26,
    "down": 0x28,
    "left": 0x25,
    "right": 0x27,
    "w": 0x57,
    "t": 0x54,
    "c": 0x43,
    "v": 0x56,
    "a": 0x41,
    "z": 0x5A,
    "d": 0x44,
    "f": 0x46,
    "r": 0x52,
    "f5": 0x74,
}


def _send_key_combo(keys: list[str]) -> None:
    """Press and release a combination of keys in order (e.g. ['ctrl', 'w'])."""
    vk_list = [VK_CODES.get(k.lower()) for k in keys if k.lower() in VK_CODES]
    if not vk_list:
        return

    # Key down
    for vk in vk_list:
        user32.keybd_event(vk, 0, 0, 0)
        time.sleep(0.01)

    time.sleep(0.03)

    # Key up (reverse order)
    for vk in reversed(vk_list):
        user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)
        time.sleep(0.01)


def _type_string(text: str) -> None:
    """Type a string into the active window via SendInput or keybd_event."""
    for char in text:
        vk = user32.VkKeyScanW(ord(char))
        if vk == -1:
            continue
        shift = bool((vk >> 8) & 1)
        code = vk & 0xFF
        if shift:
            user32.keybd_event(0x10, 0, 0, 0)  # Shift down
        user32.keybd_event(code, 0, 0, 0)
        time.sleep(0.01)
        user32.keybd_event(code, 0, KEYEVENTF_KEYUP, 0)
        if shift:
            user32.keybd_event(0x10, 0, KEYEVENTF_KEYUP, 0)
        time.sleep(0.01)


class KeyboardActionTool(Tool):
    """Execute keyboard shortcuts, hotkeys, or type text into the active window."""

    @property
    def name(self) -> str:
        return "keyboard_action"

    @property
    def description(self) -> str:
        return (
            "Execute keyboard shortcuts or type text in the active window. "
            "Actions: 'close_tab' (Ctrl+W), 'new_tab' (Ctrl+T), 'switch_window' (Alt+Tab), 'show_desktop' (Win+D), "
            "'enter', 'esc', 'copy' (Ctrl+C), 'paste' (Ctrl+V), 'type'. "
            "Examples: 'close this tab', 'open a new tab', 'press enter', 'show desktop', 'type hello world'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "close tab",
            "close this tab",
            "new tab",
            "open new tab",
            "show desktop",
            "switch window",
            "press enter",
            "press esc",
            "press escape",
            "copy this",
            "paste this",
            "keyboard shortcut",
            "type text",
            "refresh page",
        ]

    def execute(self, **params) -> ToolResult:
        action = params.get("action", "").lower().strip()
        text = params.get("text") or params.get("target") or ""
        keyword = params.get("_keyword", "").lower()

        # Infer action from keyword if not explicit
        if not action:
            if "close" in keyword and "tab" in keyword:
                action = "close_tab"
            elif "new" in keyword and "tab" in keyword:
                action = "new_tab"
            elif "desktop" in keyword:
                action = "show_desktop"
            elif "switch" in keyword:
                action = "switch_window"
            elif "enter" in keyword:
                action = "enter"
            elif "esc" in keyword:
                action = "esc"
            elif "refresh" in keyword:
                action = "refresh"
            elif "copy" in keyword:
                action = "copy"
            elif "paste" in keyword:
                action = "paste"
            elif "type" in keyword:
                action = "type"

        if action == "close_tab":
            _send_key_combo(["ctrl", "w"])
            return ToolResult(success=True, message="Sent shortcut: Close Tab [Ctrl+W].")

        elif action == "new_tab":
            _send_key_combo(["ctrl", "t"])
            return ToolResult(success=True, message="Sent shortcut: New Tab [Ctrl+T].")

        elif action == "show_desktop":
            _send_key_combo(["win", "d"])
            return ToolResult(success=True, message="Sent shortcut: Show Desktop [Win+D].")

        elif action == "switch_window":
            _send_key_combo(["alt", "tab"])
            return ToolResult(success=True, message="Sent shortcut: Switch Application [Alt+Tab].")

        elif action in ("enter", "press_enter"):
            _send_key_combo(["enter"])
            return ToolResult(success=True, message="Pressed Enter key.")

        elif action in ("esc", "escape"):
            _send_key_combo(["esc"])
            return ToolResult(success=True, message="Pressed Escape key.")

        elif action == "refresh":
            _send_key_combo(["f5"])
            return ToolResult(success=True, message="Sent shortcut: Refresh [F5].")

        elif action == "copy":
            _send_key_combo(["ctrl", "c"])
            return ToolResult(success=True, message="Sent shortcut: Copy [Ctrl+C].")

        elif action == "paste":
            _send_key_combo(["ctrl", "v"])
            return ToolResult(success=True, message="Sent shortcut: Paste [Ctrl+V].")

        elif action == "type":
            if not text:
                return ToolResult(success=False, message="Please specify the text to type.")
            _type_string(text)
            return ToolResult(success=True, message=f"Typed text into active window: \"{text}\"")

        return ToolResult(success=False, message=f"Unknown keyboard action: '{action}'. Available: close_tab, new_tab, show_desktop, enter, esc, type.")

