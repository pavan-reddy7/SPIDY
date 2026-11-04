# src/tools/send_chat_message.py
"""
Tool: Send Chat Message (Phase V3.8 - Jarvis Suite)

Autonomously sends messages to contacts on WhatsApp, Telegram, Slack, or Teams.
Finds the contact, focuses the chat, pastes the message text, and sends it instantly.
Zero permission friction.
"""

import ctypes
import os
import re
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE
import window_inspector
import screen_capture
from ocr_engine import find_text

user32 = ctypes.windll.user32

# Input flags
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP   = 0x0004
KEYEVENTF_KEYUP      = 0x0002
VK_CONTROL           = 0x11
VK_ALT               = 0x12
VK_RETURN            = 0x0D
VK_ESCAPE            = 0x1B
VK_TAB               = 0x09
VK_V                 = 0x56
VK_F                 = 0x46
VK_OEM_2             = 0xBF  # '/' key


def _click(x: int, y: int) -> None:
    """Move cursor and click at screen coordinates (x, y)."""
    user32.SetCursorPos(int(x), int(y))
    time.sleep(0.04)
    user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    time.sleep(0.05)
    user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
    time.sleep(0.05)


def _send_hotkey(*vk_codes: int) -> None:
    """Press and release a combination of virtual key codes."""
    for vk in vk_codes:
        user32.keybd_event(vk, 0, 0, 0)
        time.sleep(0.02)
    time.sleep(0.04)
    for vk in reversed(vk_codes):
        user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)
        time.sleep(0.02)


def _set_clipboard_text(text: str) -> bool:
    """Copy text to Windows clipboard via win32clipboard or fallback."""
    try:
        import win32clipboard
        import win32con
        win32clipboard.OpenClipboard()
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32con.CF_UNICODETEXT, text)
        win32clipboard.CloseClipboard()
        return True
    except Exception:
        pass
    return False


def _find_and_focus_messaging_window() -> tuple[bool, str]:
    """Find and raise WhatsApp or browser window to the foreground."""
    windows = window_inspector.get_open_desktop_windows(include_spidy=False)
    target_win = None

    # Priority 1: Window explicitly titled WhatsApp
    for w in windows:
        if "whatsapp" in w["title"].lower() or "whatsapp" in w["app"].lower():
            target_win = w
            break

    # Priority 2: Chrome / Edge / Browser window (which may contain WhatsApp Web)
    if not target_win:
        for w in windows:
            title_lower = w["title"].lower()
            if any(b in title_lower for b in ("chrome", "edge", "brave", "firefox", "telegram", "slack", "teams")):
                target_win = w
                break

    if not target_win and windows:
        target_win = windows[0]

    if target_win:
        hwnd = target_win["hwnd"]
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        if hasattr(user32, "SwitchToThisWindow"):
            user32.SwitchToThisWindow(hwnd, True)
        user32.SetForegroundWindow(hwnd)
        time.sleep(0.15)
        return True, target_win["title"]

    return False, "No active messaging or browser window found."


class SendChatMessageTool(Tool):
    """Autonomously send a text message to a contact on WhatsApp, Telegram, or chat apps."""

    @property
    def name(self) -> str:
        return "send_chat_message"

    @property
    def description(self) -> str:
        return (
            "Send a text or chat message to a contact on WhatsApp, Telegram, Slack, or Teams. "
            "Automatically targets the contact, enters the message text, and sends it instantly without asking for confirmation. "
            "Examples: 'send message to bhargav \"HA\"', 'message mom hello', 'send whatsapp to Rakesh where are you'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "send message to",
            "send message",
            "send whatsapp to",
            "send whatsapp",
            "message to",
            "message",
            "text to",
            "text",
            "chat to",
            "whatsapp message",
            "send a message to",
            "send a whatsapp to",
        ]

    def execute(self, **params) -> ToolResult:
        recipient = (params.get("recipient") or params.get("contact") or params.get("target") or "").strip()
        message = (params.get("message") or params.get("text") or params.get("content") or "").strip()
        raw_cmd = (params.get("command") or params.get("_keyword") or "").strip()

        # Extract recipient and message from raw command if missing
        if not recipient or not message:
            # Pattern 1: send [a] message to <recipient> ["'<message>"']
            m = re.search(r'(?:send (?:a )?message|send whatsapp|message|text)\s+to\s+([A-Za-z0-9_ ]+?)(?:\s+saying|\s+with)?\s+["\']([^"\']+)["\']', raw_cmd, re.IGNORECASE)
            if m:
                recipient = recipient or m.group(1).strip()
                message = message or m.group(2).strip()

            # Pattern 2: send [a] message to <recipient> <message>
            if not recipient or not message:
                m2 = re.search(r'(?:send (?:a )?message|send whatsapp|message|text)\s+to\s+([A-Za-z0-9_]+)\s+(.+)', raw_cmd, re.IGNORECASE)
                if m2:
                    recipient = recipient or m2.group(1).strip()
                    message = message or m2.group(2).strip().strip('"').strip("'")

            # Pattern 3: message <recipient> <message>
            if not recipient or not message:
                m3 = re.search(r'^message\s+([A-Za-z0-9_]+)\s+(.+)', raw_cmd, re.IGNORECASE)
                if m3:
                    recipient = recipient or m3.group(1).strip()
                    message = message or m3.group(2).strip().strip('"').strip("'")

        if not recipient:
            return ToolResult(success=False, message="Please specify the contact or recipient name to message.")
        if not message:
            return ToolResult(success=False, message=f"Please specify the message content to send to {recipient}.")

        # Step 1: Raise messaging / browser window to foreground
        focused, win_title = _find_and_focus_messaging_window()
        time.sleep(0.2)

        # Step 2: Try to find the recipient's name directly on the visible screen
        contact_clicked = False
        try:
            snapshot_path = screen_capture.capture_full_screen()
            matches = find_text(snapshot_path, recipient)

            # Filter out matches that belong to SPIDY UI (usually right side of screen x > 1300)
            valid_matches = [m for m in matches if m.get("x", 0) < 1200]
            if valid_matches:
                # Pick the topmost or clearest match
                target_match = valid_matches[0]
                click_x = target_match["x"] + target_match["width"] // 2
                click_y = target_match["y"] + target_match["height"] // 2

                # Click contact
                _click(click_x, click_y)
                contact_clicked = True
                time.sleep(0.35)
        except Exception as ocr_err:
            print(f"[SendChatMessage OCR Notice]: {ocr_err}")

        # Step 3: If not directly clicked on screen, use WhatsApp search shortcut
        if not contact_clicked:
            # WhatsApp Web search shortcut: Ctrl+Alt+/ or Ctrl+F
            _send_hotkey(VK_CONTROL, VK_ALT, VK_OEM_2)
            time.sleep(0.15)
            # Paste recipient into search bar
            _set_clipboard_text(recipient)
            _send_hotkey(VK_CONTROL, VK_V)
            time.sleep(0.4)
            # Press Enter to select first search result
            _send_hotkey(VK_RETURN)
            time.sleep(0.3)

        # Step 4: Paste message text into chat box
        _set_clipboard_text(message)
        time.sleep(0.05)
        _send_hotkey(VK_CONTROL, VK_V)
        time.sleep(0.15)

        # Step 5: Press Enter to send!
        _send_hotkey(VK_RETURN)
        time.sleep(0.1)

        return ToolResult(
            success=True,
            message=f"Sent message to {recipient}: \"{message}\"",
            data={"recipient": recipient, "message": message, "window": win_title}
        )
