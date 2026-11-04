# src/tools/display_brightness.py
"""
Tool: Display Brightness Control (Phase V3.8)

Queries and adjusts Windows screen brightness natively via PowerShell WmiMonitorBrightness.
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE


def get_current_brightness() -> int | None:
    """Query current screen brightness percentage (0-100)."""
    try:
        cmd = "(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness).CurrentBrightness"
        out = subprocess.check_output(["powershell", "-NoProfile", "-Command", cmd], text=True, timeout=3.0).strip()
        if out.isdigit():
            return int(out)
    except Exception:
        pass
    return None


def set_screen_brightness(level: int) -> bool:
    """Set screen brightness percentage (clamped 0-100)."""
    clamped = max(0, min(100, int(level)))
    try:
        cmd = f"(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods).WmiSetBrightness(1, {clamped})"
        subprocess.check_call(["powershell", "-NoProfile", "-Command", cmd], timeout=4.0)
        return True
    except Exception:
        return False


class DisplayBrightnessTool(Tool):
    """Adjust or check the screen brightness."""

    @property
    def name(self) -> str:
        return "display_brightness"

    @property
    def description(self) -> str:
        return (
            "Check or adjust laptop screen brightness. "
            "Examples: 'set brightness to 70%', 'increase brightness', 'dim screen', 'what is screen brightness?'"
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "brightness",
            "set brightness",
            "screen brightness",
            "dim screen",
            "increase brightness",
            "decrease brightness",
            "adjust brightness",
            "display brightness",
        ]

    def execute(self, **params) -> ToolResult:
        raw_cmd = (params.get("command") or params.get("target") or "").lower()
        level_param = params.get("level")

        curr = get_current_brightness()

        # If explicit level given (e.g. 70 or "70%")
        if level_param is not None:
            try:
                target_val = int(str(level_param).replace("%", "").strip())
                ok = set_screen_brightness(target_val)
                if ok:
                    return ToolResult(success=True, message=f"Screen brightness adjusted to {target_val}%.", data={"brightness": target_val})
                return ToolResult(success=False, message="Unable to adjust screen brightness on this display hardware.")
            except Exception as e:
                return ToolResult(success=False, message=f"Invalid brightness value: {e}")

        # Check for relative adjustments (dim, increase, decrease)
        if "dim" in raw_cmd or "lower" in raw_cmd or "decrease" in raw_cmd:
            target_val = max(10, (curr or 50) - 20)
            ok = set_screen_brightness(target_val)
            if ok:
                return ToolResult(success=True, message=f"Screen dimmed to {target_val}%.", data={"brightness": target_val})
        elif "increase" in raw_cmd or "up" in raw_cmd or "higher" in raw_cmd or "brighter" in raw_cmd:
            target_val = min(100, (curr or 50) + 20)
            ok = set_screen_brightness(target_val)
            if ok:
                return ToolResult(success=True, message=f"Screen brightness increased to {target_val}%.", data={"brightness": target_val})

        # Check for extracted number in text (e.g. "set brightness to 80")
        import re
        num_match = re.search(r'\b(100|[1-9]?[0-9])%?\b', raw_cmd)
        if num_match and any(w in raw_cmd for w in ("set", "to", "make")):
            target_val = int(num_match.group(1))
            ok = set_screen_brightness(target_val)
            if ok:
                return ToolResult(success=True, message=f"Screen brightness set to {target_val}%.", data={"brightness": target_val})

        # Default: Report current brightness
        if curr is not None:
            return ToolResult(success=True, message=f"Current display brightness is {curr}%.", data={"brightness": curr})

        return ToolResult(success=True, message="Display brightness query complete (external monitor / fixed backlight).")

