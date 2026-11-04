# src/tools/focus_window.py
"""
Tool: Focus Window (Phase V3.8)

Brings any background application or window to the foreground instantly.
Bypasses Windows foreground lock timeouts using Win32 SwitchToThisWindow and SetForegroundWindow.
"""

import ctypes
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE
import window_inspector

user32 = ctypes.windll.user32
SW_RESTORE = 9


def bring_window_to_foreground(target_query: str) -> tuple[bool, str]:
    """Find a window matching target_query and bring it to the foreground."""
    query_lower = target_query.lower().strip()
    windows = window_inspector.get_open_desktop_windows(include_spidy=False)

    if not windows:
        return False, "No background applications found to focus."

    # Priority 1: Match application name or window title
    matched_win = None
    for w in windows:
        app_lower = w["app"].lower()
        title_lower = w["title"].lower()
        if query_lower in app_lower or query_lower in title_lower:
            matched_win = w
            break

    # Priority 2: Word-based partial match
    if not matched_win:
        words = query_lower.split()
        for w in windows:
            haystack = (w["app"] + " " + w["title"]).lower()
            if any(word in haystack for word in words if len(word) > 2):
                matched_win = w
                break

    if not matched_win:
        available = ", ".join(f"{w['app']} (\"{w['title'][:25]}\")" for w in windows[:5])
        return False, f"Could not find a window matching '{target_query}'. Open windows: {available}"

    hwnd = matched_win["hwnd"]
    try:
        # Restore if minimized
        user32.ShowWindow(hwnd, SW_RESTORE)
        # Force foreground switch bypassing Windows lock
        if hasattr(user32, "SwitchToThisWindow"):
            user32.SwitchToThisWindow(hwnd, True)
        user32.SetForegroundWindow(hwnd)
        return True, f"Switched to {matched_win['app']}: \"{matched_win['title']}\""
    except Exception as e:
        return False, f"Failed to focus window: {e}"


class FocusWindowTool(Tool):
    """Switch to or focus any open desktop application or window."""

    @property
    def name(self) -> str:
        return "focus_window"

    @property
    def description(self) -> str:
        return (
            "Bring an open application or background window to the front. "
            "Examples: 'switch to chrome', 'bring vs code to front', 'focus meet', 'switch to terminal'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "switch to",
            "focus window",
            "bring to front",
            "switch window",
            "focus",
            "bring to foreground",
            "switch app",
            "go to window",
        ]

    def execute(self, **params) -> ToolResult:
        target = params.get("target") or params.get("app") or params.get("window") or ""
        keyword = params.get("_keyword", "")

        # If target is empty, extract from raw prompt or keyword
        if not target and keyword:
            raw = (params.get("raw") or "").lower()
            if keyword in raw:
                target = raw.split(keyword, 1)[1].strip()

        if not target:
            # If no target specified, show available windows to switch to
            windows = window_inspector.get_open_desktop_windows(include_spidy=False)
            if windows:
                listing = "\n".join(f"- {w['app']}: \"{w['title']}\"" for w in windows)
                return ToolResult(
                    success=True,
                    message=f"Specify which window to focus. Currently open:\n{listing}",
                    data={"windows": windows}
                )
            return ToolResult(success=False, message="Please specify an application or window to switch to.")

        success, msg = bring_window_to_foreground(target)
        return ToolResult(
            success=success,
            message=msg,
            data={"target": target}
        )

