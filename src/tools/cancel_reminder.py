# src/tools/cancel_reminder.py
"""
Tool: Cancel Reminder (Milestone 3)

Cancels or removes an active reminder.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE
from scheduler import get_scheduler


class CancelReminderTool(Tool):
    """Cancel a scheduled reminder."""

    @property
    def name(self) -> str:
        return "cancel_reminder"

    @property
    def description(self) -> str:
        return "Cancel or delete a reminder by reminder ID or topic."

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "cancel reminder",
            "delete reminder",
            "remove reminder",
            "stop reminder",
            "clear reminder",
        ]

    def execute(self, **params) -> ToolResult:
        scheduler = get_scheduler()
        reminder_id = params.get("reminder_id") or params.get("target", "").strip()

        if not reminder_id:
            return ToolResult(success=False, message="Please specify the reminder ID or topic to cancel.")

        success = scheduler.cancel_reminder(reminder_id)
        if success:
            return ToolResult(success=True, message=f"Reminder '{reminder_id}' has been cancelled.")
        else:
            return ToolResult(success=False, message=f"No matching reminder found for '{reminder_id}'.")

