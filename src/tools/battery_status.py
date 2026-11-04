# src/tools/battery_status.py
"""
Tool: Battery & Power Status (Phase V3.8)

Checks Windows laptop battery level, charging/AC power state, and estimated remaining time.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False


class BatteryStatusTool(Tool):
    """Retrieve laptop battery percentage, power plugged state, and health."""

    @property
    def name(self) -> str:
        return "battery_status"

    @property
    def description(self) -> str:
        return (
            "Check laptop battery percentage, charging state, and power status. "
            "Examples: 'battery status', 'how much battery is left?', 'is my laptop charging?'"
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "battery",
            "battery status",
            "battery percentage",
            "how much battery",
            "check battery",
            "is laptop charging",
            "is it charging",
            "power status",
            "power plugged",
            "battery level",
        ]

    def execute(self, **params) -> ToolResult:
        if not PSUTIL_AVAILABLE:
            return ToolResult(success=False, message="psutil is not available to sample battery.")

        battery = psutil.sensors_battery()
        if battery is None:
            return ToolResult(
                success=True,
                message="No battery detected on this system (desktop workstation running on direct AC power).",
                data={"has_battery": False, "power_plugged": True}
            )

        pct = battery.percent
        plugged = battery.power_plugged
        secs = battery.secsleft

        status_str = "Plugged in & Charging" if plugged else "Discharging on Battery"
        time_str = ""
        if secs > 0 and not plugged:
            hrs = secs // 3600
            mins = (secs % 3600) // 60
            time_str = f" (~{hrs}h {mins}m remaining)"

        msg = f"Battery Level: {pct}% [{status_str}]{time_str}."
        if pct <= 20 and not plugged:
            msg += " Warning: Battery is running low, Sir. Please connect your charger."

        return ToolResult(
            success=True,
            message=msg,
            data={
                "percent": pct,
                "power_plugged": plugged,
                "seconds_left": secs,
                "status": status_str,
            }
        )

