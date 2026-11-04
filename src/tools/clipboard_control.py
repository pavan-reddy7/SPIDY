# src/tools/clipboard_control.py
"""
Tool: Clipboard Control (Phase V3.8)

Read, write, or clear Windows clipboard text natively via win32clipboard.
Zero external bloat, instantaneous access.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE

try:
    import win32clipboard
    import win32con
    CLIPBOARD_AVAILABLE = True
except ImportError:
    CLIPBOARD_AVAILABLE = False


def read_clipboard_text() -> str:
    """Read plain text from Windows clipboard."""
    if not CLIPBOARD_AVAILABLE:
        return ""
    try:
        win32clipboard.OpenClipboard()
        if win32clipboard.IsClipboardFormatAvailable(win32con.CF_UNICODETEXT):
            text = win32clipboard.GetClipboardData(win32con.CF_UNICODETEXT)
            return text or ""
        return ""
    finally:
        try:
            win32clipboard.CloseClipboard()
        except Exception:
            pass


def write_clipboard_text(text: str) -> bool:
    """Copy text into Windows clipboard."""
    if not CLIPBOARD_AVAILABLE:
        return False
    try:
        win32clipboard.OpenClipboard()
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32con.CF_UNICODETEXT, text)
        return True
    finally:
        try:
            win32clipboard.CloseClipboard()
        except Exception:
            pass


def clear_clipboard() -> bool:
    """Clear all data from Windows clipboard."""
    if not CLIPBOARD_AVAILABLE:
        return False
    try:
        win32clipboard.OpenClipboard()
        win32clipboard.EmptyClipboard()
        return True
    finally:
        try:
            win32clipboard.CloseClipboard()
        except Exception:
            pass


class ClipboardControlTool(Tool):
    """Read, copy, or clear the system clipboard."""

    @property
    def name(self) -> str:
        return "clipboard_control"

    @property
    def description(self) -> str:
        return (
            "Read what is copied on your clipboard, copy text to clipboard, or clear clipboard. "
            "Actions: 'read', 'copy', 'clear'. "
            "Examples: 'what is on my clipboard?', 'read clipboard', 'copy hello to clipboard', 'clear clipboard'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "clipboard",
            "read clipboard",
            "what is on my clipboard",
            "what's on my clipboard",
            "copy to clipboard",
            "copy this",
            "get clipboard",
            "clear clipboard",
            "empty clipboard",
            "paste text",
        ]

    def execute(self, **params) -> ToolResult:
        if not CLIPBOARD_AVAILABLE:
            return ToolResult(success=False, message="Clipboard service unavailable (pywin32 required).")

        action = params.get("action", "").lower().strip()
        text = params.get("text") or params.get("target") or ""
        keyword = params.get("_keyword", "").lower()

        # Infer action if not explicit
        if not action:
            if any(k in keyword for k in ("clear", "empty")):
                action = "clear"
            elif any(k in keyword for k in ("copy", "set")) or text:
                action = "copy"
            else:
                action = "read"

        if action == "read":
            content = read_clipboard_text()
            if content:
                preview = content if len(content) <= 300 else content[:300] + "..."
                return ToolResult(
                    success=True,
                    message=f"Current clipboard contents:\n\n{preview}",
                    data={"text": content, "length": len(content)}
                )
            return ToolResult(success=True, message="Your clipboard is currently empty.", data={"text": ""})

        elif action in ("copy", "write", "set"):
            if not text:
                return ToolResult(success=False, message="Please specify text to copy to the clipboard.")
            write_clipboard_text(text)
            return ToolResult(
                success=True,
                message=f"Copied to clipboard: \"{text[:100]}\"",
                data={"copied": text}
            )

        elif action == "clear":
            clear_clipboard()
            return ToolResult(success=True, message="Clipboard cleared successfully.")

        return ToolResult(success=False, message=f"Unknown clipboard action: '{action}'. Use read, copy, or clear.")
