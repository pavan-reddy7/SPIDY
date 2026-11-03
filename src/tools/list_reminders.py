# src/tools/list_reminders.py
"""
Tool: List Reminders (Milestone 3)

Displays currently active reminders and scheduled jobs.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_SAFE
from scheduler import get_scheduler


class ListRemindersTool(Tool):
    """View active scheduled reminders."""

    @property
    def name(self) -> str:
        return "list_reminders"

    @property
    def description(self) -> str:
        return "List all active scheduled reminders and recurring alerts."

    @property
    def permission_level(self) -> str:
        return PERMISSION_SAFE

    @property
    def keywords(self) -> list[str]:
        return [
            "list reminders",
            "show reminders",
            "view reminders",
            "what are my reminders",
            "check reminders",
            "active reminders",
        ]

    def execute(self, **params) -> ToolResult:
        scheduler = get_scheduler()
        include_completed = params.get("include_completed", False)
        items = scheduler.list_reminders(include_completed=include_completed)

        if not items:
            return ToolResult(success=True, message="You have no active reminders scheduled.")

        lines = ["Active Reminders:"]
        for idx, item in enumerate(items, 1):
            rec = f" [repeats {item['recurring']}]" if item.get("recurring") else ""
            lines.append(f"{idx}. {item.get('text')} — Due: {item.get('due_time')}{rec} (ID: {item.get('id')})")

        return ToolResult(success=True, message="\n".join(lines), data={"reminders": items})

