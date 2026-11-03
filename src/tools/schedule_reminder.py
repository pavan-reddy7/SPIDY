# src/tools/schedule_reminder.py
"""
Tool: Schedule Reminder (Milestone 3)

Schedules a reminder or recurring alert with persistent storage.
"""

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE
from scheduler import get_scheduler


class ScheduleReminderTool(Tool):
    """Schedule a persistent reminder or alarm."""

    @property
    def name(self) -> str:
        return "schedule_reminder"

    @property
    def description(self) -> str:
        return (
            "Schedule a reminder or task for a future time. "
            "Examples: 'remind me in 20 minutes to check oven', 'remind me at 6 PM to call Dad', 'daily reminder at 9 AM to take vitamins'."
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "remind me in",
            "remind me at",
            "remind me to",
            "schedule reminder",
            "set reminder",
            "set a reminder",
            "create reminder",
        ]

    def execute(self, **params) -> ToolResult:
        scheduler = get_scheduler()

        # If LLM passed explicit parameters
        text = params.get("text", "")
        due = params.get("due", "")
        recurring = params.get("recurring", None)

        target = params.get("target", "")
        if not text and target:
            # Parse target string: e.g. "in 30 minutes to check the build"
            # or "at 6 PM to call Dad"
            time_match = re.search(r"^(in\s+\d+\s*(?:sec|min|hour|day)s?|at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?|tomorrow\s+at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?)\s+(?:to\s+)?(.*)$", target, re.IGNORECASE)
            if time_match:
                due = time_match.group(1).strip()
                text = time_match.group(2).strip()
            else:
                to_split = re.split(r"\s+to\s+", target, maxsplit=1, flags=re.IGNORECASE)
                if len(to_split) == 2:
                    due = to_split[0].strip()
                    text = to_split[1].strip()
                else:
                    text = target
                    due = "in 1 hour"

        if not text:
            return ToolResult(success=False, message="Please specify what to remind you about.")

        if not due:
            due = "in 1 hour"

        # Check for recurring keywords
        if "daily" in target.lower() or "every day" in target.lower():
            recurring = "daily"
        elif "hourly" in target.lower() or "every hour" in target.lower():
            recurring = "hourly"
        elif "weekly" in target.lower() or "every week" in target.lower():
            recurring = "weekly"

        try:
            item = scheduler.add_reminder(text=text, due=due, recurring=recurring)
            rec_str = f" (repeating {recurring})" if recurring else ""
            msg = f"Reminder scheduled{rec_str}: '{item['text']}' for {item['due_time']}."
            return ToolResult(success=True, message=msg, data=item)
        except Exception as e:
            return ToolResult(success=False, message=f"Failed to schedule reminder: {e}")

