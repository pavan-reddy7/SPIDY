# src/tools/mouse_click.py
"""
Tool: Click on Screen (Phase V3.8 - Jarvis Suite)

Clicks on any UI button, link, text, or coordinates on the Windows screen.
Finds the target visually using high-speed OCR or accepts direct (x, y) coordinates.
Zero permission friction.
"""

import ctypes
import os
import re
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE
import screen_capture
from ocr_engine import find_text

user32 = ctypes.windll.user32

MOUSEEVENTF_LEFTDOWN   = 0x0002
MOUSEEVENTF_LEFTUP     = 0x0004
MOUSEEVENTF_RIGHTDOWN  = 0x0008
MOUSEEVENTF_RIGHTUP    = 0x0010


def _perform_click(x: int, y: int, click_type: str = "left") -> None:
    """Move cursor and perform mouse click at (x, y)."""
    user32.SetCursorPos(int(x), int(y))
    time.sleep(0.04)

    if click_type == "right":
        user32.mouse_event(MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
        time.sleep(0.05)
        user32.mouse_event(MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)
    elif click_type == "double":
        user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        time.sleep(0.04)
        user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        time.sleep(0.08)
        user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        time.sleep(0.04)
        user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
    else:  # left click
        user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        time.sleep(0.05)
        user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)


class ClickOnScreenTool(Tool):
    """Click on any visible button, text element, or coordinates on the Windows screen."""

    @property
    def name(self) -> str:
        return "click_on_screen"

    @property
    def description(self) -> str:
        return (
            "Click on a visible button, text element, or screen coordinates. "
            "Examples: 'click on Bhargav', 'click Submit button', 'click at 350, 770', 'double click text'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "click on",
            "click on screen",
            "click button",
            "click at",
            "click the",
            "left click",
            "double click",
            "right click",
            "press button on screen",
        ]

    def execute(self, **params) -> ToolResult:
        target = (params.get("target") or params.get("element") or params.get("text") or "").strip()
        click_type = (params.get("action") or params.get("button") or "left").lower().strip()
        raw_cmd = (params.get("command") or params.get("_keyword") or "").lower()

        # Extract target from raw command if missing
        if not target and raw_cmd:
            for trigger in ["click on button", "click on", "click the", "click at", "click"]:
                if trigger in raw_cmd:
                    target = raw_cmd.split(trigger, 1)[1].strip()
                    break

        if not target:
            return ToolResult(success=False, message="Please specify what element or coordinates to click on.")

        # Check for explicit coordinates format (e.g. '350, 770' or 'x=350 y=770')
        coord_match = re.search(r'(\d{1,4})\s*[,x\s]\s*(\d{1,4})', target)
        if coord_match:
            cx = int(coord_match.group(1))
            cy = int(coord_match.group(2))
            _perform_click(cx, cy, click_type)
            return ToolResult(
                success=True,
                message=f"Clicked at coordinates ({cx}, {cy}).",
                data={"x": cx, "y": cy, "action": click_type}
            )

        # Visual OCR search on screen
        try:
            snapshot_path = screen_capture.capture_full_screen()
            matches = find_text(snapshot_path, target)

            if not matches:
                return ToolResult(
                    success=False,
                    message=f"Could not find '{target}' visible on screen to click."
                )

            # Choose best match
            match = matches[0]
            cx = match["x"] + match["width"] // 2
            cy = match["y"] + match["height"] // 2

            _perform_click(cx, cy, click_type)
            return ToolResult(
                success=True,
                message=f"Clicked on '{match.get('text', target)}' at ({cx}, {cy}).",
                data={"text": match.get("text"), "x": cx, "y": cy, "action": click_type}
            )
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to click on '{target}': {e}")
